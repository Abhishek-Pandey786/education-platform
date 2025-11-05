# 🎓 Education Platform - Microservices Architecture (CIA3)

A complete microservices-based education platform built with Python Flask and MongoDB for managing students, courses, and enrollments.

## 🏗️ Architecture

This project implements a microservices architecture with three independent services:

1. **Student Management Service** (Port 5001)
2. **Course Management Service** (Port 5002) 
3. **Enrollment Service** (Port 5003)

## 🛠️ Technology Stack

- **Backend**: Python Flask
- **Database**: MongoDB
- **API Style**: REST APIs
- **Inter-Service Communication**: HTTP requests
- **CORS**: Enabled for frontend integration

## 📋 Prerequisites

- Python 3.8+
- MongoDB running on localhost:27017
- MongoDB Compass (optional, for GUI)

## 🚀 Quick Start

1. **Clone and setup:**
```bash
cd Project
```

2. **Install dependencies for each service:**
```bash
# Student Service
cd student-service
pip install -r requirements.txt

# Course Service  
cd ../course-service
pip install -r requirements.txt

# Enrollment Service
cd ../enrollment-service  
pip install -r requirements.txt
```

3. **Start MongoDB** (ensure it's running on localhost:27017)

4. **Start each service in separate terminals:**

```bash
# Terminal 1 - Student Service
cd student-service
python app.py

# Terminal 2 - Course Service
cd course-service  
python app.py

# Terminal 3 - Enrollment Service
cd enrollment-service
python app.py
```

## 🧪 Testing the System

Run the comprehensive test script:
```bash
python test_mongodb_system.py
```

## 🔌 API Endpoints

### Student Service (Port 5001)
- `GET /health` - Health check
- `GET /students` - List all students
- `POST /students` - Create student
- `GET /students/{id}` - Get student by ID
- `PUT /students/{id}` - Update student
- `DELETE /students/{id}` - Delete student

### Course Service (Port 5002)  
- `GET /health` - Health check
- `GET /courses` - List all courses
- `POST /courses` - Create course
- `GET /courses/{id}` - Get course by ID
- `PUT /courses/{id}` - Update course
- `DELETE /courses/{id}` - Delete course

### Enrollment Service (Port 5003)
- `GET /health` - Health check
- `GET /enrollments` - List all enrollments
- `POST /enrollments` - Create enrollment
- `GET /enrollments/{id}` - Get enrollment by ID
- `PUT /enrollments/{id}` - Update enrollment  
- `DELETE /enrollments/{id}` - Delete enrollment
- `GET /enrollments/student/{student_id}/courses` - Get student's courses
- `GET /enrollments/course/{course_id}/students` - Get course's students

## 📊 MongoDB Collections

The system uses `education_platform` database with three collections:

- **students** - Student profiles and information
- **courses** - Course catalog and details  
- **enrollments** - Student-course enrollment records

View data using MongoDB Compass at `localhost:27017`.

## ✅ Features

- ✅ Complete CRUD operations for all entities
- ✅ MongoDB integration with ObjectId references
- ✅ Inter-service communication
- ✅ Data validation and error handling
- ✅ Health monitoring endpoints
- ✅ Pagination support
- ✅ CORS enabled for frontend integration
- ✅ Duplicate prevention
- ✅ Comprehensive API documentation

## 🎯 CIA3 Assignment Completion

This project demonstrates:
- Microservices architecture design
- Database integration (MongoDB)
- RESTful API development
- Inter-service communication
- Error handling and validation
- Health monitoring
- Complete CRUD functionality

**Status**: ✅ Ready for submission
