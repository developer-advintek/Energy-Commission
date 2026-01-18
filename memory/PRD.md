# ST Energy Commission Exam & Certification System - PRD

## Original Problem Statement
Build a comprehensive examination and competency certification management system for Suruhanjaya Tenaga (Energy Commission Malaysia) managing:
- Gas competency certification exams (Engineer, Supervisor, Fitter Classes I/II/III)
- Institution accreditation and student batch management
- Audit scheduling and enforcement
- Digital certificates with QR code verification

## Architecture
- **Frontend**: React with Tailwind CSS, Shadcn UI components
- **Backend**: FastAPI (Python)
- **Database**: MongoDB
- **Authentication**: JWT-based with MFA support
- **QR Generation**: qrcode.js/pyqrcode

## Documentation
Technical documentation generated at `/app/docs/`:
- `TECHNICAL_DOCUMENTATION.md` - Complete system overview, architecture, modules, workflows
- `API_REFERENCE.md` - All 150+ API endpoints with request/response examples
- `DATABASE_SCHEMA.md` - All 25+ MongoDB collections with field definitions
- `FUNCTIONAL_FLOW_DOCUMENT.md` - Client-ready functional documentation covering all 13 modules with step-by-step workflows, user roles, and compliance features (Added December 2025)

## User Personas

### 1. Super Admin
- Full system access
- User/role management
- Analytics and audit logs
- System configuration

### 2. ST Staff
- Application review and approval
- Exam session management
- Certificate issuance
- Enforcement actions

### 3. Candidate
- Exam application
- Session booking
- Result viewing
- Certificate download

### 4. Institution Admin
- Accreditation application
- Student batch management
- Audit coordination

### 5. Interviewer
- Interview session management
- Candidate evaluation

### 6. Auditor
- Audit scheduling
- Compliance checklists
- CAR management

## Core Requirements (Static)

### Authentication & Security
- JWT-based authentication
- MFA mandatory for Admin/Staff/Auditor
- Session timeout: 15min (staff), 30min (others)
- Account lock after 5 failed attempts
- Full audit logging

### Exam Management
- 5 Gas Competency Classes (Gas Supply Regulations 1997)
- Written exam + Interview process
- Auto-grading for written exams
- Panel evaluation for interviews

### Certificate System
- Digital certificates with QR codes
- Public verification portal (/verify/{cert_no})
- 12-month validity
- Renewal window: 2 months before expiry

### Payment (MOCKED for MVP)
- Mock payment with success simulation
- Payment reference generation
- Ready for real gateway integration

### Notifications (MOCKED for MVP)
- Stored in database
- Ready for SendGrid/SMS integration

## What's Been Implemented

### 2026-01-05 - MVP Release
- [x] User registration and authentication (JWT)
- [x] Role-based access control with 6 roles
- [x] Candidate dashboard with stats
- [x] Exam type management (5 gas competency classes)
- [x] Written exam application (multi-step wizard)
- [x] Application review workflow for staff
- [x] Mock payment processing
- [x] Exam session creation and booking
- [x] Certificate generation with QR codes
- [x] Public certificate verification portal
- [x] Notification system (in-app)
- [x] Audit logging
- [x] Professional government theme UI

### 2026-01-05 - Bug Fixes (Session 2)
- [x] **P0 FIXED: Session persistence** - JWT token now persists after page refresh and direct URL navigation
- [x] **P0 FIXED: AuthContext refactored** - Uses useEffect on mount for proper auth initialization
- [x] **P1 VERIFIED: Admin portal** - User Management, Role Management, Exam Types, Exam Sessions all functional
- [x] **P1 VERIFIED: Role-based login** - Users with multiple roles see role selection screen after login
- [x] **P1 VERIFIED: Candidate registration** - Form submission correctly redirects to candidate dashboard

### 2026-01-05 - P0 Feature Implementation (Session 3)
- [x] **P0 FIXED: User-specific notifications** - Notifications now filtered by user_id, no cross-user visibility
- [x] **P0 IMPLEMENTED: Document upload** - PDF/JPG/PNG support, 5MB max, validation rules enforced
- [x] **P0 IMPLEMENTED: Mock payment flow** - Payment button for payment_pending applications, generates reference
- [x] **P0 IMPLEMENTED: Payment slip download** - Printable receipt with all payment details
- [x] **P0 IMPLEMENTED: Application summary download** - Complete application data export
- [x] **P1 CREATED: ApplicationDetail page** - Full view with payment, documents, booking, timeline

### 2026-01-05 - Phase 1 & 2 Security & RBAC (Session 4)
- [x] **SECURITY: Removed demo credentials** - No admin/password visible on login page
- [x] **SECURITY: Removed role listing** - System roles not exposed before authentication
- [x] **AUTH: Role selection after login** - Users authenticate first, then select role if multiple
- [x] **AUTH: Active role in JWT** - /auth/set-active-role embeds active_role in token
- [x] **RBAC: Server-side enforcement** - require_role() dependency on all protected endpoints
- [x] **RBAC: Admin endpoints** - Require active_role=super_admin
- [x] **RBAC: Staff endpoints** - Require active_role in [super_admin, st_staff]
- [x] **RBAC: Candidate isolation** - Cannot access any admin or staff endpoints (403)
- [x] **AUDIT: Role selection logged** - action_type=ROLE_SELECT with session_id

### 2026-01-06 - Gate 1 & Gate 2 Verification (Session 5)
- [x] **GATE 1 FIX: Auto-set active_role for single-role users** - Login now automatically sets active_role in JWT for users with one role
- [x] **GATE 1 VERIFIED: Staff Dashboard** - Applications and notifications visible to staff after login
- [x] **GATE 1 VERIFIED: Payment Flow** - Pay Now creates payment record, status updates to payment_completed
- [x] **GATE 2 IMPLEMENTED: Payment Slip PDF** - Backend PDF generation with reportlab, downloadable PDF
- [x] **GATE 2 IMPLEMENTED: Application Summary PDF** - Comprehensive PDF with all application details
- [x] **Backend: PDF Generation** - Installed reportlab, added /payment-slip/pdf and /summary/pdf endpoints
- [x] **Frontend: Download Buttons** - Updated ApplicationDetail.js with actual PDF download (blob response)

### 2026-01-06 - P2 Implementation (Session 6)
- [x] **Institution Admin Role** - New role type `institution_admin` with strict permissions
- [x] **Institution Registration Flow** - Register institution with admin user (pending ST approval)
- [x] **ST Staff Institution Approval** - Approve/reject endpoint activates institution and admin user
- [x] **Institution Dashboard** - Get dashboard stats for institution admin
- [x] **Student Batch Creation** - Create batch with exam type link
- [x] **Batch Student Upload** - Add students via JSON (supports CSV/Excel parsing on frontend)
- [x] **Batch Submission** - Submit batch for ST Staff review with notification
- [x] **ST Staff Batch Review** - View pending batches, approve/reject/request amendment
- [x] **Batch Approval Processing** - Auto-creates user accounts, candidate profiles, and applications
- [x] **Batch Payment** - Per-candidate payment processed as single batch payment
- [x] **Batch Applications** - Students' applications marked with `source=institution_batch`

### 2026-01-06 - RBAC & Admin Fixes (Session 6 cont.)
- [x] **FIX: Institution Admin Role Type** - Changed from 'institution' to 'institution_admin' across frontend
- [x] **FIX: Emergent Branding Removed** - Deleted "Made with Emergent" badge from index.html
- [x] **Dynamic Role Management** - Enhanced RoleManagement.js with permission matrix UI
- [x] **Permission Matrix** - Module-based permissions (view, create, update, approve, delete)
- [x] **Exam Management Page** - New ExamManagement.js for create/edit/toggle exam types
- [x] **Role User Count** - API returns user count for each role
- [x] **Exam Type Toggle** - Enable/disable exam types via API
- [x] **Navigation Updates** - Updated admin nav to include Exams, Staff nav to include Batches
**Institution Admin:**
- GET `/api/institution/dashboard` - Institution dashboard stats
- POST `/api/institution/batches` - Create student batch
- GET `/api/institution/batches` - List institution batches
- GET `/api/institution/batches/{id}` - Get batch details with students
- POST `/api/institution/batches/{id}/students` - Add students to batch
- DELETE `/api/institution/batches/{id}/students/{student_id}` - Remove student
- POST `/api/institution/batches/{id}/submit` - Submit batch for review
- POST `/api/institution/batches/{id}/pay` - Process batch payment

**ST Staff:**
- PUT `/api/staff/institutions/{id}/approve` - Approve institution
- PUT `/api/staff/institutions/{id}/reject` - Reject institution
- GET `/api/staff/batches` - List batches for review
- GET `/api/staff/batches/{id}` - Get batch details
- PUT `/api/staff/batches/{id}/review` - Approve/reject/amend batch

### API Endpoints Implemented
**Authentication:**
- POST `/api/auth/register` - User registration
- POST `/api/auth/login` - User login (returns roles, no active_role yet)
- POST `/api/auth/set-active-role` - Set active role for session (returns new token)
- GET `/api/auth/me` - Get current user with active_role

**Notifications:**
- GET `/api/notifications` - User-specific notifications
- PUT `/api/notifications/read-all` - Mark all as read

**Candidate:**
- POST `/api/candidate/applications` - Create application
- GET `/api/candidate/applications` - List applications
- GET `/api/candidate/applications/{id}` - Get application details
- POST `/api/candidate/applications/{id}/documents` - Upload document
- GET `/api/candidate/applications/{id}/documents` - List documents
- DELETE `/api/candidate/applications/{id}/documents/{doc_id}` - Delete document
- POST `/api/candidate/applications/{id}/photo` - Upload candidate photo (required)
- GET `/api/candidate/applications/{id}/photo` - Get candidate photo
- POST `/api/candidate/applications/{id}/pay` - Process mock payment
- GET `/api/candidate/applications/{id}/payment-slip` - Get payment slip data (JSON)
- GET `/api/candidate/applications/{id}/payment-slip/pdf` - Download payment slip PDF
- GET `/api/candidate/applications/{id}/summary` - Get application summary (JSON)
- GET `/api/candidate/applications/{id}/summary/pdf` - Download application summary PDF
- GET `/api/candidate/applications/{id}/hall-ticket/pdf` - Download hall ticket PDF (requires payment + booking)
- POST `/api/candidate/applications/{id}/book` - Book exam session
- GET `/api/documents/{id}/download` - Download document file

**Admin:**
- GET `/api/admin/users` - List all users
- POST `/api/admin/users` - Create user
- PUT `/api/admin/users/{id}/status` - Toggle user status
- GET `/api/admin/roles` - List all roles
- POST `/api/admin/roles` - Create role
- PUT `/api/admin/roles/{id}` - Update role permissions
- GET `/api/admin/exam-types` - List exam types
- POST `/api/admin/exam-types` - Create exam type
- GET `/api/exam-sessions` - List exam sessions
- POST `/api/admin/exam-sessions` - Create exam session
- GET `/api/admin/audit-logs` - Query audit logs

**Staff:**
- GET `/api/staff/applications` - List pending applications
- PUT `/api/staff/applications/{id}/review` - Approve/reject/amend application

**Public:**
- GET `/api/verify/{certificate_number}` - Verify certificate (no auth)

## Prioritized Backlog

### P0 - Critical (Next Sprint)
- [ ] Document upload for exam applications (degrees, experience letters)
- [ ] Exam booking UI with calendar-based session selection
- [ ] Certificate PDF generation and download
- [ ] Complete end-to-end exam workflow test

### P1 - High Priority
- [ ] Interview scheduling and booking after passing written exam
- [ ] Interview evaluation forms for panel
- [ ] Application detail view with status history
- [ ] Payment confirmation page
- [ ] Result publishing workflow

### P2 - Medium Priority
- [ ] Institution registration and accreditation
- [ ] Student batch upload (CSV)
- [ ] Reschedule request flow
- [ ] Question bank management
- [ ] Exam paper generation
- [ ] Audit scheduling
- [ ] CAR (Corrective Action Request) management
- [ ] Enforcement actions and appeals

### P3 - Nice to Have
- [ ] Real payment gateway integration (Stripe/local)
- [ ] Email/SMS notifications (SendGrid/Twilio)
- [ ] Mobile attendance API
- [ ] Advanced analytics dashboard
- [ ] Export to CSV/PDF

## Technical Debt
- Add input validation for all forms
- Implement file upload for documents
- Add comprehensive error handling
- Performance optimization for large datasets
- Add pagination for list views

### 2026-01-07 - Staff Certificate Control & Candidate Portal Fixes (Session 18)
- [x] **Fix #1: Issue Certificate (Staff Only)**
  - Added "Issue Certificate" button in Staff Interview Results
  - Only enabled when: Written=PASS AND Interview=PASS AND Published
  - POST `/staff/interview-results/{id}/issue-certificate` creates certificate
  - Updates candidate status to "Competent", logs audit
  - Shows "Certified" badge after issuance
- [x] **Fix #2: Candidate Results - No Certificate Text**
  - Removed all certificate-related text from Results page
  - Only shows: Exam result (Pass/Fail), Grade
- [x] **Fix #3: Certificate Access Control**
  - Certificate download ONLY in Certificates section
  - Visible ONLY after Staff issues certificate
- [x] **Fix #4: Reschedule Rule**
  - Removed reschedule button for PASSED exams
  - Only available for: Missed/Failed/Approved reschedule cases
- [x] **Testing**: 13/14 backend tests passed (1 skipped), all UI verified

### 2026-01-07 - Complete Interview-to-Certificate Workflow (Session 17)
- [x] **Req #1: Interviewer Evaluation**
  - POST `/interviewer/bookings/{id}/evaluate` - Submit scores + remarks per criteria
  - Saved against: Candidate + Interview Session + Exam Type
- [x] **Req #2: Staff Interview Results Page** (`/staff/interview-results`)
  - Shows: Candidate Name, Application ID, Exam Type, All Panel Scores, Avg Score
  - Staff sets FINAL result: POST `/staff/interview-bookings/{id}/set-final-result` (PASS/FAIL)
  - Publish result: PUT `/staff/interview-results/{id}/publish`
- [x] **Req #3: Certificate Rule**
  - Certificate ONLY if: Written Exam = PASS AND Interview = PASS (staff confirmed)
  - On publish PASS: Updates candidate `competency_status='competent'`
  - Logs issuance in audit
- [x] **Req #4: Candidate Portal**
  - Before interview result: Shows interview status only, NO certificate option
  - After interview PASS: Shows "Download Certificate" button
- [x] **Req #5: Data Consistency**
  - Same backend tables: `interview_evaluations`, `interview_results`, `certificates`
  - Updates reflect instantly across all portals
- [x] **Testing**: 13/13 backend tests passed, all UI verified

### 2026-01-07 - Critical Fixes: Interview Eligibility & Reschedule Flow (Session 16)
- [x] **FIX #1: Interview Eligibility from Results Section ONLY**
  - Changed `/staff/interview-sessions/{id}/eligible-candidates` to fetch from `exam_results` (status=pass, is_published=true)
  - Results section is now the SINGLE SOURCE OF TRUTH for interview eligibility
  - Eligible candidates include: result_id, application_number, written_score, source='results'
  - Assignment now uses `result_id` instead of `interview_app_id`
- [x] **FIX #2: Removed Wrong Filters**
  - No longer fetches from bookings, upcoming exams, or interview_applications
  - Criteria: Written Exam = PASS + Interview Status = NOT ASSIGNED + Exam Type Match
- [x] **FIX #3: Post-Reschedule Booking Flow**
  - Approved reschedule marks booking as 'rescheduled' and sets application `can_rebook=True`
  - Candidate receives notification to SELECT and BOOK new session (not auto-assigned)
  - "Book New Session" button shown in approved reschedule requests
- [x] **Bug Fix**: Interview session detail endpoint updated to use `candidate_id` directly
- [x] **Testing**: 17/17 backend tests passed, all UI verifications passed

### 2026-01-07 - P1 Staff Results Page & Reschedule Fix (Session 15)
- [x] **Staff Results Page** (`/staff/results`)
  - Comprehensive results dashboard with stats: Total, Passed, Failed, Published, Pending Publish
  - Search by candidate name, application number, or exam type
  - Filter by status (pass/fail) and publication status
  - Table view with: Candidate, Application ID, Exam Type, Exam Date, Score, Grade, Result, Status
  - Publish button for unpublished results
  - Detail modal with complete result breakdown
- [x] **Testing**: Staff Results page verified with 4 existing results

### 2026-01-07 - P1 Reschedule Request UI (Session 14)
- [x] **Candidate Bookings Page - Reschedule Button & Modal**
  - Added "Reschedule" button for confirmed bookings
  - Modal with reason input (required) and optional document upload
  - Reschedule Requests tab showing request status (pending/approved/rejected)
  - Stats card showing "Reschedule Pending" count
- [x] **Staff Reschedule Management Page** (`/staff/reschedule-requests`)
  - Tabs for Pending/Approved/Rejected/All requests
  - Stats cards: Total, Pending Review, Approved, Rejected
  - Approve/Reject buttons with review modal
  - Review notes input for staff feedback
  - Candidate info enrichment (name, email) in requests list
- [x] **Navigation Updates**
  - Added "Reschedule" link to Staff sidebar navigation
- [x] **Testing**: 15/15 backend tests passed, all frontend UI verified

### 2026-01-07 - P0 Fixes: Strict Interview Control & Certificate Logic (Session 13)
- [x] **P0 FIX 1: Strict Interview Control - Candidates CANNOT self-book interviews**
  - Removed POST `/api/candidate/interview-bookings` endpoint (now returns 404)
  - Added POST `/api/staff/interview-sessions/{id}/assign-candidate` - Staff-only assignment
  - Added GET `/api/staff/interview-sessions/{id}/eligible-candidates` - List eligible candidates
  - Interview assignment creates notification to candidate
  - Updated interview application status to `assigned` when staff assigns
- [x] **P0 FIX 2: Candidate Bookings Page shows ONLY Written Exam Bookings**
  - GET `/api/candidate/bookings` returns only `exam_bookings`, not `interview_bookings`
  - All bookings have `type='exam'` and `type_label='Written Exam'`
  - Interview data moved exclusively to `/api/candidate/interview-bookings` (GET only)
- [x] **P0 FIX 3: Certificate Visibility requires BOTH Written AND Interview Pass**
  - Added GET `/api/candidate/certificate-eligibility` endpoint
  - Returns `eligible_for_certificate` (passed both) vs `pending_interview` (only passed written)
  - POST `/api/staff/results/{id}/certificate` strictly checks for published interview pass
  - Returns 400 error if interview not completed/passed
- [x] **Frontend Updates**
  - `Bookings.js`: Shows only written exam bookings, links to "My Interviews" page
  - `Interviews.js`: Shows "Awaiting Assignment" status, no self-booking UI
  - `Certificates.js`: Shows "Pending Interview" and "Ready to Issue" stats
  - `InterviewSessionDetail.js`: Added "Assign Candidate" button with candidate selector dialog
- [x] **Testing**: 18/18 backend tests passed, all frontend UI features verified

### 2026-01-06 - Booking Visibility & Reschedule Workflow (Session 11)
- [x] **My Bookings - Merged View**
  - `/candidate/bookings` now returns BOTH exam_bookings AND interview_bookings
  - Each booking has `type` field ('exam' or 'interview')
  - Shows: Type, Date, Time, Venue, Status (Booked/Completed/Cancelled)
  - Created new Bookings.js page with proper UI
- [x] **Reschedule Request Workflow (S01-2)**
  - Candidate: Create reschedule request with reason + document URL
  - Staff: List pending requests, review and approve/reject
  - On approval: Booking marked as 'rescheduled', candidate notified
  - Prevents duplicate pending requests for same booking
- [x] **Certificate Gating** (already enforced)
  - Certificate generation requires BOTH written AND interview pass
- [x] **Testing**: 19/19 backend tests passed

### 2026-01-06 - P0 Fixes: Interview Flow & Certificate Logic (Session 10)
- [x] **Written Exam Pass → Interview Eligibility**
  - `publish_result` now creates `interview_application` with status=`pending`
  - Automatic creation when candidate passes written exam
  - Notification updated to mention "Book Your Interview"
- [x] **Dashboard Stats Fixed**
  - `upcoming_exams`: excludes passed/failed applications via aggregation
  - `pending_interviews`: includes both `pending` and `booked` status
- [x] **Certificate Generation Restriction**
  - Requires BOTH written exam AND interview to be passed
  - Returns 400 error: "Certificate requires BOTH written exam AND interview to be passed"
  - Checks for `interview_passed` flag or `interview_application.status=passed`
- [x] **Application Status Badge**
  - Added "Passed - Book Interview" status with green styling
- [x] **Testing**: 20/20 P0 fix tests passed

### 2026-01-06 - Phase 7: Interview Module (Session 9)
- [x] **Interview Session Management** - Staff can create and manage interview sessions
  - Create session with exam type, date, time, venue, capacity
  - List sessions with stats (Total, Open, Bookings, With Panel)
  - Filter by status
  - Session detail with candidates, evaluations, results
- [x] **Panel Assignment** - Staff assigns interviewers to sessions
  - List available interviewers with specialization
  - Multi-select interviewer assignment
  - Panel member tracking per session
- [x] **Interviewer Role** - Separate role for panel members
  - Interviewer Dashboard with assigned sessions
  - Pending evaluations list
  - Upcoming sessions view
  - Stats: Assigned, Upcoming, Pending, Completed
- [x] **Candidate Interview Booking** - Only for passed written exam candidates
  - Eligibility check (passed written exam creates interview_application)
  - List available interview sessions
  - Book interview slot
  - Track booking status and results
- [x] **Multi-criteria Evaluation** - Panel members score candidates
  - Technical Knowledge (30% weight)
  - Communication Skills (20% weight)
  - Safety Awareness (30% weight)
  - Overall Impression (20% weight)
  - Optional comments per criterion
  - Calculated weighted score (pass ≥60%)
- [x] **Result Finalization & Publishing**
  - Staff finalizes result (averages all panel evaluations)
  - Staff publishes result to candidate
  - Notification sent to candidate
  - If passed both written AND interview → certificate eligible
- [x] **Navigation Updates**
  - Staff sidebar: "Interviews" link
  - Candidate sidebar: "My Interviews" link
  - Interviewer role: Dashboard-only navigation
- [x] **Testing**: 21/21 backend tests passed, all frontend UI features verified

### 2026-01-06 - Phase 6c: Exam Execution (Session 8)
- [x] **Exam Session Detail Page** - Comprehensive session management for staff
  - Overview tab with session details and quick actions
  - Attendance tab with candidate list and Present/Late/Absent marking
  - Grading tab for entering candidate answers and auto-grading
  - Results tab with pass/fail stats and publish controls
  - Stats cards: Registered, Present, Absent, Passed, Published
- [x] **Exam Paper Generator** - Auto-generate papers with difficulty distribution
  - Select active question bank
  - Configure total questions and difficulty % (Easy/Medium/Hard)
  - Validates percentages sum to 100%
  - Random question selection with shuffle
  - Paper activation workflow (draft → active)
- [x] **Attendance Management**
  - Mark individual attendance (Present/Late/Absent)
  - Lock attendance for session (marks unmarked as absent)
  - Attendance stats in real-time
- [x] **Auto-Grading System**
  - Enter candidate answers via UI
  - Automatic comparison with correct answers
  - Calculate score, percentage, pass/fail status
  - Store detailed grading breakdown
- [x] **Result Publishing**
  - Publish individual results
  - Bulk publish all session results
  - Notifications sent to candidates
  - Application status update (passed/failed)
- [x] **Candidate Results Page**
  - Stats: Total Exams, Passed, Failed, Avg Score
  - Result cards with score breakdown
  - Visual progress rings
  - Pass/Fail status with color coding
- [x] **Bug Fix**: Auto-grade endpoint now accepts both 'present' and 'late' attendance
- [x] **Testing**: 21/21 backend tests passed, all frontend UI features verified

### 2026-01-06 - Phase 6a & 6b: Question Bank & Certificates UI (Session 7)
- [x] **Question Bank UI for Staff** - Full CRUD interface for managing question banks
  - List view with stats (Total Banks, Active Banks, Total Questions, Draft Banks)
  - Create/Edit question bank dialog with exam type selection
  - Detail view with question stats by difficulty (Easy, Medium, Hard, Active)
  - Search and filter by difficulty and status
  - Status management (draft → approved → active)
- [x] **Question Management** - Full CRUD for questions within banks
  - MCQ and True/False question types
  - Options with correct answer selection (visual highlighting)
  - Difficulty levels and categories
  - Toggle enable/disable questions
  - Delete questions
- [x] **Certificates Page for Candidates** - View and download certificates
  - Stats: Total Certificates, Active, Expiring Soon, Valid
  - Empty state for candidates without certificates
  - Download PDF button (backend already implemented)
  - Certificate verification info section
  - QR code verification link
- [x] **Navigation Updates**
  - Added "Question Bank" to Staff sidebar
  - "My Certificates" route now uses dedicated Certificates page
- [x] **Testing**: 16/16 backend tests passed, all frontend UI features verified

### API Endpoints Added
**Question Bank (Staff):**
- GET `/api/staff/question-banks` - List all question banks
- POST `/api/staff/question-banks` - Create question bank
- GET `/api/staff/question-banks/{id}` - Get bank with questions and stats
- PUT `/api/staff/question-banks/{id}` - Update bank details
- PUT `/api/staff/question-banks/{id}/status?status=` - Update bank status
- POST `/api/staff/question-banks/{id}/questions` - Add question to bank
- PUT `/api/staff/questions/{id}` - Update question
- PUT `/api/staff/questions/{id}/toggle` - Enable/disable question
- DELETE `/api/staff/questions/{id}` - Delete question

**Certificates (Candidate):**
- GET `/api/candidate/certificates` - List candidate's certificates
- GET `/api/candidate/certificates/{id}/pdf` - Download certificate PDF
- GET `/api/verify/{certificate_number}` - Public verification (no auth)

**Exam Execution (Phase 6c - Staff):**
- GET `/api/staff/exam-sessions/{id}` - Get session details with stats
- GET `/api/staff/exam-sessions/{id}/attendance` - Get attendance list
- PUT `/api/staff/bookings/{id}/attendance?status=` - Mark attendance (present/late/absent)
- PUT `/api/staff/exam-sessions/{id}/lock-attendance` - Lock attendance for session
- POST `/api/staff/exam-papers/generate` - Generate exam paper with difficulty distribution
- GET `/api/staff/exam-papers` - List exam papers
- GET `/api/staff/exam-papers/{id}` - Get paper with questions
- PUT `/api/staff/exam-papers/{id}/activate` - Activate paper for exam
- POST `/api/staff/exam/auto-grade` - Auto-grade MCQ exam
- PUT `/api/staff/results/{id}/publish` - Publish individual result
- PUT `/api/staff/sessions/{id}/publish-all-results` - Bulk publish session results

**Results (Candidate):**
- GET `/api/candidate/results` - List candidate's exam results

**Interview Module (Phase 7 - Staff/Interviewer/Candidate):**
- POST `/api/staff/interview-sessions` - Create interview session
- GET `/api/staff/interview-sessions` - List interview sessions
- GET `/api/staff/interview-sessions/{id}` - Get session details with candidates, evaluations
- PUT `/api/staff/interview-sessions/{id}/panel` - Assign panel members
- POST `/api/staff/interview-sessions/{id}/assign-candidate` - **P0 FIX: Staff-only interview assignment**
- GET `/api/staff/interview-sessions/{id}/eligible-candidates` - **P0 FIX: List eligible candidates for session**
- GET `/api/admin/interviewers` - List interviewers
- GET `/api/candidate/interview-eligibility` - Check if eligible for interview (passed written)
- GET `/api/candidate/interview-sessions?exam_type_id=` - List available sessions
- GET `/api/candidate/interview-bookings` - List candidate's assigned interviews (GET only, no POST)
- GET `/api/candidate/certificate-eligibility` - **P0 FIX: Check certificate eligibility (requires both exam+interview)**
- GET `/api/interview/evaluation-criteria` - Get evaluation criteria config
- POST `/api/interviewer/bookings/{id}/evaluate` - Submit multi-criteria evaluation
- POST `/api/staff/interview-bookings/{id}/finalize` - Finalize interview result
- PUT `/api/staff/interview-results/{id}/publish` - Publish interview result
- GET `/api/interviewer/dashboard` - Get interviewer dashboard data

## Next Actions
1. **PHASE 8:** Institution Accreditation (P05-P06) - Accreditation application, review, approval workflow
2. **PHASE 9:** Enforcement & Appeals (P08-P12) - Certificate suspension/revocation, appeals handling
3. **Backlog:** Bulk question import, Question versioning, Multiple certificate templates

## Test Reports
- `/app/test_reports/iteration_22.json` - P0 Fixes (100% - 15/15 backend + all frontend)
- `/app/test_reports/iteration_21.json` - P0 Fixes & P06 Audit Management (100% - 15/15 backend + all frontend)
- `/app/test_reports/iteration_18.json` - Staff Certificate Control & Portal Fixes (100% - 13/13 tests)
- `/app/test_reports/iteration_16.json` - Interview-to-Certificate Workflow (100% - 13/13 tests)
- `/app/test_reports/iteration_15.json` - Critical Fixes: Interview Eligibility & Reschedule (100% - 17/17 tests)
- `/app/test_reports/iteration_14.json` - P1 Reschedule Request UI (100% - 15/15 tests)
- `/app/test_reports/iteration_13.json` - P0 Fixes: Strict Interview Control (100% - 18/18 tests)
- `/app/test_reports/iteration_12.json` - Bookings & Reschedule Tests (100% - 19/19 tests)
- `/app/test_reports/iteration_11.json` - P0 Fixes Tests (100% - 20/20 tests)
- `/app/test_reports/iteration_10.json` - Phase 7 Interview Module Tests (100% - 21/21 tests)
- `/app/test_reports/iteration_9.json` - Phase 6c Exam Execution Tests (100% - 21/21 tests)
- `/app/test_reports/iteration_8.json` - Phase 6a/6b Question Bank & Certificates Tests (100%)
- `/app/test_reports/iteration_7.json` - Phases 3-5 Tests (93% pass rate, 14/15 tests)
- `/app/test_reports/iteration_6.json` - Phase 1-2 Security/RBAC Tests (100%)
- `/app/tests/test_p0_fixes_iteration13.py` - P0 fixes: Strict Interview Control test suite
- `/app/tests/test_p0_fixes_iteration11.py` - P0 fixes test suite
- `/app/tests/test_phase7_interview_module.py` - Interview module test suite
- `/app/tests/test_phase6c_exam_execution.py` - Exam execution test suite
- `/app/tests/test_phases_3_5_exam_flow.py` - Exam flow test suite
- `/app/tests/test_phase2_rbac.py` - RBAC enforcement test suite

## Test Credentials
- **Admin**: admin@st-energy.gov.my / Admin@123
- **Candidate**: Register new user via /register page

## Security Model
- **Authentication:** JWT tokens with active_role embedded
- **Authorization:** require_role() dependency checks active_role from token
- **Audit:** All actions logged with user_id, ip_address, user_agent
- **RBAC Matrix:**
  - super_admin: Full access to admin and staff endpoints
  - st_staff: Access to staff endpoints only
  - candidate: Own applications, bookings, results only

## Completed Phases Summary
| Phase | Description | Status |
|-------|-------------|--------|
| Phase 1 | Security - Remove demo credentials, role selection after auth | ✅ Complete |
| Phase 2 | RBAC Enforcement - require_role on all endpoints | ✅ Complete |
| Phase 3 | Application Flow - Submit, staff review, approve/amend/reject | ✅ Complete |
| Phase 4 | Payment Module - Mock payment, payment slip download | ✅ Complete |
| Phase 5 | Exam Booking - Calendar UI, docket generation | ✅ Complete |
| Gate 1 | Staff Dashboard & Payment Flow Verification | ✅ Verified |
| Gate 2 | PDF Downloads (Payment Slip & Application Summary) | ✅ Complete |
| P1 | Candidate Photo + Hall Ticket + Cleanup Invalid Exam Types | ✅ Complete |
| P2 | Institution Admin Role + Batch Upload + Batch Review | ✅ Complete |
| Phase 6a | Question Bank UI - CRUD, search/filter, status management | ✅ Complete |
| Phase 6b | Certificate Download UI - List, PDF download, verification info | ✅ Complete |
| Phase 6c | Exam Execution - Paper Generator, Attendance, Auto-grading, Results | ✅ Complete |
| Phase 7 | Interview Module - Sessions, Panel, Booking, Evaluation, Results | ✅ Complete |
| P0 Fixes | Strict Interview Control - Staff-only assignment, Certificate gating | ✅ Complete |
| P1 Reschedule | Reschedule Request UI - Candidate request, Staff review | ✅ Complete |
| Phase 9 | Institution Accreditation - Staff management UI for institution accreditation | ✅ Complete |
| Phase 10 | Enforcement & Appeals - Suspend/Revoke certificates, Appeal workflow | ✅ Complete |
| P0 Fix | Certificate PDF Download - Fixed KeyError for certificates without application_id | ✅ Complete |
| P05 | Institution Self-Registration - Public registration page, auto-generate institution_id | ✅ Complete |
| P04 | Student Batch Upload - CSV/Excel upload with candidate_id auto-generation | ✅ Complete |
| P0 Fix | Institution Accreditation 403 - Created missing Accreditation page and API endpoint | ✅ Complete |
| P0 Fix | Exam Type Dropdown Empty - Verified working, returns 5 exam types | ✅ Complete |
| P06 | Audit Management - Scheduling, Online Checklist, CAR workflow, full status tracking | ✅ Complete |
| P0 Fix | Certificate Verification - Public /verify page working with QR/certificate number | ✅ Complete |
| P0 Fix | Staff Batch Management - Created /staff/batches page with review workflow | ✅ Complete |
| P1 | Institution Appeals - Enforcement view and appeal submission | ✅ Complete |
| P0 | FCC Separate Workflow - Atomic public registration (/api/fcc/register), 2-step wizard UI | ✅ Complete |
| P2 | Reschedule Error Messages - Clear error when no booking exists | ✅ Complete |

### 2026-01-12 - P0 FCC Workflow & P2 Reschedule Fix (Session 24)
- [x] **P0: FCC Separate Application Flow**
  - Created `/api/fcc/register` public endpoint for atomic FCC registration
  - Creates user account, candidate profile, and FCC application in single transaction
  - Implements rollback on failure for data consistency
  - Validates target competency class and email uniqueness
  - Auto-submits FCC application with status "submitted", stage "document_review"
- [x] **P0: FCC Registration UI**
  - Updated `/fcc/register` page to use atomic endpoint
  - 2-step wizard: Step 1 (Account Details), Step 2 (Foreign Qualification)
  - Validates required fields including years of experience
  - Success message and redirect to login
- [x] **P0: Home Page FCC Button**
  - "Foreign Competency Conversion" button visible in hero section
  - Links to `/fcc/register` page
  - Clear visual separation between Normal and FCC flows
- [x] **P2: Reschedule Error Messages**
  - Updated reschedule endpoint to return clear error message when no booking exists
  - Message: "No confirmed {booking_type} booking found. You can only reschedule an active booking that you have previously made."
- [x] **Testing**: 11/11 backend tests passed, all frontend verifications passed

### API Endpoints Added (Session 24)
- POST `/api/fcc/register` - Public FCC registration (atomic: user + candidate + fcc_application)

### 2026-01-12 - P0/P1/P2 Module Fixes (Session 25)
- [x] **P0: Home Page Fixes**
  - Fixed "Verify {cert_no}" label to proper "Verify Certificate" text
  - "Apply for Accreditation" button now redirects to `/institution/register`
- [x] **P0: Candidate Profile - Candidate ID Display**
  - Candidate ID shown prominently at top of System Identifiers section
  - Blue highlighted card with Copy button for easy reference
  - Institution ID also prominently displayed for institution admins
- [x] **P0: Enforcement Module - Application ID Support**
  - Backend accepts Application ID for candidate enforcements
  - Automatically looks up candidate from application record
  - Accepts Institution ID format (INST-XXX) for institution enforcements
  - Clear error messages when IDs not found
  - UI updated with proper labels and helper text
- [x] **P1: Audit CAR Modal**
  - Replaced browser prompt with proper modal dialog
  - Fields: Non-Compliance Description, Severity, Due Days
  - Create CAR button functional and clickable
- [x] **P2: Institution Batch Fee Breakdown**
  - Batch view shows exam type, student count, fee per student
  - Total payable amount displayed
  - Payment button enabled after batch approval
  - Submit for Review button for draft batches
- [x] **Testing**: 15/15 backend tests passed, all frontend verifications passed

### Technical Documentation (Session 25)
- Created `/app/docs/TECHNICAL_DOCUMENTATION.md` - Complete system overview (40KB)
- Created `/app/docs/API_REFERENCE.md` - All 150+ API endpoints (24KB)
- Created `/app/docs/DATABASE_SCHEMA.md` - All 25+ MongoDB collections (27KB)

### 2026-01-12 - FCC Enhancement, Audit Payment, Batch Notifications (Session 26)
- [x] **FCC Flow Enhancement - Staff Document Review**
  - Added PUT `/staff/fcc/applications/{id}/document-review` endpoint
  - Decisions: approved (→ eligibility_approved), rejected (→ failed), needs_revision
  - Review modal in FCCManagement.js with decision dropdown, review notes, missing documents checkboxes
  - Notifications sent to candidates on each decision
- [x] **FCC Flow Enhancement - Candidate Exam Application**
  - Added GET `/candidate/fcc/applications/{id}/available-sessions` endpoint
  - Added POST `/candidate/fcc/applications/{id}/apply-exam` endpoint (selects session, moves to payment_pending)
  - Added POST `/candidate/fcc/applications/{id}/pay` endpoint (creates booking, generates docket, moves to exam_scheduled)
  - FCCApplications.js: "Apply for Exam" button after eligibility_approved
  - Exam Session Selection modal with fee breakdown
  - Payment button after session selection
- [x] **Audit Payment for Institutions**
  - Added POST `/institution/audits/{id}/pay` endpoint
  - Added GET `/institution/audits/{id}/payment-details` endpoint
  - Fee structure: Initial (RM 2000), Annual (RM 1500), Follow-up (RM 500), Special (RM 1000)
  - Institution Audits.js: Payment section with fee breakdown and "Pay Now" button
  - Payment reference generated and stored
- [x] **Staff Notifications on Batch Upload**
  - Verified existing `notify_users_by_role` call in batch upload/submit endpoints
  - Notifications sent to super_admin and st_staff when batches are uploaded
- [x] **Testing**: 16/18 backend tests passed (2 skipped due to no exam sessions), 100% frontend verified

### API Endpoints Added (Session 26)
- PUT `/api/staff/fcc/applications/{id}/document-review` - Staff document review decision
- GET `/api/candidate/fcc/applications/{id}/available-sessions` - Get available exam sessions
- POST `/api/candidate/fcc/applications/{id}/apply-exam` - Apply for exam after eligibility
- POST `/api/candidate/fcc/applications/{id}/pay` - Pay for exam and confirm booking
- POST `/api/institution/audits/{id}/pay` - Pay for scheduled audit
- GET `/api/institution/audits/{id}/payment-details` - Get audit payment details

### 2026-01-13 - FCC Requirements & Access Control (Session 27)
- [x] **Requirement 1: Application Structure - FCC Only for FCC Candidates**
  - Updated DashboardLayout.js with separate nav items for `candidate` (normal) vs `candidate_fcc`
  - FCC candidates see: Dashboard, FCC Application, Bookings, Interviews, Results, Certificates, Appeals
  - Normal candidates see: Dashboard, My Applications, Bookings, Interviews, Results, Certificates, Appeals
  - Navigation controlled by `registration_type` from user profile
- [x] **Requirement 2: FCC Registration with Mandatory Documents**
  - Rebuilt FCCRegister.js as 3-step wizard: Account → Qualification → Documents
  - Step 3 requires 3 mandatory documents: Foreign Certificate, Identity Proof, Employment Verification
  - File validation: PDF/JPG/PNG only, max 5MB per file
  - Submission blocked if any document missing
  - Added document upload endpoint: POST `/candidate/fcc/applications/{id}/documents`
- [x] **Requirement 3: ST Staff Verification Before Exam**
  - Staff reviews documents via FCC Management page
  - Candidate cannot apply for exam until status = "eligibility_approved"
  - "Apply for Exam" button disabled until staff approves documents
- [x] **Requirement 4: Normal Candidate Restriction from FCC**
  - Backend `/candidate/fcc/applications` GET endpoint returns 403 for non-FCC candidates
  - Backend POST endpoint now also checks registration_type before allowing FCC application creation
  - Frontend navigation hides FCC menu from normal candidates
- [x] **Requirement 5: Institution Batch Upload Error Fix**
  - Fixed error handling in StudentBatches.js handleUpload()
  - Properly extracts user-readable messages from FastAPI validation errors
  - Handles array errors, object errors, and string errors
  - No more "Objects are not valid as React child" runtime errors
- [x] **Testing**: 17/17 backend tests passed, 100% frontend verified

### API Endpoints Added/Modified (Session 27)
- POST `/api/candidate/fcc/applications/{id}/documents` - Upload mandatory FCC documents
- GET `/api/candidate/fcc/applications/{id}/documents` - List FCC documents
- Modified `/api/auth/me` to return `registration_type` in system_ids


### 2026-01-14 - FCC Interview Scheduling & Institution Portal Verification (Session 28)
- [x] **Verified Institution Portal Fixes**
  - Batch upload endpoint working with Form() parameters
  - Dashboard navigation to Student Batches page working
  - Payment workflow UI clarified (Submitted → Approved → Payment)
  - Tested end-to-end: institution registration, approval, batch creation, CSV upload
- [x] **P1: FCC Interview Scheduling**
  - Added GET `/staff/fcc/interview-eligible` endpoint - Lists FCC candidates who passed written exam and await interview assignment
  - Added POST `/staff/fcc/assign-interview` endpoint - Staff assigns candidate to interview session
  - Added POST `/staff/fcc/applications/{app_id}/complete-interview` endpoint - Staff records interview result (pass/fail)
  - Added GET `/candidate/fcc/applications/{app_id}/interview-eligibility` endpoint - Check candidate eligibility
  - Status transitions implemented: exam_completed → interview_scheduled → interview_completed/failed
  - Notifications sent on assignment and result recording
- [x] **Frontend: Interview Assignment Tab**
  - Added "Interview Assignment" tab to FCC Management page
  - "Eligible for Interview" section shows candidates who passed exam
  - "Scheduled FCC Interviews" section shows candidates awaiting evaluation
  - Assign Interview modal with session selection
  - Record Result modal with pass/fail, score, and notes fields
- [x] **Frontend: FCC Application Status Alerts**
  - Added alerts for exam_completed, interview_scheduled, interview_completed, final_review statuses
  - Candidate sees appropriate messages for each status
- [x] **Testing**: 14/14 backend tests passed, 100% frontend verified

### API Endpoints Added (Session 28)
- GET `/api/staff/fcc/interview-eligible` - List FCC candidates eligible for interview
- POST `/api/staff/fcc/assign-interview` - Assign FCC candidate to interview session
- POST `/api/staff/fcc/applications/{app_id}/complete-interview` - Record FCC interview result
- GET `/api/candidate/fcc/applications/{app_id}/interview-eligibility` - Check interview eligibility

### Completed Phases Summary Update
| P1 | FCC Interview Scheduling - Staff assigns candidates to interview after written exam pass | ✅ Complete |

## Next Actions
1. **Multiple Certificate Templates** - Support different templates for certificate issuance
2. **Backend Refactoring** - Break down monolithic server.py into separate router files

## Test Reports
- `/app/test_reports/iteration_27.json` - FCC Interview Scheduling (100% - 14/14 backend + all frontend)



### 2026-01-14 - Final FCC Evaluation Feature (Session 29)
- [x] **Final FCC Evaluation Implementation**
  - Backend endpoint `POST /staff/fcc/applications/{app_id}/final-evaluation` (already existed, verified working)
  - Accepts evaluation scores: document_verification, qualification_equivalency, experience_assessment, exam_performance, interview_performance
  - Calculates total score as average of all 5 scores
  - Validates: application not locked, status not already approved/failed
  - On approval: sets status to 'approved', sends notification, certificate to be issued
  - On failure: uses process_fcc_failure logic, 90-day reapplication wait period
- [x] **Frontend: Final Evaluation Tab**
  - Added "Final Evaluation" tab to FCC Management page (between Interview Assignment and Failure Logs)
  - Shows applications pending final evaluation (interview_completed or final_review status)
  - Table with application details, exam score, interview result
  - "Evaluate" button for each application
- [x] **Frontend: Final Evaluation Modal**
  - Candidate info display with total score calculation
  - 5 evaluation score inputs (0-100 each)
  - Decision select (Approve - Issue Certificate / Reject - Deny Certification)
  - Decision reason (required) and recommendations (optional)
  - Warning alerts for approval below 70% and rejection consequences
- [x] **Frontend: Candidate Status Alerts**
  - Added 'approved' status alert (green) with congratulations message
  - Added 'failed' status alert (red) with reapplication date
- [x] **Testing**: 14/14 backend tests passed, 100% frontend verified

## Completed FCC Workflow Summary
| Stage | Status | Feature |
|-------|--------|---------|
| 1. Registration | ✅ Complete | FCC candidate registration with document uploads |
| 2. Document Review | ✅ Complete | Staff reviews documents, approves eligibility |
| 3. Exam Application | ✅ Complete | Candidate selects exam session, pays fee |
| 4. Written Exam | ✅ Complete | Exam booking, docket generation |
| 5. Interview Scheduling | ✅ Complete | Staff assigns candidate to interview session |
| 6. Interview Completion | ✅ Complete | Staff records interview result (pass/fail) |
| 7. Final Evaluation | ✅ Complete | Staff approves/rejects, certificate issued |

### 2026-01-14 - FCC Document Review Enhancement (Session 30)
- [x] **Staff Document Viewing**
  - Added GET `/api/staff/fcc/applications/{app_id}/documents` endpoint
  - Returns documents array with download URLs
  - Document Review modal now shows "Uploaded Documents" section
  - Each document shows type, filename, upload date, and View button
  - If no documents uploaded, shows warning alert to staff
- [x] **Eligibility Approved Badge Color**
  - Changed from grey to blue (bg-blue-100 text-blue-700)
  - Updated in both FCCManagement.js (staff) and FCCApplications.js (candidate)
  - Also added payment_pending status badge
- [x] **Testing**: 13/13 backend tests passed, 100% frontend verified


### 2026-01-14 - Institution Portal Exam Session Booking & Hall Tickets (Session 31)
- [x] **Post-Payment Exam Session Booking**
  - GET `/api/institution/batches/{batch_id}/available-sessions` - Returns sessions with available slots
  - POST `/api/institution/batches/{batch_id}/book-session` - Books session for all batch students
  - Auto-generates: Student IDs (STU-YYYYMMDD-XXXXXX), Hall Tickets (HT-YYYYMMDD-XXXXXXXX), Docket numbers
  - Updates batch status to "session_booked"
- [x] **Hall Ticket Generation**
  - GET `/api/institution/batches/{batch_id}/hall-tickets/bulk` - Bulk PDF download with QR codes
  - GET `/api/institution/batches/{batch_id}/students/{student_id}/hall-ticket` - Individual hall ticket
  - QR code format: HT:{hall_ticket}|ID:{student_id}|DOC:{docket}
  - Includes: Student ID, Name, Institution, Exam Centre, Date, Time, Type, Docket Number
- [x] **Session Summary**
  - GET `/api/institution/batches/{batch_id}/session-summary` - Shows all student assignments
  - Table with Student ID, Name, Centre, Date, Time, Hall Ticket
- [x] **Student Portal View**
  - GET `/api/student/exam-details` - Returns booking info for logged-in student
  - GET `/api/student/hall-ticket/download` - Download own hall ticket
  - Status indicators: Payment Completed, Session Booked, Hall Ticket Generated
- [x] **Institution Registration Bug Fix**
  - Added proper validation for duplicate: email, name, registration_number, admin_email
  - Graceful error handling with user-friendly messages
  - Returns 400 with specific error messages for duplicates
- [x] **Frontend Updates (StudentBatches.js)**
  - New status badges: session_booked (purple), hall_tickets_ready (indigo)
  - "Book Session" button appears after payment completed
  - "Summary" and "Hall Tickets" buttons appear after session booked
  - Book Session modal with session selection dropdown
  - Session Summary modal with student assignments table
  - Bulk and individual hall ticket downloads
- [x] **Testing**: 21/22 backend tests passed (1 skipped), 100% frontend verified

### API Endpoints Added (Session 31)
- GET `/api/institution/batches/{batch_id}/available-sessions` - List available exam sessions
- POST `/api/institution/batches/{batch_id}/book-session` - Book session for batch
- GET `/api/institution/batches/{batch_id}/session-summary` - Get booking summary
- GET `/api/institution/batches/{batch_id}/hall-tickets/bulk` - Download all hall tickets
- GET `/api/institution/batches/{batch_id}/students/{student_id}/hall-ticket` - Download individual ticket
- GET `/api/student/exam-details` - Student's exam booking details
- GET `/api/student/hall-ticket/download` - Student download own hall ticket


### 2026-01-14 - FCC Workflow Enhancement (Session 32)
- [x] **Target Competency Class Locking**
  - Selected during FCC registration, persisted as locked source of truth
  - `competency_class_locked: true` on auto-created exam applications
  - Cannot be changed by candidate throughout lifecycle
- [x] **ST Staff Review & Application Visibility**
  - FCC applications visible in Staff Applications page with purple "FCC Application" badge
  - Globe icon distinguishes FCC from normal applications
  - FCC details section shows: Foreign Country, Qualification, Target Class
  - Full review capabilities: document verification, approval/rejection, audit logs
- [x] **Auto Exam Application Creation (Post Approval)**
  - On document approval, automatically creates exam application (WEA-FCC-*)
  - Pre-fills and locks Target Competency Class
  - Notification sent to candidate with exam application number
  - Candidate proceeds to standard flow: photo upload, identity verification, payment, booking
- [x] **Unified Interview Eligibility**
  - `/staff/interview-sessions/{session_id}/eligible-candidates?include_fcc=true` returns both normal and FCC candidates
  - FCC candidates marked with `is_fcc: true` and `candidate_type: "fcc"`
  - Shows foreign country for FCC candidates
- [x] **Interview Assignment with FCC Support**
  - Interview Session Detail page shows FCC badge for FCC candidates
  - Purple border for FCC candidate cards
  - Foreign country displayed alongside application info
  - Same validation, conflict checks, and status updates as normal candidates
- [x] **FCC Candidate Dashboard**
  - New endpoint: GET `/candidate/fcc/dashboard`
  - Returns comprehensive status tracking:
    - document_submitted, document_reviewed, exam_application_created
    - payment_completed, exam_scheduled, exam_completed
    - interview_scheduled, interview_completed, approved
  - Includes exam_details (date, time, centre, hall ticket)
  - Includes interview_details (date, time, venue, panel)
  - Includes exam_result and interview_result when available
- [x] **System Consistency**
  - Reuses existing exam and interview engines
  - No duplicate FCC-only workflows
  - Maintains data integrity, role-based access, auditability
- [x] **Testing**: 14/14 backend tests passed, 100% frontend verified

### API Endpoints Modified/Added (Session 32)
- GET `/api/staff/applications` - Now includes `is_fcc_application` flag and `fcc_details`
- GET `/api/candidate/fcc/dashboard` - New comprehensive FCC dashboard endpoint
- PUT `/api/staff/fcc/applications/{app_id}/approve-documents` - Now auto-creates exam application
- GET `/api/staff/interview-sessions/{session_id}/eligible-candidates` - Now includes FCC candidates with `include_fcc=true`

### FCC Workflow Summary (Complete)
| Stage | Status | Description |
|-------|--------|-------------|
| 1. Registration | ✅ | Target Competency Class selected & locked |
| 2. Document Review | ✅ | Staff reviews documents, FCC badge visible |
| 3. Auto Exam App | ✅ | Created on document approval, competency locked |
| 4. Payment & Booking | ✅ | Standard flow with locked competency |
| 5. Written Exam | ✅ | Same as normal candidates |
| 6. Interview Eligibility | ✅ | FCC candidates shown in unified list |
| 7. Interview Assignment | ✅ | Staff assigns session, panel, date/time |
| 8. Interview Completion | ✅ | Staff records result |
| 9. Final Evaluation | ✅ | Staff approves/rejects |
| 10. Certificate | ✅ | Issued on approval |

