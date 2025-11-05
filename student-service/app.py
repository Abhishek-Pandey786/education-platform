# Type hints and annotations
from __future__ import annotations

import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, date
import logging
from typing import Optional, Dict, Any, Union
from pymongo import MongoClient
from bson import ObjectId

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# MongoDB configuration
MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/')
client = MongoClient(MONGO_URI)
db = client['education_platform']  # Database name
students_collection = db['students']  # Collection name

# MongoDB Helper Functions
def student_to_dict(student_doc: Dict[str, Any]) -> Dict[str, Any]:
    """Convert MongoDB document to API response format"""
    if student_doc:
        student_doc['id'] = str(student_doc['_id'])  # Convert ObjectId to string
        del student_doc['_id']  # Remove MongoDB's _id field
        
        # Convert date fields to ISO format if they exist
        if 'date_of_birth' in student_doc and student_doc['date_of_birth']:
            if isinstance(student_doc['date_of_birth'], str):
                student_doc['date_of_birth'] = student_doc['date_of_birth']
            else:
                student_doc['date_of_birth'] = student_doc['date_of_birth'].isoformat()
        
        if 'enrollment_date' in student_doc and student_doc['enrollment_date']:
            student_doc['enrollment_date'] = student_doc['enrollment_date'].isoformat()
        
        if 'created_at' in student_doc and student_doc['created_at']:
            student_doc['created_at'] = student_doc['created_at'].isoformat()
        
        if 'updated_at' in student_doc and student_doc['updated_at']:
            student_doc['updated_at'] = student_doc['updated_at'].isoformat()
    
    return student_doc

def create_student_document(data: Dict[str, Any]) -> Dict[str, Any]:
    """Create a student document for MongoDB"""
    now = datetime.utcnow()
    
    # Parse date if provided
    date_of_birth = None
    if data.get('date_of_birth'):
        try:
            date_of_birth = datetime.fromisoformat(data['date_of_birth']).date().isoformat()
        except ValueError:
            date_of_birth = data['date_of_birth']  # Keep as string if invalid
    
    return {
        'student_id': data['student_id'],
        'first_name': data['first_name'],
        'last_name': data['last_name'],
        'email': data['email'],
        'phone': data.get('phone'),
        'date_of_birth': date_of_birth,
        'enrollment_date': now,
        'status': data.get('status', 'active'),
        'address': data.get('address'),
        'created_at': now,
        'updated_at': now
    }

# Routes

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'student-management-service',
        'timestamp': datetime.utcnow().isoformat()
    }), 200

@app.route('/', methods=['GET'])
def root():
    """Root endpoint - API information"""
    return jsonify({
        'service': 'Student Management Service',
        'version': '1.0.0',
        'status': 'running',
        'database': 'MongoDB',
        'endpoints': {
            'health': '/health',
            'students': '/students',
            'student_by_id': '/students/{id}',
            'search_students': '/students/search'
        },
        'documentation': 'See API_DOCUMENTATION.md for details'
    }), 200

@app.route('/students', methods=['GET'])
def get_students():
    """Get all students with optional filtering"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        status_filter = request.args.get('status')
        
        # Build MongoDB query
        query_filter = {}
        if status_filter:
            query_filter['status'] = status_filter
        
        # Calculate pagination
        skip = (page - 1) * per_page
        
        # Get students with pagination
        students_cursor = students_collection.find(query_filter).skip(skip).limit(per_page)
        total_count = students_collection.count_documents(query_filter)
        
        # Convert to list and format
        students_list = []
        for student in students_cursor:
            students_list.append(student_to_dict(student))
        
        total_pages = (total_count + per_page - 1) // per_page
        
        return jsonify({
            'students': students_list,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total_count,
                'pages': total_pages
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching students: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/students', methods=['POST'])
def create_student():
    """Create a new student"""
    try:
        data: Optional[Dict[str, Any]] = request.get_json()
        if not data:
            return jsonify({'error': 'Invalid JSON data'}), 400
        
        # Validate required fields
        required_fields = ['student_id', 'first_name', 'last_name', 'email']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Check if student_id or email already exists
        existing_student = students_collection.find_one({
            '$or': [
                {'student_id': data['student_id']},
                {'email': data['email']}
            ]
        })
        
        if existing_student:
            return jsonify({'error': 'Student ID or email already exists'}), 409
        
        # Create student document
        student_doc = create_student_document(data)
        
        # Insert into MongoDB
        result = students_collection.insert_one(student_doc)
        
        # Get the created student
        created_student = students_collection.find_one({'_id': result.inserted_id})
        
        logger.info(f"Created student: {data['student_id']}")
        
        return jsonify(student_to_dict(created_student)), 201
        
    except Exception as e:
        logger.error(f"Error creating student: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/students/<string:student_id>', methods=['GET'])
def get_student(student_id: str):
    """Get a student by ID"""
    try:
        # Try to find by MongoDB ObjectId or by student_id field
        if ObjectId.is_valid(student_id):
            student = students_collection.find_one({'_id': ObjectId(student_id)})
        else:
            # Try to find by student_id field or convert to int for id field
            student = students_collection.find_one({'student_id': student_id})
            if not student:
                try:
                    # Try as integer ID
                    student = students_collection.find_one({'id': int(student_id)})
                except ValueError:
                    pass
        
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        
        return jsonify(student_to_dict(student)), 200
        
    except Exception as e:
        logger.error(f"Error fetching student {student_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/students/<string:student_id>', methods=['PUT'])
def update_student(student_id: str):
    """Update a student"""
    try:
        # Find student
        if ObjectId.is_valid(student_id):
            student = students_collection.find_one({'_id': ObjectId(student_id)})
            query = {'_id': ObjectId(student_id)}
        else:
            student = students_collection.find_one({'student_id': student_id})
            query = {'student_id': student_id}
            if not student:
                try:
                    student = students_collection.find_one({'id': int(student_id)})
                    query = {'id': int(student_id)}
                except ValueError:
                    pass
        
        if not student:
            return jsonify({'error': 'Student not found'}), 404
        
        data: Optional[Dict[str, Any]] = request.get_json()
        if not data:
            return jsonify({'error': 'Invalid JSON data'}), 400
        
        # Check for duplicate email if email is being updated
        if 'email' in data and data['email'] != student.get('email'):
            existing = students_collection.find_one({
                'email': data['email'],
                '_id': {'$ne': student['_id']}
            })
            if existing:
                return jsonify({'error': 'Email already exists'}), 409
        
        # Prepare update data
        update_data = {}
        updatable_fields = ['first_name', 'last_name', 'email', 'phone', 'status', 'address']
        
        for field in updatable_fields:
            if field in data:
                update_data[field] = data[field]
        
        if 'date_of_birth' in data:
            try:
                update_data['date_of_birth'] = datetime.fromisoformat(data['date_of_birth']).date().isoformat()
            except ValueError:
                update_data['date_of_birth'] = data['date_of_birth']
        
        update_data['updated_at'] = datetime.utcnow()
        
        # Update in MongoDB
        students_collection.update_one(query, {'$set': update_data})
        
        # Get updated student
        updated_student = students_collection.find_one(query)
        
        logger.info(f"Updated student {student_id}")
        return jsonify(student_to_dict(updated_student)), 200
        
    except Exception as e:
        logger.error(f"Error updating student {student_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/students/<string:student_id>', methods=['DELETE'])
def delete_student(student_id: str):
    """Delete a student"""
    try:
        # Find and delete student
        if ObjectId.is_valid(student_id):
            result = students_collection.delete_one({'_id': ObjectId(student_id)})
        else:
            result = students_collection.delete_one({'student_id': student_id})
            if result.deleted_count == 0:
                try:
                    result = students_collection.delete_one({'id': int(student_id)})
                except ValueError:
                    pass
        
        if result.deleted_count == 0:
            return jsonify({'error': 'Student not found'}), 404
        
        logger.info(f"Deleted student {student_id}")
        return jsonify({'message': 'Student deleted successfully'}), 200
        
    except Exception as e:
        logger.error(f"Error deleting student {student_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/students/search', methods=['GET'])
def search_students():
    """Search students by name, email, or student ID"""
    try:
        query_param = request.args.get('query', '').strip()
        if not query_param:
            return jsonify({'error': 'Query parameter is required'}), 400
        
        # MongoDB text search using regex
        search_filter = {
            '$or': [
                {'first_name': {'$regex': query_param, '$options': 'i'}},
                {'last_name': {'$regex': query_param, '$options': 'i'}},
                {'email': {'$regex': query_param, '$options': 'i'}},
                {'student_id': {'$regex': query_param, '$options': 'i'}}
            ]
        }
        
        students_cursor = students_collection.find(search_filter)
        students_list = []
        for student in students_cursor:
            students_list.append(student_to_dict(student))
        
        return jsonify({
            'students': students_list,
            'query': query_param,
            'count': len(students_list)
        }), 200
        
    except Exception as e:
        logger.error(f"Error searching students: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    logger.info("Starting Student Management Service with MongoDB")
    app.run(host='0.0.0.0', port=5001, debug=True)
