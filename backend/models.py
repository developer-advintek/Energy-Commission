"""
ST Energy Commission - Database Models
All Pydantic models for MongoDB collections
"""
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from enum import Enum
import uuid


def generate_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# ============ ENUMS ============

class RoleType(str, Enum):
    SUPER_ADMIN = "super_admin"
    ST_STAFF = "st_staff"
    CANDIDATE = "candidate"
    INSTITUTION_ADMIN = "institution_admin"  # For approved institution admins
    INTERVIEWER = "interviewer"
    AUDITOR = "auditor"


class ApplicationStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    AMENDMENT_REQUIRED = "amendment_required"
    APPROVED = "approved"
    REJECTED = "rejected"
    PAYMENT_PENDING = "payment_pending"
    PAYMENT_COMPLETED = "payment_completed"
    CANCELLED = "cancelled"


class BookingStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    RESCHEDULED = "rescheduled"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    NO_SHOW = "no_show"


class ExamResultStatus(str, Enum):
    PENDING = "pending"
    PASSED = "passed"
    FAILED = "failed"


class CertificateStatus(str, Enum):
    VALID = "valid"
    EXPIRED = "expired"
    SUSPENDED = "suspended"
    CANCELLED = "cancelled"


class CompetencyClass(str, Enum):
    GAS_ENGINEER = "gas_engineer"
    GAS_ENGINEER_SUPERVISOR = "gas_engineer_supervisor"
    GAS_FITTER_I = "gas_fitter_i"
    GAS_FITTER_II = "gas_fitter_ii"
    GAS_FITTER_III = "gas_fitter_iii"


class AccreditationStatus(str, Enum):
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUSPENDED = "suspended"
    EXPIRED = "expired"


class AuditStatus(str, Enum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class CARStatus(str, Enum):
    OPEN = "open"
    EVIDENCE_SUBMITTED = "evidence_submitted"
    ACKNOWLEDGED = "acknowledged"
    CLOSED = "closed"


class EnforcementActionType(str, Enum):
    SUSPENSION = "suspension"
    CANCELLATION = "cancellation"
    WARNING = "warning"


class AppealStatus(str, Enum):
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class NotificationType(str, Enum):
    EMAIL = "email"
    SMS = "sms"
    IN_APP = "in_app"


# ============ BASE MODELS ============

class BaseDocument(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)
    
    id: str = Field(default_factory=generate_uuid, alias="_id")
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


# ============ USER & AUTH MODELS ============

class User(BaseDocument):
    email: EmailStr
    password_hash: str
    first_name: str
    last_name: str
    phone: Optional[str] = None
    ic_passport: Optional[str] = None
    date_of_birth: Optional[str] = None
    sex: Optional[str] = None
    nationality: Optional[str] = None
    address: Optional[str] = None
    photo_url: Optional[str] = None
    mfa_enabled: bool = False
    mfa_secret: Optional[str] = None
    is_active: bool = True
    is_verified: bool = False
    failed_attempts: int = 0
    locked_until: Optional[datetime] = None
    last_login: Optional[datetime] = None
    role_ids: List[str] = []


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    phone: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str
    email: str
    first_name: str
    last_name: str
    phone: Optional[str] = None
    is_active: bool
    is_verified: bool
    mfa_enabled: bool
    role_ids: List[str] = []
    roles: List[Dict[str, Any]] = []


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
    requires_mfa: bool = False
    requires_role_selection: bool = False


class MFAVerify(BaseModel):
    user_id: str
    otp_code: str


# ============ ROLE & PERMISSION MODELS ============

class Permission(BaseModel):
    module_name: str  # e.g., "users", "exams", "certificates"
    resource_type: str  # e.g., "user", "exam_application"
    can_create: bool = False
    can_read: bool = False
    can_update: bool = False
    can_delete: bool = False
    can_approve: bool = False
    can_export: bool = False


class Role(BaseDocument):
    role_name: str
    role_type: RoleType
    description: Optional[str] = None
    permissions: List[Permission] = []
    requires_mfa: bool = False
    session_timeout_minutes: int = 30
    is_system_role: bool = False
    is_active: bool = True


class RoleCreate(BaseModel):
    role_name: str
    role_type: RoleType
    description: Optional[str] = None
    permissions: List[Permission] = []
    requires_mfa: bool = False
    session_timeout_minutes: int = 30
    is_active: bool = True


# ============ AUDIT LOG ============

class AuditLog(BaseDocument):
    user_id: str
    user_email: str
    action_type: str  # CREATE, READ, UPDATE, DELETE, LOGIN, LOGOUT, etc.
    module: str
    entity_type: str
    entity_id: Optional[str] = None
    old_value: Optional[Dict[str, Any]] = None
    new_value: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    description: Optional[str] = None


# ============ SESSION LOG ============

class SessionLog(BaseDocument):
    user_id: str
    login_time: datetime
    logout_time: Optional[datetime] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    mfa_verified: bool = False
    is_active: bool = True


# ============ CANDIDATE MODELS ============

class Candidate(BaseDocument):
    user_id: str
    competency_status: str = "none"  # none, pending, competent
    current_class: Optional[CompetencyClass] = None
    certificate_number: Optional[str] = None
    is_suspended: bool = False
    suspension_reason: Optional[str] = None
    
    # Employer details
    employer_name: Optional[str] = None
    employer_address: Optional[str] = None
    
    # Experience
    experience_details: List[Dict[str, Any]] = []
    
    # Documents
    documents: List[Dict[str, Any]] = []


# ============ EXAM MODELS ============

class ExamType(BaseDocument):
    name: str
    competency_class: CompetencyClass
    description: Optional[str] = None
    exam_fee: float
    registration_fee: float
    duration_minutes: int = 120
    passing_score: int = 60
    is_active: bool = True
    eligibility_requirements: Optional[str] = None


class ExamSession(BaseDocument):
    exam_type_id: str
    session_date: datetime
    start_time: str
    end_time: str
    venue: str
    capacity: int
    booked_count: int = 0
    status: str = "open"  # open, full, completed, cancelled
    proctor_id: Optional[str] = None


class WrittenExamApplication(BaseDocument):
    candidate_id: str
    exam_type_id: str
    application_number: str
    status: ApplicationStatus = ApplicationStatus.DRAFT
    
    # Applicant details snapshot
    applicant_details: Dict[str, Any] = {}
    employer_details: Dict[str, Any] = {}
    experience_details: List[Dict[str, Any]] = []
    documents: List[Dict[str, Any]] = []
    
    # Review
    reviewed_by: Optional[str] = None
    review_date: Optional[datetime] = None
    review_notes: Optional[str] = None
    amendment_notes: Optional[str] = None
    
    # Payment
    payment_status: str = "pending"
    payment_amount: Optional[float] = None
    payment_date: Optional[datetime] = None
    payment_reference: Optional[str] = None


class ExamBooking(BaseDocument):
    application_id: str
    exam_session_id: str
    candidate_id: str
    docket_number: str
    status: BookingStatus = BookingStatus.PENDING
    booking_date: datetime = Field(default_factory=utc_now)
    check_in_time: Optional[datetime] = None
    proctor_id: Optional[str] = None


class RescheduleRequest(BaseDocument):
    booking_id: str
    candidate_id: str
    reason: str
    supporting_doc_url: Optional[str] = None
    status: str = "pending"  # pending, approved, rejected
    new_session_id: Optional[str] = None
    reviewed_by: Optional[str] = None
    review_date: Optional[datetime] = None


class ExamResult(BaseDocument):
    booking_id: str
    candidate_id: str
    exam_type_id: str
    score: float
    passing_score: float
    passed: bool
    marked_by: Optional[str] = None
    marked_date: Optional[datetime] = None
    published_date: Optional[datetime] = None
    is_published: bool = False


# ============ QUESTION BANK MODELS ============

class QuestionBank(BaseDocument):
    exam_type_id: str
    version: str
    name: str
    is_active: bool = True
    created_by: str


class Question(BaseDocument):
    bank_id: str
    question_text: str
    question_type: str = "mcq"  # mcq, true_false
    options: List[Dict[str, Any]] = []  # [{id, text, is_correct}]
    correct_answer: str
    difficulty: str = "medium"  # easy, medium, hard
    category: Optional[str] = None
    marks: int = 1
    is_active: bool = True


class ExamPaper(BaseDocument):
    session_id: str
    paper_code: str
    question_ids: List[str] = []
    total_marks: int
    generated_by: str


# ============ INTERVIEW MODELS ============

class InterviewApplication(BaseDocument):
    candidate_id: str
    written_result_id: str
    status: ApplicationStatus = ApplicationStatus.DRAFT
    eligible_until: datetime
    interview_type: str = "standard"


class InterviewSession(BaseDocument):
    session_date: datetime
    start_time: str
    end_time: str
    venue: str
    capacity: int = 10
    booked_count: int = 0
    status: str = "open"


class InterviewBooking(BaseDocument):
    interview_app_id: str
    interview_session_id: str
    candidate_id: str
    status: BookingStatus = BookingStatus.PENDING


class InterviewPanel(BaseDocument):
    interview_session_id: str
    interviewer_id: str
    role: str = "member"  # lead, member
    assigned_by: str


class InterviewEvaluation(BaseDocument):
    booking_id: str
    interviewer_id: str
    candidate_id: str
    criteria_scores: List[Dict[str, Any]] = []  # [{criteria, score, max_score}]
    total_score: float
    outcome: str = "pending"  # pending, pass, fail
    comments: Optional[str] = None
    evaluation_date: datetime = Field(default_factory=utc_now)


# ============ FOREIGN COMPETENCY CONVERSION (FCC) MODELS ============

class FCCApplicationStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    DOCUMENT_REVIEW = "document_review"
    EXAM_SCHEDULED = "exam_scheduled"
    EXAM_COMPLETED = "exam_completed"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    INTERVIEW_COMPLETED = "interview_completed"
    FINAL_REVIEW = "final_review"
    APPROVED = "approved"
    FAILED = "failed"
    ARCHIVED = "archived"


class FCCFailureStage(str, Enum):
    WRITTEN_EXAM = "written_exam"
    INTERVIEW = "interview"
    FINAL_EVALUATION = "final_evaluation"
    DOCUMENT_VERIFICATION = "document_verification"


class FCCApplication(BaseDocument):
    application_number: str
    candidate_id: str
    user_id: str
    
    # Foreign qualification details
    foreign_country: str
    foreign_qualification: str
    foreign_institution: str
    qualification_date: str
    years_of_experience: int
    
    # Target competency
    target_competency_class: str
    
    # Status and workflow
    status: FCCApplicationStatus = FCCApplicationStatus.DRAFT
    current_stage: str = "application"
    is_locked: bool = False
    
    # Failure handling
    failure_stage: Optional[str] = None
    failure_reason: Optional[str] = None
    failure_date: Optional[str] = None
    failure_decided_by: Optional[str] = None
    
    # Exam & Interview references
    written_exam_result_id: Optional[str] = None
    interview_evaluation_id: Optional[str] = None
    final_evaluation_id: Optional[str] = None
    
    # Reapplication
    previous_application_id: Optional[str] = None
    reapplication_eligible_date: Optional[str] = None
    
    # Timestamps
    submitted_at: Optional[str] = None
    reviewed_at: Optional[str] = None
    completed_at: Optional[str] = None


class FCCFinalEvaluation(BaseDocument):
    fcc_application_id: str
    evaluator_id: str
    
    # Evaluation scores
    document_verification_score: int = 0
    qualification_equivalency_score: int = 0
    experience_assessment_score: int = 0
    exam_performance_score: int = 0
    interview_performance_score: int = 0
    total_score: int = 0
    
    # Decision
    outcome: str = "pending"  # pending, approved, failed
    decision_reason: str = ""
    recommendations: Optional[str] = None
    
    # Approval details
    approved_competency_class: Optional[str] = None
    conditions: Optional[List[str]] = None
    
    evaluation_date: datetime = Field(default_factory=utc_now)


class FCCFailureLog(BaseDocument):
    fcc_application_id: str
    application_number: str
    candidate_id: str
    
    failure_stage: str
    failure_reason: str
    failure_details: Optional[str] = None
    
    decided_by: str
    decision_authority: str  # Role of the decision maker
    decision_timestamp: datetime = Field(default_factory=utc_now)
    
    # Notification tracking
    email_notification_sent: bool = False
    email_sent_at: Optional[str] = None
    portal_notification_sent: bool = False
    portal_sent_at: Optional[str] = None
    sms_notification_sent: bool = False
    sms_sent_at: Optional[str] = None
    
    # Reapplication info
    cooling_off_days: int = 90
    reapplication_eligible_date: str
    
    # Immutable hash for compliance
    record_hash: Optional[str] = None


# ============ CERTIFICATE MODELS ============

class DigitalCertificate(BaseDocument):
    candidate_id: str
    certificate_number: str
    certificate_type: str  # competency, accreditation
    competency_class: Optional[CompetencyClass] = None
    holder_name: str
    issue_date: datetime
    expiry_date: datetime
    status: CertificateStatus = CertificateStatus.VALID
    qr_code_data: str
    qr_code_url: Optional[str] = None
    pdf_url: Optional[str] = None
    
    # For verification
    verification_url: str


# ============ INSTITUTION MODELS ============

class Institution(BaseDocument):
    user_id: str  # Admin user for this institution
    name: str
    registration_number: str
    address: str
    phone: str
    email: EmailStr
    website: Optional[str] = None
    contact_person: str
    accreditation_status: AccreditationStatus = AccreditationStatus.PENDING
    is_active: bool = True


class Course(BaseDocument):
    name: str
    code: str
    description: Optional[str] = None
    duration_hours: int
    competency_class: CompetencyClass
    is_active: bool = True


class AccreditationApplication(BaseDocument):
    institution_id: str
    course_id: str
    status: AccreditationStatus = AccreditationStatus.PENDING
    application_number: str
    documents: List[Dict[str, Any]] = []
    reviewed_by: Optional[str] = None
    review_date: Optional[datetime] = None
    review_notes: Optional[str] = None
    approved_date: Optional[datetime] = None
    
    # Payment
    payment_status: str = "pending"
    payment_amount: Optional[float] = None
    payment_date: Optional[datetime] = None
    payment_reference: Optional[str] = None


class AccreditationCertificate(BaseDocument):
    institution_id: str
    course_id: str
    certificate_number: str
    issue_date: datetime
    expiry_date: datetime
    status: CertificateStatus = CertificateStatus.VALID
    qr_code_data: str
    qr_code_url: Optional[str] = None


class StudentBatch(BaseDocument):
    institution_id: str
    exam_type_id: str  # Links to exam type for batch candidates
    batch_name: str
    batch_number: Optional[str] = None  # Auto-generated batch reference
    student_count: int = 0
    status: str = "draft"  # draft, submitted, under_review, approved, rejected, amendment_required
    submitted_at: Optional[datetime] = None
    reviewed_by: Optional[str] = None
    review_date: Optional[datetime] = None
    review_notes: Optional[str] = None
    amendment_notes: Optional[str] = None
    
    # Payment tracking
    payment_status: str = "pending"  # pending, completed
    payment_amount: Optional[float] = None
    payment_date: Optional[datetime] = None
    payment_reference: Optional[str] = None


class BatchStudent(BaseDocument):
    """Individual student in a batch - creates application automatically"""
    batch_id: str
    institution_id: str
    name: str
    email: EmailStr
    ic_number: str
    phone: Optional[str] = None
    
    # Auto-generated application reference
    application_id: Optional[str] = None
    candidate_id: Optional[str] = None
    user_id: Optional[str] = None
    
    # Status tracking
    status: str = "pending"  # pending, user_created, application_created, error
    error_message: Optional[str] = None
    certificate_issued: bool = False
    certificate_id: Optional[str] = None


# ============ AUDIT MODELS ============

class AuditSchedule(BaseDocument):
    institution_id: str
    auditor_id: str
    scheduled_date: datetime
    scheduled_time: str
    audit_type: str = "routine"  # routine, follow_up, special
    status: AuditStatus = AuditStatus.SCHEDULED
    notification_sent: bool = False


class AuditReport(BaseDocument):
    audit_schedule_id: str
    institution_id: str
    auditor_id: str
    compliance_status: str = "pending"  # compliant, non_compliant, partial
    findings: List[Dict[str, Any]] = []
    recommendations: Optional[str] = None
    overall_score: Optional[float] = None
    jk_decision: Optional[str] = None
    jk_decision_date: Optional[datetime] = None


class CorrectiveActionRequest(BaseDocument):
    audit_report_id: str
    institution_id: str
    non_compliance_description: str
    severity: str = "medium"  # low, medium, high, critical
    issue_date: datetime = Field(default_factory=utc_now)
    due_date: datetime
    status: CARStatus = CARStatus.OPEN


class CAREvidence(BaseDocument):
    car_id: str
    description: str
    document_url: str
    submitted_by: str
    submitted_date: datetime = Field(default_factory=utc_now)
    acknowledged_by: Optional[str] = None
    acknowledged_date: Optional[datetime] = None


# ============ ENFORCEMENT MODELS ============

class Enforcement(BaseDocument):
    entity_type: str  # candidate, institution
    entity_id: str
    action_type: EnforcementActionType
    reason: str
    evidence_docs: List[str] = []
    action_date: datetime = Field(default_factory=utc_now)
    actioned_by: str
    effective_date: datetime
    end_date: Optional[datetime] = None
    status: str = "active"  # active, lifted, appealed


class Appeal(BaseDocument):
    enforcement_id: str
    appellant_id: str
    appellant_type: str  # candidate, institution
    reason: str
    supporting_docs: List[str] = []
    status: AppealStatus = AppealStatus.SUBMITTED
    reviewed_by: Optional[str] = None
    review_date: Optional[datetime] = None
    decision: Optional[str] = None
    decision_notes: Optional[str] = None


# ============ FOREIGN CONVERSION ============

class ForeignConversion(BaseDocument):
    candidate_id: str
    credential_type: str
    credential_number: str
    issuing_country: str
    issuing_body: str
    issue_date: datetime
    documents: List[Dict[str, Any]] = []
    status: ApplicationStatus = ApplicationStatus.SUBMITTED
    approved: bool = False
    reviewed_by: Optional[str] = None
    review_date: Optional[datetime] = None
    review_notes: Optional[str] = None


# ============ NOTIFICATION ============

class Notification(BaseDocument):
    user_id: str
    notification_type: NotificationType
    subject: str
    message: str
    sent_at: Optional[datetime] = None
    is_read: bool = False
    read_at: Optional[datetime] = None
    delivery_method: str = "in_app"
    delivery_status: str = "pending"  # pending, sent, failed
    metadata: Dict[str, Any] = {}


# ============ STAFF & INTERVIEWER ============

class Staff(BaseDocument):
    user_id: str
    employee_id: str
    department: Optional[str] = None
    designation: str
    join_date: datetime
    is_active: bool = True


class Interviewer(BaseDocument):
    user_id: str
    specialization: Optional[str] = None
    certification_level: Optional[str] = None
    max_interviews_per_day: int = 5
    is_active: bool = True


class Auditor(BaseDocument):
    user_id: str
    auditor_id: str
    specialization: Optional[str] = None
    certification: Optional[str] = None
    is_active: bool = True
