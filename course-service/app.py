# Type hints and annotations
from __future__ import annotations

import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, date
from decimal import Decimal
import logging
from typing import Optional, Dict, Any, List
from pymongo import MongoClient
from bson import ObjectId

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# MongoDB configuration
try:
    MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/')
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    client.admin.command('ismaster')
    db = client['education_platform']
    courses_collection = db['courses']
    logger.info("Successfully connected to MongoDB")
except Exception as e:
    logger.error(f"Failed to connect to MongoDB: {str(e)}")
    courses_collection = None

# MongoDB Helper Functions
def course_to_dict(course_doc: Dict[str, Any]) -> Dict[str, Any]:
    """Convert MongoDB document to API response format"""
    if course_doc:
        course_doc['id'] = str(course_doc['_id'])
        del course_doc['_id']
        
        # Convert date fields to ISO format if they exist
        for date_field in ['start_date', 'end_date', 'created_at', 'updated_at']:
            if date_field in course_doc and course_doc[date_field]:
                if hasattr(course_doc[date_field], 'isoformat'):
                    course_doc[date_field] = course_doc[date_field].isoformat()
    
    return course_doc

def create_course_document(data: Dict[str, Any]) -> Dict[str, Any]:
    """Create a course document for MongoDB"""
    now = datetime.utcnow()
    
    # Parse dates if provided
    start_date = None
    end_date = None
    
    if data.get('start_date'):
        try:
            start_date = datetime.fromisoformat(data['start_date'])
        except ValueError:
            start_date = data['start_date']
    
    if data.get('end_date'):
        try:
            end_date = datetime.fromisoformat(data['end_date'])
        except ValueError:
            end_date = data['end_date']
    
    return {
        'course_code': data['course_code'],
        'title': data['title'],
        'description': data.get('description'),
        'instructor': data['instructor'],
        'category': data['category'],
        'credits': data.get('credits', 3),
        'duration_weeks': data.get('duration_weeks', 12),
        'difficulty_level': data.get('difficulty_level', 'beginner'),
        'price': float(data.get('price', 0.0)),
        'max_students': data.get('max_students', 100),
        'prerequisites': data.get('prerequisites'),
        'learning_outcomes': data.get('learning_outcomes'),
        'start_date': start_date,
        'end_date': end_date,
        'status': data.get('status', 'active'),
        'created_at': now,
        'updated_at': now
    }

# Routes
@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'course-management-service',
        'timestamp': datetime.utcnow().isoformat()
    }), 200

@app.route('/', methods=['GET'])
def root():
    """Root endpoint - API information"""
    return jsonify({
        'service': 'Course Management Service',
        'version': '1.0.0',
        'status': 'running',
        'database': 'MongoDB',
        'endpoints': {
            'health': '/health',
            'courses': '/courses',
            'course_by_id': '/courses/{id}',
            'courses_by_category': '/courses/category/{category}'
        },
        'documentation': 'See API_DOCUMENTATION.md for details'
    }), 200

@app.route('/courses', methods=['GET'])
def get_courses():
    """Get all courses with optional filtering"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        category_filter = request.args.get('category')
        status_filter = request.args.get('status')
        
        # Build MongoDB query
        query_filter = {}
        if category_filter:
            query_filter['category'] = category_filter
        if status_filter:
            query_filter['status'] = status_filter
        
        # Calculate pagination
        skip = (page - 1) * per_page
        
        # Get courses with pagination
        courses_cursor = courses_collection.find(query_filter).skip(skip).limit(per_page)
        total_count = courses_collection.count_documents(query_filter)
        
        # Convert to list and format
        courses_list = []
        for course in courses_cursor:
            courses_list.append(course_to_dict(course))
        
        total_pages = (total_count + per_page - 1) // per_page
        
        return jsonify({
            'courses': courses_list,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total_count,
                'pages': total_pages
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching courses: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/courses', methods=['POST'])
def create_course():
    """Create a new course"""
    try:
        data: Optional[Dict[str, Any]] = request.get_json()
        if not data:
            return jsonify({'error': 'Invalid JSON data'}), 400
        
        # Validate required fields
        required_fields = ['course_code', 'title', 'instructor', 'category']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Check if course_code already exists
        existing_course = courses_collection.find_one({'course_code': data['course_code']})
        if existing_course:
            return jsonify({'error': 'Course code already exists'}), 409
        
        # Create course document
        course_doc = create_course_document(data)
        
        # Insert into MongoDB
        result = courses_collection.insert_one(course_doc)
        
        # Get the created course
        created_course = courses_collection.find_one({'_id': result.inserted_id})
        
        logger.info(f"Created course: {data['course_code']}")
        
        return jsonify(course_to_dict(created_course)), 201
        
    except Exception as e:
        logger.error(f"Error creating course: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/courses/<string:course_id>', methods=['GET'])
def get_course(course_id: str):
    """Get a course by ID"""
    try:
        # Try to find by MongoDB ObjectId or by course_code
        if ObjectId.is_valid(course_id):
            course = courses_collection.find_one({'_id': ObjectId(course_id)})
        else:
            course = courses_collection.find_one({'course_code': course_id})
            if not course:
                try:
                    course = courses_collection.find_one({'id': int(course_id)})
                except ValueError:
                    pass
        
        if not course:
            return jsonify({'error': 'Course not found'}), 404
        
        return jsonify(course_to_dict(course)), 200
        
    except Exception as e:
        logger.error(f"Error fetching course {course_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/courses/<string:course_id>', methods=['PUT'])
def update_course(course_id: str):
    """Update a course"""
    try:
        # Find course
        if ObjectId.is_valid(course_id):
            course = courses_collection.find_one({'_id': ObjectId(course_id)})
            query = {'_id': ObjectId(course_id)}
        else:
            course = courses_collection.find_one({'course_code': course_id})
            query = {'course_code': course_id}
            if not course:
                try:
                    course = courses_collection.find_one({'id': int(course_id)})
                    query = {'id': int(course_id)}
                except ValueError:
                    pass
        
        if not course:
            return jsonify({'error': 'Course not found'}), 404
        
        data: Optional[Dict[str, Any]] = request.get_json()
        if not data:
            return jsonify({'error': 'Invalid JSON data'}), 400
        
        # Prepare update data
        update_data = {}
        updatable_fields = ['title', 'description', 'instructor', 'category', 'credits', 
                           'duration_weeks', 'difficulty_level', 'price', 'max_students', 
                           'prerequisites', 'learning_outcomes', 'status']
        
        for field in updatable_fields:
            if field in data:
                if field == 'price':
                    update_data[field] = float(data[field])
                else:
                    update_data[field] = data[field]
        
        # Handle dates
        for date_field in ['start_date', 'end_date']:
            if date_field in data:
                try:
                    update_data[date_field] = datetime.fromisoformat(data[date_field])
                except ValueError:
                    update_data[date_field] = data[date_field]
        
        update_data['updated_at'] = datetime.utcnow()
        
        # Update in MongoDB
        courses_collection.update_one(query, {'$set': update_data})
        
        # Get updated course
        updated_course = courses_collection.find_one(query)
        
        logger.info(f"Updated course {course_id}")
        return jsonify(course_to_dict(updated_course)), 200
        
    except Exception as e:
        logger.error(f"Error updating course {course_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/courses/<string:course_id>', methods=['DELETE'])
def delete_course(course_id: str):
    """Delete a course"""
    try:
        # Find and delete course
        if ObjectId.is_valid(course_id):
            result = courses_collection.delete_one({'_id': ObjectId(course_id)})
        else:
            result = courses_collection.delete_one({'course_code': course_id})
            if result.deleted_count == 0:
                try:
                    result = courses_collection.delete_one({'id': int(course_id)})
                except ValueError:
                    pass
        
        if result.deleted_count == 0:
            return jsonify({'error': 'Course not found'}), 404
        
        logger.info(f"Deleted course {course_id}")
        return jsonify({'message': 'Course deleted successfully'}), 200
        
    except Exception as e:
        logger.error(f"Error deleting course {course_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/courses/category/<string:category>', methods=['GET'])
def get_courses_by_category(category: str):
    """Get courses by category"""
    try:
        courses_cursor = courses_collection.find({'category': category})
        courses_list = []
        for course in courses_cursor:
            courses_list.append(course_to_dict(course))
        
        return jsonify({
            'courses': courses_list,
            'category': category,
            'count': len(courses_list)
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching courses by category {category}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    logger.info("Starting Course Management Service with MongoDB")
    app.run(host='0.0.0.0', port=5002, debug=True)
