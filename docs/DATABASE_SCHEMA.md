# ST Energy Commission - Database Schema Documentation

**Database:** MongoDB  
**Collections:** 25+  
**Last Updated:** January 12, 2026

---

## Table of Contents

1. [Core Collections](#1-core-collections)
2. [Exam Module Collections](#2-exam-module-collections)
3. [Interview Module Collections](#3-interview-module-collections)
4. [Institution Module Collections](#4-institution-module-collections)
5. [Certificate Module Collections](#5-certificate-module-collections)
6. [FCC Module Collections](#6-fcc-module-collections)
7. [Enforcement Module Collections](#7-enforcement-module-collections)
8. [Audit Module Collections](#8-audit-module-collections)
9. [System Collections](#9-system-collections)
10. [Indexes](#10-indexes)

---

## 1. Core Collections

### users

Stores all user accounts regardless of role.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",                          // Primary identifier
  "email": "string",                     // Unique, indexed
  "password_hash": "string",             // bcrypt hash
  "first_name": "string",
  "last_name": "string",
  "phone": "string",
  "ic_number": "string",                 // IC/Passport number
  "mfa_enabled": Boolean,
  "mfa_secret": "string",                // TOTP secret
  "is_active": Boolean,
  "is_verified": Boolean,
  "failed_attempts": Number,             // For account lockout
  "locked_until": "ISODate",
  "last_login": "ISODate",
  "role_ids": ["UUID"],                  // References to roles
  "registration_type": "string",         // "normal" | "fcc" | "institution"
  "address": "string",
  "date_of_birth": "string",
  "nationality": "string",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

**Indexes:**
- `email`: Unique
- `id`: Unique
- `role_ids`: Regular

---

### roles

Defines user roles and permissions.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "role_name": "string",                 // Display name
  "role_type": "string",                 // Enum: super_admin, st_staff, candidate, institution_admin, interviewer, auditor
  "description": "string",
  "permissions": [
    {
      "module_name": "string",           // exams, certificates, institutions, etc.
      "resource_type": "string",
      "can_create": Boolean,
      "can_read": Boolean,
      "can_update": Boolean,
      "can_delete": Boolean,
      "can_approve": Boolean,
      "can_export": Boolean
    }
  ],
  "requires_mfa": Boolean,
  "session_timeout_minutes": Number,
  "is_system_role": Boolean,             // Protected from deletion
  "is_active": Boolean,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### candidates

Candidate profile information linked to user account.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "user_id": "UUID",                     // Reference to users
  "ic_number": "string",
  "competency_status": "string",         // none, in_progress, competent, suspended
  "is_suspended": Boolean,
  "employer_name": "string",
  "employer_address": "string",
  "experience_details": [
    {
      "employer": "string",
      "job_scope": "string",
      "position": "string",
      "period_from": "string",
      "period_to": "string"
    }
  ],
  "documents": [
    {
      "id": "UUID",
      "document_type": "string",
      "original_filename": "string",
      "stored_filename": "string",
      "uploaded_at": "ISODate"
    }
  ],
  "registration_type": "string",         // normal | fcc
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

## 2. Exam Module Collections

### exam_types

Configuration for different exam categories.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "name": "string",                      // e.g., "Gas Engineer"
  "competency_class": "string",          // Enum: gas_engineer, gas_engineer_supervisor, gas_fitter_i/ii/iii
  "description": "string",
  "exam_fee": Number,                    // Decimal
  "registration_fee": Number,
  "duration_minutes": Number,
  "passing_score": Number,               // Percentage
  "eligibility_requirements": "string",
  "is_active": Boolean,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### exam_sessions

Scheduled exam sessions.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "exam_type_id": "UUID",
  "session_date": "string",              // YYYY-MM-DD
  "session_time": "string",              // HH:MM
  "venue": "string",
  "capacity": Number,
  "booked_count": Number,
  "status": "string",                    // scheduled, in_progress, completed, cancelled
  "exam_paper_id": "UUID",               // Active paper for this session
  "attendance_locked": Boolean,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### written_exam_applications

Candidate exam applications.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "candidate_id": "UUID",
  "exam_type_id": "UUID",
  "application_number": "string",        // e.g., "WE-20260112-ABC123"
  "status": "string",                    // Enum: submitted, under_review, approved, rejected, amendment_required, payment_pending, payment_completed, passed, failed
  "applicant_details": {
    "full_name": "string",
    "ic_passport": "string",
    "date_of_birth": "string",
    "sex": "string",
    "nationality": "string",
    "address": "string",
    "phone": "string",
    "email": "string"
  },
  "employer_details": {
    "company_name": "string",
    "company_address": "string"
  },
  "experience_details": [
    {
      "employer": "string",
      "job_scope": "string",
      "position": "string",
      "period_from": "string",
      "period_to": "string"
    }
  ],
  "documents": [
    {
      "id": "UUID",
      "application_id": "UUID",
      "document_type": "string",         // degree, experience, certificate, ic, other
      "original_filename": "string",
      "stored_filename": "string",
      "file_size": Number,
      "mime_type": "string",
      "uploaded_at": "ISODate",
      "uploaded_by": "UUID"
    }
  ],
  "candidate_photo": {
    "id": "UUID",
    "stored_filename": "string",
    "original_filename": "string",
    "file_size": Number,
    "mime_type": "string",
    "uploaded_at": "ISODate"
  },
  "payment_status": "string",            // pending, completed
  "payment_amount": Number,
  "payment_reference": "string",
  "payment_date": "ISODate",
  "booking_id": "UUID",
  "can_rebook": Boolean,                 // After approved reschedule
  "rescheduled_from_booking": "UUID",
  "review_notes": "string",
  "reviewed_by": "UUID",
  "reviewed_at": "ISODate",
  "source": "string",                    // direct | institution_batch
  "batch_id": "UUID",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### exam_bookings

Candidate exam session bookings.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "application_id": "UUID",
  "candidate_id": "UUID",
  "session_id": "UUID",
  "docket_number": "string",             // e.g., "DOC-20260112-XYZ"
  "status": "string",                    // confirmed, completed, cancelled, rescheduled, no_show
  "attendance_status": "string",         // present, late, absent
  "rescheduled_at": "ISODate",
  "reschedule_request_id": "UUID",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### exam_results

Exam grading results.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "booking_id": "UUID",
  "candidate_id": "UUID",
  "session_id": "UUID",
  "exam_type_id": "UUID",
  "application_id": "UUID",
  "score": Number,
  "max_score": Number,
  "percentage": Number,                  // Decimal
  "status": "string",                    // pass, fail, pending
  "grading_breakdown": {
    "correct": Number,
    "incorrect": Number,
    "unanswered": Number,
    "answers": {
      "q1": "A",
      "q2": "B"
    }
  },
  "is_published": Boolean,
  "published_at": "ISODate",
  "remarks": "string",
  "graded_by": "UUID",
  "graded_at": "ISODate",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### reschedule_requests

Candidate requests to reschedule exams/interviews.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "booking_id": "UUID",
  "booking_type": "string",              // exam | interview
  "candidate_id": "UUID",
  "reason": "string",
  "document_url": "string",              // Supporting document
  "status": "string",                    // pending, approved, rejected
  "review_notes": "string",
  "reviewed_by": "UUID",
  "reviewed_at": "ISODate",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### question_banks

Question bank containers.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "name": "string",
  "exam_type_id": "UUID",
  "description": "string",
  "status": "string",                    // draft, approved, active, archived
  "question_count": Number,
  "created_by": "UUID",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### questions

Individual questions within banks.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "bank_id": "UUID",
  "question_text": "string",
  "question_type": "string",             // mcq, true_false
  "options": [
    {
      "text": "string",
      "is_correct": Boolean
    }
  ],
  "correct_answer": "string",
  "difficulty": "string",                // easy, medium, hard
  "category": "string",
  "explanation": "string",
  "is_active": Boolean,
  "version": Number,                     // For version tracking
  "created_by": "UUID",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### question_versions

Question version history for audit trail.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "question_id": "UUID",
  "version": Number,
  "question_text": "string",
  "options": [...],
  "correct_answer": "string",
  "difficulty": "string",
  "changed_by": "UUID",
  "change_reason": "string",
  "created_at": "ISODate"
}
```

---

### exam_papers

Generated exam papers.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "bank_id": "UUID",
  "name": "string",
  "exam_type_id": "UUID",
  "question_ids": ["UUID"],              // Ordered list
  "total_questions": Number,
  "difficulty_distribution": {
    "easy": Number,
    "medium": Number,
    "hard": Number
  },
  "status": "string",                    // draft, active, retired
  "is_active": Boolean,
  "created_by": "UUID",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

## 3. Interview Module Collections

### interview_applications

Interview eligibility records.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "candidate_id": "UUID",
  "exam_type_id": "UUID",
  "written_result_id": "UUID",
  "application_id": "UUID",
  "status": "string",                    // pending, assigned, scheduled, completed, passed, failed
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### interview_sessions

Interview session scheduling.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "exam_type_id": "UUID",
  "session_date": "string",
  "session_time": "string",
  "venue": "string",
  "capacity": Number,
  "booked_count": Number,
  "status": "string",                    // scheduled, in_progress, completed, cancelled
  "panel_ids": ["UUID"],                 // Assigned interviewers
  "created_by": "UUID",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### interview_bookings

Candidate interview assignments.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "session_id": "UUID",
  "candidate_id": "UUID",
  "interview_application_id": "UUID",
  "result_id": "UUID",                   // Written exam result
  "status": "string",                    // scheduled, completed, cancelled, no_show
  "attendance_status": "string",
  "assigned_by": "UUID",
  "assigned_at": "ISODate",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### interview_evaluations

Panel member evaluations.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "booking_id": "UUID",
  "session_id": "UUID",
  "candidate_id": "UUID",
  "interviewer_id": "UUID",
  "criteria_scores": [
    {
      "criterion": "string",             // technical_knowledge, communication_skills, safety_awareness, overall_impression
      "score": Number,                   // 0-10
      "comments": "string"
    }
  ],
  "weighted_score": Number,              // Calculated
  "overall_remarks": "string",
  "submitted_at": "ISODate",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### interview_results

Final interview results.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "booking_id": "UUID",
  "candidate_id": "UUID",
  "session_id": "UUID",
  "exam_type_id": "UUID",
  "evaluations": ["UUID"],               // All panel evaluations
  "average_score": Number,
  "final_status": "string",              // pass, fail, pending
  "is_published": Boolean,
  "published_at": "ISODate",
  "remarks": "string",
  "decided_by": "UUID",
  "decided_at": "ISODate",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### interviewers

Interviewer profiles.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "user_id": "UUID",
  "specialization": ["string"],          // Exam types qualified to evaluate
  "max_interviews_per_day": Number,
  "is_active": Boolean,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

## 4. Institution Module Collections

### institutions

Registered training institutions.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "institution_id": "string",            // e.g., "INST-001"
  "user_id": "UUID",                     // Admin user
  "name": "string",
  "registration_number": "string",
  "address": "string",
  "contact_person": "string",
  "phone": "string",
  "email": "string",
  "accreditation_status": "string",      // pending, active, under_review, approved, accredited, rejected, suspended
  "accreditation_certificate": {
    "certificate_number": "string",
    "issue_date": "ISODate",
    "expiry_date": "ISODate"
  },
  "accreditation_expiry": "ISODate",
  "is_active": Boolean,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### student_batches

Institution student batches.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "institution_id": "UUID",
  "batch_name": "string",
  "exam_type_id": "UUID",
  "training_start_date": "string",
  "training_end_date": "string",
  "status": "string",                    // draft, submitted, under_review, approved, rejected, amendment_required
  "student_count": Number,
  "payment_status": "string",
  "payment_reference": "string",
  "payment_amount": Number,
  "payment_date": "ISODate",
  "review_notes": "string",
  "reviewed_by": "UUID",
  "reviewed_at": "ISODate",
  "submitted_at": "ISODate",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### batch_students

Students within batches.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "batch_id": "UUID",
  "candidate_id": "string",              // Auto-generated: CAND-XXXXXX
  "first_name": "string",
  "last_name": "string",
  "email": "string",
  "ic_number": "string",
  "phone": "string",
  "user_id": "UUID",                     // Created after batch approval
  "application_id": "UUID",              // Created after batch approval
  "status": "string",                    // pending, registered, active
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

## 5. Certificate Module Collections

### certificates

Digital competency certificates.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "certificate_number": "string",        // e.g., "CERT-2026-001234"
  "certificate_type": "string",          // competency, accreditation
  "candidate_id": "UUID",
  "exam_type_id": "UUID",
  "competency_class": "string",
  "holder_name": "string",
  "issue_date": "ISODate",
  "expiry_date": "ISODate",
  "status": "string",                    // valid, expired, suspended, revoked
  "qr_code": "string",                   // Base64 QR code
  "qr_data": "string",                   // Verification URL
  "issued_by": "UUID",
  "application_id": "UUID",
  "written_result_id": "UUID",
  "interview_result_id": "UUID",
  "renewal_of": "UUID",                  // Previous certificate if renewal
  "suspension_reason": "string",
  "suspension_date": "ISODate",
  "revocation_reason": "string",
  "revocation_date": "ISODate",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### accreditation_certificates

Institution accreditation certificates.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "certificate_number": "string",        // e.g., "ACC-2026-001"
  "institution_id": "UUID",
  "institution_name": "string",
  "issue_date": "ISODate",
  "expiry_date": "ISODate",
  "status": "string",                    // valid, expired, suspended, revoked
  "qr_code": "string",
  "issued_by": "UUID",
  "courses_accredited": ["string"],
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

## 6. FCC Module Collections

### fcc_applications

Foreign Competency Conversion applications.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "application_number": "string",        // e.g., "FCC-20260112-ABC123"
  "candidate_id": "UUID",
  "user_id": "UUID",
  "foreign_country": "string",
  "foreign_qualification": "string",
  "foreign_institution": "string",
  "qualification_date": "string",
  "years_of_experience": Number,
  "target_competency_class": "string",
  "status": "string",                    // draft, submitted, document_review, technical_review, exam_scheduled, exam_completed, interview_scheduled, interview_completed, final_evaluation, approved, failed, archived
  "current_stage": "string",
  "is_locked": Boolean,
  "previous_application_id": "UUID",     // If reapplication
  "failure_stage": "string",             // written_exam, interview, final_evaluation
  "failure_reason": "string",
  "failure_date": "ISODate",
  "reapplication_eligible_date": "ISODate",  // After 90-day cooling off
  "submitted_at": "ISODate",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### fcc_final_evaluations

FCC final committee evaluations.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "fcc_application_id": "UUID",
  "evaluator_id": "UUID",
  "decision": "string",                  // approved, failed
  "technical_score": Number,
  "interview_score": Number,
  "overall_score": Number,
  "remarks": "string",
  "evaluation_criteria": {...},
  "evaluated_at": "ISODate",
  "created_at": "ISODate"
}
```

---

### fcc_failure_logs

Immutable FCC failure audit trail.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "fcc_application_id": "UUID",
  "candidate_id": "UUID",
  "application_number": "string",
  "failure_stage": "string",
  "failure_reason": "string",
  "failure_code": "string",
  "decision_timestamp": "ISODate",
  "decided_by": "UUID",
  "cooling_off_start": "ISODate",
  "cooling_off_end": "ISODate",
  "notification_sent": Boolean,
  "record_hash": "string",               // SHA256 for integrity
  "created_at": "ISODate"
}
```

---

## 7. Enforcement Module Collections

### enforcements

Certificate enforcement actions.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "target_type": "string",               // candidate, institution
  "target_id": "UUID",
  "certificate_id": "UUID",
  "action_type": "string",               // suspension, revocation, warning, penalty
  "reason": "string",
  "effective_date": "ISODate",
  "expiry_date": "ISODate",              // For suspension
  "status": "string",                    // active, lifted, appealed
  "issued_by": "UUID",
  "lifted_by": "UUID",
  "lifted_at": "ISODate",
  "lift_reason": "string",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### appeals

Appeals against enforcements.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "enforcement_id": "UUID",
  "appellant_type": "string",            // candidate, institution
  "appellant_id": "UUID",
  "grounds": "string",
  "supporting_documents": ["string"],
  "status": "string",                    // submitted, under_review, upheld, partially_upheld, overturned, dismissed
  "decision": "string",
  "decision_notes": "string",
  "decided_by": "UUID",
  "decided_at": "ISODate",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

## 8. Audit Module Collections

### audit_schedules

Institution audit scheduling.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "institution_id": "UUID",
  "audit_type": "string",                // annual, spot_check, follow_up
  "scheduled_date": "ISODate",
  "auditor_id": "UUID",
  "auditor_name": "string",
  "auditor_contact": "string",
  "status": "string",                    // scheduled, in_progress, report_submitted, jk_review, approved, conditional, rejected, closed
  "report": {
    "findings": "string",
    "checklist_results": {...},
    "photos": ["string"],
    "submitted_at": "ISODate"
  },
  "findings": "string",
  "recommendation": "string",
  "jk_decision": "string",
  "jk_decision_date": "ISODate",
  "jk_notes": "string",
  "car_ids": ["UUID"],
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### corrective_action_requests

CARs issued from audits.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "audit_id": "UUID",
  "institution_id": "UUID",
  "finding": "string",
  "severity": "string",                  // minor, major, critical
  "deadline": "ISODate",
  "status": "string",                    // issued, evidence_submitted, verified, closed, escalated
  "evidence": [
    {
      "id": "UUID",
      "description": "string",
      "document_urls": ["string"],
      "submitted_at": "ISODate"
    }
  ],
  "verification_notes": "string",
  "verified_by": "UUID",
  "verified_at": "ISODate",
  "issued_by": "UUID",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### auditors

Auditor profiles.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "user_id": "UUID",
  "auditor_id": "string",                // e.g., "AUD-001"
  "specialization": ["string"],
  "is_active": Boolean,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### checklist_templates

Audit checklist templates.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "name": "string",
  "audit_type": "string",
  "items": [
    {
      "category": "string",
      "description": "string",
      "compliance_required": Boolean
    }
  ],
  "is_active": Boolean,
  "created_by": "UUID",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

## 9. System Collections

### notifications

User notifications.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "user_id": "UUID",
  "notification_type": "string",         // in_app, email, sms
  "subject": "string",
  "message": "string",
  "event_type": "string",
  "reference_type": "string",
  "reference_id": "UUID",
  "sent_at": "ISODate",
  "is_read": Boolean,
  "read_at": "ISODate",
  "delivery_method": "string",
  "delivery_status": "string",
  "metadata": {...},
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### notification_logs

Notification delivery tracking.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "notification_id": "UUID",
  "user_id": "UUID",
  "institution_id": "UUID",
  "subject": "string",
  "event_type": "string",
  "delivery_method": "string",           // portal, email, sms
  "delivery_status": "string",           // sent, delivered, failed
  "recipient_email": "string",
  "attempted_at": "ISODate",
  "delivered_at": "ISODate",
  "failure_reason": "string",
  "metadata": {...},
  "created_at": "ISODate"
}
```

---

### audit_logs

System audit trail.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "user_id": "UUID",
  "user_email": "string",
  "action_type": "string",               // CREATE, UPDATE, DELETE, LOGIN, etc.
  "module": "string",
  "entity_type": "string",
  "entity_id": "UUID",
  "old_value": {...},
  "new_value": {...},
  "ip_address": "string",
  "user_agent": "string",
  "description": "string",
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### session_logs

User session tracking.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "user_id": "UUID",
  "active_role": "string",
  "login_time": "ISODate",
  "logout_time": "ISODate",
  "ip_address": "string",
  "user_agent": "string",
  "mfa_verified": Boolean,
  "is_active": Boolean,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

### staff

Staff profiles.

```javascript
{
  "_id": ObjectId,
  "id": "UUID",
  "user_id": "UUID",
  "employee_id": "string",
  "designation": "string",
  "department": "string",
  "join_date": "ISODate",
  "is_active": Boolean,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

---

## 10. Indexes

### Recommended Indexes

```javascript
// users
db.users.createIndex({ "email": 1 }, { unique: true })
db.users.createIndex({ "id": 1 }, { unique: true })
db.users.createIndex({ "role_ids": 1 })

// candidates
db.candidates.createIndex({ "user_id": 1 }, { unique: true })
db.candidates.createIndex({ "id": 1 }, { unique: true })

// written_exam_applications
db.written_exam_applications.createIndex({ "id": 1 }, { unique: true })
db.written_exam_applications.createIndex({ "application_number": 1 }, { unique: true })
db.written_exam_applications.createIndex({ "candidate_id": 1 })
db.written_exam_applications.createIndex({ "status": 1 })
db.written_exam_applications.createIndex({ "exam_type_id": 1 })

// exam_bookings
db.exam_bookings.createIndex({ "id": 1 }, { unique: true })
db.exam_bookings.createIndex({ "docket_number": 1 }, { unique: true })
db.exam_bookings.createIndex({ "candidate_id": 1 })
db.exam_bookings.createIndex({ "session_id": 1 })

// exam_results
db.exam_results.createIndex({ "id": 1 }, { unique: true })
db.exam_results.createIndex({ "booking_id": 1 })
db.exam_results.createIndex({ "candidate_id": 1 })

// certificates
db.certificates.createIndex({ "id": 1 }, { unique: true })
db.certificates.createIndex({ "certificate_number": 1 }, { unique: true })
db.certificates.createIndex({ "candidate_id": 1 })
db.certificates.createIndex({ "status": 1 })

// institutions
db.institutions.createIndex({ "id": 1 }, { unique: true })
db.institutions.createIndex({ "institution_id": 1 }, { unique: true })
db.institutions.createIndex({ "user_id": 1 })

// fcc_applications
db.fcc_applications.createIndex({ "id": 1 }, { unique: true })
db.fcc_applications.createIndex({ "application_number": 1 }, { unique: true })
db.fcc_applications.createIndex({ "candidate_id": 1 })
db.fcc_applications.createIndex({ "status": 1 })

// audit_logs
db.audit_logs.createIndex({ "user_id": 1 })
db.audit_logs.createIndex({ "created_at": -1 })
db.audit_logs.createIndex({ "module": 1, "action_type": 1 })

// notifications
db.notifications.createIndex({ "user_id": 1, "is_read": 1 })
db.notifications.createIndex({ "created_at": -1 })
```

---

*Document generated: January 12, 2026*
