# Type hints and annotations
from __future__ import annotations

import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime
import logging
import requests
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
    enrollments_collection = db['enrollments']
    logger.info("Successfully connected to MongoDB")
except Exception as e:
    logger.error(f"Failed to connect to MongoDB: {str(e)}")
    enrollments_collection = None

# Service URLs
STUDENT_SERVICE_URL = os.environ.get('STUDENT_SERVICE_URL', 'http://localhost:5001')
COURSE_SERVICE_URL = os.environ.get('COURSE_SERVICE_URL', 'http://localhost:5002')

# MongoDB Helper Functions
def enrollment_to_dict(enrollment_doc: Dict[str, Any]) -> Dict[str, Any]:
    """Convert MongoDB document to API response format"""
    if enrollment_doc:
        enrollment_doc['id'] = str(enrollment_doc['_id'])
        del enrollment_doc['_id']
        
        # Convert date fields to ISO format if they exist
        for date_field in ['enrollment_date', 'completion_date', 'created_at', 'updated_at']:
            if date_field in enrollment_doc and enrollment_doc[date_field]:
                if hasattr(enrollment_doc[date_field], 'isoformat'):
                    enrollment_doc[date_field] = enrollment_doc[date_field].isoformat()
    
    return enrollment_doc

def create_enrollment_document(data: Dict[str, Any]) -> Dict[str, Any]:
    """Create an enrollment document for MongoDB"""
    now = datetime.utcnow()
    
    return {
        'student_id': str(data['student_id']),  # Store as string for ObjectId compatibility
        'course_id': str(data['course_id']),    # Store as string for ObjectId compatibility
        'enrollment_date': now,
        'status': data.get('status', 'active'),
        'progress_percentage': data.get('progress_percentage', 0.0),
        'grade': data.get('grade'),
        'completion_date': None,
        'payment_status': data.get('payment_status', 'pending'),
        'notes': data.get('notes'),
        'created_at': now,
        'updated_at': now
    }

# Helper functions for inter-service communication
def get_student_details(student_id: str) -> Optional[Dict[str, Any]]:
    """Fetch student details from student service"""
    try:
        response = requests.get(f"{STUDENT_SERVICE_URL}/students/{student_id}", timeout=10)
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        logger.error(f"Error fetching student details for ID {student_id}: {str(e)}")
        return None

def get_course_details(course_id: str) -> Optional[Dict[str, Any]]:
    """Fetch course details from course service"""
    try:
        response = requests.get(f"{COURSE_SERVICE_URL}/courses/{course_id}", timeout=10)
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        logger.error(f"Error fetching course details for ID {course_id}: {str(e)}")
        return None

# Routes
@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'enrollment-service',
        'timestamp': datetime.utcnow().isoformat()
    }), 200

@app.route('/', methods=['GET'])
def root():
    """Root endpoint - API information"""
    return jsonify({
        'service': 'Enrollment Service',
        'version': '1.0.0',
        'status': 'running',
        'database': 'MongoDB',
        'endpoints': {
            'health': '/health',
            'enrollments': '/enrollments',
            'enrollment_by_id': '/enrollments/{id}',
            'student_courses': '/enrollments/student/{student_id}/courses',
            'course_students': '/enrollments/course/{course_id}/students'
        },
        'documentation': 'See API_DOCUMENTATION.md for details'
    }), 200

@app.route('/enrollments', methods=['GET'])
def get_enrollments():
    """Get all enrollments with optional filtering"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        student_id_filter = request.args.get('student_id', type=int)
        course_id_filter = request.args.get('course_id', type=int)
        status_filter = request.args.get('status')
        include_details = request.args.get('include_details', 'false').lower() == 'true'
        
        # Build MongoDB query
        query_filter = {}
        if student_id_filter:
            query_filter['student_id'] = student_id_filter
        if course_id_filter:
            query_filter['course_id'] = course_id_filter
        if status_filter:
            query_filter['status'] = status_filter
        
        # Calculate pagination
        skip = (page - 1) * per_page
        
        # Get enrollments with pagination
        enrollments_cursor = enrollments_collection.find(query_filter).skip(skip).limit(per_page)
        total_count = enrollments_collection.count_documents(query_filter)
        
        # Convert to list and format
        enrollment_list = []
        for enrollment in enrollments_cursor:
            enrollment_dict = enrollment_to_dict(enrollment)
            if include_details:
                student_data = get_student_details(enrollment['student_id'])
                course_data = get_course_details(enrollment['course_id'])
                enrollment_dict['student_details'] = student_data
                enrollment_dict['course_details'] = course_data
            enrollment_list.append(enrollment_dict)
        
        total_pages = (total_count + per_page - 1) // per_page
        
        return jsonify({
            'enrollments': enrollment_list,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total_count,
                'pages': total_pages
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching enrollments: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/enrollments', methods=['POST'])
def create_enrollment():
    """Create a new enrollment"""
    try:
        data: Optional[Dict[str, Any]] = request.get_json()
        if not data:
            return jsonify({'error': 'Invalid JSON data'}), 400
        
        # Validate required fields
        required_fields = ['student_id', 'course_id']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Verify student exists
        student_data = get_student_details(data['student_id'])
        if not student_data:
            return jsonify({'error': 'Student not found'}), 404
        
        # Verify course exists
        course_data = get_course_details(data['course_id'])
        if not course_data:
            return jsonify({'error': 'Course not found'}), 404
        
        # Check if enrollment already exists
        existing_enrollment = enrollments_collection.find_one({
            'student_id': data['student_id'],
            'course_id': data['course_id']
        })
        
        if existing_enrollment:
            return jsonify({'error': 'Student is already enrolled in this course'}), 409
        
        # Create enrollment document
        enrollment_doc = create_enrollment_document(data)
        
        # Insert into MongoDB
        result = enrollments_collection.insert_one(enrollment_doc)
        
        # Get the created enrollment
        created_enrollment = enrollments_collection.find_one({'_id': result.inserted_id})
        
        logger.info(f"Created enrollment: Student {data['student_id']} -> Course {data['course_id']}")
        
        # Return enrollment with details
        enrollment_dict = enrollment_to_dict(created_enrollment)
        enrollment_dict['student_details'] = student_data
        enrollment_dict['course_details'] = course_data
        
        return jsonify(enrollment_dict), 201
        
    except Exception as e:
        logger.error(f"Error creating enrollment: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/enrollments/<string:enrollment_id>', methods=['GET'])
def get_enrollment(enrollment_id: str):
    """Get an enrollment by ID"""
    try:
        # Find enrollment
        if ObjectId.is_valid(enrollment_id):
            enrollment = enrollments_collection.find_one({'_id': ObjectId(enrollment_id)})
        else:
            try:
                enrollment = enrollments_collection.find_one({'id': int(enrollment_id)})
            except ValueError:
                return jsonify({'error': 'Invalid enrollment ID'}), 400
        
        if not enrollment:
            return jsonify({'error': 'Enrollment not found'}), 404
        
        include_details = request.args.get('include_details', 'false').lower() == 'true'
        
        enrollment_dict = enrollment_to_dict(enrollment)
        if include_details:
            student_data = get_student_details(enrollment['student_id'])
            course_data = get_course_details(enrollment['course_id'])
            enrollment_dict['student_details'] = student_data
            enrollment_dict['course_details'] = course_data
        
        return jsonify(enrollment_dict), 200
        
    except Exception as e:
        logger.error(f"Error fetching enrollment {enrollment_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/enrollments/<string:enrollment_id>', methods=['PUT'])
def update_enrollment(enrollment_id: str):
    """Update an enrollment"""
    try:
        # Find enrollment
        if ObjectId.is_valid(enrollment_id):
            enrollment = enrollments_collection.find_one({'_id': ObjectId(enrollment_id)})
            query = {'_id': ObjectId(enrollment_id)}
        else:
            try:
                enrollment = enrollments_collection.find_one({'id': int(enrollment_id)})
                query = {'id': int(enrollment_id)}
            except ValueError:
                return jsonify({'error': 'Invalid enrollment ID'}), 400
        
        if not enrollment:
            return jsonify({'error': 'Enrollment not found'}), 404
        
        data: Optional[Dict[str, Any]] = request.get_json()
        if not data:
            return jsonify({'error': 'Invalid JSON data'}), 400
        
        # Prepare update data
        update_data = {}
        updatable_fields = ['status', 'progress_percentage', 'grade', 'payment_status', 'notes']
        
        for field in updatable_fields:
            if field in data:
                update_data[field] = data[field]
        
        if 'completion_date' in data:
            if data['completion_date']:
                try:
                    update_data['completion_date'] = datetime.fromisoformat(data['completion_date'])
                except ValueError:
                    return jsonify({'error': 'Invalid date format for completion_date. Use YYYY-MM-DDTHH:MM:SS'}), 400
            else:
                update_data['completion_date'] = None
        
        update_data['updated_at'] = datetime.utcnow()
        
        # Update in MongoDB
        enrollments_collection.update_one(query, {'$set': update_data})
        
        # Get updated enrollment
        updated_enrollment = enrollments_collection.find_one(query)
        
        logger.info(f"Updated enrollment {enrollment_id}")
        return jsonify(enrollment_to_dict(updated_enrollment)), 200
        
    except Exception as e:
        logger.error(f"Error updating enrollment {enrollment_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/enrollments/<string:enrollment_id>', methods=['DELETE'])
def delete_enrollment(enrollment_id: str):
    """Delete an enrollment"""
    try:
        # Find and delete enrollment
        if ObjectId.is_valid(enrollment_id):
            result = enrollments_collection.delete_one({'_id': ObjectId(enrollment_id)})
        else:
            try:
                result = enrollments_collection.delete_one({'id': int(enrollment_id)})
            except ValueError:
                return jsonify({'error': 'Invalid enrollment ID'}), 400
        
        if result.deleted_count == 0:
            return jsonify({'error': 'Enrollment not found'}), 404
        
        logger.info(f"Deleted enrollment {enrollment_id}")
        return jsonify({'message': 'Enrollment deleted successfully'}), 200
        
    except Exception as e:
        logger.error(f"Error deleting enrollment {enrollment_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/enrollments/student/<string:student_id>/courses', methods=['GET'])
def get_student_courses(student_id: str):
    """Get all courses for a specific student"""
    try:
        enrollments_cursor = enrollments_collection.find({'student_id': student_id})
        
        courses = []
        for enrollment in enrollments_cursor:
            course_data = get_course_details(enrollment['course_id'])
            if course_data:
                course_data['enrollment_details'] = enrollment_to_dict(enrollment)
                courses.append(course_data)
        
        return jsonify({
            'student_id': student_id,
            'courses': courses,
            'total_enrollments': len(courses)
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching courses for student {student_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/enrollments/course/<string:course_id>/students', methods=['GET'])
def get_course_students(course_id: str):
    """Get all students enrolled in a specific course"""
    try:
        enrollments_cursor = enrollments_collection.find({'course_id': course_id})
        
        students = []
        for enrollment in enrollments_cursor:
            student_data = get_student_details(enrollment['student_id'])
            if student_data:
                student_data['enrollment_details'] = enrollment_to_dict(enrollment)
                students.append(student_data)
        
        return jsonify({
            'course_id': course_id,
            'students': students,
            'total_enrollments': len(students)
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching students for course {course_id}: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    logger.info("Starting Enrollment Service with MongoDB")
    app.run(host='0.0.0.0', port=5003, debug=True)
