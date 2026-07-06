# Education Platform Microservices

A distributed RESTful API system built with Flask and MongoDB, consisting of independent microservices for managing students, courses, and enrollments.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-3.0.0-lightgrey.svg)
![MongoDB](https://img.shields.io/badge/MongoDB-7.0-green.svg)
![Docker](https://img.shields.io/badge/Docker-Compose-blue.svg)

## Project Overview
This project provides a backend foundation for an educational platform, resolving domain concerns into three isolated microservices: Student, Course, and Enrollment. It demonstrates inter-service HTTP communication, robust data validation, and independent service scalability. Designed to handle basic university operations, the system currently exposes 24 discrete API endpoints and manages entity state using MongoDB document collections. 

## Architecture Diagram

```mermaid
graph TD
    Client[Client Applications] -->|HTTP/REST| Nginx[Nginx API Gateway]
    
    Nginx -->|Route /students| S[Student Service :5001]
    Nginx -->|Route /courses| C[Course Service :5002]
    Nginx -->|Route /enrollments| E[Enrollment Service :5003]
    
    E -->|Fetch Student Details| S
    E -->|Fetch Course Details| C
    
    S -->|PyMongo| M[(MongoDB :27017)]
    C -->|PyMongo| M
    E -->|PyMongo| M
```

## Key Features

- **Microservice Isolation** — Distinct Flask services manage isolated domains (Students, Courses, Enrollments), reducing tight coupling and enabling independent horizontal scaling.
- **Inter-Service Communication** — The Enrollment service synchronously fetches data from the Student and Course services via direct HTTP calls to enrich enrollment responses with full entity details.
- **Automated Container Orchestration** — Uses a `docker-compose.yml` defining an isolated bridge network, health checks, and dependent service startup sequencing for reliable local deployments.
- **Robust Pagination and Filtering** — Native MongoDB cursor skipping and limiting implemented across all `GET` collection endpoints, combined with dynamic query building based on query parameters.
- **Flexible Document Validation** — Employs custom PyMongo helper functions to sanitize dates and manage `ObjectId` to string conversions without relying on heavy ODM abstractions.

## Tech Stack

| Category | Technologies Used |
|----------|-------------------|
| **Backend Framework** | Python 3.8+, Flask 3.0.0 |
| **Database** | MongoDB (via PyMongo 4.6.0) |
| **API Gateway** | Nginx |
| **Containerization** | Docker, Docker Compose |

## Project Structure

```text
.
├── course-service/           # Course Management API
│   ├── app.py                # Main Flask application
│   ├── Dockerfile            # Container definition
│   └── requirements.txt      # Python dependencies
├── enrollment-service/       # Enrollment Management API
│   ├── app.py                # Main Flask application
│   ├── Dockerfile            # Container definition
│   └── requirements.txt      # Python dependencies
├── student-service/          # Student Management API
│   ├── app.py                # Main Flask application
│   ├── Dockerfile            # Container definition
│   └── requirements.txt      # Python dependencies
├── docker-compose.yml        # Orchestration configuration
└── nginx.conf                # API Gateway reverse proxy configuration
```

## API Reference

### Student Service
| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/health` | Service health check | No |
| GET | `/students` | List all students (paginated, filterable) | No |
| POST | `/students` | Create a new student | No |
| GET | `/students/{id}` | Retrieve student by ID or ObjectId | No |
| PUT | `/students/{id}` | Update student details | No |
| DELETE | `/students/{id}` | Delete a student | No |
| GET | `/students/search` | Search students by name or email via Regex | No |

### Course Service
| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/health` | Service health check | No |
| GET | `/courses` | List all courses (paginated, filterable) | No |
| POST | `/courses` | Create a new course | No |
| GET | `/courses/{id}` | Retrieve course by ID or Code | No |
| PUT | `/courses/{id}` | Update course details | No |
| DELETE | `/courses/{id}` | Delete a course | No |
| GET | `/courses/category/{category}` | Get courses by category | No |

### Enrollment Service
| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/health` | Service health check | No |
| GET | `/enrollments` | List all enrollments | No |
| POST | `/enrollments` | Enroll a student in a course | No |
| GET | `/enrollments/{id}` | Retrieve enrollment details | No |
| PUT | `/enrollments/{id}` | Update enrollment status/grade | No |
| DELETE | `/enrollments/{id}` | Remove an enrollment | No |
| GET | `/enrollments/student/{id}/courses`| Get all courses for a student | No |
| GET | `/enrollments/course/{id}/students`| Get all students in a course | No |

## Database Schema

### `students` Collection
| Column | Type | Description |
|--------|------|-------------|
| `_id` | ObjectId | Primary Key |
| `student_id` | String | Unique human-readable ID |
| `first_name` | String | Student's first name |
| `last_name` | String | Student's last name |
| `email` | String | Unique email address |
| `date_of_birth` | String | ISO formatted birth date |
| `enrollment_date` | Date | Timestamp of registration |
| `status` | String | Active/Inactive |

### `courses` Collection
| Column | Type | Description |
|--------|------|-------------|
| `_id` | ObjectId | Primary Key |
| `course_code` | String | Unique course identifier |
| `title` | String | Course title |
| `instructor` | String | Assigned instructor |
| `category` | String | Field of study |
| `credits` | Integer | Academic credits |
| `price` | Float | Cost of the course |

### `enrollments` Collection
| Column | Type | Description |
|--------|------|-------------|
| `_id` | ObjectId | Primary Key |
| `student_id` | String | Foreign key reference to students |
| `course_id` | String | Foreign key reference to courses |
| `enrollment_date` | Date | Registration timestamp |
| `status` | String | Active/Completed/Dropped |
| `grade` | String | Final awarded grade |

## Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `MONGO_URI` | MongoDB connection string | `mongodb://admin:admin123@mongodb:27017/` |
| `STUDENT_SERVICE_URL`| Internal URL for Student Service | `http://student-service:5001` |
| `COURSE_SERVICE_URL` | Internal URL for Course Service | `http://course-service:5002` |
| `FLASK_ENV` | Environment context | `production` |

## Getting Started

### Prerequisites
- Docker and Docker Compose
- Python 3.8+ (for local bare-metal execution)

### Installation
1. Clone the repository
```bash
git clone https://github.com/Abhishek-Pandey786/education-platform.git
cd education-platform
```

### Running locally (Docker)
The recommended way to run the application is via Docker Compose:
```bash
docker-compose up -d --build
```
This will start MongoDB, all three microservices, and the Nginx API gateway.

### Running locally (Bare-metal)
If you prefer running services directly:
```bash
# 1. Start a local MongoDB instance on port 27017

# 2. Run Student Service
cd student-service
pip install -r requirements.txt
python app.py

# 3. Run Course Service
cd course-service
pip install -r requirements.txt
python app.py

# 4. Run Enrollment Service
cd enrollment-service
pip install -r requirements.txt
python app.py
```

## Screenshots / Demo

*(Placeholder for future API testing screenshots via Postman/Swagger or Frontend application views)*

## Known Limitations

- **Synchronous inter-service communication:** The Enrollment service makes synchronous HTTP requests to Student and Course services; if either is down, enrollment creation fails.
- **Lack of Authentication/Authorization:** API endpoints are currently unprotected and do not implement JWT or session-based auth.
- **No API Gateway rate limiting:** The Nginx proxy configuration does not restrict requests, leaving the platform vulnerable to DoS attacks.
- **Eventual consistency issues:** There is no distributed transaction mechanism (like Saga pattern) for operations that span multiple services.

## Future Improvements

- Implement an asynchronous messaging queue (e.g., RabbitMQ or Kafka) for inter-service communication to improve fault tolerance.
- Add JWT-based authentication and Role-Based Access Control (RBAC).
- Integrate a global API documentation standard such as Swagger/OpenAPI.
- Introduce Redis caching for frequently accessed read operations like course catalogs.

## Author

**Abhishek Pandey** - [GitHub](https://github.com/Abhishek-Pandey786)
