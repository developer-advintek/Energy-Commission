# Energy Commission Examination & Certification System
## Functional Flow Document

---

**Document Version:** 1.0  
**Prepared For:** Government Officials, Regulators, Auditors, and Senior Stakeholders  
**Date:** December 2025  
**Prepared By:** ST Energy Commission IT Department

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [User Roles Summary](#2-user-roles-summary)
3. [Module 1: Candidate Registration for Exam](#module-1-candidate-registration-for-exam)
4. [Module 2: Foreign Competency Candidate Registration](#module-2-foreign-competency-candidate-registration)
5. [Module 3: Document Upload & Verification](#module-3-document-upload--verification)
6. [Module 4: ST Staff Review, Amendment & Approval](#module-4-st-staff-review-amendment--approval)
7. [Module 5: Institute Accreditation & Institute Admin Module](#module-5-institute-accreditation--institute-admin-module)
8. [Module 6: Question Bank Creation & Management](#module-6-question-bank-creation--management)
9. [Module 7: Exam Configuration, Booking & Payment](#module-7-exam-configuration-booking--payment)
10. [Module 8: Exam Attendance & Monitoring](#module-8-exam-attendance--monitoring)
11. [Module 9: Interview Scheduling, Panel Assignment & Evaluation](#module-9-interview-scheduling-panel-assignment--evaluation)
12. [Module 10: Result Processing & Result Issuance](#module-10-result-processing--result-issuance)
13. [Module 11: Certification Issuance & Certificate Verification](#module-11-certification-issuance--certificate-verification)
14. [Module 12: Audit Checklist, Audit Review & Compliance Module](#module-12-audit-checklist-audit-review--compliance-module)
15. [Module 13: Notifications, Alerts, Reminders & Re-application on Expiry](#module-13-notifications-alerts-reminders--re-application-on-expiry)
16. [Data Flow Between Modules](#data-flow-between-modules)
17. [Auto-Progression After Approvals](#auto-progression-after-approvals)
18. [Audit Trail & Compliance Checkpoints](#audit-trail--compliance-checkpoints)
19. [Appendix](#appendix)

---

## 1. System Overview

### 1.1 Purpose

The **Energy Commission Examination & Certification System** is a comprehensive digital platform designed to manage the complete lifecycle of gas competency certification in Malaysia. The system automates and streamlines the process from candidate registration through examination, interview, and final certification, ensuring regulatory compliance and transparency.

### 1.2 Key Objectives

- **Automation**: Eliminate manual paperwork and reduce processing time
- **Transparency**: Provide clear visibility into application status for all stakeholders
- **Compliance**: Enforce regulatory requirements at every step
- **Security**: Maintain complete audit trails for all actions
- **Accessibility**: Enable 24/7 access through web-based portals

### 1.3 Competency Classes Managed

| Class | Description |
|-------|-------------|
| Gas Engineer | Professional level gas engineering certification |
| Gas Engineer Supervisor | Supervisory level gas engineering certification |
| Gas Fitter Class I | Advanced gas fitting certification |
| Gas Fitter Class II | Intermediate gas fitting certification |
| Gas Fitter Class III | Entry-level gas fitting certification |

---

## 2. User Roles Summary

| Role | Description | Primary Responsibilities |
|------|-------------|-------------------------|
| **Candidate** | Individual seeking gas competency certification | Submit applications, upload documents, book exams, attend interviews, download certificates |
| **FCC Candidate** | Foreign-qualified candidate seeking competency conversion | Submit FCC application, provide foreign credentials, undergo evaluation process |
| **Institution Admin** | Administrator of accredited training institution | Register institution, manage student batches, book exam sessions, download hall tickets |
| **ST Staff** | ST Energy Commission staff member | Review applications, approve/reject submissions, manage exam sessions, issue certificates |
| **Interviewer** | Panel member for competency interviews | Evaluate candidates, submit scores, provide recommendations |
| **Auditor** | Compliance auditor for institutions | Conduct audits, complete checklists, submit reports |
| **Super Admin** | System administrator | Manage users, roles, system configuration, view all audit logs |

---

## Module 1: Candidate Registration for Exam

### 1. Users Involved
- **Candidate** (Primary user)
- **System** (Automated processing)

### 2. Features Available
- Account registration with email verification
- Personal information capture
- Exam type selection
- Photo upload (mandatory)
- Document upload
- Application submission

### 3. End-to-End Lifecycle

```
Step 1: Account Creation
├── Candidate visits registration page
├── Enters: Email, Password, First Name, Last Name, Phone
├── System validates email uniqueness
└── Account created with "Candidate" role assigned automatically

Step 2: New Application Initiation
├── Candidate logs in to portal
├── Navigates to "New Application"
├── Selects desired Exam Type (e.g., Gas Fitter Class II)
└── System displays exam details, fees, and requirements

Step 3: Personal Details Entry
├── Full Name (as per IC/Passport)
├── IC/Passport Number
├── Date of Birth, Sex, Nationality
├── Residential Address
├── Phone Number, Email
└── System validates mandatory fields

Step 4: Photo Upload (Mandatory)
├── Candidate uploads passport-size photograph
├── System validates file type (JPG/PNG) and size (<2MB)
└── Photo stored for Hall Ticket generation

Step 5: Employer Details
├── Company Name
├── Company Address
└── Contact Information

Step 6: Work Experience
├── Employer Name
├── Position Held
├── Job Scope Description
├── Period (From - To)
└── Option to add multiple experience entries

Step 7: Document Upload
├── Degree/Diploma Certificate (Required)
├── Experience Letter (Required)
├── IC/Passport Copy (Required)
├── Previous Competency Certificate (Optional)
├── Other Supporting Documents (Optional)
└── System validates file types and sizes

Step 8: Review & Submit
├── Candidate reviews all entered information
├── Confirms accuracy of data
├── Submits application
└── System generates unique Application Number (e.g., APP-2024-XXXXXX)

Step 9: Post-Submission
├── Application status: "Submitted"
├── Notification sent to ST Staff for review
├── Candidate can track status via dashboard
└── Amendment requests handled if required
```

### 4. What Is Happening in This Module (Plain English)

This module serves as the **entry point** for Malaysian citizens seeking gas competency certification. When a candidate decides to become a certified gas professional, they first create an account in the system using their email address.

Once registered, candidates can apply for the specific competency class they wish to obtain. The system guides them through a **7-step wizard** that collects all necessary information: personal details, employment information, work experience, and supporting documents.

The system **validates all inputs** to ensure completeness and accuracy. For example, it checks that mandatory documents are uploaded and that the photo meets specifications for the Hall Ticket.

Upon submission, the application receives a **unique tracking number** and enters the review queue. The candidate can log in anytime to check their application status, respond to amendment requests, or view notifications.

This module ensures that:
- All required information is collected upfront
- Document formats and sizes comply with requirements
- Candidates have a clear record of their submission
- ST Staff receives complete applications for review

### 5. Visuals / Screenshots

```
[Screenshot Placeholder: Registration Page]
- Shows account creation form with email, password, name fields

[Screenshot Placeholder: New Application Wizard - Step 1]
- Exam Type selection cards showing fee and requirements

[Screenshot Placeholder: Personal Details Form]
- Form showing IC number, date of birth, address fields

[Screenshot Placeholder: Photo Upload Interface]
- Camera capture or file upload options with preview

[Screenshot Placeholder: Document Upload Section]
- List of required documents with upload status indicators

[Screenshot Placeholder: Review & Submit Page]
- Summary of all entered information with Submit button

[Screenshot Placeholder: Application Submitted Confirmation]
- Success message with Application Number displayed
```

---

## Module 2: Foreign Competency Candidate Registration

### 1. Users Involved
- **FCC Candidate** (Primary user)
- **ST Staff** (Reviewer)
- **System** (Automated processing)

### 2. Features Available
- Combined registration and FCC application submission
- Foreign qualification documentation
- Country-specific credential capture
- Target competency class selection
- Mandatory document enforcement
- Multi-step registration wizard

### 3. End-to-End Lifecycle

```
Step 1: FCC Registration Initiation
├── Candidate visits FCC Registration page (public access)
├── System displays 3-step registration wizard
└── Information about FCC process provided

Step 2: Account Information (Step 1 of 3)
├── First Name, Last Name
├── IC/Passport Number (mandatory for FCC)
├── Email Address
├── Phone Number
├── Password setup (minimum 8 characters)
└── System validates uniqueness of email and IC

Step 3: Foreign Qualification Details (Step 2 of 3)
├── Country of Qualification (dropdown selection)
│   └── Supported: UK, Australia, Singapore, Japan, Germany, etc.
├── Foreign Qualification/Certificate Name
│   └── Example: "Gas Safe Registered Engineer"
├── Issuing Institution/Authority
│   └── Example: "Gas Safe Register UK"
├── Qualification Date
├── Years of Experience in Gas Industry
└── Target Competency Class Selection
    └── System maps foreign qualification to Malaysian equivalent

Step 4: Mandatory Document Upload (Step 3 of 3)
├── Foreign Competency Certificate (Required)
│   └── Certified copy of original certificate
├── Proof of Identity (Required)
│   └── Passport or IC copy
├── Employment Verification Letter(s) (Required)
│   └── Letters verifying gas-related work experience
└── System enforces all 3 documents before submission

Step 5: Application Submission
├── System validates all fields and documents
├── Creates User Account (with Candidate role)
├── Creates Candidate Profile
├── Creates FCC Application with status: "Submitted"
├── Generates FCC Application Number (e.g., FCC-2024-XXXXXX)
└── Uploads all documents to application record

Step 6: Post-Registration
├── Confirmation page displayed with Application Number
├── Instructions for next steps provided
├── Candidate can log in using registered email
├── Application appears in FCC Dashboard
└── Status: "Document Review" (awaiting ST Staff review)

Step 7: Document Review (ST Staff)
├── ST Staff receives notification of new FCC application
├── Reviews uploaded documents for authenticity
├── Verifies foreign qualification against known credentials
├── Decision Options:
│   ├── APPROVED: Candidate proceeds to exam application
│   ├── NEEDS REVISION: Specific documents requested
│   └── REJECTED: Application closed with reason

Step 8: Post-Document Approval
├── If Approved:
│   ├── System automatically creates Exam Application
│   ├── FCC candidate can now book written exam
│   └── Status changes to "Eligibility Approved"
├── If Needs Revision:
│   ├── Candidate notified with specific requirements
│   └── Can upload additional documents
└── If Rejected:
    ├── Candidate notified with rejection reason
    └── Can reapply after 90-day cooling period
```

### 4. What Is Happening in This Module (Plain English)

The Foreign Competency Conversion (FCC) module is designed for **professionals who hold gas competency certifications from other countries** and wish to have them recognized in Malaysia.

Unlike regular candidates, FCC applicants go through a **specialized registration process** that captures their foreign credentials. The system needs to verify that their existing qualifications are legitimate and equivalent to Malaysian standards.

The registration combines account creation with the FCC application in one seamless process. Candidates must provide:
- Details of their foreign qualification
- The institution that issued their certificate
- How many years they've worked in the gas industry
- Which Malaysian competency class they're seeking

**Three mandatory documents** are enforced:
1. The foreign competency certificate itself
2. Identity proof (passport)
3. Employment verification letters

This strict document requirement ensures that ST Staff has sufficient evidence to evaluate the application. The documents are reviewed for:
- Authenticity (is the certificate real?)
- Validity (is it still current?)
- Equivalency (does it match Malaysian requirements?)

Upon successful document approval, the system **automatically creates an exam application** for the FCC candidate, streamlining their path to certification.

### 5. Visuals / Screenshots

```
[Screenshot Placeholder: FCC Registration Landing Page]
- Information about FCC process with "Start Registration" button

[Screenshot Placeholder: Step 1 - Account Information]
- Form fields for name, IC, email, password

[Screenshot Placeholder: Step 2 - Foreign Qualification]
- Country dropdown, qualification name, institution fields

[Screenshot Placeholder: Step 3 - Document Upload]
- Three mandatory document upload sections with status indicators

[Screenshot Placeholder: Application Summary]
- Pre-submission review of all entered information

[Screenshot Placeholder: Success Page]
- FCC Application Number displayed with next steps

[Screenshot Placeholder: FCC Dashboard (Candidate View)]
- Status tracker showing document review progress
```

---

## Module 3: Document Upload & Verification

### 1. Users Involved
- **Candidate / FCC Candidate** (Uploader)
- **ST Staff** (Verifier)
- **System** (Validation and storage)

### 2. Features Available
- Multi-format document upload (PDF, JPG, PNG)
- File size validation (max 5MB per file)
- Document type categorization
- Secure document storage
- Document viewing for staff
- Version control for re-uploads
- Download capability

### 3. End-to-End Lifecycle

```
Step 1: Document Upload Initiation
├── Candidate selects document type from dropdown
│   ├── Degree/Diploma Certificate
│   ├── Experience Letter
│   ├── IC/Passport Copy
│   ├── Previous Competency Certificate
│   ├── Foreign Certificate (FCC only)
│   ├── Employment Verification (FCC only)
│   └── Other Supporting Document
├── Clicks "Choose File" or drags file to upload area
└── System validates file type and size

Step 2: File Validation
├── System checks:
│   ├── File extension (PDF, JPG, JPEG, PNG only)
│   ├── File size (must be under 5MB)
│   ├── MIME type verification
│   └── Virus/malware scan (if configured)
├── If validation fails:
│   └── Error message displayed with specific issue
└── If validation passes:
    └── File uploaded and linked to application

Step 3: Document Storage
├── Document stored in secure server location
├── Unique document ID generated
├── Metadata recorded:
│   ├── Upload timestamp
│   ├── Uploader user ID
│   ├── Document type
│   ├── Original filename
│   └── File size
└── Document linked to application record

Step 4: Document Review (Staff)
├── ST Staff opens application for review
├── Views list of uploaded documents
├── Clicks document to view in browser
├── Download option available for detailed review
└── Notes any issues with specific documents

Step 5: Document Status Update
├── Staff marks individual documents as:
│   ├── VERIFIED: Document is authentic and acceptable
│   ├── NEEDS CLARIFICATION: Additional info needed
│   └── REJECTED: Document not acceptable
├── Notes added for candidate if needed
└── Status reflected in candidate's portal

Step 6: Re-upload (if required)
├── Candidate notified of document issues
├── Can upload replacement document
├── Previous version retained for audit
└── New document linked to application
```

### 4. What Is Happening in This Module (Plain English)

Document management is **critical to the certification process**. This module handles the secure upload, storage, and verification of all supporting documents that prove a candidate's eligibility for certification.

The system acts as a **digital filing cabinet** that:
- Accepts documents in common formats (PDF, images)
- Validates that files aren't corrupted or too large
- Stores documents securely with proper access controls
- Links each document to the correct application

For ST Staff, the module provides:
- A clear list of all documents for each application
- The ability to view documents directly in the browser
- Options to download for detailed offline review
- Tools to mark documents as verified or needing attention

**Why this matters for compliance:**
- Every document is timestamped and attributed to the uploader
- Document history is preserved even after re-uploads
- Staff review actions are logged for audit purposes
- Documents cannot be modified after upload (integrity preserved)

The module ensures that:
- No application proceeds without required documents
- Staff can efficiently review submissions
- There's a clear record of what was submitted and when

### 5. Visuals / Screenshots

```
[Screenshot Placeholder: Document Upload Interface]
- Document type dropdown, file selector, upload button

[Screenshot Placeholder: Upload Progress Indicator]
- Progress bar showing upload percentage

[Screenshot Placeholder: Uploaded Documents List]
- Table showing document type, filename, upload date, status

[Screenshot Placeholder: Staff Document Review]
- Document viewer with verification options

[Screenshot Placeholder: Document Status Indicators]
- Green checkmark (verified), Yellow warning (needs attention), Red X (rejected)
```

---

## Module 4: ST Staff Review, Amendment & Approval

### 1. Users Involved
- **ST Staff** (Primary reviewer)
- **Super Admin** (Escalation authority)
- **Candidate** (Amendment responder)
- **System** (Workflow automation)

### 2. Features Available
- Unified application dashboard
- Status-based filtering
- Document verification tools
- Amendment request system
- Approval/Rejection workflow
- Review notes and audit logging
- Email/Portal notifications
- Payment gateway unlocking

### 3. End-to-End Lifecycle

```
Step 1: Application Queue Management
├── ST Staff logs into Staff Portal
├── Navigates to "Application Review" section
├── Dashboard displays:
│   ├── Applications awaiting review
│   ├── Applications under review
│   ├── Applications pending amendment
│   └── FCC Applications (unified view)
├── Filter options:
│   ├── By status (Submitted, Under Review, etc.)
│   ├── By exam type
│   ├── By date range
│   └── By source (Normal/FCC)
└── Search by Application Number or Candidate Name

Step 2: Application Selection
├── Staff clicks on application to review
├── System marks application as "Under Review"
├── Locks application from other staff members
└── Full application details displayed

Step 3: Document Verification
├── Staff reviews each uploaded document:
│   ├── Opens document in viewer
│   ├── Verifies authenticity
│   ├── Checks document type matches category
│   └── Confirms information matches application
├── For FCC Applications:
│   ├── Verify foreign qualification authenticity
│   ├── Check with known issuing authorities if needed
│   └── Assess experience documentation
└── Notes any discrepancies

Step 4: Eligibility Check
├── Staff verifies:
│   ├── Candidate meets age requirements
│   ├── Work experience is sufficient
│   ├── Educational qualifications match exam type
│   └── No outstanding enforcement actions
└── Cross-references with existing records

Step 5: Decision Making
├── Based on review, staff selects:

Option A: APPROVE
├── Staff clicks "Approve" button
├── Adds review notes (optional)
├── System changes status to "Approved"
├── Payment gateway unlocked for candidate
├── Notification sent to candidate
└── Audit log created

Option B: REQUEST AMENDMENT
├── Staff clicks "Request Amendment"
├── Enters specific amendment requirements:
│   └── "Please provide certified copy of degree"
│   └── "Experience letter missing supervisor signature"
├── System changes status to "Amendment Required"
├── Notification sent to candidate with requirements
├── Candidate can respond via portal
└── Staff receives notification when amendment submitted

Option C: REJECT
├── Staff clicks "Reject" button
├── Must enter rejection reason (mandatory)
├── System changes status to "Rejected"
├── Notification sent to candidate with reason
├── Candidate can appeal or reapply after cooling period
└── Audit log created with rejection details

Step 6: Amendment Handling
├── Candidate receives amendment notification
├── Reviews staff feedback
├── Updates required information or documents
├── Resubmits application
├── Status changes to "Submitted" (re-enters queue)
├── Original staff may review or reassigned
└── Amendment history preserved

Step 7: Post-Approval Actions
├── For Normal Applications:
│   ├── Candidate notified to proceed with payment
│   └── Can book exam session after payment
├── For FCC Applications:
│   ├── System auto-creates exam application
│   ├── Status changes to "Eligibility Approved"
│   └── Candidate proceeds with exam booking
└── All actions logged for audit
```

### 4. What Is Happening in This Module (Plain English)

This module is the **heart of the regulatory process**. ST Staff members are responsible for ensuring that every candidate who receives certification has legitimately met all requirements.

When applications are submitted, they enter a **review queue**. Staff members can see all pending applications and prioritize based on date or urgency. The dashboard shows both normal exam applications and FCC applications in a **unified view**, making it easier to manage workload.

The review process involves:
1. **Document Verification**: Confirming that uploaded documents are authentic and match what was declared
2. **Eligibility Assessment**: Checking that the candidate meets requirements for their chosen exam type
3. **Decision Making**: Approving, requesting amendments, or rejecting the application

The **amendment system** is particularly important. Instead of outright rejection, staff can request specific corrections. This saves candidates from starting over and ensures minor issues don't delay certification unnecessarily.

**Key compliance features:**
- Every review action is logged with timestamp and staff ID
- Staff must provide reasons for rejections
- Amendment communications are recorded
- Applications are locked during review to prevent conflicts

When approved, the system **automatically unlocks payment**, allowing candidates to proceed with their examination journey.

### 5. Visuals / Screenshots

```
[Screenshot Placeholder: Staff Applications Dashboard]
- List of applications with status badges, search bar, filters

[Screenshot Placeholder: Application Detail View]
- Full application information with document list

[Screenshot Placeholder: Document Review Panel]
- Document viewer with verification checkboxes

[Screenshot Placeholder: Amendment Request Dialog]
- Text area for amendment notes, requirement checkboxes

[Screenshot Placeholder: Approval Confirmation]
- Success message with next steps for candidate

[Screenshot Placeholder: Rejection Dialog]
- Reason selection dropdown, notes field
```

---

## Module 5: Institute Accreditation & Institute Admin Module

### 1. Users Involved
- **Institution Admin** (Primary user)
- **ST Staff** (Approver)
- **Students** (Beneficiaries)
- **Auditor** (Compliance checker)

### 2. Features Available
- Institution registration
- Admin account creation
- Accreditation certificate issuance
- Student batch management
- Bulk student upload (Excel)
- Batch exam booking
- Hall ticket generation
- Payment processing
- Accreditation renewal alerts

### 3. End-to-End Lifecycle

```
Step 1: Institution Registration
├── Authorized representative visits Institution Registration page
├── Enters Institution Details:
│   ├── Institution Name
│   ├── SSM Registration Number
│   ├── Physical Address
│   ├── Phone Number
│   ├── Email Address
│   ├── Website (optional)
│   └── Contact Person Name
├── Creates Admin Account:
│   ├── Admin First Name, Last Name
│   ├── Admin Email
│   └── Admin Password
└── Submits registration request

Step 2: Registration Review
├── ST Staff receives notification
├── Reviews institution credentials
├── Verifies SSM registration (external check)
├── Decision:
│   ├── APPROVE: Admin account activated
│   ├── REQUEST INFO: Additional documents needed
│   └── REJECT: Registration denied with reason
└── Audit log created

Step 3: Accreditation Certificate Issuance
├── Upon approval, ST Staff issues accreditation certificate
├── System generates:
│   ├── Unique Certificate Number (ACC-XXXX-XXXX)
│   ├── Issue Date
│   ├── Expiry Date (typically 2 years)
│   └── QR Code for verification
├── Certificate PDF generated
├── Institution admin notified
└── Institution can now manage student batches

Step 4: Institution Portal Access
├── Admin logs in with approved credentials
├── Dashboard shows:
│   ├── Accreditation status
│   ├── Certificate details
│   ├── Student batch count
│   └── Upcoming exam sessions
└── Navigation to all institution features

Step 5: Student Batch Creation
├── Admin navigates to "Student Batches"
├── Clicks "Create New Batch"
├── Enters Batch Details:
│   ├── Batch Name (e.g., "January 2025 - Gas Fitter II")
│   ├── Exam Type selection
│   └── Target exam date (optional)
└── Batch created with status "Draft"

Step 6: Student Addition
├── Option A: Manual Entry
│   ├── Enter student name, email, IC number
│   ├── Add phone number (optional)
│   └── Save student to batch
├── Option B: Bulk Upload (Excel)
│   ├── Download template file
│   ├── Fill in student details
│   ├── Upload completed file
│   └── System validates and imports
└── Student list displayed with status indicators

Step 7: Batch Submission
├── Admin reviews student list
├── Confirms all required students added
├── Clicks "Submit for Review"
├── System generates batch number
├── Status changes to "Submitted"
└── ST Staff notified for review

Step 8: Batch Review (ST Staff)
├── Staff reviews batch details
├── Verifies institution accreditation is active
├── Checks student information
├── Decision:
│   ├── APPROVE: Batch approved for payment
│   ├── REQUEST AMENDMENT: Issues identified
│   └── REJECT: Batch rejected with reason
└── Institution notified

Step 9: Payment Processing
├── Upon approval, payment unlocked
├── Admin initiates payment:
│   ├── Total = (Per Student Fee) x (Student Count)
│   ├── Registration fees included
│   └── Payment gateway displayed
├── Completes payment
├── Status changes to "Paid"
└── Payment receipt generated

Step 10: Exam Session Booking
├── After payment, booking unlocked
├── Admin views available exam sessions
├── Selects session for batch
├── Confirms booking
├── System:
│   ├── Creates bookings for all students
│   ├── Generates docket numbers
│   └── Updates session capacity
└── Status: "Session Booked"

Step 11: Hall Ticket Generation
├── Admin can generate hall tickets
├── Options:
│   ├── Individual download per student
│   └── Bulk download (ZIP file)
├── Hall ticket includes:
│   ├── Student name and photo placeholder
│   ├── Exam date, time, venue
│   ├── Docket number
│   └── Instructions
└── Status: "Hall Tickets Generated"
```

### 4. What Is Happening in This Module (Plain English)

Training institutions play a **crucial role** in preparing candidates for gas competency certification. This module manages the relationship between ST Energy Commission and accredited training providers.

**For Institutions:**
The registration process ensures only legitimate training providers can use the system. ST Staff verifies their credentials (SSM registration) before granting access. Once approved, institutions receive an **accreditation certificate** that proves they're authorized to train gas professionals.

**For Student Management:**
Instead of each student applying individually, institutions can register their students in **batches**. This is more efficient because:
- One submission for multiple students
- Consolidated payment processing
- Coordinated exam session booking
- Bulk hall ticket generation

The **Excel upload feature** allows institutions with large classes to quickly add all students without manual data entry. The system validates the uploaded data to catch errors before submission.

**Compliance & Quality Control:**
- Only accredited institutions can submit batches
- Each batch is reviewed by ST Staff before approval
- Payment must be completed before exam booking
- Hall tickets are generated with official formatting

This module ensures that:
- Training providers are properly vetted
- Students from institutions have streamlined access
- Payment and booking processes are automated
- Records link students to their training institution

### 5. Visuals / Screenshots

```
[Screenshot Placeholder: Institution Registration Form]
- Institution details fields, admin account creation

[Screenshot Placeholder: Institution Dashboard]
- Accreditation status, batch statistics, quick actions

[Screenshot Placeholder: Accreditation Certificate (PDF)]
- Official certificate with QR code

[Screenshot Placeholder: Student Batch Creation]
- Batch name, exam type selection, student list

[Screenshot Placeholder: Excel Upload Interface]
- Template download, file upload, validation results

[Screenshot Placeholder: Batch Payment Page]
- Student count, fee calculation, payment button

[Screenshot Placeholder: Session Booking Calendar]
- Available sessions with capacity indicators

[Screenshot Placeholder: Hall Ticket Sample]
- Student information, exam details, instructions
```

---

## Module 6: Question Bank Creation & Management

### 1. Users Involved
- **ST Staff** (Content creator/manager)
- **Super Admin** (Oversight)
- **System** (Exam paper generation)

### 2. Features Available
- Question bank creation by exam type
- Individual question entry (MCQ, True/False)
- Bulk import from Excel
- Difficulty level tagging
- Category classification
- Question versioning
- Activation/deactivation controls
- Version history tracking
- Template download

### 3. End-to-End Lifecycle

```
Step 1: Question Bank Creation
├── Staff navigates to "Question Bank" module
├── Clicks "Create Question Bank"
├── Enters:
│   ├── Bank Name (e.g., "Gas Engineer Questions 2025")
│   ├── Associated Exam Type
│   └── Version Number (e.g., "1.0")
├── Bank created with status "Draft"
└── Ready for question entry

Step 2: Individual Question Entry
├── Staff opens question bank
├── Clicks "Add Question"
├── Enters Question Details:
│   ├── Question Text
│   ├── Question Type (MCQ or True/False)
│   ├── Difficulty Level (Easy/Medium/Hard)
│   ├── Category (e.g., Safety, Regulations)
│   └── Marks (typically 1)
├── For MCQ:
│   ├── Enter Option A, B, C, D
│   └── Select correct answer
├── For True/False:
│   └── Select True or False as correct
└── Question saved to bank

Step 3: Bulk Import (Excel)
├── Staff clicks "Bulk Import"
├── Downloads template file with columns:
│   ├── question_text
│   ├── option_a, option_b, option_c, option_d
│   ├── correct_answer (A/B/C/D)
│   ├── difficulty (easy/medium/hard)
│   ├── category
│   └── marks
├── Fills template with questions
├── Uploads completed file
├── System validates:
│   ├── Required fields present
│   ├── Valid difficulty levels
│   └── Correct answer matches option
├── Import results displayed:
│   ├── X questions imported successfully
│   └── Y errors found (with row numbers)
└── Valid questions added to bank

Step 4: Question Management
├── View all questions in bank
├── Filter by:
│   ├── Difficulty level
│   ├── Category
│   └── Active/Inactive status
├── Search by question text
├── Edit existing questions
│   └── Creates new version (history preserved)
├── Toggle question active/inactive
└── Delete questions (soft delete)

Step 5: Question Versioning
├── When question is edited:
│   ├── Original version preserved
│   ├── New version created
│   └── Version number incremented
├── View version history:
│   ├── All previous versions listed
│   ├── Timestamp and editor shown
│   └── Can compare versions
└── Ensures audit trail of changes

Step 6: Bank Activation
├── Staff reviews question distribution:
│   ├── Total questions count
│   ├── Easy/Medium/Hard breakdown
│   └── Category coverage
├── Updates bank status:
│   ├── Draft: Not ready for use
│   ├── Active: Can be used for exams
│   ├── Archived: Historical reference only
│   └── Under Review: Being updated
└── Only "Active" banks used for paper generation
```

### 4. What Is Happening in This Module (Plain English)

The question bank is the **foundation of the examination system**. This module allows ST Staff to create, organize, and manage the questions that will appear on certification exams.

**Creating Question Banks:**
Each competency class has its own question bank. Banks are versioned (e.g., "2025 v1.0") so that question sets can be updated while maintaining historical records. This is important for:
- Tracking which questions were used in past exams
- Updating questions when regulations change
- Ensuring exam fairness over time

**Question Entry:**
Staff can add questions one at a time or use bulk upload for efficiency. Each question includes:
- The question text
- Multiple choice options (or True/False)
- The correct answer
- Difficulty level (affects exam paper balance)
- Category (ensures topic coverage)

**Version Control:**
When a question is edited, the system doesn't overwrite it. Instead:
- The old version is preserved
- A new version is created
- History shows who changed what and when

This is **critical for compliance** because:
- Auditors can verify past exam content
- Disputed questions can be traced
- Accountability is maintained

**Quality Management:**
The activation status controls which question banks are used:
- Draft banks allow preparation without affecting live exams
- Active banks are used for paper generation
- Archived banks are kept for historical reference

### 5. Visuals / Screenshots

```
[Screenshot Placeholder: Question Banks List]
- Grid of question banks with exam type, version, question count

[Screenshot Placeholder: Create Question Bank Dialog]
- Bank name, exam type, version fields

[Screenshot Placeholder: Question Entry Form]
- Question text, options, correct answer selection

[Screenshot Placeholder: Bulk Import Interface]
- Template download, file upload, import results

[Screenshot Placeholder: Question List with Filters]
- Search bar, difficulty filter, category filter

[Screenshot Placeholder: Version History View]
- List of question versions with timestamps

[Screenshot Placeholder: Bank Statistics Dashboard]
- Difficulty distribution pie chart, category breakdown
```

---

## Module 7: Exam Configuration, Booking & Payment

### 1. Users Involved
- **ST Staff** (Exam configuration)
- **Super Admin** (Exam type management)
- **Candidate** (Booking and payment)
- **System** (Automation)

### 2. Features Available
- Exam type configuration
- Exam session scheduling
- Session capacity management
- Exam fee configuration
- Payment gateway integration
- Booking confirmation
- Docket number generation
- Hall ticket download

### 3. End-to-End Lifecycle

```
Step 1: Exam Type Configuration (Admin)
├── Super Admin accesses "Exam Type Management"
├── Creates or updates exam types:
│   ├── Name (e.g., "Gas Fitter Class II")
│   ├── Competency Class (dropdown)
│   ├── Description
│   ├── Exam Fee (e.g., RM 150.00)
│   ├── Registration Fee (e.g., RM 50.00)
│   ├── Duration (e.g., 120 minutes)
│   ├── Passing Score (e.g., 60%)
│   └── Eligibility Requirements (text)
├── Toggle exam type active/inactive
└── Changes logged in audit trail

Step 2: Exam Session Scheduling (Staff)
├── Staff navigates to "Exam Session Management"
├── Clicks "Create Exam Session"
├── Enters session details:
│   ├── Exam Type (dropdown)
│   ├── Session Date
│   ├── Start Time, End Time
│   ├── Venue Location
│   ├── Capacity (max candidates)
│   └── Proctor assignment (optional)
├── Session created with status "Open"
└── Available for candidate booking

Step 3: Application Approval Triggers Payment
├── Candidate's application approved by staff
├── System unlocks payment for candidate
├── Candidate notified:
│   └── "Your application is approved. Please proceed with payment."
└── Status: "Approved" → "Payment Pending"

Step 4: Payment Processing
├── Candidate logs into portal
├── Views approved application
├── Clicks "Proceed to Payment"
├── Payment details displayed:
│   ├── Exam Type: Gas Fitter Class II
│   ├── Exam Fee: RM 150.00
│   ├── Registration Fee: RM 50.00
│   └── Total: RM 200.00
├── Candidate selects payment method
├── Redirected to payment gateway
├── Completes payment
├── System receives confirmation
├── Status: "Payment Completed"
└── Payment receipt generated

Step 5: Exam Session Booking
├── After payment, booking unlocked
├── Candidate views available sessions:
│   ├── Session date and time
│   ├── Venue location
│   ├── Available slots
│   └── Distance from address (if configured)
├── Selects preferred session
├── Confirms booking
├── System:
│   ├── Creates exam booking record
│   ├── Generates docket number (e.g., DOC-2024-XXXXXX)
│   ├── Decrements session capacity
│   └── Sends confirmation notification
└── Status: "Exam Booked"

Step 6: Hall Ticket Generation
├── After booking confirmed
├── Candidate can download hall ticket
├── Hall ticket contains:
│   ├── Candidate name and photo
│   ├── Exam type
│   ├── Session date, time, venue
│   ├── Docket number
│   ├── Reporting time
│   └── Instructions
├── PDF format with official letterhead
└── Must bring to examination venue

Step 7: Reschedule Request (If Needed)
├── Candidate requests reschedule
├── Provides:
│   ├── Reason for reschedule
│   └── Supporting document (optional)
├── Request submitted to ST Staff
├── Staff reviews and approves/rejects
├── If approved:
│   ├── Original booking cancelled
│   ├── Candidate books new session
│   └── New hall ticket generated
└── If rejected:
    └── Candidate must attend original session
```

### 4. What Is Happening in This Module (Plain English)

This module manages **how examinations are organized and how candidates secure their exam slots**.

**Exam Configuration:**
Administrators define the exam types available in the system. Each type has specific parameters:
- What fees apply
- How long the exam lasts
- What score is needed to pass
- What requirements candidates must meet

**Session Scheduling:**
ST Staff creates individual exam sessions. Each session has:
- A specific date and time
- A venue (examination center)
- A capacity limit (seats available)

This allows controlled scheduling and prevents overcrowding at venues.

**Payment & Booking Flow:**
Once a candidate's application is approved, they must:
1. Pay the exam fees through the integrated payment gateway
2. Select an available exam session
3. Confirm their booking
4. Download their hall ticket

The system enforces this sequence - candidates cannot book without paying, and cannot get hall tickets without booking.

**Hall Tickets:**
The hall ticket is an **official document** that:
- Confirms the candidate's exam booking
- Provides venue and timing details
- Includes identification information
- Contains instructions for exam day

This module ensures:
- Fees are collected before exam seats are allocated
- Capacity is managed accurately
- Candidates have official documentation for exam day
- Rescheduling follows proper approval process

### 5. Visuals / Screenshots

```
[Screenshot Placeholder: Exam Type Configuration]
- Form with fee, duration, passing score fields

[Screenshot Placeholder: Exam Session Calendar]
- Monthly calendar view with scheduled sessions

[Screenshot Placeholder: Create Session Dialog]
- Date, time, venue, capacity fields

[Screenshot Placeholder: Payment Summary Page]
- Fee breakdown, total amount, pay button

[Screenshot Placeholder: Session Selection Grid]
- Available sessions with capacity indicators

[Screenshot Placeholder: Booking Confirmation]
- Docket number, session details, download button

[Screenshot Placeholder: Hall Ticket PDF]
- Official format with candidate details
```

---

## Module 8: Exam Attendance & Monitoring

### 1. Users Involved
- **ST Staff / Proctor** (Attendance recording)
- **Candidate** (Attendee)
- **System** (Tracking and logging)

### 2. Features Available
- Session attendance dashboard
- Candidate check-in
- Identity verification
- Attendance status tracking
- No-show recording
- Attendance locking
- Real-time capacity monitoring

### 3. End-to-End Lifecycle

```
Step 1: Exam Day Preparation
├── Staff opens "Exam Session Detail" for the day
├── Dashboard displays:
│   ├── Session date, time, venue
│   ├── Total booked candidates
│   ├── Check-in statistics
│   └── Candidate list with booking details
└── Ready for candidate arrivals

Step 2: Candidate Check-In
├── Candidate arrives at venue
├── Presents hall ticket and IC
├── Staff verifies:
│   ├── Photo matches candidate
│   ├── IC number matches booking
│   └── Docket number is correct
├── Staff clicks "Check In" for candidate
├── System records:
│   ├── Check-in timestamp
│   ├── Staff who performed check-in
│   └── Status: "Checked In"
└── Candidate proceeds to exam room

Step 3: Attendance Status Options
├── CHECKED IN: Candidate present and verified
├── NO SHOW: Candidate did not arrive
│   └── Staff can mark as no-show after cutoff time
├── LATE ARRIVAL: Arrived after start time
│   └── Staff discretion on admission
└── CANCELLED: Booking was cancelled before exam

Step 4: Real-Time Monitoring
├── Dashboard updates in real-time:
│   ├── X of Y candidates checked in
│   ├── Z candidates pending
│   └── Timeline of check-ins
├── Staff can view:
│   ├── Who has arrived
│   ├── Who is missing
│   └── Time since session start
└── Helps manage late arrivals

Step 5: Attendance Locking
├── After exam begins (configurable time)
├── Staff locks attendance
├── System:
│   ├── Marks remaining as "No Show"
│   ├── Prevents further check-ins
│   └── Finalizes attendance record
├── No Show candidates:
│   ├── Forfeit exam attempt
│   ├── Must reapply and repay
│   └── Notified of no-show status
└── Record immutable after locking

Step 6: Post-Exam Actions
├── Attendance data linked to exam results
├── Only checked-in candidates can have results recorded
├── Attendance statistics available for reporting:
│   ├── Session attendance rate
│   ├── No-show rate by exam type
│   └── Trends over time
└── Data feeds into compliance reports
```

### 4. What Is Happening in This Module (Plain English)

On examination day, this module helps ST Staff **manage candidate attendance** at the exam venue.

**Why Attendance Matters:**
- Confirms that the registered candidate actually took the exam
- Prevents impersonation through identity verification
- Creates an official record of who was present
- Identifies no-shows who forfeit their attempt

**Check-In Process:**
When candidates arrive, staff verify their identity by matching:
- Their face to the photo on the hall ticket
- Their IC number to the booking record
- Their docket number to ensure correct session

Once verified, the candidate is marked as "Checked In" and allowed to take the exam.

**No-Show Management:**
Candidates who don't appear are marked as "No Show." This is important because:
- It affects their certification timeline
- They may need to reapply and pay again
- Statistics help identify patterns

**Attendance Locking:**
After a reasonable time past the exam start, staff lock the attendance. This:
- Prevents late changes to records
- Creates an immutable audit trail
- Triggers no-show notifications

This module ensures:
- Exam integrity through identity verification
- Accurate attendance records
- Fair treatment of all candidates
- Data for operational improvement

### 5. Visuals / Screenshots

```
[Screenshot Placeholder: Exam Session Attendance Dashboard]
- Candidate list with check-in status, search, stats

[Screenshot Placeholder: Check-In Button]
- Candidate row with "Check In" action button

[Screenshot Placeholder: Attendance Statistics]
- Pie chart of checked in vs pending vs no-show

[Screenshot Placeholder: No-Show Confirmation Dialog]
- Warning before marking candidate as no-show

[Screenshot Placeholder: Locked Attendance View]
- Read-only view after locking with timestamp
```

---

## Module 9: Interview Scheduling, Panel Assignment & Evaluation

### 1. Users Involved
- **ST Staff** (Scheduler and coordinator)
- **Interviewer** (Panel member)
- **Candidate** (Interviewee)
- **System** (Workflow automation)

### 2. Features Available
- Interview session creation
- Panel member assignment
- Candidate assignment to sessions
- Evaluation criteria management
- Score entry interface
- Pass/Fail determination
- Result recording
- Notification automation

### 3. End-to-End Lifecycle

```
Step 1: Interview Eligibility
├── Candidate passes written exam
├── System checks:
│   ├── Exam result is "Pass"
│   ├── Result has been published
│   └── Candidate hasn't exceeded attempt limits
├── If eligible:
│   └── Status: "Interview Eligible"
├── Candidate notified:
│   └── "Congratulations! You are now eligible for the interview stage."
└── Appears in interview assignment queue

Step 2: Interview Session Creation (Staff)
├── Staff navigates to "Interview Sessions"
├── Clicks "Schedule Session"
├── Enters session details:
│   ├── Exam Type (for which competency)
│   ├── Session Date
│   ├── Start Time, End Time
│   ├── Venue/Room
│   └── Capacity (candidates per session)
├── Session created with status "Open"
└── Ready for panel and candidate assignment

Step 3: Panel Assignment
├── Staff opens session details
├── Clicks "Assign Panel Members"
├── Views available interviewers:
│   ├── Name and specialization
│   ├── Current workload
│   └── Availability (if integrated with calendar)
├── Selects 2-3 interviewers
├── Assigns roles:
│   ├── Lead Interviewer
│   └── Panel Members
├── Saves panel assignment
└── Interviewers notified of assignment

Step 4: Candidate Assignment
├── Staff views interview-eligible candidates
├── Selects candidates for session
├── System checks:
│   ├── Candidate is eligible
│   ├── Session has capacity
│   └── No scheduling conflict
├── Assigns candidate to session
├── System:
│   ├── Creates interview booking
│   ├── Notifies candidate
│   └── Updates session capacity
└── Status: "Interview Scheduled"

Step 5: Interview Day - Interviewer Portal
├── Interviewers log in to portal
├── View assigned sessions for the day
├── Access candidate information:
│   ├── Name and background
│   ├── Exam performance
│   └── Application details
└── Ready to conduct interviews

Step 6: Interview Evaluation
├── After interview conducted
├── Each interviewer evaluates independently:
│   ├── Technical Knowledge (score out of X)
│   ├── Practical Experience (score out of X)
│   ├── Safety Awareness (score out of X)
│   ├── Communication Skills (score out of X)
│   └── Professional Conduct (score out of X)
├── Adds comments and observations
├── Submits individual evaluation
└── System records evaluation with timestamp

Step 7: Final Result Determination
├── Lead interviewer or Staff reviews all evaluations
├── System calculates:
│   ├── Average score across criteria
│   ├── Weighted total (if configured)
│   └── Comparison to passing threshold
├── Staff sets final result:
│   ├── PASS: Candidate proceeds to certification
│   ├── FAIL: Candidate may reapply after cooling period
│   └── BORDERLINE: May require additional review
├── Result recorded with justification
└── Status: "Interview Completed"

Step 8: Result Notification
├── Candidate notified of interview result
├── If PASS:
│   └── "Congratulations! You have passed the interview. Your certification will be issued shortly."
├── If FAIL:
│   └── "We regret to inform you... You may reapply after [date]."
├── Detailed feedback available (if policy allows)
└── Audit log records notification

Step 9: FCC Interview Flow (Special)
├── FCC candidates follow same process
├── Additional evaluation criteria:
│   ├── Equivalency Assessment
│   └── Local Regulation Knowledge
├── Staff may conduct "Final Evaluation"
│   ├── Document verification score
│   ├── Qualification equivalency score
│   ├── Experience assessment score
│   ├── Exam performance score
│   └── Interview performance score
└── Determines approved competency class
```

### 4. What Is Happening in This Module (Plain English)

The interview stage is where candidates demonstrate **practical competency** beyond written knowledge. This module manages the entire interview process from scheduling to result determination.

**Why Interviews Matter:**
Written exams test theoretical knowledge, but gas work requires:
- Practical problem-solving abilities
- Safety-conscious decision making
- Communication skills for real-world situations

The interview ensures candidates can apply their knowledge.

**Session Management:**
Staff create interview sessions specifying:
- When and where the interview happens
- How many candidates can be interviewed
- Which exam type it's for

**Panel Assignment:**
Multiple interviewers evaluate each candidate for:
- Fair assessment (multiple perspectives)
- Reducing individual bias
- Specialized evaluation (different expertise areas)

**Evaluation Process:**
Each interviewer scores the candidate independently using defined criteria. This creates:
- Transparent scoring
- Documented justification
- Comparable results across candidates

**Result Determination:**
The final pass/fail decision considers:
- All interviewer scores
- Minimum threshold requirements
- Overall candidate assessment

This module ensures:
- Interviews are properly scheduled and staffed
- Evaluations are consistent and documented
- Results are fair and defensible
- FCC candidates receive appropriate additional assessment

### 5. Visuals / Screenshots

```
[Screenshot Placeholder: Interview Sessions List]
- Table with date, exam type, panel members, capacity

[Screenshot Placeholder: Create Interview Session]
- Form with date, time, venue, capacity fields

[Screenshot Placeholder: Panel Assignment Interface]
- Interviewer list with checkboxes, role selection

[Screenshot Placeholder: Candidate Assignment]
- Eligible candidates list with assign buttons

[Screenshot Placeholder: Interviewer Evaluation Form]
- Criteria with score inputs, comments section

[Screenshot Placeholder: Final Result Determination]
- Score summary, pass/fail buttons, justification

[Screenshot Placeholder: FCC Final Evaluation Form]
- Additional criteria for foreign qualification assessment
```

---

## Module 10: Result Processing & Result Issuance

### 1. Users Involved
- **ST Staff** (Result processor)
- **System** (Auto-grading and notifications)
- **Candidate** (Result recipient)

### 2. Features Available
- Automatic exam grading
- Manual result entry
- Score calculation
- Pass/Fail determination
- Result publishing
- Result notification
- Appeal handling (for failures)
- Statistical reporting

### 3. End-to-End Lifecycle

```
Step 1: Written Exam Completion
├── Candidate completes exam
├── Answer sheet collected/submitted
├── System marks attendance as "Completed"
└── Ready for grading

Step 2: Automatic Grading (If Computer-Based)
├── System accesses candidate's answers
├── Compares with correct answers from question bank
├── Calculates:
│   ├── Total correct answers
│   ├── Score per category (if tracked)
│   └── Total percentage
├── Determines pass/fail:
│   ├── Score >= Passing % → PASS
│   └── Score < Passing % → FAIL
├── Result created with status "Pending Publish"
└── Staff notified of grading completion

Step 3: Manual Result Entry (If Paper-Based)
├── Staff navigates to session results
├── Enters results for each candidate:
│   ├── Score achieved
│   ├── Total possible marks
│   ├── Pass/Fail status
│   └── Any remarks
├── System calculates percentage
├── Result saved with status "Pending Publish"
└── Staff can edit before publishing

Step 4: Result Review
├── Staff reviews results before publishing
├── Checks for:
│   ├── Unusual score patterns
│   ├── Data entry errors
│   ├── Missing results
│   └── Anomalies requiring investigation
├── Can edit results if needed
├── Adds review notes
└── Marks as ready for publishing

Step 5: Result Publishing
├── Staff initiates publish action:
│   ├── Individual: Publish one result
│   └── Bulk: Publish all session results
├── System:
│   ├── Changes status to "Published"
│   ├── Sends notification to candidate
│   ├── Updates candidate dashboard
│   └── Triggers next workflow step
├── For PASS results:
│   └── Candidate moves to interview eligibility (if required)
├── For FAIL results:
│   └── Candidate receives failure notification with next steps
└── Audit log records publishing action

Step 6: Result Viewing (Candidate)
├── Candidate logs into portal
├── Navigates to "Results"
├── Views published result:
│   ├── Exam type and date
│   ├── Score achieved
│   ├── Pass/Fail status
│   ├── Percentile ranking (optional)
│   └── Next steps
├── Can download result slip (PDF)
└── If failed, sees reapplication guidelines

Step 7: Statistical Reporting
├── System generates statistics:
│   ├── Pass rate by exam type
│   ├── Average score distribution
│   ├── Category-wise performance
│   ├── Trend analysis over time
│   └── Institution-wise performance (for batches)
├── Available to authorized staff
└── Supports quality improvement initiatives
```

### 4. What Is Happening in This Module (Plain English)

Result processing transforms exam answers into **official certification outcomes**. This module handles everything from grading to notifying candidates of their results.

**Grading Process:**
For computer-based exams, the system can automatically:
- Compare submitted answers to correct answers
- Calculate scores instantly
- Determine pass/fail status

For paper-based exams, staff manually enter scores. Either way, the result is stored with:
- The score achieved
- The passing threshold
- The outcome (pass or fail)

**Publishing Control:**
Results aren't immediately visible to candidates. Staff must **publish** them, which:
- Allows review for errors before release
- Ensures coordinated announcement
- Triggers official notifications

This prevents premature or incorrect result disclosure.

**Candidate Experience:**
Once published, candidates see their results in their portal dashboard. They receive:
- Clear indication of pass or fail
- Their score and the passing threshold
- Guidance on next steps

**For Successful Candidates:**
- Move to interview stage (if required)
- Or proceed to certification (if exam-only)

**For Unsuccessful Candidates:**
- Receive clear explanation
- Learn when they can reapply
- Understand requirements for improvement

This module ensures:
- Accurate and timely grading
- Controlled result release
- Clear communication to candidates
- Data for system improvement

### 5. Visuals / Screenshots

```
[Screenshot Placeholder: Session Results Dashboard]
- List of candidates with scores, status, publish buttons

[Screenshot Placeholder: Manual Result Entry Form]
- Score input, pass/fail selection, remarks

[Screenshot Placeholder: Bulk Publish Confirmation]
- Number of results to publish, confirm button

[Screenshot Placeholder: Candidate Result View]
- Score card with pass/fail, percentage, download option

[Screenshot Placeholder: Results Statistics]
- Pass rate chart, score distribution, trends
```

---

## Module 11: Certification Issuance & Certificate Verification

### 1. Users Involved
- **ST Staff** (Certificate issuer)
- **System** (Certificate generation)
- **Candidate** (Certificate recipient)
- **Public** (Certificate verifier)

### 2. Features Available
- Certificate generation
- Unique certificate number creation
- QR code generation
- PDF certificate download
- Public verification portal
- Certificate status management
- Expiry tracking
- Renewal reminders

### 3. End-to-End Lifecycle

```
Step 1: Certificate Eligibility
├── Candidate completes all requirements:
│   ├── Application approved
│   ├── Written exam passed
│   ├── Interview passed (if required)
│   └── No outstanding issues
├── System marks candidate as:
│   └── "Certificate Eligible"
└── Appears in certificate issuance queue

Step 2: Certificate Issuance (Staff)
├── Staff navigates to certificate management
├── Views eligible candidates
├── Selects candidate for certificate issuance
├── Reviews candidate details:
│   ├── Full name
│   ├── IC number
│   ├── Competency class achieved
│   └── Examination/interview results
├── Clicks "Issue Certificate"
└── System begins certificate generation

Step 3: Certificate Generation
├── System generates:
│   ├── Unique Certificate Number (ST-COMP-YYYY-XXXXXXXX)
│   ├── Issue Date (current date)
│   ├── Expiry Date (typically +3 years)
│   ├── QR Code containing:
│   │   └── Verification URL with certificate number
│   └── PDF Certificate with:
│       ├── Official letterhead
│       ├── Candidate name
│       ├── Competency class
│       ├── Certificate number
│       ├── Issue and expiry dates
│       ├── QR code
│       └── Authorized signatures
├── Certificate saved to database
├── PDF stored for download
└── Status: "Active"

Step 4: Certificate Notification
├── Candidate notified:
│   └── "Congratulations! Your certificate has been issued."
├── Email includes:
│   ├── Certificate number
│   ├── Download link (requires login)
│   └── Validity period
└── Dashboard updated with certificate

Step 5: Certificate Download (Candidate)
├── Candidate logs into portal
├── Navigates to "My Certificates"
├── Sees certificate details:
│   ├── Certificate number
│   ├── Competency class
│   ├── Issue date
│   ├── Expiry date
│   └── Status (Active)
├── Clicks "Download Certificate"
├── PDF downloaded to device
└── Can download multiple times

Step 6: Public Verification
├── Any member of public can verify certificates
├── Visits public verification page
├── Two verification methods:
│   ├── Method A: Scan QR code on certificate
│   │   └── Opens verification page with certificate number
│   └── Method B: Enter certificate number manually
├── System verifies:
│   ├── Certificate exists in database
│   ├── Certificate is not suspended/cancelled
│   └── Certificate has not expired
├── Verification result displayed:
│   ├── If VALID:
│   │   ├── "Certificate Verified"
│   │   ├── Holder name
│   │   ├── Competency class
│   │   ├── Issue date
│   │   └── Expiry date
│   ├── If EXPIRED:
│   │   ├── "Certificate Expired"
│   │   └── Expiry date shown
│   └── If INVALID:
│       └── "Certificate Not Found"
└── No login required for verification

Step 7: Certificate Status Management
├── Staff can update certificate status:
│   ├── Active: Certificate is valid
│   ├── Suspended: Temporarily invalid (enforcement action)
│   ├── Cancelled: Permanently invalid
│   └── Expired: Past validity date
├── Reason for status change required
├── Notification sent to certificate holder
└── Audit log records change

Step 8: Expiry Tracking & Renewal
├── System tracks certificate expiry dates
├── Automated reminders sent:
│   ├── 90 days before expiry
│   ├── 30 days before expiry
│   └── 7 days before expiry
├── Reminder content:
│   └── "Your certificate expires on [date]. Please apply for renewal."
├── Renewal process:
│   ├── Candidate applies for renewal
│   ├── May require refresher examination
│   └── New certificate issued if requirements met
└── Ensures continuous certification validity
```

### 4. What Is Happening in This Module (Plain English)

The certificate is the **ultimate deliverable** of the certification system. This module handles everything from creating the certificate to allowing public verification.

**Certificate Generation:**
When a candidate completes all requirements, staff can issue their official certificate. The system generates:
- A unique certificate number (traceable, hard to forge)
- A QR code that links to verification
- A professional PDF document

**Digital & Physical Options:**
Candidates can download their certificate as a PDF. This can be:
- Printed for physical display
- Shared electronically when needed
- Stored securely as a digital record

**Public Verification:**
Perhaps the most important feature - **anyone can verify a certificate**:
- Employers checking a job applicant
- Clients verifying a contractor
- Regulators during inspections

The verification doesn't require login, making it accessible. It confirms:
- The certificate exists
- The holder's name
- The competency level
- Whether it's still valid

**Status Management:**
Certificates can be:
- **Active**: Normal, valid status
- **Suspended**: Temporarily invalid (e.g., under investigation)
- **Cancelled**: Permanently revoked
- **Expired**: Past the validity date

This ensures the public always sees accurate, current information.

**Renewal Process:**
Certificates have an expiry date (typically 3 years). The system:
- Tracks approaching expiries
- Sends reminders to certificate holders
- Guides them through renewal

This ensures continuous professional certification.

### 5. Visuals / Screenshots

```
[Screenshot Placeholder: Certificate Issuance Queue]
- List of eligible candidates with issue buttons

[Screenshot Placeholder: Certificate Generation Confirmation]
- Certificate details preview before issuance

[Screenshot Placeholder: Candidate Certificates Page]
- List of certificates with download buttons

[Screenshot Placeholder: Certificate PDF Sample]
- Official certificate with letterhead, QR code, signatures

[Screenshot Placeholder: Public Verification Page]
- Certificate number input, verify button

[Screenshot Placeholder: Verification Success Result]
- Green checkmark, holder details, validity info

[Screenshot Placeholder: Verification Failed Result]
- Red indicator, "Certificate Not Found" message
```

---

## Module 12: Audit Checklist, Audit Review & Compliance Module

### 1. Users Involved
- **ST Staff** (Audit scheduler)
- **Auditor** (Field auditor)
- **Institution Admin** (Auditee)
- **Super Admin** (JK Committee decision maker)

### 2. Features Available
- Audit schedule management
- Auditor assignment
- Standardized checklist templates
- On-site checklist completion
- Audit report submission
- Compliance scoring
- Corrective Action Requests (CAR)
- Evidence submission
- JK Committee decisions
- Compliance tracking

### 3. End-to-End Lifecycle

```
Step 1: Audit Planning
├── Staff reviews institution audit schedule:
│   ├── Routine audits (annual/bi-annual)
│   ├── Follow-up audits (after CAR)
│   └── Special audits (complaints/incidents)
├── Identifies institutions due for audit
└── Initiates audit scheduling

Step 2: Audit Scheduling
├── Staff creates new audit schedule:
│   ├── Select Institution
│   ├── Select Auditor (from approved list)
│   ├── Audit Type (Routine/Follow-up/Special)
│   ├── Scheduled Date
│   └── Notes/Instructions
├── System:
│   ├── Creates audit record
│   ├── Notifies assigned auditor
│   └── Notifies institution admin
├── Status: "Scheduled"
└── Appears in both auditor and institution calendars

Step 3: Pre-Audit Preparation
├── Institution receives notification
├── Prepares for audit:
│   ├── Organizes required documents
│   ├── Ensures facilities ready for inspection
│   └── Assigns staff to assist auditor
├── Auditor reviews:
│   ├── Institution profile
│   ├── Previous audit reports
│   └── Any open CARs
└── Both parties confirm audit date

Step 4: Audit Day - Checklist Completion
├── Auditor arrives at institution
├── Opens audit in mobile/tablet interface
├── Clicks "Start Audit"
├── Status changes to "In Progress"
├── Completes standardized checklist:
│   
│   Section: Facilities & Safety
│   ├── Training rooms meet space requirements: [Yes/No/NA]
│   ├── Adequate ventilation and lighting: [Yes/No/NA]
│   ├── Fire safety equipment available: [Yes/No/NA]
│   └── Emergency exits clearly marked: [Yes/No/NA]
│   
│   Section: Trainer Qualification
│   ├── All trainers have valid certificates: [Yes/No/NA]
│   ├── Minimum 3 years work experience: [Yes/No/NA]
│   └── Training-to-trainer ratio meets standards: [Yes/No/NA]
│   
│   Section: Equipment Availability
│   ├── All required equipment available: [Yes/No/NA]
│   ├── Equipment calibrated and certified: [Yes/No/NA]
│   └── Safety equipment for practical sessions: [Yes/No/NA]
│   
│   Section: Record Keeping
│   ├── Student attendance records maintained: [Yes/No/NA]
│   ├── Assessment records documented: [Yes/No/NA]
│   └── Training materials version controlled: [Yes/No/NA]
│   
├── Adds remarks for each item
├── Takes photos as evidence (optional)
└── All sections must be completed

Step 5: Audit Report Submission
├── Auditor completes all checklist items
├── Enters overall assessment:
│   ├── Compliance Status:
│   │   ├── Compliant: Meets all standards
│   │   ├── Partial: Some non-compliance
│   │   └── Non-Compliant: Major issues
│   ├── Overall Score (percentage)
│   ├── Findings Summary
│   └── Recommendations
├── Submits audit report
├── Status: "Completed"
└── Report available to staff and institution

Step 6: Corrective Action Request (CAR) Issuance
├── For non-compliance findings:
├── Staff creates CAR:
│   ├── Non-Compliance Description
│   ├── Severity Level:
│   │   ├── Low: Minor documentation issues
│   │   ├── Medium: Requires corrective action
│   │   ├── High: Significant safety concern
│   │   └── Critical: Immediate action required
│   └── Due Date (7/14/30/60/90 days)
├── CAR sent to institution
├── Institution notified with requirements
└── Status: "Open"

Step 7: CAR Response (Institution)
├── Institution admin reviews CAR
├── Implements corrective actions
├── Submits evidence:
│   ├── Description of actions taken
│   ├── Supporting documents
│   ├── Photos of corrections
│   └── Updated procedures (if applicable)
├── Evidence submitted for review
└── Status: "Evidence Submitted"

Step 8: CAR Verification
├── Auditor reviews submitted evidence
├── Verifies corrective actions adequate
├── Acknowledges evidence
├── Status: "Acknowledged"
├── Staff makes final decision:
│   ├── APPROVED: CAR closed successfully
│   └── REJECTED: Additional action required
├── If approved:
│   └── Status: "Closed"
└── If rejected:
    └── Institution must resubmit

Step 9: JK Committee Decision
├── For serious compliance issues:
├── Report escalated to JK Committee
├── Committee reviews:
│   ├── Audit report
│   ├── CAR history
│   ├── Institution response
│   └── Severity of issues
├── Committee decision:
│   ├── Accreditation maintained
│   ├── Accreditation suspended
│   └── Accreditation revoked
├── Decision recorded with date
└── Institution notified of outcome
```

### 4. What Is Happening in This Module (Plain English)

Audits ensure that accredited training institutions **continue to meet standards** after initial approval. This module manages the complete audit lifecycle.

**Why Audits Matter:**
- Training quality directly affects certification value
- Facilities must remain safe and adequate
- Trainers must maintain qualifications
- Records must be properly kept

**Audit Scheduling:**
ST Staff schedules audits based on:
- Regular audit cycles (e.g., annual)
- Follow-up on previous issues
- Complaints or incident investigations

Institutions and auditors are notified in advance.

**Standardized Checklists:**
Auditors use official checklists covering:
- **Facilities & Safety**: Physical environment meets standards
- **Trainer Qualification**: Instructors are properly certified
- **Equipment**: Training tools are adequate and maintained
- **Record Keeping**: Documentation is proper

This ensures consistent evaluation across all audits.

**Corrective Action Requests:**
When issues are found, CARs are issued specifying:
- What's wrong
- How serious it is
- When it must be fixed

Institutions must respond with evidence of corrections.

**Escalation Process:**
Serious or repeated issues go to the JK Committee, which can:
- Allow continued operation
- Suspend accreditation temporarily
- Revoke accreditation permanently

This module ensures:
- Regular quality monitoring of training providers
- Consistent evaluation standards
- Clear corrective action process
- Accountability for compliance

### 5. Visuals / Screenshots

```
[Screenshot Placeholder: Audit Schedule Calendar]
- Monthly view with scheduled audits

[Screenshot Placeholder: Create Audit Dialog]
- Institution, auditor, date selection

[Screenshot Placeholder: Audit Checklist Interface]
- Section with Yes/No/NA toggles, remarks

[Screenshot Placeholder: Audit Report Summary]
- Compliance status, score, findings

[Screenshot Placeholder: Create CAR Dialog]
- Non-compliance description, severity, due date

[Screenshot Placeholder: Institution CAR Response]
- Evidence upload, description, submit

[Screenshot Placeholder: JK Committee Decision Panel]
- Options for accreditation status change
```

---

## Module 13: Notifications, Alerts, Reminders & Re-application on Expiry

### 1. Users Involved
- **System** (Automated sender)
- **All Users** (Recipients)

### 2. Features Available
- In-app notifications
- Email notifications (future enhancement)
- SMS notifications (future enhancement)
- Notification preferences
- Read/unread tracking
- Notification history
- Automated reminders
- Expiry alerts

### 3. End-to-End Lifecycle

```
Step 1: Notification Triggers
├── System monitors for notification events:
│   
│   Application Events:
│   ├── Application submitted → Staff notified
│   ├── Application approved → Candidate notified
│   ├── Amendment requested → Candidate notified
│   ├── Application rejected → Candidate notified
│   └── Payment received → Staff notified
│   
│   Exam Events:
│   ├── Exam session booking confirmed → Candidate notified
│   ├── Exam result published → Candidate notified
│   ├── Interview scheduled → Candidate & Interviewers notified
│   └── Interview result available → Candidate notified
│   
│   Certificate Events:
│   ├── Certificate issued → Candidate notified
│   ├── Certificate expiry approaching → Candidate notified
│   └── Certificate status changed → Candidate notified
│   
│   Institution Events:
│   ├── Batch approved → Institution Admin notified
│   ├── Audit scheduled → Institution Admin notified
│   └── CAR issued → Institution Admin notified
│   
│   Enforcement Events:
│   ├── Enforcement action taken → Affected party notified
│   └── Appeal decision made → Appellant notified

Step 2: Notification Creation
├── Event trigger detected
├── System creates notification record:
│   ├── Recipient user ID
│   ├── Subject line
│   ├── Message body
│   ├── Notification type (in_app/email/sms)
│   ├── Event type
│   ├── Reference (application ID, etc.)
│   └── Timestamp
├── Notification saved to database
└── Delivery process initiated

Step 3: In-App Notification Delivery
├── User logs into portal
├── Notification bell shows count of unread
├── Clicking bell shows notification list:
│   ├── Subject and preview
│   ├── Date/time
│   └── Read/unread status
├── User clicks notification:
│   ├── Full message displayed
│   ├── Marked as read
│   └── Link to relevant page (if applicable)
└── Can mark all as read

Step 4: Automated Reminders
├── Certificate Expiry Reminders:
│   ├── 90 days before: "Your certificate expires in 90 days"
│   ├── 30 days before: "Your certificate expires in 30 days"
│   └── 7 days before: "Your certificate expires in 7 days"
│   
├── Payment Reminders:
│   └── "Your application is approved. Payment pending for 14 days."
│   
├── Document Upload Reminders:
│   └── "Amendment requested. Please respond within 7 days."
│   
├── Exam Session Reminders:
│   └── "Your exam is scheduled for tomorrow."
│   
└── Interview Reminders:
    └── "Your interview is scheduled for tomorrow."

Step 5: Re-application on Expiry
├── Certificate expires
├── System:
│   ├── Updates certificate status to "Expired"
│   ├── Notifies certificate holder
│   └── Provides re-application instructions
├── Candidate options:
│   ├── If recently expired (within grace period):
│   │   └── Renewal with simplified process
│   └── If long expired:
│       └── Full re-application required
├── Re-application follows standard process
└── Upon completion, new certificate issued

Step 6: Notification History
├── All notifications logged in database
├── Delivery log includes:
│   ├── Notification ID
│   ├── Recipient
│   ├── Subject
│   ├── Delivery method
│   ├── Delivery status (sent/failed)
│   ├── Timestamp
│   └── Error reason (if failed)
├── Available for audit purposes
└── Supports troubleshooting

Step 7: Notification Management (User)
├── User views notification inbox
├── Can filter by:
│   ├── Read/Unread
│   ├── Date range
│   └── Type
├── Can mark as read/unread
├── Cannot delete (audit compliance)
└── Older notifications archived
```

### 4. What Is Happening in This Module (Plain English)

Notifications keep all system users **informed of important events** without requiring them to constantly check the portal.

**How Notifications Work:**
When something important happens - an application is approved, an exam is scheduled, a certificate is about to expire - the system automatically creates a notification for the relevant user(s).

**Types of Notifications:**
- **In-App**: Displayed in the portal notification center
- **Email**: Sent to registered email address (future)
- **SMS**: Sent to registered phone (future)

**Automated Reminders:**
The system proactively reminds users about:
- **Upcoming Deadlines**: Payment due dates, document submissions
- **Scheduled Events**: Exam dates, interview times
- **Certificate Expiry**: Progressive reminders as expiry approaches

**Re-Application Process:**
When certificates expire, the notification guides holders through renewal:
- Within grace period: Simplified renewal
- After grace period: Full re-application

**Why This Matters:**
- Users don't miss important deadlines
- Communication is documented and traceable
- Reduces administrative follow-up calls
- Ensures continuous certification for professionals

**Compliance Features:**
- All notifications are logged permanently
- Delivery status is tracked
- History available for audit
- Cannot be deleted by users

### 5. Visuals / Screenshots

```
[Screenshot Placeholder: Notification Bell with Count]
- Bell icon showing "5" unread notifications

[Screenshot Placeholder: Notification Dropdown]
- List of recent notifications with previews

[Screenshot Placeholder: Notification Detail]
- Full notification message with action link

[Screenshot Placeholder: Certificate Expiry Reminder Email]
- Sample email format with renewal instructions

[Screenshot Placeholder: Notification History (Admin)]
- Log of all notifications with delivery status
```

---

## Data Flow Between Modules

The following diagram illustrates how data flows through the system:

```
                                    ┌─────────────────────┐
                                    │   CANDIDATE ENTRY   │
                                    │   (Registration)    │
                                    └──────────┬──────────┘
                                               │
                    ┌──────────────────────────┼──────────────────────────┐
                    │                          │                          │
                    ▼                          ▼                          ▼
         ┌──────────────────┐      ┌──────────────────┐      ┌──────────────────┐
         │  Normal Candidate │      │  FCC Candidate   │      │  Institution     │
         │  Registration     │      │  Registration    │      │  Registration    │
         └────────┬─────────┘      └────────┬─────────┘      └────────┬─────────┘
                  │                         │                          │
                  ▼                         ▼                          ▼
         ┌──────────────────┐      ┌──────────────────┐      ┌──────────────────┐
         │  Document Upload │      │  Document Upload │      │  Accreditation   │
         │  & Application   │      │  & FCC App       │      │  Review          │
         └────────┬─────────┘      └────────┬─────────┘      └────────┬─────────┘
                  │                         │                          │
                  └──────────────┬──────────┘                          │
                                 │                                     │
                                 ▼                                     ▼
                      ┌──────────────────┐                  ┌──────────────────┐
                      │  ST Staff Review │                  │  Student Batch   │
                      │  & Approval      │                  │  Management      │
                      └────────┬─────────┘                  └────────┬─────────┘
                               │                                     │
                               └──────────────┬──────────────────────┘
                                              │
                                              ▼
                                   ┌──────────────────┐
                                   │  Payment         │
                                   │  Processing      │
                                   └────────┬─────────┘
                                            │
                                            ▼
                                   ┌──────────────────┐
                                   │  Exam Booking    │◄────────────────┐
                                   │  & Hall Ticket   │                 │
                                   └────────┬─────────┘                 │
                                            │                           │
                                            ▼                           │
                                   ┌──────────────────┐      ┌──────────┴─────────┐
                                   │  Exam Attendance │      │  Question Bank     │
                                   │  & Monitoring    │      │  Management        │
                                   └────────┬─────────┘      └────────────────────┘
                                            │
                                            ▼
                                   ┌──────────────────┐
                                   │  Result          │
                                   │  Processing      │
                                   └────────┬─────────┘
                                            │
                          ┌─────────────────┼─────────────────┐
                          │                 │                 │
                          ▼                 ▼                 ▼
                    ┌───────────┐    ┌───────────┐    ┌───────────┐
                    │   PASS    │    │   FAIL    │    │ Interview │
                    │(Exam Only)│    │           │    │ Required  │
                    └─────┬─────┘    └─────┬─────┘    └─────┬─────┘
                          │                │                │
                          │                │                ▼
                          │                │       ┌──────────────────┐
                          │                │       │  Interview       │
                          │                │       │  Scheduling &    │
                          │                │       │  Evaluation      │
                          │                │       └────────┬─────────┘
                          │                │                │
                          │                │       ┌────────┴────────┐
                          │                │       │                 │
                          │                │       ▼                 ▼
                          │                │  ┌─────────┐      ┌─────────┐
                          │                │  │  PASS   │      │  FAIL   │
                          │                │  └────┬────┘      └────┬────┘
                          │                │       │                │
                          ▼                │       ▼                │
                   ┌──────────────────┐    │ ┌─────────────────┐    │
                   │  Certificate     │◄───┼─┤  Certificate    │    │
                   │  Issuance        │    │ │  Issuance       │    │
                   └────────┬─────────┘    │ └────────┬────────┘    │
                            │              │          │             │
                            │              ▼          │             ▼
                            │       ┌──────────────┐  │      ┌──────────────┐
                            │       │ Re-apply     │  │      │ Re-apply     │
                            │       │ (after wait) │  │      │ (after wait) │
                            │       └──────────────┘  │      └──────────────┘
                            │                         │
                            └────────────┬────────────┘
                                         │
                                         ▼
                              ┌──────────────────┐
                              │  Public          │
                              │  Verification    │
                              └──────────────────┘


                    ┌─────────────────────────────────────────┐
                    │           COMPLIANCE LAYER              │
                    ├─────────────────────────────────────────┤
                    │  Audit Management ──► CAR Issuance      │
                    │         │                  │            │
                    │         ▼                  ▼            │
                    │  Compliance Review    Evidence Submit   │
                    │         │                  │            │
                    │         └────────┬─────────┘            │
                    │                  ▼                      │
                    │         JK Committee Decision           │
                    │                  │                      │
                    │         ┌────────┴────────┐             │
                    │         ▼                 ▼             │
                    │    Accreditation    Enforcement         │
                    │    Maintained       Action              │
                    └─────────────────────────────────────────┘


                    ┌─────────────────────────────────────────┐
                    │           SUPPORT SYSTEMS               │
                    ├─────────────────────────────────────────┤
                    │  ┌────────────┐    ┌────────────────┐   │
                    │  │ Audit Logs │    │ Notifications  │   │
                    │  │ (All       │    │ (All Users)    │   │
                    │  │ Modules)   │    │                │   │
                    │  └────────────┘    └────────────────┘   │
                    └─────────────────────────────────────────┘
```

---

## Auto-Progression After Approvals

The system automatically advances workflows when certain conditions are met:

| Trigger Event | Auto Action | Next Status |
|---------------|-------------|-------------|
| Application Approved | Payment gateway unlocked | Payment Pending |
| Payment Completed | Exam booking enabled | Exam Booking Available |
| Exam Session Booked | Hall ticket generated | Exam Scheduled |
| Exam Attended | Ready for grading | Pending Results |
| Exam Passed (Exam-Only) | Certificate eligibility set | Certificate Eligible |
| Exam Passed (Interview Required) | Interview eligibility set | Interview Eligible |
| Interview Scheduled | Booking created | Interview Scheduled |
| Interview Passed | Certificate eligibility set | Certificate Eligible |
| Certificate Issued | Verification enabled | Certified |
| FCC Documents Approved | Exam application created | Eligibility Approved |
| Institution Approved | Admin account activated | Accredited |
| Batch Approved | Payment unlocked | Payment Pending |
| Batch Payment Completed | Session booking enabled | Booking Available |

---

## Audit Trail & Compliance Checkpoints

### Audit Log Capture Points

Every significant action in the system is logged:

| Module | Actions Logged |
|--------|----------------|
| User Management | Login, logout, password changes, role assignments |
| Applications | Creation, submission, review, approval, rejection, amendments |
| Documents | Upload, download, verification, deletion |
| Payments | Initiation, completion, refunds |
| Exam Sessions | Creation, modifications, cancellations |
| Bookings | Creation, check-in, no-show marking |
| Results | Entry, modification, publication |
| Certificates | Issuance, status changes, downloads |
| Audits | Scheduling, checklist completion, report submission |
| CARs | Creation, evidence submission, closure |
| Enforcements | Actions taken, appeals, lifting |

### Audit Log Fields

Each audit entry contains:
- **Timestamp**: Exact date and time of action
- **User ID**: Who performed the action
- **User Email**: Email of the acting user
- **Action Type**: CREATE, UPDATE, DELETE, LOGIN, etc.
- **Module**: Which system module
- **Entity Type**: What kind of record
- **Entity ID**: Specific record affected
- **Old Value**: Previous state (for updates)
- **New Value**: New state (for updates)
- **IP Address**: Where the action originated
- **User Agent**: Browser/device information
- **Description**: Human-readable description

### Compliance Checkpoints

The system enforces compliance at these critical points:

1. **Application Submission**: All required documents must be uploaded
2. **Application Approval**: Staff must provide review notes
3. **Payment Processing**: Payment must complete before booking
4. **Exam Attendance**: Identity verification before check-in
5. **Result Publication**: Staff authorization required
6. **Certificate Issuance**: All prerequisites must be met
7. **Audit Completion**: All checklist items must be answered
8. **CAR Closure**: Evidence must be reviewed and approved

---

## Appendix

### A. Glossary

| Term | Definition |
|------|------------|
| **CAR** | Corrective Action Request - formal requirement to fix non-compliance |
| **Competency Class** | Level of gas work certification (Engineer, Supervisor, Fitter I/II/III) |
| **Docket Number** | Unique identifier for exam booking |
| **FCC** | Foreign Competency Conversion - process for foreign-qualified candidates |
| **Hall Ticket** | Official document allowing entry to examination venue |
| **JK Committee** | Decision-making committee for serious compliance matters |
| **Proctor** | Staff member supervising examination |
| **SSM** | Suruhanjaya Syarikat Malaysia - company registration authority |
| **ST** | Suruhanjaya Tenaga - Energy Commission of Malaysia |

### B. Status Definitions

#### Application Statuses
- **Draft**: Application started but not submitted
- **Submitted**: Application submitted for review
- **Under Review**: Staff is reviewing application
- **Amendment Required**: Changes needed from candidate
- **Approved**: Application approved, payment unlocked
- **Rejected**: Application denied
- **Payment Pending**: Awaiting payment
- **Payment Completed**: Payment received

#### Booking Statuses
- **Pending**: Booking created, awaiting confirmation
- **Confirmed**: Booking confirmed for session
- **Rescheduled**: Moved to different session
- **Cancelled**: Booking cancelled
- **Completed**: Exam attended
- **No Show**: Candidate did not attend

#### Certificate Statuses
- **Valid/Active**: Certificate is currently valid
- **Expired**: Past validity date
- **Suspended**: Temporarily invalid
- **Cancelled**: Permanently revoked

### C. Assumptions

1. All users have access to internet-enabled devices
2. Email addresses provided are valid and monitored
3. Payment gateway integration is available
4. Document storage has adequate capacity
5. System is available 24/7 with appropriate uptime SLA
6. Staff have been trained on system usage

### D. Screenshot Index

| Screenshot Reference | Description | Module |
|---------------------|-------------|--------|
| Registration Page | Account creation form | Module 1 |
| New Application Wizard | Multi-step application form | Module 1 |
| FCC Registration | Foreign candidate registration | Module 2 |
| Document Upload | File upload interface | Module 3 |
| Staff Applications Dashboard | Application review queue | Module 4 |
| Institution Registration | Training provider signup | Module 5 |
| Student Batch Management | Batch and student list | Module 5 |
| Question Bank | Question management interface | Module 6 |
| Exam Session Calendar | Session scheduling view | Module 7 |
| Payment Page | Fee breakdown and payment | Module 7 |
| Attendance Dashboard | Check-in management | Module 8 |
| Interview Evaluation | Scoring form | Module 9 |
| Results Table | Result listing with publish options | Module 10 |
| Certificate PDF | Sample certificate format | Module 11 |
| Verification Page | Public verification interface | Module 11 |
| Audit Checklist | On-site audit form | Module 12 |
| Notification Center | User notification inbox | Module 13 |

---

**Document End**

*This document is confidential and intended for authorized stakeholders only.*

*ST Energy Commission - Energy Commission of Malaysia*
