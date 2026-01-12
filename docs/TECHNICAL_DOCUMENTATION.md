# ST Energy Commission Exam & Certification System
## Technical Documentation

**Version:** 1.0.0  
**Last Updated:** January 12, 2026  
**System:** Suruhanjaya Tenaga (Energy Commission Malaysia) - Gas Competency Certification Management System

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Architecture](#2-architecture)
3. [User Roles & Permissions](#3-user-roles--permissions)
4. [Authentication & Security](#4-authentication--security)
5. [Module Documentation](#5-module-documentation)
   - 5.1 [Candidate Module](#51-candidate-module)
   - 5.2 [Staff Module](#52-staff-module)
   - 5.3 [Institution Module](#53-institution-module)
   - 5.4 [Interview Module](#54-interview-module)
   - 5.5 [Audit Module](#55-audit-module)
   - 5.6 [Enforcement & Appeals Module](#56-enforcement--appeals-module)
   - 5.7 [Foreign Competency Conversion (FCC) Module](#57-foreign-competency-conversion-fcc-module)
   - 5.8 [Certificate Module](#58-certificate-module)
   - 5.9 [Admin Module](#59-admin-module)
6. [Database Schema](#6-database-schema)
7. [API Reference](#7-api-reference)
8. [Frontend Structure](#8-frontend-structure)
9. [Workflows](#9-workflows)
10. [Environment Configuration](#10-environment-configuration)

---

## 1. System Overview

The ST Energy Commission Exam & Certification System is a comprehensive digital platform for managing gas competency certifications in Malaysia under the Gas Supply Regulations 1997.

### Core Functionalities

| Function | Description |
|----------|-------------|
| **Candidate Certification** | Written exams and interviews for gas competency |
| **Institution Accreditation** | Training institution accreditation and audit management |
| **Foreign Competency Conversion** | Convert foreign qualifications to Malaysian certification |
| **Certificate Management** | Digital certificates with QR code verification |
| **Enforcement & Appeals** | Certificate suspension/revocation and appeals handling |

### Competency Classes

| Class | Description |
|-------|-------------|
| Gas Engineer | Professional gas engineering certification |
| Gas Engineer Supervisor | Supervisory gas engineering certification |
| Gas Fitter Class I | Senior gas fitting certification |
| Gas Fitter Class II | Intermediate gas fitting certification |
| Gas Fitter Class III | Entry-level gas fitting certification |

---

## 2. Architecture

### Technology Stack

```
┌─────────────────────────────────────────────────────────────┐
│                      FRONTEND                                │
│  React 18 + Tailwind CSS + Shadcn/UI + React Router         │
│  Port: 3000                                                  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                       BACKEND                                │
│  FastAPI (Python) + Motor (Async MongoDB) + JWT Auth        │
│  Port: 8001 (internal), /api prefix for routing             │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      DATABASE                                │
│  MongoDB (Document Store)                                    │
│  Port: 27017                                                 │
└─────────────────────────────────────────────────────────────┘
```

### Directory Structure

```
/app/
├── backend/
│   ├── server.py          # Main FastAPI application (11,000+ lines)
│   ├── models.py          # Pydantic models and enums
│   ├── auth.py            # Authentication utilities
│   ├── utils.py           # Helper functions
│   ├── uploads/           # Document uploads
│   └── photos/            # Candidate photos
├── frontend/
│   └── src/
│       ├── App.js         # Route definitions
│       ├── context/       # AuthContext
│       ├── components/    # Shared components + Shadcn UI
│       └── pages/         # Page components by role
├── docs/                  # Documentation
└── memory/                # PRD and project memory
```

---

## 3. User Roles & Permissions

### Role Types

| Role | Description | Access Level |
|------|-------------|--------------|
| `super_admin` | Full system access | All modules, all operations |
| `st_staff` | ST Commission Staff | Application review, certificate issuance |
| `candidate` | Exam candidates | Own applications, bookings, certificates |
| `institution_admin` | Institution administrators | Batch management, accreditation |
| `interviewer` | Interview panel members | Interview evaluations |
| `auditor` | Institution auditors | Audit execution, CAR management |

### Permission Matrix

```
Module          | super_admin | st_staff | candidate | institution | interviewer | auditor
----------------|-------------|----------|-----------|-------------|-------------|--------
Users           | CRUD        | R        | -         | -           | -           | -
Roles           | CRUD        | R        | -         | -           | -           | -
Applications    | CRUD        | RU       | CR        | R           | R           | -
Exams           | CRUD        | CRUD     | R         | R           | -           | -
Interviews      | CRUD        | CRUD     | R         | -           | RU          | -
Certificates    | CRUD        | CRU      | R         | R           | -           | -
Institutions    | CRUD        | RU       | -         | RU          | -           | R
Audits          | CRUD        | CRUD     | -         | R           | -           | RU
Enforcements    | CRUD        | CRUD     | R         | R           | -           | -
Appeals         | CRUD        | RU       | CR        | CR          | -           | -
FCC             | CRUD        | CRUD     | CR        | -           | -           | -
```

---

## 4. Authentication & Security

### JWT Authentication

```python
# Token Structure
{
    "sub": "user_id",
    "email": "user@example.com",
    "role_ids": ["role_uuid"],
    "active_role": "candidate",
    "permissions": [...],
    "session_id": "session_uuid",
    "exp": 1704067200
}
```

### Security Features

| Feature | Implementation |
|---------|----------------|
| Password Hashing | bcrypt with salt |
| Token Expiry | 15-30 minutes based on role |
| MFA Support | TOTP-based (Google Authenticator) |
| Account Lockout | 5 failed attempts = 15-minute lock |
| Session Logging | All logins tracked with IP/User-Agent |
| Audit Logging | All actions logged for compliance |

### Authentication Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Normal candidate registration |
| POST | `/api/auth/login` | User login |
| POST | `/api/auth/verify-mfa` | MFA verification |
| POST | `/api/auth/setup-mfa` | Setup MFA for user |
| POST | `/api/auth/enable-mfa` | Enable MFA after verification |
| POST | `/api/auth/set-active-role` | Set active role for multi-role users |
| GET | `/api/auth/me` | Get current user profile |
| PUT | `/api/auth/profile` | Update user profile |

---

## 5. Module Documentation

### 5.1 Candidate Module

#### Overview
Manages the complete candidate journey from registration to certification.

#### Workflow
```
Registration → Application → Payment → Exam Booking → Written Exam → 
Results → Interview Assignment → Interview → Final Result → Certificate
```

#### Features

| Feature | Description |
|---------|-------------|
| Application Wizard | Multi-step form with validation |
| Document Upload | PDF/JPG/PNG, max 5MB per file |
| Photo Capture | Webcam or file upload for hall ticket |
| Exam Booking | Calendar-based session selection |
| Payment Processing | Mock payment with reference generation |
| Hall Ticket | PDF download with QR code |
| Results Viewing | Score, grade, pass/fail status |
| Certificate Download | Digital certificate with QR verification |

#### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/candidate/applications` | List candidate's applications |
| POST | `/api/candidate/applications` | Create new application |
| GET | `/api/candidate/applications/{id}` | Get application details |
| POST | `/api/candidate/applications/{id}/documents` | Upload document |
| GET | `/api/candidate/applications/{id}/documents` | List documents |
| DELETE | `/api/candidate/applications/{id}/documents/{doc_id}` | Delete document |
| POST | `/api/candidate/applications/{id}/photo` | Upload candidate photo |
| GET | `/api/candidate/applications/{id}/photo` | Get candidate photo |
| POST | `/api/candidate/applications/{id}/pay` | Process payment |
| POST | `/api/candidate/applications/{id}/book` | Book exam session |
| GET | `/api/candidate/applications/{id}/booking` | Get booking details |
| GET | `/api/candidate/applications/{id}/payment-slip` | Get payment data |
| GET | `/api/candidate/applications/{id}/payment-slip/pdf` | Download payment slip PDF |
| GET | `/api/candidate/applications/{id}/summary` | Get application summary |
| GET | `/api/candidate/applications/{id}/summary/pdf` | Download summary PDF |
| GET | `/api/candidate/applications/{id}/hall-ticket/pdf` | Download hall ticket PDF |
| GET | `/api/candidate/bookings` | List all bookings |
| GET | `/api/candidate/results` | List exam results |
| POST | `/api/candidate/reschedule-requests` | Request reschedule |
| GET | `/api/candidate/reschedule-requests` | List reschedule requests |
| GET | `/api/candidate/certificates` | List certificates |
| GET | `/api/candidate/certificates/{id}/pdf` | Download certificate PDF |
| GET | `/api/candidate/certificate-eligibility` | Check certificate eligibility |
| GET | `/api/candidate/interview-eligibility` | Check interview eligibility |
| GET | `/api/candidate/interview-sessions` | List available interview sessions |
| GET | `/api/candidate/interview-bookings` | List interview assignments |
| GET | `/api/candidate/enforcements` | View enforcements against candidate |
| GET | `/api/candidate/appeals` | List appeals |
| POST | `/api/candidate/appeals` | Submit appeal |

#### Application Status Flow

```
submitted → under_review → [approved/rejected/amendment_required]
    ↓
approved → payment_pending → payment_completed → [booked]
    ↓
booked → [exam_taken] → results_pending → [passed/failed]
    ↓
passed → interview_pending → interview_completed → [certified]
```

---

### 5.2 Staff Module

#### Overview
ST Commission staff manage applications, exams, interviews, and certifications.

#### Features

| Feature | Description |
|---------|-------------|
| Application Review | Approve, reject, or request amendments |
| Exam Session Management | Create sessions, manage attendance |
| Question Bank | Create/edit questions with difficulty levels |
| Exam Paper Generation | Auto-generate papers with difficulty distribution |
| Auto-Grading | MCQ automatic scoring |
| Result Publishing | Individual or bulk publish |
| Interview Management | Create sessions, assign panels and candidates |
| Certificate Issuance | Issue certificates after both exams pass |
| Reschedule Handling | Approve/reject reschedule requests |
| Institution Management | Approve/reject institutions, manage accreditation |
| Batch Review | Review institution student batches |
| Enforcement Actions | Suspend/revoke certificates |
| Appeal Processing | Review and decide on appeals |
| Audit Management | Schedule and manage institution audits |

#### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/staff/applications` | List pending applications |
| GET | `/api/staff/applications/{id}` | Get application details |
| PUT | `/api/staff/applications/{id}/review` | Review application |
| GET | `/api/staff/question-banks` | List question banks |
| POST | `/api/staff/question-banks` | Create question bank |
| GET | `/api/staff/question-banks/{id}` | Get bank with questions |
| PUT | `/api/staff/question-banks/{id}` | Update bank |
| PUT | `/api/staff/question-banks/{id}/status` | Update bank status |
| POST | `/api/staff/question-banks/{id}/questions` | Add question |
| POST | `/api/staff/question-banks/{id}/bulk-import` | Bulk import questions |
| PUT | `/api/staff/questions/{id}` | Update question |
| PUT | `/api/staff/questions/{id}/toggle` | Enable/disable question |
| GET | `/api/staff/questions/{id}/history` | Get question version history |
| DELETE | `/api/staff/questions/{id}` | Delete question |
| POST | `/api/staff/exam-papers/generate` | Generate exam paper |
| GET | `/api/staff/exam-papers` | List exam papers |
| GET | `/api/staff/exam-papers/{id}` | Get paper details |
| PUT | `/api/staff/exam-papers/{id}/activate` | Activate paper |
| GET | `/api/staff/exam-sessions/{id}` | Get session details |
| GET | `/api/staff/exam-sessions/{id}/attendance` | Get attendance list |
| PUT | `/api/staff/bookings/{id}/attendance` | Mark attendance |
| PUT | `/api/staff/exam-sessions/{id}/lock-attendance` | Lock attendance |
| POST | `/api/staff/exam/auto-grade` | Auto-grade exam |
| GET | `/api/staff/results` | List all results |
| POST | `/api/staff/results` | Create result manually |
| PUT | `/api/staff/results/{id}/publish` | Publish result |
| PUT | `/api/staff/sessions/{id}/publish-all-results` | Bulk publish |
| POST | `/api/staff/results/{id}/certificate` | Issue certificate |
| GET | `/api/staff/reschedule-requests` | List reschedule requests |
| PUT | `/api/staff/reschedule-requests/{id}` | Review reschedule |
| POST | `/api/staff/interview-sessions` | Create interview session |
| GET | `/api/staff/interview-sessions` | List interview sessions |
| GET | `/api/staff/interview-sessions/{id}` | Get session details |
| PUT | `/api/staff/interview-sessions/{id}/panel` | Assign panel |
| POST | `/api/staff/interview-sessions/{id}/assign-candidate` | Assign candidate |
| GET | `/api/staff/interview-sessions/{id}/eligible-candidates` | List eligible |
| GET | `/api/staff/interview-results` | List interview results |
| POST | `/api/staff/interview-bookings/{id}/set-final-result` | Set result |
| POST | `/api/staff/interview-bookings/{id}/finalize` | Finalize result |
| PUT | `/api/staff/interview-results/{id}/publish` | Publish result |
| POST | `/api/staff/interview-results/{id}/issue-certificate` | Issue certificate |
| GET | `/api/staff/institutions` | List institutions |
| PUT | `/api/staff/institutions/{id}/accreditation` | Update accreditation |
| PUT | `/api/staff/institutions/{id}/approve` | Approve institution |
| PUT | `/api/staff/institutions/{id}/reject` | Reject institution |
| POST | `/api/staff/institutions/{id}/issue-accreditation-certificate` | Issue certificate |
| GET | `/api/staff/batches` | List student batches |
| GET | `/api/staff/batches/{id}` | Get batch details |
| PUT | `/api/staff/batches/{id}/review` | Review batch |
| GET | `/api/staff/enforcements` | List enforcements |
| POST | `/api/staff/enforcements` | Create enforcement |
| PUT | `/api/staff/enforcements/{id}/lift` | Lift enforcement |
| GET | `/api/staff/appeals` | List appeals |
| PUT | `/api/staff/appeals/{id}/decide` | Decide appeal |
| GET | `/api/staff/audits` | List audits |
| POST | `/api/staff/audits` | Schedule audit |
| GET | `/api/staff/audits/{id}` | Get audit details |
| PUT | `/api/staff/audits/{id}/reschedule` | Reschedule audit |
| PUT | `/api/staff/audits/{id}/cancel` | Cancel audit |
| POST | `/api/staff/audits/{id}/car` | Create CAR |
| PUT | `/api/staff/cars/{id}/decide` | Decide CAR |
| PUT | `/api/staff/audits/{id}/jk-decision` | JK committee decision |
| GET | `/api/staff/checklist-templates` | List checklist templates |
| POST | `/api/staff/checklist-templates` | Create template |

---

### 5.3 Institution Module

#### Overview
Training institutions manage student batches and accreditation.

#### Accreditation Workflow

```
Registration (pending) → Activation (active) → Audit Scheduled (under_review) →
Audit Approved (approved) → Certificate Issued (accredited)
```

#### Features

| Feature | Description |
|---------|-------------|
| Self-Registration | Public registration with validation |
| Dashboard | Stats, notifications, audit schedule |
| Student Batches | Create batches, add/upload students |
| Batch Submission | Submit for ST staff review |
| Batch Payment | Per-student payment processing |
| Accreditation Certificate | Download accreditation certificate |
| Audit Coordination | View scheduled audits, respond to CARs |
| Appeals | Submit appeals against enforcements |

#### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/institutions/register` | Public institution registration |
| GET | `/api/institutions` | List public institutions |
| GET | `/api/institution/dashboard` | Get dashboard stats |
| GET | `/api/institution/accreditation-applications` | List accreditation apps |
| GET | `/api/institution/accreditation-certificate` | Get certificate data |
| GET | `/api/institution/accreditation-certificate/pdf` | Download certificate |
| POST | `/api/institution/batches` | Create student batch |
| GET | `/api/institution/batches` | List batches |
| GET | `/api/institution/batches/{id}` | Get batch details |
| GET | `/api/institution/batches/{id}/students` | List batch students |
| POST | `/api/institution/batches/{id}/students` | Add students |
| DELETE | `/api/institution/batches/{id}/students/{student_id}` | Remove student |
| POST | `/api/institution/batches/{id}/submit` | Submit batch |
| POST | `/api/institution/batches/with-students` | Create batch with students |
| POST | `/api/institution/batches/upload` | Upload students from file |
| POST | `/api/institution/batches/{id}/pay` | Process batch payment |
| GET | `/api/institution/audits` | List institution's audits |
| GET | `/api/institution/cars` | List CARs |
| POST | `/api/institution/cars/{id}/evidence` | Submit CAR evidence |
| GET | `/api/institution/enforcements` | List enforcements |
| GET | `/api/institution/appeals` | List appeals |
| POST | `/api/institution/appeals` | Submit appeal |

---

### 5.4 Interview Module

#### Overview
Panel-based interview evaluation after written exam pass.

#### Evaluation Criteria

| Criterion | Weight |
|-----------|--------|
| Technical Knowledge | 30% |
| Communication Skills | 20% |
| Safety Awareness | 30% |
| Overall Impression | 20% |

#### Workflow

```
Written Pass → Interview Eligible → Staff Assigns to Session →
Panel Evaluates → Staff Sets Final Result → Result Published → Certificate
```

#### API Endpoints (Interviewer)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/interviewer/dashboard` | Get interviewer dashboard |
| POST | `/api/interviewer/bookings/{id}/evaluate` | Submit evaluation |
| GET | `/api/interviewer/bookings/{id}/evaluations` | View evaluations |

---

### 5.5 Audit Module

#### Overview
Institution compliance audits with corrective actions.

#### Audit Status Flow

```
scheduled → in_progress → report_submitted → [jk_review] → 
[approved/conditional/rejected] → [car_issued] → [car_resolved] → closed
```

#### Features

| Feature | Description |
|---------|-------------|
| Audit Scheduling | Schedule audits with auditor assignment |
| Online Checklist | Digital audit checklist completion |
| Report Submission | Auditor submits findings |
| CAR Management | Corrective Action Requests |
| Evidence Upload | Institution submits evidence |
| JK Decision | Committee final decision |

#### API Endpoints (Auditor)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/auditor/audits` | List assigned audits |
| GET | `/api/auditor/audits/{id}` | Get audit details |
| PUT | `/api/auditor/audits/{id}/start` | Start audit |
| POST | `/api/auditor/audits/{id}/submit-report` | Submit report |
| GET | `/api/auditor/cars/{id}/evidence` | View CAR evidence |
| PUT | `/api/auditor/cars/{id}/acknowledge` | Acknowledge evidence |

---

### 5.6 Enforcement & Appeals Module

#### Overview
Certificate enforcement actions and appeals handling.

#### Enforcement Types

| Type | Description |
|------|-------------|
| `suspension` | Temporary certificate suspension |
| `revocation` | Permanent certificate cancellation |
| `warning` | Formal warning |
| `penalty` | Financial penalty |

#### Appeal Status Flow

```
submitted → under_review → [upheld/partially_upheld/overturned/dismissed]
```

#### Features

| Feature | Description |
|---------|-------------|
| Create Enforcement | Staff creates against candidate/institution |
| Lift Enforcement | Staff can lift active enforcements |
| Submit Appeal | Candidates/Institutions can appeal |
| Appeal Decision | Staff decides with supporting documents |

---

### 5.7 Foreign Competency Conversion (FCC) Module

#### Overview
Convert foreign gas competency certifications to Malaysian certification.

#### FCC Workflow

```
Public Registration → Document Review → Technical Review → 
Written Exam → Interview → Final Evaluation → [Approved/Failed]
```

#### FCC Status Values

| Status | Description |
|--------|-------------|
| `draft` | Application started |
| `submitted` | Submitted for review |
| `document_review` | Documents being verified |
| `technical_review` | Technical assessment |
| `exam_scheduled` | Written exam scheduled |
| `exam_completed` | Written exam done |
| `interview_scheduled` | Interview scheduled |
| `interview_completed` | Interview done |
| `final_evaluation` | Final committee review |
| `approved` | Certification approved |
| `failed` | Application unsuccessful |
| `archived` | Historical record |

#### Features

| Feature | Description |
|---------|-------------|
| Public Registration | Atomic user + candidate + FCC application creation |
| Document Upload | Foreign certificates, passport, experience letters |
| Failure Handling | 90-day cooling-off period, clear failure reasons |
| Stage Tracking | Progress through multiple evaluation stages |

#### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/fcc/register` | Public FCC registration (atomic) |
| POST | `/api/candidate/fcc/applications` | Create FCC app (logged in) |
| PUT | `/api/candidate/fcc/applications/{id}/submit` | Submit application |
| GET | `/api/candidate/fcc/applications` | List FCC applications |
| GET | `/api/candidate/fcc/applications/{id}` | Get FCC details |
| GET | `/api/staff/fcc/applications` | Staff list FCC apps |
| GET | `/api/staff/fcc/applications/{id}` | Staff get FCC details |
| POST | `/api/staff/fcc/applications/{id}/process-failure` | Process failure |
| POST | `/api/staff/fcc/applications/{id}/final-evaluation` | Submit evaluation |
| POST | `/api/staff/fcc/auto-detect-failures` | Auto-detect failures |
| GET | `/api/staff/fcc/failure-logs` | List failure logs |
| GET | `/api/staff/fcc/dashboard-stats` | FCC dashboard stats |

---

### 5.8 Certificate Module

#### Overview
Digital certificates with QR code verification.

#### Certificate Types

| Type | Description |
|------|-------------|
| Competency Certificate | Candidate gas competency |
| Accreditation Certificate | Institution accreditation |

#### Features

| Feature | Description |
|---------|-------------|
| PDF Generation | Professional certificate with QR code |
| QR Verification | Public verification via QR scan |
| Status Tracking | Valid, Expired, Suspended, Revoked |
| 12-Month Validity | Certificates valid for 1 year |
| Renewal Window | 2 months before expiry |

#### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/verify/{certificate_number}` | Public verification |
| GET | `/api/verify/certificate/{certificate_number}` | Alternative verify |
| GET | `/api/verify/institution/{certificate_number}` | Verify institution cert |
| POST | `/api/staff/certificates/issue` | Issue certificate |
| GET | `/api/staff/certificates` | List all certificates |

---

### 5.9 Admin Module

#### Overview
Super admin system configuration and monitoring.

#### Features

| Feature | Description |
|---------|-------------|
| User Management | Create, edit, activate/deactivate users |
| Role Management | CRUD roles with permission matrix |
| Exam Type Management | Configure exam types and fees |
| Exam Session Management | Create and manage sessions |
| Audit Logs | View all system audit entries |
| System Overview | Dashboard with all system stats |
| Notification Logs | View notification delivery history |

#### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/admin/users` | List all users |
| POST | `/api/admin/users` | Create user |
| PUT | `/api/admin/users/{id}/status` | Toggle user status |
| GET | `/api/admin/roles` | List all roles |
| POST | `/api/admin/roles` | Create role |
| PUT | `/api/admin/roles/{id}` | Update role |
| POST | `/api/admin/exam-types` | Create exam type |
| PUT | `/api/admin/exam-types/{id}` | Update exam type |
| PUT | `/api/admin/exam-types/{id}/toggle` | Toggle exam type |
| POST | `/api/admin/exam-sessions` | Create exam session |
| GET | `/api/admin/audit-logs` | Query audit logs |
| GET | `/api/admin/interviewers` | List interviewers |
| GET | `/api/admin/notification-logs` | View notification logs |
| GET | `/api/admin/system-overview` | System statistics |
| GET | `/api/admin/all-applications` | View all applications |

---

## 6. Database Schema

### Collections

#### users
```json
{
  "id": "uuid",
  "email": "string",
  "password_hash": "string",
  "first_name": "string",
  "last_name": "string",
  "phone": "string",
  "ic_number": "string",
  "mfa_enabled": "boolean",
  "mfa_secret": "string",
  "is_active": "boolean",
  "is_verified": "boolean",
  "failed_attempts": "integer",
  "locked_until": "datetime",
  "last_login": "datetime",
  "role_ids": ["uuid"],
  "registration_type": "string",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### roles
```json
{
  "id": "uuid",
  "role_name": "string",
  "role_type": "enum",
  "description": "string",
  "permissions": [{
    "module_name": "string",
    "resource_type": "string",
    "can_create": "boolean",
    "can_read": "boolean",
    "can_update": "boolean",
    "can_delete": "boolean",
    "can_approve": "boolean",
    "can_export": "boolean"
  }],
  "requires_mfa": "boolean",
  "session_timeout_minutes": "integer",
  "is_system_role": "boolean",
  "is_active": "boolean"
}
```

#### candidates
```json
{
  "id": "uuid",
  "user_id": "uuid",
  "ic_number": "string",
  "competency_status": "string",
  "is_suspended": "boolean",
  "employer_name": "string",
  "employer_address": "string",
  "experience_details": ["object"],
  "documents": ["object"],
  "registration_type": "string"
}
```

#### written_exam_applications
```json
{
  "id": "uuid",
  "candidate_id": "uuid",
  "exam_type_id": "uuid",
  "application_number": "string",
  "status": "enum",
  "applicant_details": "object",
  "employer_details": "object",
  "experience_details": ["object"],
  "documents": ["object"],
  "candidate_photo": "object",
  "payment_status": "string",
  "payment_amount": "decimal",
  "payment_reference": "string",
  "payment_date": "datetime",
  "booking_id": "uuid",
  "can_rebook": "boolean",
  "review_notes": "string",
  "reviewed_by": "uuid",
  "reviewed_at": "datetime"
}
```

#### exam_bookings
```json
{
  "id": "uuid",
  "application_id": "uuid",
  "candidate_id": "uuid",
  "session_id": "uuid",
  "docket_number": "string",
  "status": "enum",
  "attendance_status": "string",
  "rescheduled_at": "datetime",
  "reschedule_request_id": "uuid"
}
```

#### exam_results
```json
{
  "id": "uuid",
  "booking_id": "uuid",
  "candidate_id": "uuid",
  "session_id": "uuid",
  "exam_type_id": "uuid",
  "score": "integer",
  "max_score": "integer",
  "percentage": "decimal",
  "status": "enum",
  "grading_breakdown": "object",
  "is_published": "boolean",
  "published_at": "datetime",
  "remarks": "string"
}
```

#### certificates
```json
{
  "id": "uuid",
  "certificate_number": "string",
  "certificate_type": "string",
  "candidate_id": "uuid",
  "exam_type_id": "uuid",
  "competency_class": "string",
  "holder_name": "string",
  "issue_date": "datetime",
  "expiry_date": "datetime",
  "status": "enum",
  "qr_code": "string",
  "issued_by": "uuid",
  "application_id": "uuid",
  "written_result_id": "uuid",
  "interview_result_id": "uuid"
}
```

#### institutions
```json
{
  "id": "uuid",
  "institution_id": "string",
  "user_id": "uuid",
  "name": "string",
  "registration_number": "string",
  "address": "string",
  "contact_person": "string",
  "phone": "string",
  "email": "string",
  "accreditation_status": "enum",
  "accreditation_certificate": "object",
  "accreditation_expiry": "datetime",
  "is_active": "boolean"
}
```

#### fcc_applications
```json
{
  "id": "uuid",
  "application_number": "string",
  "candidate_id": "uuid",
  "user_id": "uuid",
  "foreign_country": "string",
  "foreign_qualification": "string",
  "foreign_institution": "string",
  "qualification_date": "string",
  "years_of_experience": "integer",
  "target_competency_class": "string",
  "status": "enum",
  "current_stage": "string",
  "is_locked": "boolean",
  "failure_stage": "string",
  "failure_reason": "string",
  "failure_date": "datetime",
  "reapplication_eligible_date": "datetime",
  "submitted_at": "datetime"
}
```

#### audit_schedules
```json
{
  "id": "uuid",
  "institution_id": "uuid",
  "audit_type": "string",
  "scheduled_date": "datetime",
  "auditor_id": "uuid",
  "auditor_name": "string",
  "auditor_contact": "string",
  "status": "enum",
  "report": "object",
  "findings": "string",
  "recommendation": "string",
  "jk_decision": "string",
  "car_ids": ["uuid"]
}
```

---

## 7. API Reference

### Response Format

All API responses follow this structure:

**Success Response:**
```json
{
  "data": {...},
  "message": "Success message"
}
```

**Error Response:**
```json
{
  "detail": "Error description"
}
```

### Status Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request (validation error) |
| 401 | Unauthorized |
| 403 | Forbidden (insufficient permissions) |
| 404 | Not Found |
| 500 | Internal Server Error |

### Authentication Header

```
Authorization: Bearer <jwt_token>
```

### File Upload

File uploads use `multipart/form-data`:
```
POST /api/candidate/applications/{id}/documents?document_type=degree
Content-Type: multipart/form-data

file: <binary>
```

---

## 8. Frontend Structure

### Page Components

```
/pages/
├── admin/
│   ├── Dashboard.js           # Admin overview with stats
│   ├── UserManagement.js      # User CRUD
│   ├── RoleManagement.js      # Role CRUD with permission matrix
│   ├── ExamTypeManagement.js  # Exam type configuration
│   ├── ExamSessionManagement.js # Session management
│   ├── ExamManagement.js      # Combined exam management
│   ├── AuditLogs.js           # System audit log viewer
│   └── SystemOverview.js      # System-wide statistics
│
├── staff/
│   ├── Dashboard.js           # Staff overview
│   ├── Applications.js        # Application list
│   ├── ApplicationDetail.js   # Application review
│   ├── QuestionBank.js        # Question CRUD
│   ├── ExamSessionDetail.js   # Session management
│   ├── Results.js             # Result publishing
│   ├── InterviewSessions.js   # Interview session list
│   ├── InterviewSessionDetail.js # Interview management
│   ├── InterviewResults.js    # Interview result management
│   ├── RescheduleManagement.js # Reschedule requests
│   ├── InstitutionManagement.js # Institution management
│   ├── BatchManagement.js     # Batch review
│   ├── EnforcementManagement.js # Enforcement actions
│   ├── AuditManagement.js     # Audit scheduling
│   └── FCCManagement.js       # FCC application management
│
├── candidate/
│   ├── Dashboard.js           # Candidate overview
│   ├── ApplicationsList.js    # Application list
│   ├── NewApplication.js      # Multi-step application wizard
│   ├── ApplicationDetail.js   # Application details
│   ├── ExamBooking.js         # Session booking
│   ├── Bookings.js            # Booking list
│   ├── Results.js             # Result viewing
│   ├── Interviews.js          # Interview status
│   ├── Certificates.js        # Certificate list/download
│   ├── Appeals.js             # Appeal submission
│   └── FCCApplications.js     # FCC application management
│
├── institution/
│   ├── Register.js            # Public registration
│   ├── Dashboard.js           # Institution overview
│   ├── StudentBatches.js      # Batch management
│   ├── Accreditation.js       # Accreditation status
│   ├── Audits.js              # Audit schedule/CAR
│   └── Appeals.js             # Appeal submission
│
├── interviewer/
│   └── Dashboard.js           # Interview assignments/evaluation
│
├── auditor/
│   └── AuditorDashboard.js    # Audit execution
│
├── auth/
│   ├── Login.js               # Login page
│   └── Register.js            # Registration page
│
├── public/
│   ├── Home.js                # Public landing page
│   ├── VerifyCertificate.js   # Public certificate verification
│   └── FCCRegister.js         # FCC public registration
│
└── common/
    └── Profile.js             # User profile management
```

### Shared Components

```
/components/
├── DashboardLayout.js    # Role-based sidebar navigation
├── ProtectedRoute.js     # Route guards
├── PhotoCapture.js       # Webcam/file photo capture
└── ui/                   # Shadcn UI components
    ├── button.jsx
    ├── card.jsx
    ├── dialog.jsx
    ├── input.jsx
    ├── select.jsx
    ├── table.jsx
    ├── tabs.jsx
    ├── toast.jsx
    └── ...
```

---

## 9. Workflows

### 9.1 Normal Candidate Certification Workflow

```mermaid
sequenceDiagram
    participant C as Candidate
    participant S as System
    participant ST as Staff
    participant I as Interviewer

    C->>S: Register Account
    C->>S: Create Application
    C->>S: Upload Documents
    C->>S: Upload Photo
    S->>ST: Notify New Application
    ST->>S: Review Application
    ST-->>C: Approved/Rejected/Amendment
    C->>S: Make Payment
    C->>S: Book Exam Session
    S->>C: Generate Hall Ticket
    C->>S: Attend Written Exam
    ST->>S: Mark Attendance
    ST->>S: Auto-Grade Exam
    ST->>S: Publish Result
    alt Passed Written
        ST->>S: Assign to Interview Session
        S->>C: Notify Interview Assignment
        I->>S: Conduct Interview
        I->>S: Submit Evaluation
        ST->>S: Finalize Interview Result
        ST->>S: Publish Interview Result
        alt Passed Interview
            ST->>S: Issue Certificate
            S->>C: Certificate Available
        end
    end
```

### 9.2 FCC Application Workflow

```mermaid
sequenceDiagram
    participant A as Applicant
    participant S as System
    participant ST as Staff

    A->>S: FCC Registration (atomic)
    Note over S: Creates User + Candidate + FCC App
    S->>ST: Notify New FCC Application
    ST->>S: Review Documents
    ST->>S: Technical Review
    ST->>S: Schedule Written Exam
    A->>S: Attend Written Exam
    ST->>S: Grade and Publish
    alt Passed
        ST->>S: Schedule Interview
        A->>S: Attend Interview
        ST->>S: Final Evaluation
        alt Approved
            ST->>S: Issue Certificate
        else Failed
            S->>A: Notify Failure + 90-day cooling off
        end
    end
```

### 9.3 Institution Accreditation Workflow

```mermaid
sequenceDiagram
    participant I as Institution
    participant S as System
    participant ST as Staff
    participant A as Auditor

    I->>S: Register Institution
    Note over S: Status: pending
    ST->>S: Activate Institution
    Note over S: Status: active
    ST->>S: Schedule Audit
    S->>A: Assign Auditor
    Note over S: Status: under_review
    A->>S: Conduct Audit
    A->>S: Submit Report
    alt Issues Found
        ST->>S: Issue CAR
        I->>S: Submit Evidence
        A->>S: Verify Evidence
        ST->>S: JK Decision
    end
    ST->>S: Approve Accreditation
    Note over S: Status: approved
    ST->>S: Issue Certificate
    Note over S: Status: accredited
```

---

## 10. Environment Configuration

### Backend (.env)

```env
MONGO_URL=mongodb://localhost:27017
DB_NAME=st_energy_commission
CORS_ORIGINS=*
JWT_SECRET=your-secret-key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### Frontend (.env)

```env
REACT_APP_BACKEND_URL=https://your-domain.com
WDS_SOCKET_PORT=443
```

### Required Directories

```
/app/backend/uploads/   # Document storage
/app/backend/photos/    # Candidate photos
```

### Dependencies

**Backend (requirements.txt):**
```
fastapi
uvicorn
motor
pymongo
pydantic[email]
python-jose[cryptography]
passlib[bcrypt]
python-multipart
pyotp
qrcode
pillow
reportlab
openpyxl
python-dotenv
```

**Frontend (package.json):**
```json
{
  "dependencies": {
    "react": "^18.x",
    "react-router-dom": "^6.x",
    "axios": "^1.x",
    "@radix-ui/*": "latest",
    "tailwindcss": "^3.x",
    "lucide-react": "latest",
    "date-fns": "^3.x",
    "sonner": "^1.x",
    "class-variance-authority": "^0.x",
    "clsx": "^2.x"
  }
}
```

---

## Appendix A: Status Enums

### Application Status
- `submitted`, `under_review`, `approved`, `rejected`, `amendment_required`
- `payment_pending`, `payment_completed`
- `exam_scheduled`, `exam_completed`
- `passed`, `failed`

### Booking Status
- `confirmed`, `completed`, `cancelled`, `rescheduled`, `no_show`

### Certificate Status
- `valid`, `expired`, `suspended`, `revoked`

### Accreditation Status
- `pending`, `active`, `under_review`, `approved`, `accredited`, `rejected`, `suspended`

### Audit Status
- `scheduled`, `in_progress`, `report_submitted`, `jk_review`
- `approved`, `conditional`, `rejected`, `closed`

### CAR Status
- `issued`, `evidence_submitted`, `verified`, `closed`, `escalated`

### FCC Status
- `draft`, `submitted`, `document_review`, `technical_review`
- `exam_scheduled`, `exam_completed`, `interview_scheduled`, `interview_completed`
- `final_evaluation`, `approved`, `failed`, `archived`

---

## Appendix B: Test Credentials

| Role | Email | Password |
|------|-------|----------|
| Super Admin | admin@st-energy.gov.my | Admin@123 |
| Candidate | Register via /register | User-defined |
| FCC Candidate | Register via /fcc/register | User-defined |
| Institution | Register via /institution/register | User-defined |

---

## Appendix C: Mocked Services

| Service | Status | Notes |
|---------|--------|-------|
| Payment Gateway | MOCKED | Generates reference, stores in DB |
| Email Notifications | MOCKED | Stored in notification_logs |
| SMS Notifications | MOCKED | Stored in notification_logs |

---

*Document generated: January 12, 2026*  
*System Version: 1.0.0*
