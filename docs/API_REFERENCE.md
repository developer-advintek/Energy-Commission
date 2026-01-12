# ST Energy Commission - API Reference Guide

**Base URL:** `https://your-domain.com/api`  
**Authentication:** Bearer JWT Token  
**Content-Type:** `application/json` (unless noted)

---

## Table of Contents

1. [Authentication](#1-authentication)
2. [Candidate Endpoints](#2-candidate-endpoints)
3. [Staff Endpoints](#3-staff-endpoints)
4. [Institution Endpoints](#4-institution-endpoints)
5. [Interviewer Endpoints](#5-interviewer-endpoints)
6. [Auditor Endpoints](#6-auditor-endpoints)
7. [Admin Endpoints](#7-admin-endpoints)
8. [FCC Endpoints](#8-fcc-endpoints)
9. [Public Endpoints](#9-public-endpoints)

---

## 1. Authentication

### POST /auth/register
Register a new candidate account.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!",
  "first_name": "John",
  "last_name": "Doe",
  "phone": "+60123456789"
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": {
    "id": "uuid",
    "email": "user@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "is_active": true,
    "roles": [{"id": "uuid", "role_name": "Candidate", "role_type": "candidate"}]
  },
  "requires_mfa": false
}
```

---

### POST /auth/login
User login with email and password.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePass123!"
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": {...},
  "requires_mfa": false,
  "requires_role_selection": true
}
```

---

### POST /auth/set-active-role
Set active role for users with multiple roles.

**Headers:** `Authorization: Bearer <token>`

**Request Body:**
```json
{
  "role_type": "st_staff"
}
```

**Response (200):**
```json
{
  "access_token": "new_token_with_active_role",
  "token_type": "bearer",
  "user": {...},
  "active_role": "st_staff"
}
```

---

### GET /auth/me
Get current user profile with roles and permissions.

**Headers:** `Authorization: Bearer <token>`

**Response (200):**
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "roles": [...],
  "permissions": [...],
  "active_role": "candidate",
  "system_ids": {
    "user_id": "uuid",
    "candidate_id": "uuid"
  }
}
```

---

### PUT /auth/profile
Update current user profile.

**Headers:** `Authorization: Bearer <token>`

**Request Body:**
```json
{
  "first_name": "John",
  "last_name": "Smith",
  "phone": "+60111222333",
  "address": "123 Main Street",
  "date_of_birth": "1990-01-15",
  "nationality": "Malaysian"
}
```

---

### POST /auth/setup-mfa
Setup MFA for current user.

**Response (200):**
```json
{
  "secret": "BASE32_SECRET",
  "totp_uri": "otpauth://totp/...",
  "qr_code": "base64_qr_image"
}
```

---

### POST /auth/verify-mfa
Verify MFA code after login.

**Request Body:**
```json
{
  "user_id": "uuid",
  "otp_code": "123456"
}
```

---

## 2. Candidate Endpoints

### GET /candidate/applications
List all applications for current candidate.

**Headers:** `Authorization: Bearer <token>`

**Response (200):**
```json
{
  "applications": [
    {
      "id": "uuid",
      "application_number": "WE-20260112-ABC123",
      "exam_type_id": "uuid",
      "exam_type_name": "Gas Engineer",
      "status": "submitted",
      "payment_status": "pending",
      "created_at": "2026-01-12T10:00:00Z"
    }
  ],
  "total": 1
}
```

---

### POST /candidate/applications
Create new exam application.

**Request Body:**
```json
{
  "exam_type_id": "uuid",
  "applicant_details": {
    "full_name": "John Doe",
    "ic_passport": "A12345678",
    "date_of_birth": "1990-01-15",
    "sex": "Male",
    "nationality": "Malaysian",
    "address": "123 Main Street",
    "phone": "+60123456789",
    "email": "john@example.com"
  },
  "employer_details": {
    "company_name": "ABC Gas Company",
    "company_address": "456 Business Park"
  },
  "experience_details": [
    {
      "employer": "Previous Company",
      "job_scope": "Gas Installation",
      "position": "Technician",
      "period_from": "2020-01",
      "period_to": "2025-12"
    }
  ]
}
```

**Response (200):**
```json
{
  "id": "uuid",
  "application_number": "WE-20260112-XYZ789",
  "message": "Application submitted successfully"
}
```

---

### GET /candidate/applications/{application_id}
Get application details.

**Response (200):**
```json
{
  "id": "uuid",
  "application_number": "WE-20260112-ABC123",
  "exam_type": {...},
  "status": "approved",
  "applicant_details": {...},
  "employer_details": {...},
  "experience_details": [...],
  "documents": [...],
  "candidate_photo": {...},
  "payment_status": "completed",
  "payment_reference": "PAY-20260112-123456",
  "booking": {...},
  "result": {...}
}
```

---

### POST /candidate/applications/{application_id}/documents
Upload document for application.

**Content-Type:** `multipart/form-data`

**Query Parameters:**
- `document_type`: `degree|experience|certificate|ic|other`

**Form Data:**
- `file`: Binary file (PDF, JPG, PNG, max 5MB)

**Response (200):**
```json
{
  "id": "uuid",
  "filename": "degree_certificate.pdf",
  "document_type": "degree",
  "message": "Document uploaded successfully"
}
```

---

### POST /candidate/applications/{application_id}/photo
Upload candidate photo.

**Content-Type:** `multipart/form-data`

**Form Data:**
- `file`: Binary image (JPG, PNG, max 2MB)

---

### POST /candidate/applications/{application_id}/pay
Process payment for application.

**Response (200):**
```json
{
  "payment_reference": "PAY-20260112-ABC123",
  "amount": 450.00,
  "status": "completed",
  "message": "Payment processed successfully"
}
```

---

### POST /candidate/applications/{application_id}/book
Book exam session.

**Request Body:**
```json
{
  "session_id": "uuid"
}
```

**Response (200):**
```json
{
  "booking_id": "uuid",
  "docket_number": "DOC-20260112-XYZ",
  "session_date": "2026-02-15",
  "venue": "ST Exam Center, KL",
  "message": "Exam booked successfully"
}
```

---

### GET /candidate/applications/{application_id}/hall-ticket/pdf
Download hall ticket PDF.

**Response:** Binary PDF file

---

### GET /candidate/applications/{application_id}/payment-slip/pdf
Download payment slip PDF.

**Response:** Binary PDF file

---

### GET /candidate/bookings
List all bookings (exam and interview).

**Response (200):**
```json
{
  "bookings": [
    {
      "id": "uuid",
      "type": "exam",
      "type_label": "Written Exam",
      "session_date": "2026-02-15",
      "session_time": "09:00",
      "venue": "ST Exam Center",
      "status": "confirmed",
      "docket_number": "DOC-123"
    }
  ]
}
```

---

### POST /candidate/reschedule-requests
Request to reschedule a booking.

**Request Body:**
```json
{
  "booking_id": "uuid",
  "booking_type": "exam",
  "reason": "Medical emergency",
  "document_url": "optional_supporting_doc_url"
}
```

---

### GET /candidate/results
Get exam results.

**Response (200):**
```json
{
  "results": [
    {
      "id": "uuid",
      "exam_type_name": "Gas Engineer",
      "exam_date": "2026-02-15",
      "score": 75,
      "max_score": 100,
      "percentage": 75.0,
      "status": "pass",
      "is_published": true
    }
  ]
}
```

---

### GET /candidate/certificates
List candidate's certificates.

**Response (200):**
```json
{
  "certificates": [
    {
      "id": "uuid",
      "certificate_number": "CERT-2026-001234",
      "competency_class": "gas_engineer",
      "issue_date": "2026-03-01",
      "expiry_date": "2027-03-01",
      "status": "valid"
    }
  ]
}
```

---

### GET /candidate/certificates/{certificate_id}/pdf
Download certificate PDF.

**Response:** Binary PDF file

---

### GET /candidate/interview-eligibility
Check if candidate is eligible for interview.

**Response (200):**
```json
{
  "eligible": true,
  "written_exam_passed": true,
  "interview_applications": [...]
}
```

---

### GET /candidate/interview-bookings
List interview assignments.

**Response (200):**
```json
{
  "bookings": [
    {
      "id": "uuid",
      "session_id": "uuid",
      "exam_type_name": "Gas Engineer",
      "session_date": "2026-03-10",
      "session_time": "14:00",
      "venue": "ST Interview Room",
      "status": "scheduled"
    }
  ]
}
```

---

### GET /candidate/enforcements
View any enforcements against candidate.

---

### GET /candidate/appeals
List candidate's appeals.

---

### POST /candidate/appeals
Submit an appeal.

**Request Body:**
```json
{
  "enforcement_id": "uuid",
  "grounds": "I believe the decision was made in error...",
  "supporting_documents": ["doc_url_1", "doc_url_2"]
}
```

---

## 3. Staff Endpoints

### GET /staff/applications
List applications for review.

**Query Parameters:**
- `status`: Filter by status
- `skip`: Pagination offset
- `limit`: Page size

---

### PUT /staff/applications/{application_id}/review
Review application (approve/reject/amend).

**Request Body:**
```json
{
  "status": "approved",
  "review_notes": "All documents verified"
}
```

---

### POST /staff/question-banks
Create question bank.

**Request Body:**
```json
{
  "name": "Gas Engineer Q1 2026",
  "exam_type_id": "uuid",
  "description": "Question bank for Gas Engineer exam"
}
```

---

### POST /staff/question-banks/{bank_id}/questions
Add question to bank.

**Request Body:**
```json
{
  "question_text": "What is the primary safety concern...",
  "question_type": "mcq",
  "options": [
    {"text": "Option A", "is_correct": false},
    {"text": "Option B", "is_correct": true},
    {"text": "Option C", "is_correct": false},
    {"text": "Option D", "is_correct": false}
  ],
  "difficulty": "medium",
  "category": "Safety",
  "explanation": "The correct answer is B because..."
}
```

---

### POST /staff/question-banks/{bank_id}/bulk-import
Bulk import questions from file.

**Content-Type:** `multipart/form-data`

**Form Data:**
- `file`: CSV/XLSX file

---

### POST /staff/exam-papers/generate
Generate exam paper with difficulty distribution.

**Request Body:**
```json
{
  "bank_id": "uuid",
  "name": "Gas Engineer Exam Paper 001",
  "total_questions": 50,
  "difficulty_distribution": {
    "easy": 30,
    "medium": 50,
    "hard": 20
  }
}
```

---

### PUT /staff/bookings/{booking_id}/attendance
Mark candidate attendance.

**Query Parameters:**
- `status`: `present|late|absent`

---

### POST /staff/exam/auto-grade
Auto-grade exam answers.

**Request Body:**
```json
{
  "booking_id": "uuid",
  "paper_id": "uuid",
  "answers": {
    "q1": "B",
    "q2": "A",
    "q3": "C"
  }
}
```

---

### PUT /staff/results/{result_id}/publish
Publish exam result to candidate.

---

### POST /staff/interview-sessions
Create interview session.

**Request Body:**
```json
{
  "exam_type_id": "uuid",
  "session_date": "2026-03-10",
  "session_time": "14:00",
  "venue": "ST Interview Room A",
  "capacity": 10
}
```

---

### PUT /staff/interview-sessions/{session_id}/panel
Assign interview panel.

**Request Body:**
```json
{
  "interviewer_ids": ["uuid1", "uuid2", "uuid3"]
}
```

---

### POST /staff/interview-sessions/{session_id}/assign-candidate
Assign candidate to interview session.

**Request Body:**
```json
{
  "result_id": "uuid"
}
```

---

### POST /staff/interview-bookings/{booking_id}/set-final-result
Set final interview result.

**Request Body:**
```json
{
  "status": "pass",
  "remarks": "Excellent performance"
}
```

---

### PUT /staff/interview-results/{result_id}/publish
Publish interview result.

---

### POST /staff/interview-results/{result_id}/issue-certificate
Issue certificate after passing both exams.

---

### GET /staff/reschedule-requests
List reschedule requests.

**Query Parameters:**
- `status`: `pending|approved|rejected`

---

### PUT /staff/reschedule-requests/{request_id}
Review reschedule request.

**Request Body:**
```json
{
  "status": "approved",
  "review_notes": "Request approved due to valid medical documentation"
}
```

---

### GET /staff/institutions
List institutions.

---

### PUT /staff/institutions/{institution_id}/accreditation
Update institution accreditation status.

**Request Body:**
```json
{
  "status": "under_review"
}
```

---

### PUT /staff/institutions/{institution_id}/approve
Approve institution registration.

---

### POST /staff/institutions/{institution_id}/issue-accreditation-certificate
Issue accreditation certificate.

---

### GET /staff/batches
List student batches for review.

---

### PUT /staff/batches/{batch_id}/review
Review student batch.

**Request Body:**
```json
{
  "status": "approved",
  "review_notes": "All students verified"
}
```

---

### POST /staff/enforcements
Create enforcement action.

**Request Body:**
```json
{
  "target_type": "candidate",
  "target_id": "uuid",
  "action_type": "suspension",
  "reason": "Violation of certification guidelines",
  "effective_date": "2026-01-15",
  "expiry_date": "2026-04-15"
}
```

---

### PUT /staff/enforcements/{enforcement_id}/lift
Lift enforcement action.

---

### PUT /staff/appeals/{appeal_id}/decide
Decide on appeal.

**Request Body:**
```json
{
  "decision": "upheld",
  "decision_notes": "Appeal granted based on new evidence"
}
```

---

### POST /staff/audits
Schedule institution audit.

**Request Body:**
```json
{
  "institution_id": "uuid",
  "audit_type": "annual",
  "scheduled_date": "2026-02-20",
  "auditor_id": "uuid"
}
```

---

### POST /staff/audits/{audit_id}/car
Create Corrective Action Request.

**Request Body:**
```json
{
  "finding": "Safety equipment not properly maintained",
  "severity": "major",
  "deadline_days": 30
}
```

---

### PUT /staff/audits/{audit_id}/jk-decision
Submit JK committee decision.

**Request Body:**
```json
{
  "decision": "approved",
  "notes": "All corrective actions satisfactorily completed"
}
```

---

## 4. Institution Endpoints

### POST /institutions/register
Public institution registration.

**Request Body:**
```json
{
  "name": "ABC Training Institute",
  "registration_number": "REG123456",
  "address": "123 Training Road, KL",
  "contact_person": "John Admin",
  "phone": "+60123456789",
  "email": "admin@abctraining.com",
  "admin_email": "admin@abctraining.com",
  "admin_password": "SecurePass123!",
  "admin_first_name": "John",
  "admin_last_name": "Admin"
}
```

---

### GET /institution/dashboard
Get institution dashboard stats.

**Response (200):**
```json
{
  "total_batches": 5,
  "pending_batches": 1,
  "approved_batches": 3,
  "total_students": 150,
  "accreditation_status": "accredited",
  "upcoming_audit": {...},
  "active_cars": 0
}
```

---

### POST /institution/batches
Create student batch.

**Request Body:**
```json
{
  "batch_name": "March 2026 Intake",
  "exam_type_id": "uuid",
  "training_start_date": "2026-03-01",
  "training_end_date": "2026-05-30"
}
```

---

### POST /institution/batches/{batch_id}/students
Add students to batch.

**Request Body:**
```json
{
  "students": [
    {
      "first_name": "Student",
      "last_name": "One",
      "email": "student1@example.com",
      "ic_number": "IC123456",
      "phone": "+60111222333"
    }
  ]
}
```

---

### POST /institution/batches/upload
Upload students from file.

**Content-Type:** `multipart/form-data`

**Form Data:**
- `batch_id`: Batch UUID
- `file`: CSV/XLSX file with student data

---

### POST /institution/batches/{batch_id}/submit
Submit batch for review.

---

### POST /institution/batches/{batch_id}/pay
Process batch payment.

---

### GET /institution/accreditation-certificate/pdf
Download accreditation certificate PDF.

---

### GET /institution/audits
List institution's audits.

---

### GET /institution/cars
List CARs for institution.

---

### POST /institution/cars/{car_id}/evidence
Submit evidence for CAR.

**Request Body:**
```json
{
  "description": "Safety equipment replaced and verified",
  "document_urls": ["evidence_doc_url"]
}
```

---

### POST /institution/appeals
Submit appeal against enforcement.

---

## 5. Interviewer Endpoints

### GET /interviewer/dashboard
Get interviewer dashboard.

**Response (200):**
```json
{
  "assigned_sessions": 3,
  "upcoming_sessions": 2,
  "pending_evaluations": 5,
  "completed_evaluations": 15,
  "sessions": [...]
}
```

---

### POST /interviewer/bookings/{booking_id}/evaluate
Submit interview evaluation.

**Request Body:**
```json
{
  "criteria_scores": [
    {
      "criterion": "technical_knowledge",
      "score": 8,
      "comments": "Good understanding of gas safety"
    },
    {
      "criterion": "communication_skills",
      "score": 7,
      "comments": "Clear explanations"
    },
    {
      "criterion": "safety_awareness",
      "score": 9,
      "comments": "Excellent safety knowledge"
    },
    {
      "criterion": "overall_impression",
      "score": 8,
      "comments": "Recommended for certification"
    }
  ],
  "overall_remarks": "Strong candidate overall"
}
```

---

### GET /interviewer/bookings/{booking_id}/evaluations
View all evaluations for a booking.

---

## 6. Auditor Endpoints

### GET /auditor/audits
List assigned audits.

---

### GET /auditor/audits/{audit_id}
Get audit details.

---

### PUT /auditor/audits/{audit_id}/start
Start audit execution.

---

### POST /auditor/audits/{audit_id}/submit-report
Submit audit report.

**Request Body:**
```json
{
  "findings": "Detailed audit findings...",
  "recommendation": "approved",
  "checklist_results": {...},
  "photos": ["photo_urls"]
}
```

---

### GET /auditor/cars/{car_id}/evidence
View evidence submitted for CAR.

---

### PUT /auditor/cars/{car_id}/acknowledge
Acknowledge CAR evidence.

**Request Body:**
```json
{
  "status": "verified",
  "notes": "Evidence satisfactory"
}
```

---

## 7. Admin Endpoints

### GET /admin/users
List all users.

**Query Parameters:**
- `role_type`: Filter by role
- `search`: Search by email/name
- `skip`: Pagination offset
- `limit`: Page size

---

### POST /admin/users
Create user with specific role.

**Request Body:**
```json
{
  "email": "staff@st-energy.gov.my",
  "password": "SecurePass123!",
  "first_name": "Staff",
  "last_name": "Member",
  "phone": "+60123456789",
  "role_type": "st_staff"
}
```

---

### PUT /admin/users/{user_id}/status
Toggle user active status.

**Query Parameters:**
- `is_active`: `true|false`

---

### GET /admin/roles
List all roles with user counts.

---

### POST /admin/roles
Create new role.

**Request Body:**
```json
{
  "role_name": "Custom Role",
  "role_type": "custom",
  "description": "Custom role for specific permissions",
  "permissions": [
    {
      "module_name": "exams",
      "resource_type": "application",
      "can_create": false,
      "can_read": true,
      "can_update": false,
      "can_delete": false,
      "can_approve": false,
      "can_export": true
    }
  ],
  "requires_mfa": false,
  "session_timeout_minutes": 30
}
```

---

### POST /admin/exam-types
Create exam type.

**Request Body:**
```json
{
  "name": "Gas Engineer",
  "competency_class": "gas_engineer",
  "description": "Professional gas engineering certification",
  "duration_minutes": 120,
  "passing_score": 60,
  "eligibility_requirements": "Bachelor's degree in engineering"
}
```

---

### POST /admin/exam-sessions
Create exam session.

**Request Body:**
```json
{
  "exam_type_id": "uuid",
  "session_date": "2026-02-15",
  "session_time": "09:00",
  "venue": "ST Exam Center, KL",
  "capacity": 50
}
```

---

### GET /admin/audit-logs
Query audit logs.

**Query Parameters:**
- `user_id`: Filter by user
- `action_type`: Filter by action
- `module`: Filter by module
- `from_date`: Start date
- `to_date`: End date

---

### GET /admin/notification-logs
View notification delivery logs.

---

### GET /admin/system-overview
Get system-wide statistics.

**Response (200):**
```json
{
  "users": {
    "total": 500,
    "active": 480,
    "by_role": {...}
  },
  "applications": {
    "total": 1000,
    "pending": 50,
    "approved": 800
  },
  "certificates": {
    "total": 700,
    "valid": 650,
    "expired": 40
  },
  "institutions": {
    "total": 50,
    "accredited": 45
  },
  "fcc": {
    "total": 30,
    "in_progress": 10,
    "approved": 15
  }
}
```

---

## 8. FCC Endpoints

### POST /fcc/register
Public FCC registration (atomic).

**Request Body:**
```json
{
  "email": "fcc@example.com",
  "password": "SecurePass123!",
  "first_name": "Foreign",
  "last_name": "Candidate",
  "phone": "+60123456789",
  "ic_number": "A12345678",
  "foreign_country": "United Kingdom",
  "foreign_qualification": "Gas Safe Registered Engineer",
  "foreign_institution": "Gas Safe Register UK",
  "qualification_date": "2020-01-15",
  "years_of_experience": 5,
  "target_competency_class": "gas_engineer"
}
```

**Response (200):**
```json
{
  "message": "Registration and FCC application submitted successfully",
  "user_id": "uuid",
  "application_id": "uuid",
  "application_number": "FCC-20260112-ABC123"
}
```

---

### POST /candidate/fcc/applications
Create FCC application (logged in user).

**Request Body:**
```json
{
  "foreign_country": "Australia",
  "foreign_qualification": "Gas Fitter License",
  "foreign_institution": "Australian Gas Association",
  "years_of_experience": 3,
  "target_competency_class": "gas_fitter_i"
}
```

---

### PUT /candidate/fcc/applications/{app_id}/submit
Submit FCC application for review.

---

### GET /candidate/fcc/applications
List candidate's FCC applications.

---

### GET /candidate/fcc/applications/{app_id}
Get FCC application details.

---

### GET /staff/fcc/applications
List all FCC applications (staff).

---

### POST /staff/fcc/applications/{app_id}/process-failure
Process FCC application failure.

**Request Body:**
```json
{
  "failure_stage": "written_exam",
  "failure_reason": "Score below passing threshold"
}
```

---

### POST /staff/fcc/applications/{app_id}/final-evaluation
Submit final FCC evaluation.

**Request Body:**
```json
{
  "decision": "approved",
  "technical_score": 85,
  "interview_score": 80,
  "overall_score": 82,
  "remarks": "Meets all requirements for certification"
}
```

---

### GET /staff/fcc/dashboard-stats
Get FCC dashboard statistics.

---

### GET /staff/fcc/failure-logs
View FCC failure logs.

---

## 9. Public Endpoints

### GET /
API root endpoint.

**Response (200):**
```json
{
  "message": "ST Energy Commission API",
  "status": "operational"
}
```

---

### GET /health
Health check endpoint.

**Response (200):**
```json
{
  "status": "healthy",
  "timestamp": "2026-01-12T10:00:00Z"
}
```

---

### GET /verify/{certificate_number}
Public certificate verification.

**Response (200):**
```json
{
  "valid": true,
  "certificate": {
    "certificate_number": "CERT-2026-001234",
    "holder_name": "John Doe",
    "competency_class": "Gas Engineer",
    "issue_date": "2026-03-01",
    "expiry_date": "2027-03-01",
    "status": "valid"
  }
}
```

---

### GET /verify/institution/{certificate_number}
Verify institution accreditation certificate.

---

### GET /exam-types
List active exam types.

**Response (200):**
```json
{
  "exam_types": [
    {
      "id": "uuid",
      "name": "Gas Engineer",
      "competency_class": "gas_engineer",
      "exam_fee": 300.00,
      "registration_fee": 150.00,
      "duration_minutes": 120,
      "passing_score": 60
    }
  ]
}
```

---

### GET /exam-sessions
List available exam sessions.

**Query Parameters:**
- `exam_type_id`: Filter by exam type
- `from_date`: Start date
- `to_date`: End date

---

### GET /institutions
List public accredited institutions.

---

### GET /interview/evaluation-criteria
Get interview evaluation criteria configuration.

**Response (200):**
```json
{
  "criteria": [
    {"name": "technical_knowledge", "weight": 30, "max_score": 10},
    {"name": "communication_skills", "weight": 20, "max_score": 10},
    {"name": "safety_awareness", "weight": 30, "max_score": 10},
    {"name": "overall_impression", "weight": 20, "max_score": 10}
  ],
  "passing_percentage": 60
}
```

---

## Error Responses

### 400 Bad Request
```json
{
  "detail": "Validation error message"
}
```

### 401 Unauthorized
```json
{
  "detail": "Not authenticated"
}
```

### 403 Forbidden
```json
{
  "detail": "Not authorized to access this resource"
}
```

### 404 Not Found
```json
{
  "detail": "Resource not found"
}
```

### 500 Internal Server Error
```json
{
  "detail": "Internal server error"
}
```

---

*Document generated: January 12, 2026*
