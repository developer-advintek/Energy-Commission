"""
ST Energy Commission - Main Server
Examination & Competency Certification Management System
"""
from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Query, UploadFile, File, Form
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import random
import string
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr, ConfigDict, validator
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta

from models import (
    User, UserCreate, UserLogin, UserResponse, TokenResponse, MFAVerify,
    Role, RoleCreate, RoleType, Permission,
    AuditLog, SessionLog,
    Candidate, ExamType, ExamSession, WrittenExamApplication, ExamBooking,
    RescheduleRequest, ExamResult, QuestionBank, Question, ExamPaper,
    InterviewApplication, InterviewSession, InterviewBooking, InterviewPanel, InterviewEvaluation,
    DigitalCertificate, CertificateStatus, CompetencyClass,
    Institution, Course, AccreditationApplication, AccreditationCertificate,
    StudentBatch, BatchStudent,
    AuditSchedule, AuditReport, CorrectiveActionRequest, CAREvidence,
    Enforcement, Appeal, EnforcementActionType, AppealStatus,
    ForeignConversion, Notification, NotificationType,
    Staff, Interviewer, Auditor,
    ApplicationStatus, BookingStatus, AccreditationStatus, AuditStatus, CARStatus
)
from auth import (
    hash_password, verify_password, create_access_token, decode_token,
    generate_mfa_secret, get_totp_uri, verify_mfa_code,
    get_current_user, check_permission, require_role, get_client_ip, get_user_agent
)
from utils import (
    generate_uuid, generate_application_number, generate_docket_number,
    generate_certificate_number, generate_qr_code, calculate_expiry_date,
    get_exam_fee, serialize_datetime
)
from fastapi.responses import StreamingResponse
from io import BytesIO
import io
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
import qrcode


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI(
    title="ST Energy Commission - Exam & Certification System",
    description="Suruhanjaya Tenaga Examination & Competency Certification Management System",
    version="1.0.0"
)

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============ HELPER FUNCTIONS ============

async def log_audit(
    user_id: str,
    user_email: str,
    action_type: str,
    module: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    old_value: Optional[Dict] = None,
    new_value: Optional[Dict] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    description: Optional[str] = None
):
    """Log an audit entry"""
    audit = {
        "id": generate_uuid(),
        "user_id": user_id,
        "user_email": user_email,
        "action_type": action_type,
        "module": module,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "old_value": old_value,
        "new_value": new_value,
        "ip_address": ip_address,
        "user_agent": user_agent,
        "description": description,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.audit_logs.insert_one(audit)


async def create_notification(
    user_id: str,
    subject: str,
    message: str,
    notification_type: str = "in_app",
    metadata: Dict = None,
    event_type: str = None,
    reference_type: str = None,
    reference_id: str = None
):
    """Create a notification for a specific user with delivery logging"""
    now = datetime.now(timezone.utc).isoformat()
    notification_id = generate_uuid()
    
    notification = {
        "id": notification_id,
        "user_id": user_id,
        "notification_type": notification_type,
        "subject": subject,
        "message": message,
        "event_type": event_type,
        "reference_type": reference_type,
        "reference_id": reference_id,
        "sent_at": now,
        "is_read": False,
        "delivery_method": notification_type,
        "delivery_status": "sent",
        "metadata": metadata or {},
        "created_at": now,
        "updated_at": now
    }
    await db.notifications.insert_one(notification)
    
    # Log notification delivery
    delivery_log = {
        "id": generate_uuid(),
        "notification_id": notification_id,
        "user_id": user_id,
        "subject": subject,
        "event_type": event_type,
        "delivery_method": notification_type,
        "delivery_status": "delivered",
        "attempted_at": now,
        "delivered_at": now,
        "failure_reason": None,
        "metadata": {
            "reference_type": reference_type,
            "reference_id": reference_id
        },
        "created_at": now
    }
    await db.notification_logs.insert_one(delivery_log)
    
    return notification_id


async def send_institution_notification(
    institution_id: str,
    subject: str,
    message: str,
    event_type: str,
    reference_type: str = None,
    reference_id: str = None,
    send_email: bool = True
):
    """Send notification to institution admin with logging"""
    institution = await db.institutions.find_one({"id": institution_id}, {"_id": 0})
    if not institution or not institution.get("user_id"):
        # Log failed delivery
        await db.notification_logs.insert_one({
            "id": generate_uuid(),
            "notification_id": None,
            "user_id": None,
            "institution_id": institution_id,
            "subject": subject,
            "event_type": event_type,
            "delivery_method": "portal",
            "delivery_status": "failed",
            "attempted_at": datetime.now(timezone.utc).isoformat(),
            "failure_reason": "Institution or admin user not found",
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        return None
    
    # Send portal notification
    notification_id = await create_notification(
        user_id=institution["user_id"],
        subject=subject,
        message=message,
        notification_type="in_app",
        event_type=event_type,
        reference_type=reference_type,
        reference_id=reference_id,
        metadata={"institution_id": institution_id, "institution_name": institution.get("name")}
    )
    
    # Log email notification (mocked)
    if send_email:
        user = await db.users.find_one({"id": institution["user_id"]}, {"_id": 0, "email": 1})
        await db.notification_logs.insert_one({
            "id": generate_uuid(),
            "notification_id": notification_id,
            "user_id": institution["user_id"],
            "institution_id": institution_id,
            "subject": subject,
            "event_type": event_type,
            "delivery_method": "email",
            "delivery_status": "sent",  # MOCKED - In production, track actual delivery
            "recipient_email": user.get("email") if user else None,
            "attempted_at": datetime.now(timezone.utc).isoformat(),
            "delivered_at": datetime.now(timezone.utc).isoformat(),
            "failure_reason": None,
            "created_at": datetime.now(timezone.utc).isoformat()
        })
    
    return notification_id


async def notify_users_by_role(
    role_types: list,
    subject: str,
    message: str,
    notification_type: str = "in_app",
    metadata: Dict = None
):
    """Create notifications for all users with specific roles"""
    # Get all roles matching the role types
    roles = await db.roles.find({"role_type": {"$in": role_types}}, {"_id": 0, "id": 1}).to_list(100)
    role_ids = [r["id"] for r in roles]
    
    if not role_ids:
        return
    
    # Get all users who have any of these role_ids in their role_ids array
    users = await db.users.find(
        {"role_ids": {"$in": role_ids}, "is_active": True},
        {"_id": 0, "id": 1}
    ).to_list(1000)
    
    # Create notification for each user
    for user in users:
        await create_notification(
            user_id=user["id"],
            subject=subject,
            message=message,
            notification_type=notification_type,
            metadata=metadata
        )


async def get_user_with_roles(user_id: str) -> Optional[Dict]:
    """Get user with their roles and permissions"""
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        return None
    
    roles = []
    permissions = []
    requires_mfa = False
    session_timeout = 30
    
    for role_id in user.get("role_ids", []):
        role = await db.roles.find_one({"id": role_id}, {"_id": 0})
        if role:
            roles.append(role)
            permissions.extend(role.get("permissions", []))
            if role.get("requires_mfa"):
                requires_mfa = True
            session_timeout = min(session_timeout, role.get("session_timeout_minutes", 30))
    
    user["roles"] = roles
    user["permissions"] = permissions
    user["requires_mfa"] = requires_mfa
    user["session_timeout"] = session_timeout
    
    return user


# ============ HEALTH CHECK ============

@api_router.get("/")
async def root():
    return {"message": "ST Energy Commission API", "status": "operational"}


@api_router.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}


# ============ AUTH ENDPOINTS ============

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate, request: Request):
    """Register a new user (candidate by default)"""
    # Check if email exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Get or create default candidate role
    candidate_role = await db.roles.find_one({"role_type": "candidate"})
    if not candidate_role:
        # Create default candidate role
        candidate_role = {
            "id": generate_uuid(),
            "role_name": "Candidate",
            "role_type": "candidate",
            "description": "Default role for examination candidates",
            "permissions": [
                {"module_name": "exams", "resource_type": "application", "can_create": True, "can_read": True, "can_update": True, "can_delete": False, "can_approve": False, "can_export": True},
                {"module_name": "certificates", "resource_type": "certificate", "can_create": False, "can_read": True, "can_update": False, "can_delete": False, "can_approve": False, "can_export": True},
                {"module_name": "profile", "resource_type": "user", "can_create": False, "can_read": True, "can_update": True, "can_delete": False, "can_approve": False, "can_export": False},
            ],
            "requires_mfa": False,
            "session_timeout_minutes": 30,
            "is_system_role": True,
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.roles.insert_one(candidate_role)
    
    # Create user
    user_id = generate_uuid()
    user = {
        "id": user_id,
        "email": user_data.email,
        "password_hash": hash_password(user_data.password),
        "first_name": user_data.first_name,
        "last_name": user_data.last_name,
        "phone": user_data.phone,
        "mfa_enabled": False,
        "is_active": True,
        "is_verified": False,
        "failed_attempts": 0,
        "role_ids": [candidate_role["id"]],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user)
    
    # Create candidate profile
    candidate = {
        "id": generate_uuid(),
        "user_id": user_id,
        "competency_status": "none",
        "is_suspended": False,
        "experience_details": [],
        "documents": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.candidates.insert_one(candidate)
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=user_data.email,
        action_type="CREATE",
        module="auth",
        entity_type="user",
        entity_id=user_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description="User registration"
    )
    
    # Create access token
    token_data = {
        "sub": user_id,
        "email": user_data.email,
        "role_ids": [candidate_role["id"]],
        "permissions": candidate_role.get("permissions", [])
    }
    access_token = create_access_token(token_data)
    
    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=user_id,
            email=user_data.email,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            phone=user_data.phone,
            is_active=True,
            is_verified=False,
            mfa_enabled=False,
            role_ids=[candidate_role["id"]],
            roles=[{"id": candidate_role["id"], "role_name": candidate_role["role_name"], "role_type": candidate_role["role_type"]}]
        ),
        requires_mfa=False
    )


@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin, request: Request):
    """Login with email and password"""
    user = await db.users.find_one({"email": credentials.email}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Check if account is locked
    if user.get("locked_until"):
        locked_until = datetime.fromisoformat(user["locked_until"])
        if datetime.now(timezone.utc) < locked_until:
            raise HTTPException(status_code=401, detail="Account is locked. Try again later.")
    
    # Verify password
    if not verify_password(credentials.password, user["password_hash"]):
        # Increment failed attempts
        failed_attempts = user.get("failed_attempts", 0) + 1
        update_data = {"failed_attempts": failed_attempts}
        
        # Lock after 5 failed attempts for 15 minutes
        if failed_attempts >= 5:
            update_data["locked_until"] = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
        
        await db.users.update_one({"id": user["id"]}, {"$set": update_data})
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Reset failed attempts on successful login
    await db.users.update_one(
        {"id": user["id"]},
        {"$set": {
            "failed_attempts": 0,
            "locked_until": None,
            "last_login": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Get user with roles
    user_with_roles = await get_user_with_roles(user["id"])
    
    # Check if MFA is required
    requires_mfa = user_with_roles.get("requires_mfa", False) and user.get("mfa_enabled", False)
    
    if requires_mfa:
        # Return partial token for MFA verification
        mfa_token = create_access_token(
            {"sub": user["id"], "mfa_pending": True},
            expires_delta=timedelta(minutes=5)
        )
        return TokenResponse(
            access_token=mfa_token,
            user=UserResponse(
                id=user["id"],
                email=user["email"],
                first_name=user["first_name"],
                last_name=user["last_name"],
                phone=user.get("phone"),
                is_active=user["is_active"],
                is_verified=user.get("is_verified", False),
                mfa_enabled=user.get("mfa_enabled", False),
                role_ids=user.get("role_ids", []),
                roles=[{"id": r["id"], "role_name": r["role_name"], "role_type": r["role_type"]} for r in user_with_roles.get("roles", [])]
            ),
            requires_mfa=True
        )
    
    # Create session log
    session = {
        "id": generate_uuid(),
        "user_id": user["id"],
        "login_time": datetime.now(timezone.utc).isoformat(),
        "ip_address": get_client_ip(request),
        "user_agent": get_user_agent(request),
        "mfa_verified": False,
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.session_logs.insert_one(session)
    
    # Log audit
    await log_audit(
        user_id=user["id"],
        user_email=user["email"],
        action_type="LOGIN",
        module="auth",
        entity_type="session",
        entity_id=session["id"],
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description="User login"
    )
    
    # Create full access token
    token_data = {
        "sub": user["id"],
        "email": user["email"],
        "role_ids": user.get("role_ids", []),
        "permissions": user_with_roles.get("permissions", []),
        "session_id": session["id"]
    }
    
    # For single-role users, automatically set the active_role
    roles = user_with_roles.get("roles", [])
    requires_role_selection = len(roles) > 1
    if len(roles) == 1:
        token_data["active_role"] = roles[0].get("role_type")
    
    # Set expiration based on role
    session_timeout = user_with_roles.get("session_timeout", 30)
    access_token = create_access_token(token_data, expires_delta=timedelta(minutes=session_timeout))
    
    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=user["id"],
            email=user["email"],
            first_name=user["first_name"],
            last_name=user["last_name"],
            phone=user.get("phone"),
            is_active=user["is_active"],
            is_verified=user.get("is_verified", False),
            mfa_enabled=user.get("mfa_enabled", False),
            role_ids=user.get("role_ids", []),
            roles=[{"id": r["id"], "role_name": r["role_name"], "role_type": r["role_type"]} for r in roles]
        ),
        requires_mfa=False,
        requires_role_selection=requires_role_selection
    )


@api_router.post("/auth/verify-mfa")
async def verify_mfa(mfa_data: MFAVerify, request: Request):
    """Verify MFA code after login"""
    user = await db.users.find_one({"id": mfa_data.user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if not user.get("mfa_secret"):
        raise HTTPException(status_code=400, detail="MFA not configured")
    
    if not verify_mfa_code(user["mfa_secret"], mfa_data.otp_code):
        raise HTTPException(status_code=401, detail="Invalid MFA code")
    
    # Get user with roles
    user_with_roles = await get_user_with_roles(user["id"])
    
    # Create session log
    session = {
        "id": generate_uuid(),
        "user_id": user["id"],
        "login_time": datetime.now(timezone.utc).isoformat(),
        "ip_address": get_client_ip(request),
        "user_agent": get_user_agent(request),
        "mfa_verified": True,
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.session_logs.insert_one(session)
    
    # Log audit
    await log_audit(
        user_id=user["id"],
        user_email=user["email"],
        action_type="MFA_VERIFY",
        module="auth",
        entity_type="session",
        entity_id=session["id"],
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description="MFA verification successful"
    )
    
    # Create full access token
    token_data = {
        "sub": user["id"],
        "email": user["email"],
        "role_ids": user.get("role_ids", []),
        "permissions": user_with_roles.get("permissions", []),
        "session_id": session["id"],
        "mfa_verified": True
    }
    
    session_timeout = user_with_roles.get("session_timeout", 30)
    access_token = create_access_token(token_data, expires_delta=timedelta(minutes=session_timeout))
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": UserResponse(
            id=user["id"],
            email=user["email"],
            first_name=user["first_name"],
            last_name=user["last_name"],
            phone=user.get("phone"),
            is_active=user["is_active"],
            is_verified=user.get("is_verified", False),
            mfa_enabled=user.get("mfa_enabled", False),
            role_ids=user.get("role_ids", []),
            roles=[{"id": r["id"], "role_name": r["role_name"], "role_type": r["role_type"]} for r in user_with_roles.get("roles", [])]
        ).model_dump()
    }


@api_router.post("/auth/setup-mfa")
async def setup_mfa(current_user: Dict = Depends(get_current_user)):
    """Setup MFA for the current user"""
    user_id = current_user.get("sub")
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Generate MFA secret
    secret = generate_mfa_secret()
    totp_uri = get_totp_uri(secret, user["email"])
    
    # Store secret (not enabled yet)
    await db.users.update_one(
        {"id": user_id},
        {"$set": {"mfa_secret": secret, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {
        "secret": secret,
        "totp_uri": totp_uri,
        "qr_code": generate_qr_code(totp_uri)
    }


@api_router.post("/auth/enable-mfa")
async def enable_mfa(otp_code: str, current_user: Dict = Depends(get_current_user)):
    """Enable MFA after verifying the code"""
    user_id = current_user.get("sub")
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if not user.get("mfa_secret"):
        raise HTTPException(status_code=400, detail="MFA not configured. Call setup-mfa first.")
    
    if not verify_mfa_code(user["mfa_secret"], otp_code):
        raise HTTPException(status_code=401, detail="Invalid MFA code")
    
    await db.users.update_one(
        {"id": user_id},
        {"$set": {"mfa_enabled": True, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "MFA enabled successfully"}


class SetActiveRoleRequest(BaseModel):
    role_type: str


@api_router.post("/auth/set-active-role")
async def set_active_role(
    role_data: SetActiveRoleRequest,
    request: Request,
    current_user: Dict = Depends(get_current_user)
):
    """Set the active role for the current session and return new token"""
    user_id = current_user.get("sub")
    requested_role = role_data.role_type
    
    # Get user with roles
    user_with_roles = await get_user_with_roles(user_id)
    if not user_with_roles:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Verify user has the requested role
    user_role_types = [r.get("role_type") for r in user_with_roles.get("roles", [])]
    if requested_role not in user_role_types:
        raise HTTPException(status_code=403, detail="You do not have access to this role")
    
    # Create session log with active role
    session = {
        "id": generate_uuid(),
        "user_id": user_id,
        "active_role": requested_role,
        "login_time": datetime.now(timezone.utc).isoformat(),
        "ip_address": get_client_ip(request),
        "user_agent": get_user_agent(request),
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.session_logs.insert_one(session)
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=user_with_roles.get("email"),
        action_type="ROLE_SELECT",
        module="auth",
        entity_type="session",
        entity_id=session["id"],
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"User selected role: {requested_role}"
    )
    
    # Create new token with active_role embedded
    session_timeout = user_with_roles.get("session_timeout", 30)
    token_data = {
        "sub": user_id,
        "email": user_with_roles.get("email"),
        "role_ids": user_with_roles.get("role_ids", []),
        "active_role": requested_role,
        "permissions": user_with_roles.get("permissions", []),
        "session_id": session["id"]
    }
    access_token = create_access_token(token_data, expires_delta=timedelta(minutes=session_timeout))
    
    # Remove sensitive fields from response
    user_with_roles.pop("password_hash", None)
    user_with_roles.pop("mfa_secret", None)
    user_with_roles["active_role"] = requested_role
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_with_roles,
        "active_role": requested_role
    }


@api_router.get("/auth/me")
async def get_me(current_user: Dict = Depends(get_current_user)):
    """Get current user profile"""
    user_id = current_user.get("sub")
    user_with_roles = await get_user_with_roles(user_id)
    if not user_with_roles:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Remove sensitive fields
    user_with_roles.pop("password_hash", None)
    user_with_roles.pop("mfa_secret", None)
    
    # Include active_role from token if present
    active_role = current_user.get("active_role")
    if active_role:
        user_with_roles["active_role"] = active_role
    
    # Get role-specific IDs
    system_ids = {"user_id": user_id}
    
    # Include registration_type from user record
    if user_with_roles.get("registration_type"):
        system_ids["registration_type"] = user_with_roles["registration_type"]
    
    # Check for candidate profile
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0, "id": 1, "registration_type": 1})
    if candidate:
        system_ids["candidate_id"] = candidate["id"]
        # Also check candidate's registration_type
        if candidate.get("registration_type"):
            system_ids["registration_type"] = candidate["registration_type"]
    
    # Check for staff profile
    staff = await db.staff.find_one({"user_id": user_id}, {"_id": 0, "id": 1, "employee_id": 1})
    if staff:
        system_ids["staff_id"] = staff["id"]
        system_ids["employee_id"] = staff.get("employee_id")
    
    # Check for interviewer profile
    interviewer = await db.interviewers.find_one({"user_id": user_id}, {"_id": 0, "id": 1})
    if interviewer:
        system_ids["interviewer_id"] = interviewer["id"]
    
    # Check for auditor profile
    auditor = await db.auditors.find_one({"user_id": user_id}, {"_id": 0, "id": 1, "auditor_id": 1})
    if auditor:
        system_ids["auditor_id"] = auditor["id"]
        system_ids["auditor_number"] = auditor.get("auditor_id")
    
    # Check for institution admin
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0, "id": 1})
    if institution:
        system_ids["institution_id"] = institution["id"]
    
    user_with_roles["system_ids"] = system_ids
    
    # Add registration_type at top level for easy access
    user_with_roles["registration_type"] = system_ids.get("registration_type", "normal")
    
    return user_with_roles


class ProfileUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    date_of_birth: Optional[str] = None
    nationality: Optional[str] = None


@api_router.put("/auth/profile")
async def update_profile(
    profile_data: ProfileUpdate,
    request: Request,
    current_user: Dict = Depends(get_current_user)
):
    """Update current user profile"""
    user_id = current_user.get("sub")
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Build update data (only non-None fields)
    update_data = {}
    if profile_data.first_name is not None:
        update_data["first_name"] = profile_data.first_name
    if profile_data.last_name is not None:
        update_data["last_name"] = profile_data.last_name
    if profile_data.phone is not None:
        update_data["phone"] = profile_data.phone
    if profile_data.address is not None:
        update_data["address"] = profile_data.address
    if profile_data.date_of_birth is not None:
        update_data["date_of_birth"] = profile_data.date_of_birth
    if profile_data.nationality is not None:
        update_data["nationality"] = profile_data.nationality
    
    if not update_data:
        return {"message": "No changes to update"}
    
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.users.update_one({"id": user_id}, {"$set": update_data})
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=user.get("email"),
        action_type="UPDATE",
        module="profile",
        entity_type="user",
        entity_id=user_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description="Profile updated"
    )
    
    return {"message": "Profile updated successfully"}


# ============ USER MANAGEMENT (Admin) ============

@api_router.get("/admin/users")
async def list_users(
    skip: int = 0,
    limit: int = 20,
    role_type: Optional[str] = None,
    search: Optional[str] = None,
    current_user: Dict = Depends(require_role(['super_admin']))
):
    """List all users (admin only)"""
    query = {}
    if role_type:
        # Get role IDs for this type
        roles = await db.roles.find({"role_type": role_type}, {"_id": 0, "id": 1}).to_list(100)
        role_ids = [r["id"] for r in roles]
        query["role_ids"] = {"$in": role_ids}
    
    if search:
        query["$or"] = [
            {"email": {"$regex": search, "$options": "i"}},
            {"first_name": {"$regex": search, "$options": "i"}},
            {"last_name": {"$regex": search, "$options": "i"}}
        ]
    
    total = await db.users.count_documents(query)
    users = await db.users.find(query, {"_id": 0, "password_hash": 0, "mfa_secret": 0}).skip(skip).limit(limit).to_list(limit)
    
    # Enrich with role info
    for user in users:
        roles = []
        for role_id in user.get("role_ids", []):
            role = await db.roles.find_one({"id": role_id}, {"_id": 0, "id": 1, "role_name": 1, "role_type": 1})
            if role:
                roles.append(role)
        user["roles"] = roles
    
    return {"users": users, "total": total, "skip": skip, "limit": limit}


class AdminUserCreate(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    phone: Optional[str] = None
    role_type: str


@api_router.post("/admin/users")
async def create_user(
    user_data: AdminUserCreate,
    request: Request,
    current_user: Dict = Depends(require_role(['super_admin']))
):
    """Create a new user with specific role (admin only)"""
    role_type = user_data.role_type
    # Check if email exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Get role
    role = await db.roles.find_one({"role_type": role_type})
    if not role:
        raise HTTPException(status_code=400, detail=f"Role type '{role_type}' not found")
    
    # Create user
    user_id = generate_uuid()
    user = {
        "id": user_id,
        "email": user_data.email,
        "password_hash": hash_password(user_data.password),
        "first_name": user_data.first_name,
        "last_name": user_data.last_name,
        "phone": user_data.phone,
        "mfa_enabled": False,
        "is_active": True,
        "is_verified": True,  # Admin-created users are verified
        "failed_attempts": 0,
        "role_ids": [role["id"]],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user)
    
    # Create role-specific profile
    if role_type == "candidate":
        await db.candidates.insert_one({
            "id": generate_uuid(),
            "user_id": user_id,
            "competency_status": "none",
            "is_suspended": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        })
    elif role_type == "st_staff":
        await db.staff.insert_one({
            "id": generate_uuid(),
            "user_id": user_id,
            "employee_id": generate_uuid()[:8].upper(),
            "designation": "Staff",
            "join_date": datetime.now(timezone.utc).isoformat(),
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        })
    elif role_type == "interviewer":
        await db.interviewers.insert_one({
            "id": generate_uuid(),
            "user_id": user_id,
            "max_interviews_per_day": 5,
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        })
    elif role_type == "auditor":
        await db.auditors.insert_one({
            "id": generate_uuid(),
            "user_id": user_id,
            "auditor_id": generate_uuid()[:8].upper(),
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        })
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="admin",
        entity_type="user",
        entity_id=user_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Admin created user with role {role_type}"
    )
    
    return {"id": user_id, "message": "User created successfully"}


@api_router.put("/admin/users/{user_id}/status")
async def update_user_status(
    user_id: str,
    is_active: bool,
    request: Request,
    current_user: Dict = Depends(require_role(['super_admin']))
):
    """Activate/deactivate a user"""
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    old_status = user.get("is_active")
    await db.users.update_one(
        {"id": user_id},
        {"$set": {"is_active": is_active, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="admin",
        entity_type="user",
        entity_id=user_id,
        old_value={"is_active": old_status},
        new_value={"is_active": is_active},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"User status changed to {'active' if is_active else 'inactive'}"
    )
    
    return {"message": "User status updated"}


# ============ ROLE MANAGEMENT ============

@api_router.get("/admin/roles")
async def list_roles(current_user: Dict = Depends(require_role(['super_admin']))):
    """List all roles with user counts"""
    roles = await db.roles.find({}, {"_id": 0}).to_list(100)
    
    # Add user count for each role
    for role in roles:
        user_count = await db.users.count_documents({"role_ids": role["id"]})
        role["user_count"] = user_count
    
    return {"roles": roles}


@api_router.post("/admin/roles")
async def create_role(
    role_data: RoleCreate,
    request: Request,
    current_user: Dict = Depends(require_role(['super_admin']))
):
    """Create a new role"""
    # Check if role name exists
    existing = await db.roles.find_one({"role_name": role_data.role_name})
    if existing:
        raise HTTPException(status_code=400, detail="Role name already exists")
    
    role_id = generate_uuid()
    role = {
        "id": role_id,
        "role_name": role_data.role_name,
        "role_type": role_data.role_type.value,
        "description": role_data.description,
        "permissions": [p.model_dump() for p in role_data.permissions],
        "requires_mfa": role_data.requires_mfa,
        "session_timeout_minutes": role_data.session_timeout_minutes,
        "is_system_role": False,
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.roles.insert_one(role)
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="admin",
        entity_type="role",
        entity_id=role_id,
        new_value=role,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Created role: {role_data.role_name}"
    )
    
    return {"id": role_id, "message": "Role created successfully"}


@api_router.put("/admin/roles/{role_id}")
async def update_role(
    role_id: str,
    role_data: RoleCreate,
    request: Request,
    current_user: Dict = Depends(require_role(['super_admin']))
):
    """Update a role"""
    role = await db.roles.find_one({"id": role_id}, {"_id": 0})
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    
    # Allow updating is_active even for system roles, but not other fields
    if role.get("is_system_role"):
        # Only allow toggling is_active for system roles
        if hasattr(role_data, 'is_active'):
            await db.roles.update_one(
                {"id": role_id}, 
                {"$set": {"is_active": role_data.is_active, "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
            return {"message": "Role status updated"}
        raise HTTPException(status_code=400, detail="Cannot modify system roles")
    
    update_data = {
        "role_name": role_data.role_name,
        "description": role_data.description,
        "permissions": [p.model_dump() for p in role_data.permissions],
        "requires_mfa": role_data.requires_mfa,
        "session_timeout_minutes": role_data.session_timeout_minutes,
        "is_active": role_data.is_active if hasattr(role_data, 'is_active') else True,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.roles.update_one({"id": role_id}, {"$set": update_data})
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="admin",
        entity_type="role",
        entity_id=role_id,
        old_value=role,
        new_value=update_data,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Updated role: {role_data.role_name}"
    )
    
    return {"message": "Role updated successfully"}


# ============ EXAM TYPE MANAGEMENT ============

@api_router.get("/exam-types")
async def list_exam_types(active_only: bool = True):
    """List all exam types"""
    query = {"is_active": True} if active_only else {}
    exam_types = await db.exam_types.find(query, {"_id": 0}).to_list(100)
    return {"exam_types": exam_types}


@api_router.get("/exam-types/{exam_type_id}")
async def get_exam_type(exam_type_id: str):
    """Get exam type details"""
    exam_type = await db.exam_types.find_one({"id": exam_type_id}, {"_id": 0})
    if not exam_type:
        raise HTTPException(status_code=404, detail="Exam type not found")
    return exam_type


class ExamTypeCreate(BaseModel):
    name: str
    competency_class: CompetencyClass
    description: Optional[str] = None
    duration_minutes: int = 120
    passing_score: int = 60
    eligibility_requirements: Optional[str] = None


@api_router.post("/admin/exam-types")
async def create_exam_type(
    exam_data: ExamTypeCreate,
    request: Request = None,
    current_user: Dict = Depends(require_role(['super_admin', 'st_staff']))
):
    """Create a new exam type"""
    fees = get_exam_fee(exam_data.competency_class.value)
    name = exam_data.name
    competency_class = exam_data.competency_class
    description = exam_data.description
    duration_minutes = exam_data.duration_minutes
    passing_score = exam_data.passing_score
    eligibility_requirements = exam_data.eligibility_requirements
    
    exam_type_id = generate_uuid()
    exam_type = {
        "id": exam_type_id,
        "name": name,
        "competency_class": competency_class.value,
        "description": description,
        "exam_fee": fees["exam"],
        "registration_fee": fees["registration"],
        "duration_minutes": duration_minutes,
        "passing_score": passing_score,
        "eligibility_requirements": eligibility_requirements,
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.exam_types.insert_one(exam_type)
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="admin",
        entity_type="exam_type",
        entity_id=exam_type_id,
        new_value={"name": name},
        ip_address=get_client_ip(request) if request else None,
        user_agent=get_user_agent(request) if request else None,
        description=f"Created exam type: {name}"
    )
    
    return {"id": exam_type_id, "message": "Exam type created successfully"}


@api_router.put("/admin/exam-types/{exam_type_id}")
async def update_exam_type(
    exam_type_id: str,
    exam_data: ExamTypeCreate,
    request: Request = None,
    current_user: Dict = Depends(require_role(['super_admin', 'st_staff']))
):
    """Update an exam type"""
    existing = await db.exam_types.find_one({"id": exam_type_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Exam type not found")
    
    fees = get_exam_fee(exam_data.competency_class.value)
    
    update_data = {
        "name": exam_data.name,
        "competency_class": exam_data.competency_class.value,
        "description": exam_data.description,
        "exam_fee": fees["exam"],
        "registration_fee": fees["registration"],
        "duration_minutes": exam_data.duration_minutes,
        "passing_score": exam_data.passing_score,
        "eligibility_requirements": exam_data.eligibility_requirements,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.exam_types.update_one({"id": exam_type_id}, {"$set": update_data})
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="admin",
        entity_type="exam_type",
        entity_id=exam_type_id,
        old_value={"name": existing.get("name")},
        new_value={"name": exam_data.name},
        ip_address=get_client_ip(request) if request else None,
        user_agent=get_user_agent(request) if request else None,
        description=f"Updated exam type: {exam_data.name}"
    )
    
    return {"message": "Exam type updated successfully"}


@api_router.put("/admin/exam-types/{exam_type_id}/toggle")
async def toggle_exam_type(
    exam_type_id: str,
    request: Request = None,
    current_user: Dict = Depends(require_role(['super_admin', 'st_staff']))
):
    """Enable or disable an exam type"""
    existing = await db.exam_types.find_one({"id": exam_type_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Exam type not found")
    
    new_status = not existing.get("is_active", True)
    
    await db.exam_types.update_one(
        {"id": exam_type_id},
        {"$set": {"is_active": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="admin",
        entity_type="exam_type",
        entity_id=exam_type_id,
        old_value={"is_active": existing.get("is_active")},
        new_value={"is_active": new_status},
        ip_address=get_client_ip(request) if request else None,
        user_agent=get_user_agent(request) if request else None,
        description=f"{'Enabled' if new_status else 'Disabled'} exam type: {existing.get('name')}"
    )
    
    return {"message": f"Exam type {'enabled' if new_status else 'disabled'}", "is_active": new_status}


# ============ QUESTION BANK MANAGEMENT (ST STAFF) ============

class QuestionCreate(BaseModel):
    question_text: str
    question_type: str = "mcq"  # mcq, true_false
    options: List[Dict[str, Any]] = []
    correct_answer: str
    difficulty: str = "medium"  # easy, medium, hard
    category: Optional[str] = None
    marks: int = 1


class QuestionBankCreate(BaseModel):
    exam_type_id: str
    name: str
    version: str = "1.0"


@api_router.post("/staff/question-banks")
async def create_question_bank(
    data: QuestionBankCreate,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Create a new question bank for an exam type"""
    user_id = current_user.get("sub")
    
    # Verify exam type exists
    exam_type = await db.exam_types.find_one({"id": data.exam_type_id}, {"_id": 0})
    if not exam_type:
        raise HTTPException(status_code=404, detail="Exam type not found")
    
    bank_id = generate_uuid()
    bank = {
        "id": bank_id,
        "exam_type_id": data.exam_type_id,
        "name": data.name,
        "version": data.version,
        "is_active": True,
        "status": "draft",  # draft, approved, active
        "question_count": 0,
        "created_by": user_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.question_banks.insert_one(bank)
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="question_bank",
        entity_type="question_bank",
        entity_id=bank_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Created question bank: {data.name}"
    )
    
    return {"id": bank_id, "message": "Question bank created successfully"}


@api_router.get("/staff/question-banks")
async def list_question_banks(
    exam_type_id: Optional[str] = None,
    status: Optional[str] = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """List question banks"""
    query = {}
    if exam_type_id:
        query["exam_type_id"] = exam_type_id
    if status:
        query["status"] = status
    
    banks = await db.question_banks.find(query, {"_id": 0}).sort("created_at", -1).to_list(100)
    
    # Enrich with exam type names
    for bank in banks:
        exam_type = await db.exam_types.find_one({"id": bank["exam_type_id"]}, {"_id": 0, "name": 1})
        bank["exam_type_name"] = exam_type.get("name") if exam_type else "N/A"
    
    return {"question_banks": banks}


@api_router.get("/staff/question-banks/{bank_id}")
async def get_question_bank(
    bank_id: str,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get question bank details with questions"""
    bank = await db.question_banks.find_one({"id": bank_id}, {"_id": 0})
    if not bank:
        raise HTTPException(status_code=404, detail="Question bank not found")
    
    # Get exam type
    exam_type = await db.exam_types.find_one({"id": bank["exam_type_id"]}, {"_id": 0})
    bank["exam_type"] = exam_type
    
    # Get questions
    questions = await db.questions.find({"bank_id": bank_id}, {"_id": 0}).to_list(500)
    
    # Stats
    stats = {
        "total": len(questions),
        "easy": len([q for q in questions if q.get("difficulty") == "easy"]),
        "medium": len([q for q in questions if q.get("difficulty") == "medium"]),
        "hard": len([q for q in questions if q.get("difficulty") == "hard"]),
        "active": len([q for q in questions if q.get("is_active", True)]),
    }
    
    return {"bank": bank, "questions": questions, "stats": stats}


@api_router.put("/staff/question-banks/{bank_id}")
async def update_question_bank(
    bank_id: str,
    data: QuestionBankCreate,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Update question bank details"""
    bank = await db.question_banks.find_one({"id": bank_id}, {"_id": 0})
    if not bank:
        raise HTTPException(status_code=404, detail="Question bank not found")
    
    await db.question_banks.update_one(
        {"id": bank_id},
        {
            "$set": {
                "name": data.name,
                "version": data.version,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    return {"message": "Question bank updated"}


@api_router.put("/staff/question-banks/{bank_id}/status")
async def update_question_bank_status(
    bank_id: str,
    status: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Update question bank status (draft, approved, active)"""
    if status not in ["draft", "approved", "active"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    bank = await db.question_banks.find_one({"id": bank_id}, {"_id": 0})
    if not bank:
        raise HTTPException(status_code=404, detail="Question bank not found")
    
    await db.question_banks.update_one(
        {"id": bank_id},
        {
            "$set": {
                "status": status,
                "is_active": status == "active",
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="question_bank",
        entity_type="question_bank",
        entity_id=bank_id,
        old_value={"status": bank.get("status")},
        new_value={"status": status},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Updated question bank status to {status}"
    )
    
    return {"message": f"Question bank status updated to {status}"}


@api_router.post("/staff/question-banks/{bank_id}/questions")
async def create_question(
    bank_id: str,
    data: QuestionCreate,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Add a question to a question bank"""
    bank = await db.question_banks.find_one({"id": bank_id}, {"_id": 0})
    if not bank:
        raise HTTPException(status_code=404, detail="Question bank not found")
    
    question_id = generate_uuid()
    question = {
        "id": question_id,
        "bank_id": bank_id,
        "question_text": data.question_text,
        "question_type": data.question_type,
        "options": data.options,
        "correct_answer": data.correct_answer,
        "difficulty": data.difficulty,
        "category": data.category,
        "marks": data.marks,
        "is_active": True,
        "created_by": current_user.get("sub"),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.questions.insert_one(question)
    
    # Update question count in bank
    count = await db.questions.count_documents({"bank_id": bank_id})
    await db.question_banks.update_one(
        {"id": bank_id},
        {"$set": {"question_count": count, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"id": question_id, "message": "Question created successfully"}


@api_router.put("/staff/questions/{question_id}")
async def update_question(
    question_id: str,
    data: QuestionCreate,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Update a question with versioning"""
    question = await db.questions.find_one({"id": question_id}, {"_id": 0})
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    # Get current version
    current_version = question.get("version", 1)
    new_version = current_version + 1
    
    # Store previous version in history
    version_history = question.get("version_history", [])
    previous_snapshot = {
        "version": current_version,
        "question_text": question.get("question_text"),
        "options": question.get("options"),
        "correct_answer": question.get("correct_answer"),
        "difficulty": question.get("difficulty"),
        "updated_at": question.get("updated_at"),
        "updated_by": question.get("updated_by")
    }
    version_history.append(previous_snapshot)
    
    await db.questions.update_one(
        {"id": question_id},
        {
            "$set": {
                "question_text": data.question_text,
                "question_type": data.question_type,
                "options": data.options,
                "correct_answer": data.correct_answer,
                "difficulty": data.difficulty,
                "category": data.category,
                "marks": data.marks,
                "version": new_version,
                "version_history": version_history,
                "updated_by": current_user.get("sub"),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    return {"message": "Question updated", "version": new_version}


@api_router.get("/staff/questions/{question_id}/history")
async def get_question_history(
    question_id: str,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get version history of a question"""
    question = await db.questions.find_one({"id": question_id}, {"_id": 0})
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    return {
        "question_id": question_id,
        "current_version": question.get("version", 1),
        "history": question.get("version_history", [])
    }


@api_router.put("/staff/questions/{question_id}/toggle")
async def toggle_question(
    question_id: str,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Enable/disable a question"""
    question = await db.questions.find_one({"id": question_id}, {"_id": 0})
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    new_status = not question.get("is_active", True)
    await db.questions.update_one(
        {"id": question_id},
        {"$set": {"is_active": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": f"Question {'enabled' if new_status else 'disabled'}", "is_active": new_status}


@api_router.post("/staff/question-banks/{bank_id}/bulk-import")
async def bulk_import_questions(
    bank_id: str,
    file: UploadFile = File(...),
    request: Request = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Bulk import questions from CSV/Excel file"""
    import csv
    import io
    from openpyxl import load_workbook
    
    bank = await db.question_banks.find_one({"id": bank_id}, {"_id": 0})
    if not bank:
        raise HTTPException(status_code=404, detail="Question bank not found")
    
    # Check file type
    filename = file.filename.lower()
    if not (filename.endswith('.csv') or filename.endswith('.xlsx')):
        raise HTTPException(status_code=400, detail="Only CSV and XLSX files are supported")
    
    content = await file.read()
    rows = []
    errors = []
    
    try:
        if filename.endswith('.csv'):
            # Parse CSV
            decoded = content.decode('utf-8-sig')
            reader = csv.DictReader(io.StringIO(decoded))
            for row in reader:
                rows.append(row)
        else:
            # Parse XLSX
            wb = load_workbook(filename=io.BytesIO(content), read_only=True)
            ws = wb.active
            headers = [cell.value for cell in next(ws.iter_rows(min_row=1, max_row=1))]
            for row in ws.iter_rows(min_row=2, values_only=True):
                row_dict = dict(zip(headers, row))
                rows.append(row_dict)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")
    
    # Required columns
    required_cols = ['question_text', 'correct_answer']
    if rows:
        first_row_keys = [k.lower().strip() for k in rows[0].keys() if k]
        for col in required_cols:
            if col not in first_row_keys:
                raise HTTPException(status_code=400, detail=f"Missing required column: {col}")
    
    # Process rows
    imported = 0
    user_id = current_user.get("sub")
    now = datetime.now(timezone.utc).isoformat()
    
    for idx, row in enumerate(rows, start=2):
        # Normalize keys
        row = {k.lower().strip(): v for k, v in row.items() if k}
        
        question_text = str(row.get('question_text', '')).strip()
        if not question_text:
            errors.append({"row": idx, "error": "Missing question_text"})
            continue
        
        correct_answer = str(row.get('correct_answer', '')).strip().upper()
        if not correct_answer:
            errors.append({"row": idx, "error": "Missing correct_answer"})
            continue
        
        # Parse options (support various formats)
        options = []
        for opt_key in ['a', 'b', 'c', 'd', 'e', 'option_a', 'option_b', 'option_c', 'option_d', 'option_e']:
            opt_text = row.get(opt_key, '')
            if opt_text:
                opt_id = opt_key[-1].upper() if 'option_' in opt_key else opt_key.upper()
                options.append({
                    "id": opt_id,
                    "text": str(opt_text).strip(),
                    "is_correct": opt_id == correct_answer
                })
        
        if len(options) < 2:
            errors.append({"row": idx, "error": "At least 2 options required"})
            continue
        
        # Validate correct answer exists in options
        option_ids = [o["id"] for o in options]
        if correct_answer not in option_ids:
            errors.append({"row": idx, "error": f"Correct answer '{correct_answer}' not in options {option_ids}"})
            continue
        
        # Get optional fields
        difficulty = str(row.get('difficulty', 'medium')).strip().lower()
        if difficulty not in ['easy', 'medium', 'hard']:
            difficulty = 'medium'
        
        category = str(row.get('category', '')).strip() or None
        marks = 1
        try:
            marks = int(row.get('marks', 1))
        except (ValueError, TypeError):
            pass
        
        question_type = str(row.get('question_type', 'mcq')).strip().lower()
        if question_type not in ['mcq', 'true_false']:
            question_type = 'mcq'
        
        # Create question
        question_id = generate_uuid()
        question = {
            "id": question_id,
            "bank_id": bank_id,
            "question_text": question_text,
            "question_type": question_type,
            "options": options,
            "correct_answer": correct_answer,
            "difficulty": difficulty,
            "category": category,
            "marks": marks,
            "is_active": True,
            "version": 1,
            "created_by": user_id,
            "created_at": now,
            "updated_at": now
        }
        await db.questions.insert_one(question)
        imported += 1
    
    # Update question count
    count = await db.questions.count_documents({"bank_id": bank_id})
    await db.question_banks.update_one(
        {"id": bank_id},
        {"$set": {"question_count": count, "updated_at": now}}
    )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="BULK_IMPORT",
        module="question_bank",
        entity_type="questions",
        entity_id=bank_id,
        ip_address=get_client_ip(request) if request else None,
        user_agent=get_user_agent(request) if request else None,
        description=f"Bulk imported {imported} questions to bank {bank['name']}"
    )
    
    return {
        "message": f"Successfully imported {imported} questions",
        "imported": imported,
        "errors": errors,
        "total_rows": len(rows)
    }


@api_router.delete("/staff/questions/{question_id}")
async def delete_question(
    question_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Delete a question"""
    question = await db.questions.find_one({"id": question_id}, {"_id": 0})
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    
    bank_id = question["bank_id"]
    await db.questions.delete_one({"id": question_id})
    
    # Update count
    count = await db.questions.count_documents({"bank_id": bank_id})
    await db.question_banks.update_one(
        {"id": bank_id},
        {"$set": {"question_count": count, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "Question deleted"}


# ============ EXAM ATTENDANCE & RESULTS ============

@api_router.get("/staff/exam-sessions/{session_id}/attendance")
async def get_session_attendance(
    session_id: str,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get attendance list for an exam session"""
    session = await db.exam_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Get all bookings for this session
    bookings = await db.exam_bookings.find({"exam_session_id": session_id}, {"_id": 0}).to_list(500)
    
    # Enrich with candidate details
    attendance_list = []
    for booking in bookings:
        application = await db.written_exam_applications.find_one(
            {"id": booking["application_id"]}, 
            {"_id": 0, "candidate_id": 1, "applicant_details": 1, "application_number": 1}
        )
        if application:
            candidate = await db.candidates.find_one({"id": application["candidate_id"]}, {"_id": 0})
            user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "email": 1}) if candidate else None
            
            attendance_list.append({
                "booking_id": booking["id"],
                "docket_number": booking.get("docket_number"),
                "application_number": application.get("application_number"),
                "candidate_name": application.get("applicant_details", {}).get("full_name"),
                "candidate_email": user.get("email") if user else None,
                "attendance_status": booking.get("attendance_status", "not_marked"),
                "check_in_time": booking.get("check_in_time"),
                "booking_date": booking.get("booking_date")
            })
    
    return {
        "session": session,
        "attendance": attendance_list,
        "total": len(attendance_list),
        "present": len([a for a in attendance_list if a["attendance_status"] == "present"]),
        "absent": len([a for a in attendance_list if a["attendance_status"] == "absent"])
    }


@api_router.put("/staff/bookings/{booking_id}/attendance")
async def mark_attendance(
    booking_id: str,
    status: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Mark attendance for a candidate"""
    if status not in ["present", "absent", "late"]:
        raise HTTPException(status_code=400, detail="Invalid status. Use: present, absent, late")
    
    booking = await db.exam_bookings.find_one({"id": booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    update_data = {
        "attendance_status": status,
        "attendance_marked_by": current_user.get("sub"),
        "attendance_marked_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    if status == "present":
        update_data["check_in_time"] = datetime.now(timezone.utc).isoformat()
    
    await db.exam_bookings.update_one({"id": booking_id}, {"$set": update_data})
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="attendance",
        entity_type="booking",
        entity_id=booking_id,
        new_value={"attendance_status": status},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Marked attendance as {status}"
    )
    
    return {"message": f"Attendance marked as {status}"}


@api_router.put("/staff/exam-sessions/{session_id}/lock-attendance")
async def lock_session_attendance(
    session_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Lock attendance for a session (no more changes allowed)"""
    session = await db.exam_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Mark absent for all unmarked bookings
    await db.exam_bookings.update_many(
        {"exam_session_id": session_id, "attendance_status": {"$exists": False}},
        {"$set": {"attendance_status": "absent", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    await db.exam_bookings.update_many(
        {"exam_session_id": session_id, "attendance_status": "not_marked"},
        {"$set": {"attendance_status": "absent", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Lock session
    await db.exam_sessions.update_one(
        {"id": session_id},
        {
            "$set": {
                "attendance_locked": True,
                "attendance_locked_by": current_user.get("sub"),
                "attendance_locked_at": datetime.now(timezone.utc).isoformat(),
                "status": "completed",
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    return {"message": "Attendance locked for session"}


# ============ EXAM RESULTS ============

class ResultCreate(BaseModel):
    score: float
    total_marks: float
    status: str = "pending"  # pending, pass, fail
    remarks: Optional[str] = None


@api_router.post("/staff/bookings/{booking_id}/result")
async def submit_exam_result(
    booking_id: str,
    data: ResultCreate,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Submit exam result for a candidate"""
    booking = await db.exam_bookings.find_one({"id": booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Get application and exam type for pass threshold
    application = await db.written_exam_applications.find_one({"id": booking["application_id"]}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    exam_type = await db.exam_types.find_one({"id": application["exam_type_id"]}, {"_id": 0})
    passing_score = exam_type.get("passing_score", 60) if exam_type else 60
    
    # Calculate percentage and determine pass/fail
    percentage = (data.score / data.total_marks * 100) if data.total_marks > 0 else 0
    result_status = "pass" if percentage >= passing_score else "fail"
    
    result_id = generate_uuid()
    result = {
        "id": result_id,
        "booking_id": booking_id,
        "application_id": booking["application_id"],
        "candidate_id": application["candidate_id"],
        "exam_type_id": application["exam_type_id"],
        "session_id": booking["exam_session_id"],
        "score": data.score,
        "total_marks": data.total_marks,
        "percentage": round(percentage, 2),
        "passing_score": passing_score,
        "status": result_status,
        "remarks": data.remarks,
        "graded_by": current_user.get("sub"),
        "graded_at": datetime.now(timezone.utc).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.exam_results.insert_one(result)
    
    # Update application status
    new_app_status = "passed" if result_status == "pass" else "failed"
    await db.written_exam_applications.update_one(
        {"id": booking["application_id"]},
        {"$set": {"status": new_app_status, "result_id": result_id, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Create notification for candidate
    candidate = await db.candidates.find_one({"id": application["candidate_id"]}, {"_id": 0})
    if candidate:
        notification = {
            "id": generate_uuid(),
            "user_id": candidate["user_id"],
            "type": "exam_result",
            "subject": f"Exam Result: {result_status.upper()}",
            "message": f"Your exam result has been published. Score: {data.score}/{data.total_marks} ({percentage:.1f}%). Status: {result_status.upper()}",
            "reference_type": "result",
            "reference_id": result_id,
            "is_read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="results",
        entity_type="exam_result",
        entity_id=result_id,
        new_value={"score": data.score, "status": result_status},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Submitted result: {result_status}"
    )
    
    return {"id": result_id, "status": result_status, "percentage": percentage, "message": "Result submitted"}


@api_router.get("/staff/results")
async def list_exam_results(
    session_id: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """List exam results"""
    query = {}
    if session_id:
        query["session_id"] = session_id
    if status:
        query["status"] = status
    
    total = await db.exam_results.count_documents(query)
    results = await db.exam_results.find(query, {"_id": 0}).sort("graded_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Enrich with candidate and exam info
    for result in results:
        application = await db.written_exam_applications.find_one(
            {"id": result["application_id"]},
            {"_id": 0, "applicant_details": 1, "application_number": 1}
        )
        if application:
            result["candidate_name"] = application.get("applicant_details", {}).get("full_name")
            result["application_number"] = application.get("application_number")
        
        exam_type = await db.exam_types.find_one({"id": result["exam_type_id"]}, {"_id": 0, "name": 1})
        result["exam_type_name"] = exam_type.get("name") if exam_type else "N/A"
    
    return {"results": results, "total": total}


@api_router.get("/candidate/results")
async def list_candidate_results(
    current_user: Dict = Depends(get_current_user)
):
    """Get exam results for the current candidate"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    results = await db.exam_results.find({"candidate_id": candidate["id"]}, {"_id": 0}).sort("graded_at", -1).to_list(50)
    
    # Enrich
    for result in results:
        exam_type = await db.exam_types.find_one({"id": result["exam_type_id"]}, {"_id": 0, "name": 1})
        result["exam_type_name"] = exam_type.get("name") if exam_type else "N/A"
        
        session = await db.exam_sessions.find_one({"id": result["session_id"]}, {"_id": 0, "session_date": 1})
        result["exam_date"] = session.get("session_date") if session else "N/A"
    
    return {"results": results}


# ============ EXAM PAPER GENERATOR ============

class ExamPaperConfig(BaseModel):
    session_id: str
    question_bank_id: str
    total_questions: int = 50
    easy_percentage: int = 20  # 20% easy
    medium_percentage: int = 60  # 60% medium
    hard_percentage: int = 20  # 20% hard


@api_router.post("/staff/exam-papers/generate")
async def generate_exam_paper(
    config: ExamPaperConfig,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Auto-generate exam paper with difficulty distribution"""
    import random
    
    # Validate session
    session = await db.exam_sessions.find_one({"id": config.session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Exam session not found")
    
    # Validate question bank
    bank = await db.question_banks.find_one({"id": config.question_bank_id}, {"_id": 0})
    if not bank:
        raise HTTPException(status_code=404, detail="Question bank not found")
    
    if bank.get("status") != "active":
        raise HTTPException(status_code=400, detail="Question bank must be active to generate papers")
    
    # Get active questions from bank
    all_questions = await db.questions.find(
        {"bank_id": config.question_bank_id, "is_active": True},
        {"_id": 0}
    ).to_list(1000)
    
    if len(all_questions) < config.total_questions:
        raise HTTPException(
            status_code=400, 
            detail=f"Not enough questions. Bank has {len(all_questions)}, need {config.total_questions}"
        )
    
    # Group by difficulty
    easy_questions = [q for q in all_questions if q.get("difficulty") == "easy"]
    medium_questions = [q for q in all_questions if q.get("difficulty") == "medium"]
    hard_questions = [q for q in all_questions if q.get("difficulty") == "hard"]
    
    # Calculate counts
    easy_count = int(config.total_questions * config.easy_percentage / 100)
    hard_count = int(config.total_questions * config.hard_percentage / 100)
    medium_count = config.total_questions - easy_count - hard_count
    
    # Validate availability
    if len(easy_questions) < easy_count:
        raise HTTPException(status_code=400, detail=f"Not enough easy questions. Have {len(easy_questions)}, need {easy_count}")
    if len(medium_questions) < medium_count:
        raise HTTPException(status_code=400, detail=f"Not enough medium questions. Have {len(medium_questions)}, need {medium_count}")
    if len(hard_questions) < hard_count:
        raise HTTPException(status_code=400, detail=f"Not enough hard questions. Have {len(hard_questions)}, need {hard_count}")
    
    # Random selection
    selected_easy = random.sample(easy_questions, easy_count)
    selected_medium = random.sample(medium_questions, medium_count)
    selected_hard = random.sample(hard_questions, hard_count)
    
    # Combine and shuffle
    selected_questions = selected_easy + selected_medium + selected_hard
    random.shuffle(selected_questions)
    
    # Calculate total marks
    total_marks = sum(q.get("marks", 1) for q in selected_questions)
    
    # Generate paper code
    paper_code = f"EP-{session['session_date'].replace('-', '')}-{generate_uuid()[:6].upper()}"
    
    # Create exam paper
    paper_id = generate_uuid()
    paper = {
        "id": paper_id,
        "paper_code": paper_code,
        "session_id": config.session_id,
        "question_bank_id": config.question_bank_id,
        "question_ids": [q["id"] for q in selected_questions],
        "questions": selected_questions,  # Store full questions for exam
        "total_questions": config.total_questions,
        "total_marks": total_marks,
        "difficulty_distribution": {
            "easy": easy_count,
            "medium": medium_count,
            "hard": hard_count
        },
        "generated_by": current_user.get("sub"),
        "status": "draft",  # draft, active, archived
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.exam_papers.insert_one(paper)
    
    # Update session with paper
    await db.exam_sessions.update_one(
        {"id": config.session_id},
        {"$set": {"exam_paper_id": paper_id, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="exam_paper",
        entity_type="exam_paper",
        entity_id=paper_id,
        new_value={"paper_code": paper_code, "total_questions": config.total_questions},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Generated exam paper: {paper_code}"
    )
    
    return {
        "id": paper_id,
        "paper_code": paper_code,
        "total_questions": config.total_questions,
        "total_marks": total_marks,
        "difficulty_distribution": paper["difficulty_distribution"],
        "message": "Exam paper generated successfully"
    }


@api_router.get("/staff/exam-papers")
async def list_exam_papers(
    session_id: Optional[str] = None,
    status: Optional[str] = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """List exam papers"""
    query = {}
    if session_id:
        query["session_id"] = session_id
    if status:
        query["status"] = status
    
    papers = await db.exam_papers.find(query, {"_id": 0, "questions": 0}).sort("created_at", -1).to_list(100)
    
    # Enrich with session info
    for paper in papers:
        session = await db.exam_sessions.find_one({"id": paper["session_id"]}, {"_id": 0, "session_date": 1, "venue": 1})
        paper["session"] = session
    
    return {"papers": papers}


@api_router.get("/staff/exam-papers/{paper_id}")
async def get_exam_paper(
    paper_id: str,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get exam paper details with questions"""
    paper = await db.exam_papers.find_one({"id": paper_id}, {"_id": 0})
    if not paper:
        raise HTTPException(status_code=404, detail="Exam paper not found")
    
    # Get session
    session = await db.exam_sessions.find_one({"id": paper["session_id"]}, {"_id": 0})
    paper["session"] = session
    
    # Get question bank
    bank = await db.question_banks.find_one({"id": paper["question_bank_id"]}, {"_id": 0, "name": 1})
    paper["question_bank"] = bank
    
    return paper


@api_router.put("/staff/exam-papers/{paper_id}/activate")
async def activate_exam_paper(
    paper_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Activate exam paper for the session"""
    paper = await db.exam_papers.find_one({"id": paper_id}, {"_id": 0})
    if not paper:
        raise HTTPException(status_code=404, detail="Exam paper not found")
    
    await db.exam_papers.update_one(
        {"id": paper_id},
        {"$set": {"status": "active", "activated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "Exam paper activated"}


# ============ AUTO-GRADING ============

class CandidateAnswers(BaseModel):
    booking_id: str
    answers: Dict[str, str]  # {question_id: selected_option}


@api_router.post("/staff/exam/auto-grade")
async def auto_grade_exam(
    data: CandidateAnswers,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Auto-grade MCQ exam based on candidate answers"""
    # Get booking
    booking = await db.exam_bookings.find_one({"id": data.booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    if booking.get("attendance_status") not in ["present", "late"]:
        raise HTTPException(status_code=400, detail="Candidate must be marked present or late for this exam")
    
    # Get session and paper
    session = await db.exam_sessions.find_one({"id": booking["exam_session_id"]}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    paper_id = session.get("exam_paper_id")
    if not paper_id:
        raise HTTPException(status_code=400, detail="No exam paper assigned to this session")
    
    paper = await db.exam_papers.find_one({"id": paper_id}, {"_id": 0})
    if not paper:
        raise HTTPException(status_code=404, detail="Exam paper not found")
    
    # Grade answers
    questions = paper.get("questions", [])
    total_marks = 0
    score = 0
    grading_details = []
    
    for question in questions:
        q_id = question["id"]
        correct_answer = question.get("correct_answer")
        marks = question.get("marks", 1)
        total_marks += marks
        
        candidate_answer = data.answers.get(q_id)
        is_correct = candidate_answer == correct_answer
        
        if is_correct:
            score += marks
        
        grading_details.append({
            "question_id": q_id,
            "candidate_answer": candidate_answer,
            "correct_answer": correct_answer,
            "is_correct": is_correct,
            "marks_obtained": marks if is_correct else 0,
            "max_marks": marks
        })
    
    # Calculate percentage
    percentage = (score / total_marks * 100) if total_marks > 0 else 0
    
    # Get passing score from exam type
    application = await db.written_exam_applications.find_one({"id": booking["application_id"]}, {"_id": 0})
    exam_type = await db.exam_types.find_one({"id": application["exam_type_id"]}, {"_id": 0})
    passing_score = exam_type.get("passing_score", 60) if exam_type else 60
    
    result_status = "pass" if percentage >= passing_score else "fail"
    
    # Store candidate answers
    answer_record_id = generate_uuid()
    answer_record = {
        "id": answer_record_id,
        "booking_id": data.booking_id,
        "paper_id": paper_id,
        "answers": data.answers,
        "grading_details": grading_details,
        "score": score,
        "total_marks": total_marks,
        "percentage": round(percentage, 2),
        "graded_at": datetime.now(timezone.utc).isoformat()
    }
    await db.candidate_answers.insert_one(answer_record)
    
    # Create result
    result_id = generate_uuid()
    result = {
        "id": result_id,
        "booking_id": data.booking_id,
        "application_id": booking["application_id"],
        "candidate_id": application["candidate_id"],
        "exam_type_id": application["exam_type_id"],
        "session_id": booking["exam_session_id"],
        "paper_id": paper_id,
        "answer_record_id": answer_record_id,
        "score": score,
        "total_marks": total_marks,
        "percentage": round(percentage, 2),
        "passing_score": passing_score,
        "status": result_status,
        "grading_method": "auto",
        "graded_by": current_user.get("sub"),
        "graded_at": datetime.now(timezone.utc).isoformat(),
        "is_published": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.exam_results.insert_one(result)
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="grading",
        entity_type="exam_result",
        entity_id=result_id,
        new_value={"score": score, "percentage": percentage, "status": result_status},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Auto-graded exam: {result_status}"
    )
    
    return {
        "result_id": result_id,
        "score": score,
        "total_marks": total_marks,
        "percentage": round(percentage, 2),
        "passing_score": passing_score,
        "status": result_status,
        "correct_count": len([g for g in grading_details if g["is_correct"]]),
        "total_questions": len(questions),
        "message": f"Exam graded: {result_status.upper()}"
    }


@api_router.put("/staff/results/{result_id}/publish")
async def publish_result(
    result_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Publish exam result to candidate"""
    result = await db.exam_results.find_one({"id": result_id}, {"_id": 0})
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    
    if result.get("is_published"):
        raise HTTPException(status_code=400, detail="Result already published")
    
    # Update result
    await db.exam_results.update_one(
        {"id": result_id},
        {
            "$set": {
                "is_published": True,
                "published_at": datetime.now(timezone.utc).isoformat(),
                "published_by": current_user.get("sub")
            }
        }
    )
    
    # Update application status
    new_app_status = "passed" if result["status"] == "pass" else "failed"
    await db.written_exam_applications.update_one(
        {"id": result["application_id"]},
        {"$set": {"status": new_app_status, "result_id": result_id, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # If passed, create interview eligibility
    if result["status"] == "pass":
        # Check if interview_application already exists
        existing_interview = await db.interview_applications.find_one({
            "written_result_id": result_id
        })
        if not existing_interview:
            application = await db.written_exam_applications.find_one({"id": result["application_id"]}, {"_id": 0})
            interview_app_id = generate_uuid()
            eligible_until = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat()
            
            interview_app = {
                "id": interview_app_id,
                "candidate_id": result["candidate_id"],
                "exam_type_id": result.get("exam_type_id") or application.get("exam_type_id"),
                "written_result_id": result_id,
                "written_score": result.get("percentage"),
                "status": "pending",  # pending = eligible to book interview
                "eligible_until": eligible_until,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            await db.interview_applications.insert_one(interview_app)
    
    # Create notification for candidate
    candidate = await db.candidates.find_one({"id": result["candidate_id"]}, {"_id": 0})
    if candidate:
        if result["status"] == "pass":
            message = f"Congratulations! You have PASSED your exam with {result['percentage']:.1f}%. You are now eligible to book your interview."
            subject = "Exam Result: PASSED - Book Your Interview"
        else:
            message = f"Your exam result: {result['percentage']:.1f}%. Unfortunately, you did not pass (required: {result.get('passing_score', 60)}%). You may re-apply."
            subject = "Exam Result: Not Passed"
        
        notification = {
            "id": generate_uuid(),
            "user_id": candidate["user_id"],
            "type": "exam_result",
            "subject": subject,
            "message": message,
            "reference_type": "result",
            "reference_id": result_id,
            "is_read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="results",
        entity_type="exam_result",
        entity_id=result_id,
        new_value={"is_published": True},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Published result: {result['status']}"
    )
    
    return {"message": "Result published successfully", "status": result["status"]}


@api_router.put("/staff/sessions/{session_id}/publish-all-results")
async def publish_all_session_results(
    session_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Publish all unpublished results for a session"""
    session = await db.exam_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Get all unpublished results for this session
    results = await db.exam_results.find(
        {"session_id": session_id, "is_published": {"$ne": True}},
        {"_id": 0}
    ).to_list(500)
    
    published_count = 0
    for result in results:
        # Update result
        await db.exam_results.update_one(
            {"id": result["id"]},
            {
                "$set": {
                    "is_published": True,
                    "published_at": datetime.now(timezone.utc).isoformat(),
                    "published_by": current_user.get("sub")
                }
            }
        )
        
        # Update application status
        new_app_status = "passed" if result["status"] == "pass" else "failed"
        await db.written_exam_applications.update_one(
            {"id": result["application_id"]},
            {"$set": {"status": new_app_status, "result_id": result["id"], "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        # If passed, create interview eligibility
        if result["status"] == "pass":
            existing_interview = await db.interview_applications.find_one({"written_result_id": result["id"]})
            if not existing_interview:
                application = await db.written_exam_applications.find_one({"id": result["application_id"]}, {"_id": 0})
                interview_app = {
                    "id": generate_uuid(),
                    "candidate_id": result["candidate_id"],
                    "exam_type_id": result.get("exam_type_id") or application.get("exam_type_id"),
                    "written_result_id": result["id"],
                    "written_score": result.get("percentage"),
                    "status": "pending",
                    "eligible_until": (datetime.now(timezone.utc) + timedelta(days=365)).isoformat(),
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
                await db.interview_applications.insert_one(interview_app)
        
        # Create notification
        candidate = await db.candidates.find_one({"id": result["candidate_id"]}, {"_id": 0})
        if candidate:
            if result["status"] == "pass":
                message = f"Congratulations! You have PASSED with {result['percentage']:.1f}%. You are now eligible to book your interview."
                subject = "Exam Result: PASSED - Book Your Interview"
            else:
                message = f"Your exam result: {result['percentage']:.1f}%. Unfortunately, you did not pass. You may re-apply."
                subject = "Exam Result: Not Passed"
            
            notification = {
                "id": generate_uuid(),
                "user_id": candidate["user_id"],
                "type": "exam_result",
                "subject": subject,
                "message": message,
                "reference_type": "result",
                "reference_id": result["id"],
                "is_read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification)
        
        published_count += 1
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="results",
        entity_type="session",
        entity_id=session_id,
        new_value={"published_count": published_count},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Bulk published {published_count} results"
    )
    
    return {"message": f"Published {published_count} results", "published_count": published_count}


# ============ EXAM SESSION MANAGEMENT ============

@api_router.get("/exam-sessions")
async def list_exam_sessions(
    exam_type_id: Optional[str] = None,
    status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None
):
    """List available exam sessions"""
    query = {}
    if exam_type_id:
        query["exam_type_id"] = exam_type_id
    if status:
        query["status"] = status
    else:
        query["status"] = "open"
    
    if from_date:
        query["session_date"] = {"$gte": from_date}
    if to_date:
        if "session_date" in query:
            query["session_date"]["$lte"] = to_date
        else:
            query["session_date"] = {"$lte": to_date}
    
    sessions = await db.exam_sessions.find(query, {"_id": 0}).to_list(100)
    
    # Enrich with exam type info
    for session in sessions:
        exam_type = await db.exam_types.find_one({"id": session["exam_type_id"]}, {"_id": 0, "name": 1, "competency_class": 1})
        session["exam_type"] = exam_type
    
    return {"sessions": sessions}


@api_router.get("/staff/exam-sessions/{session_id}")
async def get_session_details(
    session_id: str,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get detailed session information including attendance, paper, and results"""
    session = await db.exam_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Enrich with exam type
    exam_type = await db.exam_types.find_one({"id": session["exam_type_id"]}, {"_id": 0})
    session["exam_type"] = exam_type
    
    # Get exam paper
    paper = None
    if session.get("exam_paper_id"):
        paper = await db.exam_papers.find_one({"id": session["exam_paper_id"]}, {"_id": 0, "questions": 0})
        if paper:
            bank = await db.question_banks.find_one({"id": paper["question_bank_id"]}, {"_id": 0, "name": 1})
            paper["question_bank"] = bank
    session["exam_paper"] = paper
    
    # Get attendance stats
    bookings = await db.exam_bookings.find({"exam_session_id": session_id}, {"_id": 0}).to_list(500)
    attendance_stats = {
        "total": len(bookings),
        "present": len([b for b in bookings if b.get("attendance_status") == "present"]),
        "absent": len([b for b in bookings if b.get("attendance_status") == "absent"]),
        "late": len([b for b in bookings if b.get("attendance_status") == "late"]),
        "not_marked": len([b for b in bookings if b.get("attendance_status") in [None, "not_marked"]])
    }
    session["attendance_stats"] = attendance_stats
    
    # Get results stats
    results = await db.exam_results.find({"session_id": session_id}, {"_id": 0, "status": 1, "is_published": 1}).to_list(500)
    results_stats = {
        "total": len(results),
        "pass": len([r for r in results if r.get("status") == "pass"]),
        "fail": len([r for r in results if r.get("status") == "fail"]),
        "published": len([r for r in results if r.get("is_published")]),
        "pending_publish": len([r for r in results if not r.get("is_published")])
    }
    session["results_stats"] = results_stats
    
    # Get available question banks for paper generation
    question_banks = await db.question_banks.find(
        {"exam_type_id": session["exam_type_id"], "status": "active"},
        {"_id": 0, "id": 1, "name": 1, "version": 1, "question_count": 1}
    ).to_list(50)
    session["available_question_banks"] = question_banks
    
    return session


class ExamSessionCreate(BaseModel):
    exam_type_id: str
    session_date: str
    start_time: str
    end_time: str
    venue: str
    capacity: int


@api_router.post("/admin/exam-sessions")
async def create_exam_session(
    session_data: ExamSessionCreate,
    request: Request,
    current_user: Dict = Depends(require_role(['super_admin', 'st_staff']))
):
    """Create a new exam session"""
    exam_type_id = session_data.exam_type_id
    session_date = session_data.session_date
    start_time = session_data.start_time
    end_time = session_data.end_time
    venue = session_data.venue
    capacity = session_data.capacity
    # Verify exam type exists
    exam_type = await db.exam_types.find_one({"id": exam_type_id})
    if not exam_type:
        raise HTTPException(status_code=404, detail="Exam type not found")
    
    session_id = generate_uuid()
    session = {
        "id": session_id,
        "exam_type_id": exam_type_id,
        "session_date": session_date,
        "start_time": start_time,
        "end_time": end_time,
        "venue": venue,
        "capacity": capacity,
        "booked_count": 0,
        "status": "open",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.exam_sessions.insert_one(session)
    
    return {"id": session_id, "message": "Exam session created successfully"}


# ============ WRITTEN EXAM APPLICATION ============

@api_router.get("/candidate/applications")
async def list_candidate_applications(current_user: Dict = Depends(get_current_user)):
    """List all applications for the current candidate"""
    user_id = current_user.get("sub")
    
    # Get candidate profile
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    applications = await db.written_exam_applications.find(
        {"candidate_id": candidate["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    # Enrich with exam type info
    for app in applications:
        exam_type = await db.exam_types.find_one({"id": app["exam_type_id"]}, {"_id": 0})
        app["exam_type"] = exam_type
        
        # Get booking if exists
        booking = await db.exam_bookings.find_one({"application_id": app["id"]}, {"_id": 0})
        app["booking"] = booking
    
    return {"applications": applications}


class ApplicationCreate(BaseModel):
    exam_type_id: str
    applicant_details: Dict[str, Any]
    employer_details: Dict[str, Any]
    experience_details: List[Dict[str, Any]]


@api_router.post("/candidate/applications")
async def create_application(
    app_data: ApplicationCreate,
    request: Request,
    current_user: Dict = Depends(get_current_user)
):
    """Create a new exam application"""
    exam_type_id = app_data.exam_type_id
    applicant_details = app_data.applicant_details
    employer_details = app_data.employer_details
    experience_details = app_data.experience_details
    user_id = current_user.get("sub")
    
    # Get candidate profile
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    # Check if candidate is suspended
    if candidate.get("is_suspended"):
        raise HTTPException(status_code=403, detail="Your account is suspended")
    
    # Verify exam type exists
    exam_type = await db.exam_types.find_one({"id": exam_type_id}, {"_id": 0})
    if not exam_type:
        raise HTTPException(status_code=404, detail="Exam type not found")
    
    # Check for existing pending/approved application for same exam type
    existing = await db.written_exam_applications.find_one({
        "candidate_id": candidate["id"],
        "exam_type_id": exam_type_id,
        "status": {"$in": ["submitted", "under_review", "approved", "payment_pending", "payment_completed"]}
    })
    if existing:
        raise HTTPException(status_code=400, detail="You already have a pending application for this exam type")
    
    application_id = generate_uuid()
    application = {
        "id": application_id,
        "candidate_id": candidate["id"],
        "exam_type_id": exam_type_id,
        "application_number": generate_application_number("WE"),
        "status": "submitted",
        "applicant_details": applicant_details,
        "employer_details": employer_details,
        "experience_details": experience_details,
        "documents": [],
        "payment_status": "pending",
        "payment_amount": exam_type["exam_fee"] + exam_type["registration_fee"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.written_exam_applications.insert_one(application)
    
    # Update candidate profile
    await db.candidates.update_one(
        {"id": candidate["id"]},
        {"$set": {
            "employer_name": employer_details.get("company_name"),
            "employer_address": employer_details.get("company_address"),
            "experience_details": experience_details,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="exams",
        entity_type="application",
        entity_id=application_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Created exam application for {exam_type['name']}"
    )
    
    # Create notification for candidate
    await create_notification(
        user_id=user_id,
        subject="Application Submitted",
        message=f"Your application for {exam_type['name']} has been submitted. Application Number: {application['application_number']}. Please wait for staff review."
    )
    
    # Notify ST Staff about new application for review
    await notify_users_by_role(
        role_types=["super_admin", "st_staff"],
        subject="New Application for Review",
        message=f"A new exam application ({application['application_number']}) for {exam_type['name']} has been submitted and requires review.",
        metadata={"application_id": application_id, "application_number": application["application_number"]}
    )
    
    return {"id": application_id, "application_number": application["application_number"], "message": "Application submitted successfully"}


# ============ DOCUMENT UPLOAD ============

UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
ALLOWED_EXTENSIONS = {"pdf", "jpg", "jpeg", "png"}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB


def validate_file(file: UploadFile) -> bool:
    """Validate file type and check extension"""
    if not file.filename:
        return False
    ext = file.filename.rsplit(".", 1)[-1].lower()
    return ext in ALLOWED_EXTENSIONS


@api_router.post("/candidate/applications/{application_id}/documents")
async def upload_document(
    application_id: str,
    document_type: str = Query(..., description="Type of document: degree, experience, certificate, other"),
    file: UploadFile = File(...),
    request: Request = None,
    current_user: Dict = Depends(get_current_user)
):
    """Upload a document for an application"""
    user_id = current_user.get("sub")
    
    # Validate file
    if not validate_file(file):
        raise HTTPException(status_code=400, detail="Invalid file type. Allowed: PDF, JPG, PNG")
    
    # Check file size by reading content
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File size exceeds 5MB limit")
    
    # Get candidate and application
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    application = await db.written_exam_applications.find_one(
        {"id": application_id, "candidate_id": candidate["id"]},
        {"_id": 0}
    )
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # Generate unique filename
    ext = file.filename.rsplit(".", 1)[-1].lower()
    doc_id = generate_uuid()
    filename = f"{application_id}_{document_type}_{doc_id}.{ext}"
    filepath = UPLOAD_DIR / filename
    
    # Save file
    with open(filepath, "wb") as f:
        f.write(content)
    
    # Create document record
    document = {
        "id": doc_id,
        "application_id": application_id,
        "document_type": document_type,
        "original_filename": file.filename,
        "stored_filename": filename,
        "file_size": len(content),
        "mime_type": file.content_type,
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "uploaded_by": user_id
    }
    
    # Add document to application
    await db.written_exam_applications.update_one(
        {"id": application_id},
        {
            "$push": {"documents": document},
            "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}
        }
    )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="UPLOAD",
        module="documents",
        entity_type="document",
        entity_id=doc_id,
        ip_address=get_client_ip(request) if request else None,
        user_agent=get_user_agent(request) if request else None,
        description=f"Uploaded {document_type} document for application {application_id}"
    )
    
    return {
        "id": doc_id,
        "filename": file.filename,
        "document_type": document_type,
        "message": "Document uploaded successfully"
    }


@api_router.get("/candidate/applications/{application_id}/documents")
async def list_documents(
    application_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """List all documents for an application"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    application = await db.written_exam_applications.find_one(
        {"id": application_id, "candidate_id": candidate["id"]},
        {"_id": 0, "documents": 1}
    )
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    return {"documents": application.get("documents", [])}


@api_router.get("/documents/{document_id}/download")
async def download_document(
    document_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Download a document"""
    from fastapi.responses import FileResponse
    
    user_id = current_user.get("sub")
    
    # Find the document in any application
    application = await db.written_exam_applications.find_one(
        {"documents.id": document_id},
        {"_id": 0}
    )
    if not application:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Check access - candidate or staff
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if candidate and application["candidate_id"] != candidate["id"]:
        # Check if user is staff/admin
        user_with_roles = await get_user_with_roles(user_id)
        role_types = [r.get("role_type") for r in user_with_roles.get("roles", [])]
        if "super_admin" not in role_types and "st_staff" not in role_types:
            raise HTTPException(status_code=403, detail="Access denied")
    
    # Find the document
    doc = None
    for d in application.get("documents", []):
        if d["id"] == document_id:
            doc = d
            break
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    filepath = UPLOAD_DIR / doc["stored_filename"]
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="File not found on server")
    
    return FileResponse(
        path=str(filepath),
        filename=doc["original_filename"],
        media_type=doc.get("mime_type", "application/octet-stream")
    )


@api_router.delete("/candidate/applications/{application_id}/documents/{document_id}")
async def delete_document(
    application_id: str,
    document_id: str,
    request: Request = None,
    current_user: Dict = Depends(get_current_user)
):
    """Delete a document from an application"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    application = await db.written_exam_applications.find_one(
        {"id": application_id, "candidate_id": candidate["id"]},
        {"_id": 0}
    )
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # Check if application can be modified
    if application["status"] not in ["draft", "submitted", "amendment_required"]:
        raise HTTPException(status_code=400, detail="Cannot modify documents after application is approved")
    
    # Find and remove document
    doc = None
    for d in application.get("documents", []):
        if d["id"] == document_id:
            doc = d
            break
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Delete file
    filepath = UPLOAD_DIR / doc["stored_filename"]
    if filepath.exists():
        filepath.unlink()
    
    # Remove from database
    await db.written_exam_applications.update_one(
        {"id": application_id},
        {
            "$pull": {"documents": {"id": document_id}},
            "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}
        }
    )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="DELETE",
        module="documents",
        entity_type="document",
        entity_id=document_id,
        ip_address=get_client_ip(request) if request else None,
        user_agent=get_user_agent(request) if request else None,
        description=f"Deleted document from application {application_id}"
    )
    
    return {"message": "Document deleted successfully"}


# Photo upload directory
PHOTO_DIR = Path("/app/uploads/photos")
PHOTO_DIR.mkdir(parents=True, exist_ok=True)
PHOTO_ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
PHOTO_MAX_SIZE = 2 * 1024 * 1024  # 2MB for photos

# General uploads directory for documents
UPLOADS_DIR = Path("/app/uploads/documents")
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)


@api_router.post("/candidate/applications/{application_id}/photo")
async def upload_candidate_photo(
    application_id: str,
    file: UploadFile = File(...),
    request: Request = None,
    current_user: Dict = Depends(get_current_user)
):
    """Upload candidate photo for an application (required for hall ticket)"""
    user_id = current_user.get("sub")
    
    # Validate file extension
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    ext = file.filename.rsplit(".", 1)[-1].lower()
    if ext not in PHOTO_ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Invalid file type. Only JPG and PNG allowed for photos.")
    
    # Read and validate file size
    content = await file.read()
    if len(content) > PHOTO_MAX_SIZE:
        raise HTTPException(status_code=400, detail="Photo size exceeds 2MB limit")
    
    # Get candidate and application
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    application = await db.written_exam_applications.find_one(
        {"id": application_id, "candidate_id": candidate["id"]},
        {"_id": 0}
    )
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # Delete old photo if exists
    old_photo = application.get("candidate_photo")
    if old_photo:
        old_path = PHOTO_DIR / old_photo.get("stored_filename", "")
        if old_path.exists():
            old_path.unlink()
    
    # Generate unique filename
    photo_id = generate_uuid()
    filename = f"photo_{application_id}_{photo_id}.{ext}"
    filepath = PHOTO_DIR / filename
    
    # Save file
    with open(filepath, "wb") as f:
        f.write(content)
    
    # Create photo record
    photo_record = {
        "id": photo_id,
        "stored_filename": filename,
        "original_filename": file.filename,
        "file_size": len(content),
        "mime_type": file.content_type,
        "uploaded_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Update application with photo
    await db.written_exam_applications.update_one(
        {"id": application_id},
        {
            "$set": {
                "candidate_photo": photo_record,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="UPLOAD",
        module="applications",
        entity_type="photo",
        entity_id=photo_id,
        ip_address=get_client_ip(request) if request else None,
        user_agent=get_user_agent(request) if request else None,
        description=f"Uploaded candidate photo for application {application_id}"
    )
    
    return {
        "id": photo_id,
        "filename": filename,
        "message": "Photo uploaded successfully"
    }


@api_router.get("/candidate/applications/{application_id}/photo")
async def get_candidate_photo(
    application_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Get candidate photo for an application"""
    from fastapi.responses import FileResponse
    
    user_id = current_user.get("sub")
    
    # Get application (allow candidate or staff access)
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    application = None
    
    if candidate:
        application = await db.written_exam_applications.find_one(
            {"id": application_id, "candidate_id": candidate["id"]},
            {"_id": 0}
        )
    
    # If not found as candidate, check if staff/admin
    if not application:
        user_with_roles = await get_user_with_roles(user_id)
        role_types = [r.get("role_type") for r in user_with_roles.get("roles", [])]
        if "super_admin" in role_types or "st_staff" in role_types:
            application = await db.written_exam_applications.find_one(
                {"id": application_id}, {"_id": 0}
            )
    
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    photo = application.get("candidate_photo")
    if not photo:
        raise HTTPException(status_code=404, detail="No photo uploaded for this application")
    
    filepath = PHOTO_DIR / photo["stored_filename"]
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="Photo file not found")
    
    return FileResponse(
        path=str(filepath),
        filename=photo.get("original_filename", "photo.jpg"),
        media_type=photo.get("mime_type", "image/jpeg")
    )


def generate_hall_ticket_number():
    """Generate unique hall ticket number"""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    random_part = uuid.uuid4().hex[:6].upper()
    return f"HT-{timestamp}-{random_part}"


@api_router.get("/candidate/applications/{application_id}/hall-ticket/pdf")
async def download_hall_ticket_pdf(
    application_id: str,
    request: Request = None,
    current_user: Dict = Depends(get_current_user)
):
    """Download hall ticket (admit card) as PDF - requires payment completed and exam booked"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    application = await db.written_exam_applications.find_one(
        {"id": application_id, "candidate_id": candidate["id"]},
        {"_id": 0}
    )
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # Check payment completed
    if application.get("payment_status") != "completed":
        raise HTTPException(status_code=400, detail="Payment must be completed before downloading hall ticket")
    
    # Check booking exists
    booking = await db.exam_bookings.find_one({"application_id": application_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=400, detail="Exam session must be booked before downloading hall ticket")
    
    # Check candidate photo exists
    if not application.get("candidate_photo"):
        raise HTTPException(status_code=400, detail="Candidate photo is required for hall ticket")
    
    # Get session details
    session = await db.exam_sessions.find_one({"id": booking["exam_session_id"]}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Exam session not found")
    
    # Get exam type
    exam_type = await db.exam_types.find_one({"id": application["exam_type_id"]}, {"_id": 0})
    
    # Get user details
    user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "email": 1, "first_name": 1, "last_name": 1})
    
    # Generate or retrieve hall ticket number
    hall_ticket_number = application.get("hall_ticket_number")
    if not hall_ticket_number:
        hall_ticket_number = generate_hall_ticket_number()
        await db.written_exam_applications.update_one(
            {"id": application_id},
            {"$set": {"hall_ticket_number": hall_ticket_number, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
    
    # Generate QR code for verification
    import qrcode
    from io import BytesIO
    
    verification_url = f"{os.environ.get('FRONTEND_URL', 'https://cert-system-docs.preview.emergentagent.com')}/verify/application/{application_id}"
    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=4, border=2)
    qr.add_data(verification_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)
    
    # Load candidate photo
    photo_path = PHOTO_DIR / application["candidate_photo"]["stored_filename"]
    
    # Generate PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=1.5*cm, bottomMargin=1.5*cm, leftMargin=1.5*cm, rightMargin=1.5*cm)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], alignment=TA_CENTER, fontSize=20, textColor=HexColor('#1e3a8a'), spaceAfter=5)
    header_style = ParagraphStyle('Header', parent=styles['Heading2'], alignment=TA_CENTER, fontSize=12, textColor=HexColor('#1e40af'))
    section_style = ParagraphStyle('Section', parent=styles['Heading3'], fontSize=11, textColor=HexColor('#1e3a8a'), spaceBefore=10, spaceAfter=5)
    normal_style = ParagraphStyle('Normal', parent=styles['Normal'], fontSize=10)
    bold_style = ParagraphStyle('Bold', parent=styles['Normal'], fontSize=10, fontName='Helvetica-Bold')
    center_style = ParagraphStyle('Center', parent=styles['Normal'], fontSize=10, alignment=TA_CENTER)
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=HexColor('#6b7280'), alignment=TA_CENTER)
    warning_style = ParagraphStyle('Warning', parent=styles['Normal'], fontSize=9, textColor=HexColor('#dc2626'))
    
    elements = []
    
    # Header
    elements.append(Paragraph("SURUHANJAYA TENAGA", title_style))
    elements.append(Paragraph("(Energy Commission Malaysia)", header_style))
    elements.append(Spacer(1, 0.3*cm))
    elements.append(Paragraph("<b>HALL TICKET / ADMIT CARD</b>", ParagraphStyle('HallTicket', parent=styles['Heading2'], alignment=TA_CENTER, fontSize=16, textColor=HexColor('#dc2626'))))
    elements.append(Spacer(1, 0.5*cm))
    
    # Hall Ticket Number banner
    elements.append(Table(
        [[Paragraph(f"<b>HALL TICKET NO: {hall_ticket_number}</b>", ParagraphStyle('HT', alignment=TA_CENTER, fontSize=14, textColor=HexColor('#ffffff')))]],
        colWidths=[17*cm],
        style=TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), HexColor('#1e3a8a')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('TOPPADDING', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ])
    ))
    elements.append(Spacer(1, 0.5*cm))
    
    # Photo and QR code section
    photo_img = None
    qr_img_reportlab = None
    try:
        if photo_path.exists():
            photo_img = Image(str(photo_path), width=3*cm, height=4*cm)
        qr_img_reportlab = Image(qr_buffer, width=3*cm, height=3*cm)
    except Exception:
        pass
    
    # Main details table with photo and QR
    applicant_details = application.get("applicant_details", {})
    candidate_name = applicant_details.get("full_name", f"{user.get('first_name', '')} {user.get('last_name', '')}")
    
    main_data = [
        [photo_img or "Photo", "", qr_img_reportlab or "QR Code"],
        ["", "", ""],
    ]
    
    details_data = [
        ["Candidate Name:", candidate_name],
        ["IC/Passport:", applicant_details.get("ic_number", applicant_details.get("ic_passport", "N/A"))],
        ["Application No:", application.get("application_number", "N/A")],
        ["Email:", user.get("email", "N/A")],
    ]
    
    details_table = Table(details_data, colWidths=[4*cm, 7*cm])
    details_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    
    photo_qr_table = Table(
        [[photo_img or "", details_table, qr_img_reportlab or ""]],
        colWidths=[3.5*cm, 10*cm, 3.5*cm]
    )
    photo_qr_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (0, 0), 'CENTER'),
        ('ALIGN', (2, 0), (2, 0), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOX', (0, 0), (-1, -1), 1, HexColor('#1e3a8a')),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(photo_qr_table)
    elements.append(Spacer(1, 0.5*cm))
    
    # Examination Details
    elements.append(Paragraph("EXAMINATION DETAILS", section_style))
    exam_data = [
        ["Examination:", exam_type.get("name", "N/A") if exam_type else "N/A"],
        ["Competency Class:", exam_type.get("competency_class", "N/A").replace("_", " ").title() if exam_type else "N/A"],
        ["Date:", session.get("session_date", "N/A")],
        ["Time:", f"{session.get('start_time', '')} - {session.get('end_time', '')}"],
        ["Venue:", session.get("venue", "N/A")],
        ["Docket Number:", booking.get("docket_number", "N/A")],
    ]
    exam_table = Table(exam_data, colWidths=[4*cm, 13*cm])
    exam_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('BOX', (0, 0), (-1, -1), 1, HexColor('#e5e7eb')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, HexColor('#e5e7eb')),
        ('BACKGROUND', (0, 0), (0, -1), HexColor('#f3f4f6')),
    ]))
    elements.append(exam_table)
    elements.append(Spacer(1, 0.5*cm))
    
    # Guidelines
    elements.append(Paragraph("IMPORTANT INSTRUCTIONS", section_style))
    guidelines = [
        "1. Report to the examination venue at least 30 minutes before the scheduled time.",
        "2. Bring this Hall Ticket along with a valid photo ID (IC/Passport) for verification.",
        "3. Electronic devices (phones, smartwatches, calculators) are NOT allowed inside the exam hall.",
        "4. Candidates arriving more than 15 minutes late will NOT be allowed to enter.",
        "5. No candidate will be allowed to leave the exam hall during the first 30 minutes.",
        "6. Possession of unauthorized materials will result in immediate disqualification.",
        "7. Follow all instructions from the invigilators.",
        "8. The QR code on this ticket is for verification purposes only.",
    ]
    for g in guidelines:
        elements.append(Paragraph(g, normal_style))
        elements.append(Spacer(1, 2))
    
    elements.append(Spacer(1, 0.5*cm))
    elements.append(Paragraph("<b>PROHIBITED ITEMS:</b> Mobile phones, smart watches, Bluetooth devices, programmable calculators, any written material or notes.", warning_style))
    
    elements.append(Spacer(1, 1*cm))
    elements.append(Paragraph("This is a computer-generated document and is valid without signature.", footer_style))
    elements.append(Paragraph(f"Generated on: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC", footer_style))
    
    doc.build(elements)
    buffer.seek(0)
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="DOWNLOAD",
        module="hall_ticket",
        entity_type="hall_ticket",
        entity_id=hall_ticket_number,
        ip_address=get_client_ip(request) if request else None,
        user_agent=get_user_agent(request) if request else None,
        description=f"Downloaded hall ticket for application {application_id}"
    )
    
    filename = f"hall_ticket_{hall_ticket_number}.pdf"
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@api_router.get("/candidate/applications/{application_id}")
async def get_application(application_id: str, current_user: Dict = Depends(get_current_user)):
    """Get application details"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    application = await db.written_exam_applications.find_one(
        {"id": application_id, "candidate_id": candidate["id"]},
        {"_id": 0}
    )
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # Enrich with exam type and booking
    exam_type = await db.exam_types.find_one({"id": application["exam_type_id"]}, {"_id": 0})
    application["exam_type"] = exam_type
    
    booking = await db.exam_bookings.find_one({"application_id": application_id}, {"_id": 0})
    if booking:
        session = await db.exam_sessions.find_one({"id": booking["exam_session_id"]}, {"_id": 0})
        booking["session"] = session
    application["booking"] = booking
    
    return application


# ============ STAFF APPLICATION REVIEW ============

@api_router.get("/staff/applications")
async def list_pending_applications(
    status: Optional[str] = None,
    include_fcc: bool = True,
    skip: int = 0,
    limit: int = 50,
    current_user: Dict = Depends(require_role(['super_admin', 'st_staff']))
):
    """List applications for staff review (includes both normal and FCC applications)"""
    query = {}
    if status:
        query["status"] = status
    else:
        query["status"] = {"$in": ["submitted", "under_review"]}
    
    # Get normal written exam applications
    total_normal = await db.written_exam_applications.count_documents(query)
    normal_apps = await db.written_exam_applications.find(query, {"_id": 0}).sort("created_at", 1).skip(skip).limit(limit).to_list(limit)
    
    # Enrich normal applications
    for app in normal_apps:
        app["application_source"] = "fcc" if app.get("is_fcc_application") else "normal"
        candidate = await db.candidates.find_one({"id": app.get("candidate_id")}, {"_id": 0})
        if candidate:
            user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "email": 1, "first_name": 1, "last_name": 1})
            app["candidate"] = {**candidate, "user": user}
        
        exam_type = await db.exam_types.find_one({"id": app.get("exam_type_id")}, {"_id": 0})
        app["exam_type"] = exam_type
        
        # If FCC application, get FCC details
        if app.get("fcc_application_id"):
            fcc_app = await db.fcc_applications.find_one({"id": app["fcc_application_id"]}, {"_id": 0})
            if fcc_app:
                app["fcc_details"] = {
                    "application_number": fcc_app.get("application_number"),
                    "foreign_country": fcc_app.get("foreign_country"),
                    "foreign_qualification": fcc_app.get("foreign_qualification"),
                    "target_competency_class": fcc_app.get("target_competency_class")
                }
    
    return {"applications": normal_apps, "total": total_normal, "skip": skip, "limit": limit}


@api_router.get("/staff/applications/{application_id}")
async def get_application_for_review(
    application_id: str,
    current_user: Dict = Depends(require_role(['super_admin', 'st_staff']))
):
    """Get a single application details for staff review"""
    application = await db.written_exam_applications.find_one({"id": application_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # Enrich with candidate info
    candidate = await db.candidates.find_one({"id": application["candidate_id"]}, {"_id": 0})
    if candidate:
        user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "email": 1, "first_name": 1, "last_name": 1})
        application["candidate"] = {**candidate, "user": user}
    
    # Enrich with exam type info
    exam_type = await db.exam_types.find_one({"id": application["exam_type_id"]}, {"_id": 0})
    application["exam_type"] = exam_type
    
    return application


class ReviewApplicationData(BaseModel):
    status: str  # approved, rejected, amendment_required
    review_notes: Optional[str] = None
    amendment_notes: Optional[str] = None


@api_router.put("/staff/applications/{application_id}/review")
async def review_application(
    application_id: str,
    review_data: ReviewApplicationData,
    request: Request = None,
    current_user: Dict = Depends(require_role(['super_admin', 'st_staff']))
):
    """Review and update application status"""
    status = review_data.status
    review_notes = review_data.review_notes
    amendment_notes = review_data.amendment_notes
    
    application = await db.written_exam_applications.find_one({"id": application_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if status not in ["approved", "rejected", "amendment_required"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    old_status = application["status"]
    new_status = status
    if status == "approved":
        new_status = "payment_pending"
    
    update_data = {
        "status": new_status,
        "reviewed_by": current_user.get("sub"),
        "review_date": datetime.now(timezone.utc).isoformat(),
        "review_notes": review_notes,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    if amendment_notes:
        update_data["amendment_notes"] = amendment_notes
    
    await db.written_exam_applications.update_one({"id": application_id}, {"$set": update_data})
    
    # Get candidate user for notification
    candidate = await db.candidates.find_one({"id": application["candidate_id"]}, {"_id": 0})
    if candidate:
        # Create notification
        if status == "approved":
            message = f"Your application {application['application_number']} has been approved. Please proceed with payment."
        elif status == "rejected":
            message = f"Your application {application['application_number']} has been rejected. Reason: {review_notes}"
        else:
            message = f"Your application {application['application_number']} requires amendment. Notes: {amendment_notes}"
        
        await create_notification(
            user_id=candidate["user_id"],
            subject=f"Application {status.replace('_', ' ').title()}",
            message=message
        )
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="exams",
        entity_type="application",
        entity_id=application_id,
        old_value={"status": old_status},
        new_value={"status": new_status},
        ip_address=get_client_ip(request) if request else None,
        user_agent=get_user_agent(request) if request else None,
        description=f"Application reviewed: {status}"
    )
    
    return {"message": f"Application {status}"}


# ============ PAYMENT (MOCK) ============

class PaymentRequest(BaseModel):
    payment_method: str = "online"


@api_router.post("/candidate/applications/{application_id}/pay")
async def process_payment(
    application_id: str,
    payment_data: PaymentRequest = None,
    request: Request = None,
    current_user: Dict = Depends(get_current_user)
):
    """Process mock payment for application"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    application = await db.written_exam_applications.find_one(
        {"id": application_id, "candidate_id": candidate["id"]},
        {"_id": 0}
    )
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application["status"] != "payment_pending":
        raise HTTPException(status_code=400, detail="Application is not pending payment. Current status: " + application["status"])
    
    # Mock payment processing
    payment_reference = f"PAY-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{generate_uuid()[:6].upper()}"
    
    # Get exam type for amount
    exam_type = await db.exam_types.find_one({"id": application["exam_type_id"]}, {"_id": 0})
    payment_amount = (exam_type.get("exam_fee", 0) + exam_type.get("registration_fee", 0)) if exam_type else 0
    
    await db.written_exam_applications.update_one(
        {"id": application_id},
        {"$set": {
            "status": "payment_completed",
            "payment_status": "completed",
            "payment_date": datetime.now(timezone.utc).isoformat(),
            "payment_reference": payment_reference,
            "payment_amount": payment_amount,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Create notification
    await create_notification(
        user_id=user_id,
        subject="Payment Successful",
        message=f"Payment for application {application['application_number']} completed. Reference: {payment_reference}. You can now book your exam session."
    )
    
    return {"payment_reference": payment_reference, "message": "Payment successful. You can now book your exam session."}


# ============ EXAM BOOKING ============

def generate_docket_number():
    """Generate unique docket number"""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    random_part = generate_uuid()[:6].upper()
    return f"DOCK-{timestamp}-{random_part}"


class BookExamRequest(BaseModel):
    session_id: str


@api_router.post("/candidate/applications/{application_id}/book")
async def book_exam_session(
    application_id: str,
    booking_data: BookExamRequest,
    request: Request,
    current_user: Dict = Depends(get_current_user)
):
    """Book an exam session for an application"""
    user_id = current_user.get("sub")
    session_id = booking_data.session_id
    
    # Get candidate
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    # Get application
    application = await db.written_exam_applications.find_one(
        {"id": application_id, "candidate_id": candidate["id"]},
        {"_id": 0}
    )
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # Check payment is completed
    if application.get("payment_status") != "completed":
        raise HTTPException(status_code=400, detail="Payment must be completed before booking")
    
    # Check not already booked
    existing_booking = await db.exam_bookings.find_one({"application_id": application_id})
    if existing_booking:
        raise HTTPException(status_code=400, detail="Application already has a booking")
    
    # Get session
    session = await db.exam_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Exam session not found")
    
    # Check session is open
    if session.get("status") != "open":
        raise HTTPException(status_code=400, detail="Exam session is not available for booking")
    
    # Check session is for the same exam type
    if session.get("exam_type_id") != application.get("exam_type_id"):
        raise HTTPException(status_code=400, detail="Session is for a different exam type")
    
    # Check capacity
    if session.get("booked_count", 0) >= session.get("capacity", 0):
        raise HTTPException(status_code=400, detail="Exam session is full")
    
    # Create booking
    booking_id = generate_uuid()
    docket_number = generate_docket_number()
    
    booking = {
        "id": booking_id,
        "application_id": application_id,
        "candidate_id": candidate["id"],
        "exam_session_id": session_id,
        "docket_number": docket_number,
        "booking_date": datetime.now(timezone.utc).isoformat(),
        "status": "confirmed",
        "attendance_status": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.exam_bookings.insert_one(booking)
    
    # Update session booked count
    await db.exam_sessions.update_one(
        {"id": session_id},
        {"$inc": {"booked_count": 1}}
    )
    
    # Update application status
    await db.written_exam_applications.update_one(
        {"id": application_id},
        {"$set": {"status": "booked", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Create notification
    await create_notification(
        user_id=user_id,
        subject="Exam Session Booked",
        message=f"Your exam session has been booked. Docket Number: {docket_number}. Date: {session['session_date']} at {session['start_time']}. Venue: {session['venue']}"
    )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="exams",
        entity_type="booking",
        entity_id=booking_id,
        ip_address=get_client_ip(request) if request else None,
        user_agent=get_user_agent(request) if request else None,
        description=f"Booked exam session. Docket: {docket_number}"
    )
    
    return {
        "id": booking_id,
        "docket_number": docket_number,
        "session_date": session["session_date"],
        "start_time": session["start_time"],
        "end_time": session["end_time"],
        "venue": session["venue"],
        "message": "Exam session booked successfully"
    }


@api_router.get("/candidate/applications/{application_id}/booking")
async def get_booking_details(
    application_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Get booking details for an application"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    booking = await db.exam_bookings.find_one(
        {"application_id": application_id, "candidate_id": candidate["id"]},
        {"_id": 0}
    )
    
    if not booking:
        raise HTTPException(status_code=404, detail="No booking found for this application")
    
    # Get session details
    session = await db.exam_sessions.find_one({"id": booking["exam_session_id"]}, {"_id": 0})
    booking["session"] = session
    
    return booking


@api_router.get("/candidate/applications/{application_id}/payment-slip")
async def get_payment_slip(
    application_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Get payment slip data for an application (JSON)"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    application = await db.written_exam_applications.find_one(
        {"id": application_id, "candidate_id": candidate["id"]},
        {"_id": 0}
    )
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application.get("payment_status") != "completed":
        raise HTTPException(status_code=400, detail="Payment not completed")
    
    # Get exam type for fee details
    exam_type = await db.exam_types.find_one({"id": application["exam_type_id"]}, {"_id": 0})
    
    # Get user details
    user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
    
    return {
        "payment_slip": {
            "reference": application.get("payment_reference"),
            "application_number": application.get("application_number"),
            "candidate_name": f"{user.get('first_name', '')} {user.get('last_name', '')}",
            "candidate_email": user.get("email"),
            "exam_type": exam_type.get("name") if exam_type else "N/A",
            "competency_class": exam_type.get("competency_class") if exam_type else "N/A",
            "exam_fee": exam_type.get("exam_fee", 0) if exam_type else 0,
            "registration_fee": exam_type.get("registration_fee", 0) if exam_type else 0,
            "total_amount": application.get("payment_amount", 0),
            "payment_date": application.get("payment_date"),
            "payment_method": "Online Payment (Mock)",
            "status": "PAID",
            "issued_by": "Suruhanjaya Tenaga (Energy Commission)",
            "generated_at": datetime.now(timezone.utc).isoformat()
        }
    }


@api_router.get("/candidate/applications/{application_id}/payment-slip/pdf")
async def download_payment_slip_pdf(
    application_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Download payment slip as PDF"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    application = await db.written_exam_applications.find_one(
        {"id": application_id, "candidate_id": candidate["id"]},
        {"_id": 0}
    )
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application.get("payment_status") != "completed":
        raise HTTPException(status_code=400, detail="Payment not completed")
    
    exam_type = await db.exam_types.find_one({"id": application["exam_type_id"]}, {"_id": 0})
    user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
    
    # Generate PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm, leftMargin=2*cm, rightMargin=2*cm)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], alignment=TA_CENTER, fontSize=18, textColor=HexColor('#1e3a8a'))
    header_style = ParagraphStyle('Header', parent=styles['Heading2'], alignment=TA_CENTER, fontSize=14, textColor=HexColor('#1e40af'))
    normal_style = ParagraphStyle('Normal', parent=styles['Normal'], fontSize=11)
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=9, textColor=HexColor('#6b7280'), alignment=TA_CENTER)
    
    elements = []
    
    # Header
    elements.append(Paragraph("SURUHANJAYA TENAGA", title_style))
    elements.append(Paragraph("(Energy Commission)", header_style))
    elements.append(Spacer(1, 0.5*cm))
    elements.append(Paragraph("<b>OFFICIAL PAYMENT RECEIPT</b>", ParagraphStyle('Receipt', parent=styles['Heading2'], alignment=TA_CENTER, fontSize=16)))
    elements.append(Spacer(1, 1*cm))
    
    # Payment details table
    payment_date = application.get("payment_date", "")
    if payment_date and isinstance(payment_date, str):
        payment_date = payment_date[:10]  # Get date part only
    
    data = [
        ["Receipt Reference:", application.get("payment_reference", "N/A")],
        ["Application Number:", application.get("application_number", "N/A")],
        ["", ""],
        ["CANDIDATE DETAILS", ""],
        ["Name:", f"{user.get('first_name', '')} {user.get('last_name', '')}"],
        ["Email:", user.get("email", "N/A")],
        ["", ""],
        ["EXAMINATION DETAILS", ""],
        ["Exam Type:", exam_type.get("name", "N/A") if exam_type else "N/A"],
        ["Competency Class:", exam_type.get("competency_class", "N/A") if exam_type else "N/A"],
        ["", ""],
        ["PAYMENT BREAKDOWN", ""],
        ["Examination Fee:", f"RM {exam_type.get('exam_fee', 0):.2f}" if exam_type else "N/A"],
        ["Registration Fee:", f"RM {exam_type.get('registration_fee', 0):.2f}" if exam_type else "N/A"],
        ["", ""],
        ["TOTAL AMOUNT:", f"RM {application.get('payment_amount', 0):.2f}"],
        ["Payment Date:", payment_date],
        ["Payment Method:", "Online Payment"],
        ["Status:", "PAID"],
    ]
    
    col_widths = [5*cm, 10*cm]
    table = Table(data, colWidths=col_widths)
    table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('FONTNAME', (0, 3), (0, 3), 'Helvetica-Bold'),
        ('FONTNAME', (0, 7), (0, 7), 'Helvetica-Bold'),
        ('FONTNAME', (0, 11), (0, 11), 'Helvetica-Bold'),
        ('FONTNAME', (0, 15), (1, 15), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 15), (1, 15), 12),
        ('TEXTCOLOR', (0, 15), (1, 15), HexColor('#1e3a8a')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('LINEBELOW', (0, 14), (1, 14), 1, HexColor('#1e3a8a')),
    ]))
    elements.append(table)
    
    elements.append(Spacer(1, 2*cm))
    elements.append(Paragraph("This is a computer-generated receipt. No signature is required.", footer_style))
    elements.append(Paragraph(f"Generated on: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC", footer_style))
    
    doc.build(elements)
    buffer.seek(0)
    
    filename = f"payment_slip_{application.get('application_number', 'unknown')}.pdf"
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@api_router.get("/candidate/applications/{application_id}/summary")
async def get_application_summary(
    application_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Get application summary for download"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    application = await db.written_exam_applications.find_one(
        {"id": application_id, "candidate_id": candidate["id"]},
        {"_id": 0}
    )
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # Get exam type
    exam_type = await db.exam_types.find_one({"id": application["exam_type_id"]}, {"_id": 0})
    
    # Get user details
    user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
    
    # Get booking if exists
    booking = await db.exam_bookings.find_one({"application_id": application_id}, {"_id": 0})
    session = None
    if booking:
        session = await db.exam_sessions.find_one({"id": booking["exam_session_id"]}, {"_id": 0})
    
    return {
        "summary": {
            "application_number": application.get("application_number"),
            "status": application.get("status"),
            "submitted_at": application.get("created_at"),
            "candidate": {
                "name": f"{user.get('first_name', '')} {user.get('last_name', '')}",
                "email": user.get("email"),
                "details": application.get("applicant_details", {})
            },
            "exam": {
                "type": exam_type.get("name") if exam_type else "N/A",
                "competency_class": exam_type.get("competency_class") if exam_type else "N/A",
                "duration_minutes": exam_type.get("duration_minutes") if exam_type else 0,
                "passing_score": exam_type.get("passing_score") if exam_type else 0
            },
            "employer": application.get("employer_details", {}),
            "experience": application.get("experience_details", []),
            "documents": application.get("documents", []),
            "payment": {
                "status": application.get("payment_status"),
                "reference": application.get("payment_reference"),
                "amount": application.get("payment_amount"),
                "date": application.get("payment_date")
            },
            "booking": {
                "docket_number": booking.get("docket_number") if booking else None,
                "session_date": session.get("session_date") if session else None,
                "session_time": f"{session.get('start_time')} - {session.get('end_time')}" if session else None,
                "venue": session.get("venue") if session else None
            } if booking else None,
            "generated_at": datetime.now(timezone.utc).isoformat()
        }
    }


@api_router.get("/candidate/applications/{application_id}/summary/pdf")
async def download_application_summary_pdf(
    application_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Download application summary as PDF"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    application = await db.written_exam_applications.find_one(
        {"id": application_id, "candidate_id": candidate["id"]},
        {"_id": 0}
    )
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    exam_type = await db.exam_types.find_one({"id": application["exam_type_id"]}, {"_id": 0})
    user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
    
    booking = await db.exam_bookings.find_one({"application_id": application_id}, {"_id": 0})
    session = None
    if booking:
        session = await db.exam_sessions.find_one({"id": booking["exam_session_id"]}, {"_id": 0})
    
    # Generate PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm, leftMargin=2*cm, rightMargin=2*cm)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], alignment=TA_CENTER, fontSize=18, textColor=HexColor('#1e3a8a'))
    header_style = ParagraphStyle('Header', parent=styles['Heading2'], alignment=TA_CENTER, fontSize=14, textColor=HexColor('#1e40af'))
    section_style = ParagraphStyle('Section', parent=styles['Heading3'], fontSize=12, textColor=HexColor('#1e3a8a'), spaceAfter=10)
    normal_style = ParagraphStyle('Normal', parent=styles['Normal'], fontSize=10)
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=9, textColor=HexColor('#6b7280'), alignment=TA_CENTER)
    
    elements = []
    
    # Header
    elements.append(Paragraph("SURUHANJAYA TENAGA", title_style))
    elements.append(Paragraph("(Energy Commission)", header_style))
    elements.append(Spacer(1, 0.5*cm))
    elements.append(Paragraph("<b>APPLICATION SUMMARY</b>", ParagraphStyle('Summary', parent=styles['Heading2'], alignment=TA_CENTER, fontSize=16)))
    elements.append(Spacer(1, 0.5*cm))
    
    # Application Status Banner
    status_color = '#22c55e' if application.get('status') == 'payment_completed' else '#eab308' if 'pending' in application.get('status', '') else '#3b82f6'
    elements.append(Paragraph(f"Status: <b>{application.get('status', 'N/A').upper().replace('_', ' ')}</b>", 
                              ParagraphStyle('Status', parent=styles['Normal'], alignment=TA_CENTER, fontSize=12, textColor=HexColor(status_color))))
    elements.append(Spacer(1, 0.5*cm))
    
    # Application Details
    elements.append(Paragraph("APPLICATION DETAILS", section_style))
    app_data = [
        ["Application Number:", application.get("application_number", "N/A")],
        ["Submission Date:", application.get("created_at", "N/A")[:10] if application.get("created_at") else "N/A"],
    ]
    app_table = Table(app_data, colWidths=[5*cm, 10*cm])
    app_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(app_table)
    elements.append(Spacer(1, 0.5*cm))
    
    # Candidate Details
    elements.append(Paragraph("CANDIDATE INFORMATION", section_style))
    applicant_details = application.get("applicant_details", {})
    candidate_data = [
        ["Full Name:", applicant_details.get("full_name", f"{user.get('first_name', '')} {user.get('last_name', '')}")],
        ["IC/Passport:", applicant_details.get("ic_number", "N/A")],
        ["Email:", user.get("email", "N/A")],
        ["Phone:", applicant_details.get("phone", "N/A")],
        ["Address:", applicant_details.get("address", "N/A")],
    ]
    candidate_table = Table(candidate_data, colWidths=[5*cm, 10*cm])
    candidate_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(candidate_table)
    elements.append(Spacer(1, 0.5*cm))
    
    # Examination Details
    elements.append(Paragraph("EXAMINATION DETAILS", section_style))
    exam_data = [
        ["Exam Type:", exam_type.get("name", "N/A") if exam_type else "N/A"],
        ["Competency Class:", exam_type.get("competency_class", "N/A") if exam_type else "N/A"],
        ["Duration:", f"{exam_type.get('duration_minutes', 0)} minutes" if exam_type else "N/A"],
        ["Passing Score:", f"{exam_type.get('passing_score', 0)}%" if exam_type else "N/A"],
    ]
    exam_table = Table(exam_data, colWidths=[5*cm, 10*cm])
    exam_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(exam_table)
    elements.append(Spacer(1, 0.5*cm))
    
    # Employer Details
    employer_details = application.get("employer_details", {})
    if employer_details:
        elements.append(Paragraph("EMPLOYER INFORMATION", section_style))
        employer_data = [
            ["Company Name:", employer_details.get("company_name", "N/A")],
            ["Job Title:", employer_details.get("job_title", "N/A")],
            ["Address:", employer_details.get("address", "N/A")],
            ["Supervisor:", employer_details.get("supervisor_name", "N/A")],
        ]
        employer_table = Table(employer_data, colWidths=[5*cm, 10*cm])
        employer_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(employer_table)
        elements.append(Spacer(1, 0.5*cm))
    
    # Payment Details
    if application.get("payment_status") == "completed":
        elements.append(Paragraph("PAYMENT INFORMATION", section_style))
        payment_data = [
            ["Payment Status:", "COMPLETED"],
            ["Reference Number:", application.get("payment_reference", "N/A")],
            ["Amount Paid:", f"RM {application.get('payment_amount', 0):.2f}"],
            ["Payment Date:", application.get("payment_date", "N/A")[:10] if application.get("payment_date") else "N/A"],
        ]
        payment_table = Table(payment_data, colWidths=[5*cm, 10*cm])
        payment_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(payment_table)
        elements.append(Spacer(1, 0.5*cm))
    
    # Booking Details
    if booking and session:
        elements.append(Paragraph("EXAM BOOKING", section_style))
        booking_data = [
            ["Docket Number:", booking.get("docket_number", "N/A")],
            ["Session Date:", session.get("session_date", "N/A")],
            ["Session Time:", f"{session.get('start_time', '')} - {session.get('end_time', '')}"],
            ["Venue:", session.get("venue", "N/A")],
        ]
        booking_table = Table(booking_data, colWidths=[5*cm, 10*cm])
        booking_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(booking_table)
    
    elements.append(Spacer(1, 1.5*cm))
    elements.append(Paragraph("This is a computer-generated document. No signature is required.", footer_style))
    elements.append(Paragraph(f"Generated on: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC", footer_style))
    
    doc.build(elements)
    buffer.seek(0)
    
    filename = f"application_summary_{application.get('application_number', 'unknown')}.pdf"
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@api_router.get("/candidate/bookings")
async def list_candidate_bookings(current_user: Dict = Depends(get_current_user)):
    """List ONLY written exam bookings for the current candidate (P0 Fix: Interview data moved to /candidate/interview-bookings)"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    all_bookings = []
    
    # Get ONLY exam bookings (P0 Fix: Remove interview bookings from this endpoint)
    exam_bookings = await db.exam_bookings.find(
        {"candidate_id": candidate["id"], "status": {"$in": ["confirmed", "completed", "cancelled"]}},
        {"_id": 0}
    ).to_list(100)
    
    for booking in exam_bookings:
        session = await db.exam_sessions.find_one({"id": booking["exam_session_id"]}, {"_id": 0})
        application = await db.written_exam_applications.find_one({"id": booking["application_id"]}, {"_id": 0})
        
        exam_type = None
        if application:
            exam_type = await db.exam_types.find_one({"id": application["exam_type_id"]}, {"_id": 0, "name": 1})
        
        all_bookings.append({
            "id": booking["id"],
            "type": "exam",
            "type_label": "Written Exam",
            "exam_type_name": exam_type.get("name") if exam_type else "N/A",
            "session_date": session.get("session_date") if session else None,
            "start_time": session.get("start_time") if session else None,
            "end_time": session.get("end_time") if session else None,
            "venue": session.get("venue") if session else "N/A",
            "status": booking.get("status", "confirmed"),
            "docket_number": booking.get("docket_number"),
            "booked_at": booking.get("booked_at"),
            "application_status": application.get("status") if application else None
        })
    
    # Sort by session_date (newest first)
    all_bookings.sort(key=lambda x: x.get("session_date") or "", reverse=True)
    
    return {"bookings": all_bookings}


# ============ EXAM RESULTS ============

@api_router.get("/candidate/results")
async def list_candidate_results(current_user: Dict = Depends(get_current_user)):
    """List all exam results for the current candidate"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    results = await db.exam_results.find(
        {"candidate_id": candidate["id"], "is_published": True},
        {"_id": 0}
    ).to_list(100)
    
    # Enrich with exam type info
    for result in results:
        exam_type = await db.exam_types.find_one({"id": result["exam_type_id"]}, {"_id": 0})
        result["exam_type"] = exam_type
    
    return {"results": results}


# ============ RESCHEDULE REQUESTS (S01-2) ============

class RescheduleRequestCreate(BaseModel):
    booking_id: str
    booking_type: str  # 'exam' or 'interview'
    reason: str
    document_url: Optional[str] = None


@api_router.post("/candidate/reschedule-requests")
async def create_reschedule_request(
    data: RescheduleRequestCreate,
    request: Request,
    current_user: Dict = Depends(get_current_user)
):
    """Request to reschedule an exam or interview booking"""
    user_id = current_user.get("sub")
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    # Validate booking
    if data.booking_type == 'exam':
        booking = await db.exam_bookings.find_one({
            "id": data.booking_id, 
            "candidate_id": candidate["id"]
        }, {"_id": 0})
    else:
        booking = await db.interview_bookings.find_one({
            "id": data.booking_id,
            "candidate_id": candidate["id"]
        }, {"_id": 0})
    
    if not booking:
        # P2 FIX: Provide clear error message when no booking exists
        raise HTTPException(
            status_code=404, 
            detail=f"No confirmed {data.booking_type} booking found. You can only reschedule an active booking that you have previously made."
        )
    
    if booking.get("status") not in ["confirmed"]:
        raise HTTPException(status_code=400, detail="Only confirmed bookings can be rescheduled")
    
    # Check if there's already a pending request
    existing = await db.reschedule_requests.find_one({
        "booking_id": data.booking_id,
        "status": "pending"
    })
    if existing:
        raise HTTPException(status_code=400, detail="There is already a pending reschedule request")
    
    request_id = generate_uuid()
    reschedule_request = {
        "id": request_id,
        "booking_id": data.booking_id,
        "booking_type": data.booking_type,
        "candidate_id": candidate["id"],
        "reason": data.reason,
        "document_url": data.document_url,
        "status": "pending",  # pending, approved, rejected
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.reschedule_requests.insert_one(reschedule_request)
    
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="reschedule",
        entity_type="reschedule_request",
        entity_id=request_id,
        new_value={"booking_type": data.booking_type, "reason": data.reason},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Created reschedule request for {data.booking_type}"
    )
    
    return {"id": request_id, "message": "Reschedule request submitted"}


@api_router.get("/candidate/reschedule-requests")
async def list_candidate_reschedule_requests(
    current_user: Dict = Depends(get_current_user)
):
    """List candidate's reschedule requests"""
    user_id = current_user.get("sub")
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    requests = await db.reschedule_requests.find(
        {"candidate_id": candidate["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    return {"requests": requests}


@api_router.get("/staff/reschedule-requests")
async def list_reschedule_requests(
    status: Optional[str] = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """List all reschedule requests for staff review"""
    query = {}
    if status:
        query["status"] = status
    
    requests = await db.reschedule_requests.find(query, {"_id": 0}).sort("created_at", -1).to_list(200)
    
    # Enrich with candidate info
    for req in requests:
        candidate = await db.candidates.find_one({"id": req["candidate_id"]}, {"_id": 0})
        if candidate:
            user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
            req["candidate_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() if user else "N/A"
            req["candidate_email"] = user.get("email") if user else "N/A"
    
    return {"requests": requests}


class RescheduleReviewData(BaseModel):
    status: str  # approved, rejected
    review_notes: Optional[str] = None


@api_router.put("/staff/reschedule-requests/{request_id}")
async def review_reschedule_request(
    request_id: str,
    data: RescheduleReviewData,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """
    FIX #3: Review and approve/reject reschedule request.
    After approval:
    - Update status to 'approved'
    - Mark original booking as 'rescheduled'
    - Notify candidate to SELECT and BOOK a new session (not auto-assigned)
    """
    reschedule_req = await db.reschedule_requests.find_one({"id": request_id}, {"_id": 0})
    if not reschedule_req:
        raise HTTPException(status_code=404, detail="Request not found")
    
    if reschedule_req.get("status") != "pending":
        raise HTTPException(status_code=400, detail="Request has already been processed")
    
    # Update request status
    await db.reschedule_requests.update_one(
        {"id": request_id},
        {
            "$set": {
                "status": data.status,
                "review_notes": data.review_notes,
                "reviewed_by": current_user.get("sub"),
                "reviewed_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # FIX #3: If approved, mark original booking and allow candidate to rebook
    if data.status == "approved":
        collection = "exam_bookings" if reschedule_req["booking_type"] == "exam" else "interview_bookings"
        
        # Get original booking to find the application
        original_booking = await db[collection].find_one({"id": reschedule_req["booking_id"]}, {"_id": 0})
        application_id = original_booking.get("application_id") if original_booking else None
        
        # Update booking status to 'rescheduled'
        await db[collection].update_one(
            {"id": reschedule_req["booking_id"]},
            {"$set": {
                "status": "rescheduled", 
                "rescheduled_at": datetime.now(timezone.utc).isoformat(),
                "reschedule_request_id": request_id,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # FIX #3: Update application to allow rebooking
        if application_id and reschedule_req["booking_type"] == "exam":
            await db.written_exam_applications.update_one(
                {"id": application_id},
                {"$set": {
                    "status": "approved",  # Reset to approved so candidate can rebook
                    "can_rebook": True,
                    "rescheduled_from_booking": reschedule_req["booking_id"],
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
        
        # FIX #3: Notify candidate to SELECT and BOOK a new slot (not auto-assigned)
        candidate = await db.candidates.find_one({"id": reschedule_req["candidate_id"]}, {"_id": 0})
        if candidate:
            notification = {
                "id": generate_uuid(),
                "user_id": candidate["user_id"],
                "type": "reschedule_approved",
                "subject": "Reschedule Request Approved - Book New Session",
                "message": f"Your reschedule request has been approved. Please go to your application and select a new {reschedule_req['booking_type']} session from the available slots. Your original booking has been cancelled.",
                "reference_type": "reschedule_request",
                "reference_id": request_id,
                "action_required": True,
                "action_url": f"/candidate/applications/{application_id}" if application_id else "/candidate/applications",
                "is_read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification)
    
    elif data.status == "rejected":
        # Notify candidate of rejection
        candidate = await db.candidates.find_one({"id": reschedule_req["candidate_id"]}, {"_id": 0})
        if candidate:
            notification = {
                "id": generate_uuid(),
                "user_id": candidate["user_id"],
                "type": "reschedule_rejected",
                "subject": "Reschedule Request Rejected",
                "message": f"Your reschedule request was not approved. Please attend your originally scheduled {reschedule_req['booking_type']}. Reason: {data.review_notes or 'No additional notes provided.'}",
                "reference_type": "reschedule_request",
                "reference_id": request_id,
                "is_read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification)
    
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="reschedule",
        entity_type="reschedule_request",
        entity_id=request_id,
        new_value={"status": data.status},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Reviewed reschedule request: {data.status}"
    )
    
    return {"message": f"Request {data.status}"}


@api_router.post("/staff/results")
async def publish_result(
    booking_id: str,
    score: float,
    request: Request,
    current_user: Dict = Depends(require_role(['super_admin', 'st_staff']))
):
    """Publish exam result (staff only)"""
    booking = await db.exam_bookings.find_one({"id": booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    application = await db.written_exam_applications.find_one({"id": booking["application_id"]}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    exam_type = await db.exam_types.find_one({"id": application["exam_type_id"]}, {"_id": 0})
    passed = score >= exam_type["passing_score"]
    
    result_id = generate_uuid()
    result = {
        "id": result_id,
        "booking_id": booking_id,
        "candidate_id": booking["candidate_id"],
        "exam_type_id": application["exam_type_id"],
        "score": score,
        "passing_score": exam_type["passing_score"],
        "passed": passed,
        "marked_by": current_user.get("sub"),
        "marked_date": datetime.now(timezone.utc).isoformat(),
        "published_date": datetime.now(timezone.utc).isoformat(),
        "is_published": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.exam_results.insert_one(result)
    
    # Update booking status
    await db.exam_bookings.update_one({"id": booking_id}, {"$set": {"status": "completed"}})
    
    # Get candidate for notification
    candidate = await db.candidates.find_one({"id": booking["candidate_id"]}, {"_id": 0})
    
    if passed:
        # Create interview invitation if passed
        interview_app_id = generate_uuid()
        eligible_until = calculate_expiry_date(datetime.now(timezone.utc), 12)  # 1 year validity
        
        interview_app = {
            "id": interview_app_id,
            "candidate_id": booking["candidate_id"],
            "written_result_id": result_id,
            "status": "draft",
            "eligible_until": eligible_until.isoformat(),
            "interview_type": "standard",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.interview_applications.insert_one(interview_app)
        
        await create_notification(
            user_id=candidate["user_id"],
            subject="Exam Result - PASSED",
            message=f"Congratulations! You have passed the {exam_type['name']} exam with a score of {score}%. You are now eligible to apply for the interview. Please book your interview session within 12 months."
        )
    else:
        await create_notification(
            user_id=candidate["user_id"],
            subject="Exam Result - NOT PASSED",
            message=f"Your result for {exam_type['name']} exam: Score {score}% (Passing: {exam_type['passing_score']}%). You may re-apply for the examination."
        )
    
    return {"result_id": result_id, "passed": passed, "message": "Result published"}


# ============ CERTIFICATES ============

@api_router.get("/candidate/certificates")
async def list_candidate_certificates(current_user: Dict = Depends(get_current_user)):
    """List all certificates for the current candidate"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    certificates = await db.certificates.find({"candidate_id": candidate["id"]}, {"_id": 0}).to_list(100)
    
    return {"certificates": certificates}


@api_router.get("/verify/{certificate_number}")
async def verify_certificate_public(certificate_number: str):
    """Public certificate verification (no auth required)"""
    certificate = await db.certificates.find_one(
        {"certificate_number": certificate_number},
        {"_id": 0}
    )
    
    if not certificate:
        return {
            "valid": False,
            "message": "Certificate not found",
            "certificate_number": certificate_number
        }
    
    # Check expiry - handle both ISO format with and without timezone
    try:
        expiry_str = certificate.get("expiry_date", "")
        if expiry_str:
            # Handle various date formats
            if "Z" in expiry_str:
                expiry_date = datetime.fromisoformat(expiry_str.replace("Z", "+00:00"))
            elif "+" in expiry_str or expiry_str.endswith("00"):
                expiry_date = datetime.fromisoformat(expiry_str)
            else:
                expiry_date = datetime.fromisoformat(expiry_str).replace(tzinfo=timezone.utc)
            is_expired = datetime.now(timezone.utc) > expiry_date
        else:
            is_expired = False
    except Exception:
        is_expired = False
    
    # Get status - handle both "valid" and "active"
    status = certificate.get("status", "unknown")
    if status == "active":
        status = "valid"  # Normalize to "valid" for display
    
    if is_expired and status == "valid":
        status = "expired"
    
    # Get holder name - check multiple fields
    holder_name = certificate.get("holder_name") or certificate.get("candidate_name") or "N/A"
    
    # Get exam type name
    exam_type_name = certificate.get("exam_type_name") or certificate.get("exam_type") or "N/A"
    
    return {
        "valid": status == "valid",
        "certificate_number": certificate["certificate_number"],
        "holder_name": holder_name,
        "exam_type": exam_type_name,
        "competency_class": certificate.get("competency_class", "N/A"),
        "issue_date": certificate.get("issue_date", "N/A")[:10] if certificate.get("issue_date") else "N/A",
        "expiry_date": certificate.get("expiry_date", "N/A")[:10] if certificate.get("expiry_date") else "N/A",
        "status": status,
        "message": "Certificate is valid and active" if status == "valid" else f"Certificate status: {status}"
    }


@api_router.post("/staff/certificates/issue")
async def issue_certificate(
    candidate_id: str,
    competency_class: CompetencyClass,
    request: Request,
    current_user: Dict = Depends(require_role(['super_admin', 'st_staff']))
):
    """Issue a competency certificate"""
    candidate = await db.candidates.find_one({"id": candidate_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Generate certificate
    cert_number = generate_certificate_number("COMP")
    issue_date = datetime.now(timezone.utc)
    expiry_date = calculate_expiry_date(issue_date, 12)
    
    # Get frontend URL for verification
    frontend_url = os.environ.get("FRONTEND_URL", "https://st-energy.gov.my")
    verify_url = f"{frontend_url}/verify/{cert_number}"
    
    # QR code data
    qr_data = f"{verify_url}|{cert_number}|{user['first_name']} {user['last_name']}|{competency_class.value}|{issue_date.strftime('%Y-%m-%d')}|{expiry_date.strftime('%Y-%m-%d')}"
    qr_code = generate_qr_code(qr_data)
    
    cert_id = generate_uuid()
    certificate = {
        "id": cert_id,
        "candidate_id": candidate_id,
        "certificate_number": cert_number,
        "certificate_type": "competency",
        "competency_class": competency_class.value,
        "holder_name": f"{user['first_name']} {user['last_name']}",
        "issue_date": issue_date.isoformat(),
        "expiry_date": expiry_date.isoformat(),
        "status": "valid",
        "qr_code_data": qr_data,
        "qr_code_url": f"data:image/png;base64,{qr_code}",
        "verification_url": verify_url,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.certificates.insert_one(certificate)
    
    # Update candidate status
    await db.candidates.update_one(
        {"id": candidate_id},
        {"$set": {
            "competency_status": "competent",
            "current_class": competency_class.value,
            "certificate_number": cert_number,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Create notification
    await create_notification(
        user_id=candidate["user_id"],
        subject="Certificate Issued",
        message=f"Your competency certificate has been issued.\nCertificate Number: {cert_number}\nClass: {competency_class.value}\nValid Until: {expiry_date.strftime('%Y-%m-%d')}"
    )
    
    return {"certificate_id": cert_id, "certificate_number": cert_number, "message": "Certificate issued successfully"}


# ============ NOTIFICATIONS ============

@api_router.get("/notifications")
async def list_notifications(
    unread_only: bool = False,
    skip: int = 0,
    limit: int = 20,
    current_user: Dict = Depends(get_current_user)
):
    """List notifications for the current user"""
    user_id = current_user.get("sub")
    
    query = {"user_id": user_id}
    if unread_only:
        query["is_read"] = False
    
    total = await db.notifications.count_documents(query)
    notifications = await db.notifications.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    unread_count = await db.notifications.count_documents({"user_id": user_id, "is_read": False})
    
    return {"notifications": notifications, "total": total, "unread_count": unread_count}


@api_router.put("/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: str, current_user: Dict = Depends(get_current_user)):
    """Mark a notification as read"""
    user_id = current_user.get("sub")
    
    result = await db.notifications.update_one(
        {"id": notification_id, "user_id": user_id},
        {"$set": {"is_read": True, "read_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    return {"message": "Notification marked as read"}


@api_router.put("/notifications/read-all")
async def mark_all_notifications_read(current_user: Dict = Depends(get_current_user)):
    """Mark all notifications as read"""
    user_id = current_user.get("sub")
    
    await db.notifications.update_many(
        {"user_id": user_id, "is_read": False},
        {"$set": {"is_read": True, "read_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "All notifications marked as read"}


# ============ AUDIT LOGS ============

@api_router.get("/admin/audit-logs")
async def list_audit_logs(
    user_id: Optional[str] = None,
    module: Optional[str] = None,
    action_type: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    current_user: Dict = Depends(require_role(['super_admin']))
):
    """List audit logs (admin only)"""
    query = {}
    if user_id:
        query["user_id"] = user_id
    if module:
        query["module"] = module
    if action_type:
        query["action_type"] = action_type
    if from_date:
        query["created_at"] = {"$gte": from_date}
    if to_date:
        if "created_at" in query:
            query["created_at"]["$lte"] = to_date
        else:
            query["created_at"] = {"$lte": to_date}
    
    total = await db.audit_logs.count_documents(query)
    logs = await db.audit_logs.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    return {"logs": logs, "total": total, "skip": skip, "limit": limit}


# ============ DASHBOARD STATS ============

@api_router.get("/dashboard/stats")
async def get_dashboard_stats(current_user: Dict = Depends(get_current_user)):
    """Get dashboard statistics based on user role"""
    user_id = current_user.get("sub")
    role_ids = current_user.get("role_ids", [])
    
    stats = {}
    
    # Get user's primary role
    primary_role = None
    for role_id in role_ids:
        role = await db.roles.find_one({"id": role_id}, {"_id": 0})
        if role:
            primary_role = role
            break
    
    if not primary_role:
        return {"stats": {}}
    
    role_type = primary_role.get("role_type")
    
    if role_type in ["super_admin", "st_staff"]:
        # Admin/Staff stats - comprehensive system overview
        stats["pending_applications"] = await db.written_exam_applications.count_documents({"status": {"$in": ["submitted", "under_review"]}})
        stats["total_candidates"] = await db.candidates.count_documents({})
        stats["total_users"] = await db.users.count_documents({})
        
        # Institution stats
        stats["total_institutions"] = await db.institutions.count_documents({})
        stats["pending_institutions"] = await db.institutions.count_documents({"accreditation_status": "pending"})
        stats["active_institutions"] = await db.institutions.count_documents({"accreditation_status": "active"})
        stats["under_review_institutions"] = await db.institutions.count_documents({"accreditation_status": "under_review"})
        stats["accredited_institutions"] = await db.institutions.count_documents({"accreditation_status": {"$in": ["approved", "accredited"]}})
        
        # Certificate stats
        stats["active_certificates"] = await db.certificates.count_documents({"status": "valid"})
        stats["institution_certificates"] = await db.institution_certificates.count_documents({"status": "active"})
        stats["total_certificates"] = stats["active_certificates"] + stats["institution_certificates"]
        
        # Audit stats
        stats["upcoming_sessions"] = await db.exam_sessions.count_documents({"status": "open"})
        stats["scheduled_audits"] = await db.audit_schedules.count_documents({"status": "scheduled"})
        stats["completed_audits"] = await db.audit_schedules.count_documents({"status": "completed"})
        stats["pending_audits"] = stats["scheduled_audits"]
        
        # Enforcement & Appeals
        stats["active_enforcements"] = await db.enforcements.count_documents({"status": "active"})
        stats["pending_appeals"] = await db.appeals.count_documents({"status": "pending"})
        
    elif role_type == "candidate":
        candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
        if candidate:
            stats["my_applications"] = await db.written_exam_applications.count_documents({"candidate_id": candidate["id"]})
            # Upcoming exams: only confirmed bookings where application is NOT passed/failed
            pipeline = [
                {"$match": {"candidate_id": candidate["id"], "status": "confirmed"}},
                {"$lookup": {
                    "from": "written_exam_applications",
                    "localField": "application_id",
                    "foreignField": "id",
                    "as": "application"
                }},
                {"$unwind": "$application"},
                {"$match": {"application.status": {"$nin": ["passed", "failed"]}}}
            ]
            upcoming_bookings = await db.exam_bookings.aggregate(pipeline).to_list(100)
            stats["upcoming_exams"] = len(upcoming_bookings)
            stats["my_certificates"] = await db.certificates.count_documents({"candidate_id": candidate["id"]})
            # Pending interviews: eligible to book (status=pending) or booked (status=booked)
            stats["pending_interviews"] = await db.interview_applications.count_documents({
                "candidate_id": candidate["id"], 
                "status": {"$in": ["pending", "booked"]}
            })
    
    elif role_type == "institution_admin":
        institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
        if institution:
            stats["accreditation_status"] = institution.get("accreditation_status")
            stats["active_courses"] = await db.accreditation_applications.count_documents({"institution_id": institution["id"], "status": "approved"})
            stats["student_batches"] = await db.student_batches.count_documents({"institution_id": institution["id"]})
            stats["pending_batches"] = await db.student_batches.count_documents({"institution_id": institution["id"], "status": {"$in": ["submitted", "under_review"]}})
            stats["pending_audits"] = await db.audit_schedules.count_documents({"institution_id": institution["id"], "status": "scheduled"})
    
    elif role_type == "interviewer":
        interviewer = await db.interviewers.find_one({"user_id": user_id}, {"_id": 0})
        if interviewer:
            stats["assigned_sessions"] = await db.interview_panels.count_documents({"interviewer_id": interviewer["id"]})
            stats["pending_evaluations"] = await db.interview_bookings.count_documents({"status": "confirmed"})
    
    elif role_type == "auditor":
        auditor = await db.auditors.find_one({"user_id": user_id}, {"_id": 0})
        if auditor:
            stats["scheduled_audits"] = await db.audit_schedules.count_documents({"auditor_id": auditor["id"], "status": "scheduled"})
            stats["completed_audits"] = await db.audit_reports.count_documents({"auditor_id": auditor["id"]})
    
    return {"stats": stats, "role_type": role_type}


# ============ CERTIFICATE GENERATION (Phase 8) ============

def generate_certificate_number_func():
    """Generate unique certificate number"""
    year = datetime.now(timezone.utc).strftime("%Y")
    random_part = uuid.uuid4().hex[:8].upper()
    return f"CERT-{year}-{random_part}"


@api_router.post("/staff/results/{result_id}/certificate")
async def generate_certificate(
    result_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Generate certificate for a passed exam result - requires BOTH written AND interview pass (P0 Fix)"""
    result = await db.exam_results.find_one({"id": result_id}, {"_id": 0})
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    
    if result["status"] != "pass":
        raise HTTPException(status_code=400, detail="Certificate can only be generated for passed results")
    
    # Check if certificate already exists
    existing = await db.certificates.find_one({"result_id": result_id}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Certificate already generated")
    
    # Get application and candidate details
    application = await db.written_exam_applications.find_one({"id": result["application_id"]}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # P0 FIX: Strict check for interview pass requirement
    # Check interview_results collection for a published "pass" outcome
    interview_result = await db.interview_results.find_one({
        "candidate_id": application["candidate_id"],
        "final_outcome": "pass",
        "is_published": True
    }, {"_id": 0})
    
    # Also check interview_applications for passed status (backward compatibility)
    interview_app_passed = await db.interview_applications.find_one({
        "candidate_id": application["candidate_id"],
        "exam_type_id": application["exam_type_id"],
        "status": "passed"
    }, {"_id": 0})
    
    # Must have either a published pass result OR a passed interview application
    if not interview_result and not interview_app_passed:
        raise HTTPException(
            status_code=400, 
            detail="Certificate requires BOTH written exam AND interview to be passed. The interview has not been completed, passed, or published yet."
        )
    
    candidate = await db.candidates.find_one({"id": application["candidate_id"]}, {"_id": 0})
    user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0}) if candidate else None
    exam_type = await db.exam_types.find_one({"id": application["exam_type_id"]}, {"_id": 0})
    
    # Generate certificate
    certificate_number = generate_certificate_number_func()
    issue_date = datetime.now(timezone.utc)
    expiry_date = issue_date + timedelta(days=365 * 3)  # 3 years validity
    
    certificate_id = generate_uuid()
    certificate = {
        "id": certificate_id,
        "certificate_number": certificate_number,
        "result_id": result_id,
        "application_id": application["id"],
        "candidate_id": application["candidate_id"],
        "candidate_name": application.get("applicant_details", {}).get("full_name"),
        "candidate_ic": application.get("applicant_details", {}).get("ic_number"),
        "exam_type_id": application["exam_type_id"],
        "exam_type_name": exam_type.get("name") if exam_type else "N/A",
        "competency_class": exam_type.get("competency_class") if exam_type else "N/A",
        "score": result["percentage"],
        "issue_date": issue_date.isoformat(),
        "expiry_date": expiry_date.isoformat(),
        "status": "active",  # active, suspended, revoked, expired
        "issued_by": current_user.get("sub"),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.certificates.insert_one(certificate)
    
    # Update application with certificate
    await db.written_exam_applications.update_one(
        {"id": application["id"]},
        {"$set": {"certificate_id": certificate_id, "status": "certified", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Notify candidate
    if candidate:
        notification = {
            "id": generate_uuid(),
            "user_id": candidate["user_id"],
            "type": "certificate_issued",
            "subject": "Certificate Issued",
            "message": f"Your certificate ({certificate_number}) has been issued. Valid until {expiry_date.strftime('%Y-%m-%d')}.",
            "reference_type": "certificate",
            "reference_id": certificate_id,
            "is_read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="certificates",
        entity_type="certificate",
        entity_id=certificate_id,
        new_value={"certificate_number": certificate_number},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Issued certificate: {certificate_number}"
    )
    
    return {"id": certificate_id, "certificate_number": certificate_number, "message": "Certificate generated"}


@api_router.get("/staff/certificates")
async def list_certificates(
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """List all certificates"""
    query = {}
    if status:
        query["status"] = status
    
    total = await db.certificates.count_documents(query)
    certificates = await db.certificates.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    return {"certificates": certificates, "total": total}


@api_router.get("/candidate/certificates")
async def list_candidate_certificates(
    current_user: Dict = Depends(get_current_user)
):
    """Get certificates for the current candidate"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    certificates = await db.certificates.find({"candidate_id": candidate["id"]}, {"_id": 0}).sort("created_at", -1).to_list(50)
    
    return {"certificates": certificates}


@api_router.get("/candidate/certificates/{certificate_id}/pdf")
async def download_certificate_pdf(
    certificate_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Download certificate as PDF with QR code"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    certificate = await db.certificates.find_one(
        {"id": certificate_id, "candidate_id": candidate["id"]},
        {"_id": 0}
    )
    if not certificate:
        raise HTTPException(status_code=404, detail="Certificate not found")
    
    # Get application for photo - handle both old and new certificate structures
    application = None
    if certificate.get("application_id"):
        application = await db.written_exam_applications.find_one({"id": certificate["application_id"]}, {"_id": 0})
    elif certificate.get("result_id"):
        # Get application via exam result
        result = await db.exam_results.find_one({"id": certificate["result_id"]}, {"_id": 0})
        if result and result.get("application_id"):
            application = await db.written_exam_applications.find_one({"id": result["application_id"]}, {"_id": 0})
    
    # Get user info for IC
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    candidate_ic = certificate.get("candidate_ic") or (application.get("applicant_details", {}).get("ic_passport") if application else None) or "N/A"
    
    # Generate QR code for verification
    import qrcode
    verification_url = f"{os.environ.get('FRONTEND_URL', 'https://cert-system-docs.preview.emergentagent.com')}/verify/certificate/{certificate['certificate_number']}"
    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=5, border=2)
    qr.add_data(verification_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)
    
    # Generate PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2*cm, bottomMargin=2*cm, leftMargin=2*cm, rightMargin=2*cm)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], alignment=TA_CENTER, fontSize=24, textColor=HexColor('#1e3a8a'), spaceAfter=10)
    header_style = ParagraphStyle('Header', parent=styles['Heading2'], alignment=TA_CENTER, fontSize=14, textColor=HexColor('#1e40af'))
    cert_style = ParagraphStyle('Cert', parent=styles['Normal'], alignment=TA_CENTER, fontSize=12)
    name_style = ParagraphStyle('Name', parent=styles['Heading1'], alignment=TA_CENTER, fontSize=28, textColor=HexColor('#1e3a8a'), fontName='Helvetica-Bold')
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=9, textColor=HexColor('#6b7280'), alignment=TA_CENTER)
    
    elements = []
    
    # Header with border effect
    elements.append(Paragraph("SURUHANJAYA TENAGA", title_style))
    elements.append(Paragraph("(Energy Commission Malaysia)", header_style))
    elements.append(Spacer(1, 0.5*cm))
    elements.append(Paragraph("CERTIFICATE OF COMPETENCY", ParagraphStyle('CertTitle', alignment=TA_CENTER, fontSize=20, fontName='Helvetica-Bold', textColor=HexColor('#dc2626'))))
    elements.append(Spacer(1, 1*cm))
    
    # Certificate body
    elements.append(Paragraph("This is to certify that", cert_style))
    elements.append(Spacer(1, 0.5*cm))
    elements.append(Paragraph(certificate["candidate_name"].upper(), name_style))
    elements.append(Spacer(1, 0.3*cm))
    elements.append(Paragraph(f"IC/Passport: {candidate_ic}", cert_style))
    elements.append(Spacer(1, 0.5*cm))
    elements.append(Paragraph("has successfully completed the examination for", cert_style))
    elements.append(Spacer(1, 0.3*cm))
    elements.append(Paragraph(f"<b>{certificate['exam_type_name']}</b>", ParagraphStyle('ExamName', alignment=TA_CENTER, fontSize=16, textColor=HexColor('#1e3a8a'))))
    elements.append(Spacer(1, 0.3*cm))
    elements.append(Paragraph(f"Competency Class: {certificate.get('competency_class', 'N/A').replace('_', ' ').upper()}", cert_style))
    elements.append(Spacer(1, 0.5*cm))
    elements.append(Paragraph(f"with a score of <b>{certificate['score']:.1f}%</b>", cert_style))
    elements.append(Spacer(1, 1*cm))
    
    # Certificate details table
    issue_date = certificate.get("issue_date", "")[:10]
    expiry_date = certificate.get("expiry_date", "")[:10]
    
    details = [
        ["Certificate Number:", certificate["certificate_number"]],
        ["Issue Date:", issue_date],
        ["Valid Until:", expiry_date],
    ]
    details_table = Table(details, colWidths=[5*cm, 8*cm])
    details_table.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
    ]))
    elements.append(details_table)
    elements.append(Spacer(1, 1*cm))
    
    # QR Code
    qr_img_reportlab = Image(qr_buffer, width=3*cm, height=3*cm)
    qr_table = Table([[qr_img_reportlab]], colWidths=[17*cm])
    qr_table.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
    elements.append(qr_table)
    elements.append(Paragraph("Scan QR code to verify certificate authenticity", footer_style))
    
    elements.append(Spacer(1, 1*cm))
    elements.append(Paragraph("This certificate is issued under the Gas Supply Act 1993 and", footer_style))
    elements.append(Paragraph("Gas Supply Regulations. It is valid for gas competency work in Malaysia.", footer_style))
    
    doc.build(elements)
    buffer.seek(0)
    
    filename = f"certificate_{certificate['certificate_number']}.pdf"
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


# ============ PUBLIC CERTIFICATE VERIFICATION ============

@api_router.get("/verify/certificate/{certificate_number}")
async def verify_certificate(certificate_number: str):
    """Public endpoint to verify certificate authenticity"""
    certificate = await db.certificates.find_one(
        {"certificate_number": certificate_number},
        {"_id": 0}
    )
    
    if not certificate:
        return {
            "valid": False,
            "message": "Certificate not found"
        }
    
    # Check status
    is_valid = certificate["status"] == "active"
    
    # Check expiry
    expiry_date = datetime.fromisoformat(certificate["expiry_date"].replace("Z", "+00:00"))
    is_expired = expiry_date < datetime.now(timezone.utc)
    
    if is_expired and certificate["status"] == "active":
        is_valid = False
        await db.certificates.update_one(
            {"id": certificate["id"]},
            {"$set": {"status": "expired"}}
        )
    
    return {
        "valid": is_valid and not is_expired,
        "certificate_number": certificate["certificate_number"],
        "holder_name": certificate["candidate_name"],
        "exam_type": certificate["exam_type_name"],
        "competency_class": certificate.get("competency_class", "N/A"),
        "issue_date": certificate["issue_date"][:10],
        "expiry_date": certificate["expiry_date"][:10],
        "status": "expired" if is_expired else certificate["status"],
        "message": "Certificate is valid and active" if (is_valid and not is_expired) else f"Certificate status: {certificate['status']}"
    }


# P0 FIX: Certificate eligibility endpoint for candidates
@api_router.get("/candidate/certificate-eligibility")
async def check_certificate_eligibility(
    current_user: Dict = Depends(get_current_user)
):
    """Check if candidate is eligible for certificates (requires BOTH written AND interview pass)"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    eligible_for_certificate = []
    pending_interview = []
    
    # Get all passed written exam results for this candidate
    passed_results = await db.exam_results.find({
        "candidate_id": candidate["id"],
        "status": "pass",
        "is_published": True
    }, {"_id": 0}).to_list(50)
    
    for result in passed_results:
        # Check if certificate already exists
        existing_cert = await db.certificates.find_one({"result_id": result["id"]}, {"_id": 0})
        if existing_cert:
            continue  # Already has certificate
        
        exam_type = await db.exam_types.find_one({"id": result["exam_type_id"]}, {"_id": 0, "name": 1})
        
        # Requirement #3: Check for STAFF-CONFIRMED interview pass (published)
        # Use the certificate_eligible flag set when interview is published
        interview_passed = result.get("interview_passed") or result.get("certificate_eligible")
        
        # Also check interview_results directly
        if not interview_passed:
            interview_result = await db.interview_results.find_one({
                "candidate_id": candidate["id"],
                "final_outcome": "pass",
                "is_published": True
            }, {"_id": 0})
            interview_passed = bool(interview_result)
        
        if interview_passed:
            # Eligible for certificate - Both written AND interview passed
            eligible_for_certificate.append({
                "result_id": result["id"],
                "exam_type_id": result["exam_type_id"],
                "exam_type_name": exam_type.get("name") if exam_type else "N/A",
                "written_score": result.get("percentage"),
                "interview_passed": True,
                "status": "competent"
            })
        else:
            # Written exam passed but interview pending - Requirement #4
            # Check interview status
            interview_booking = await db.interview_bookings.find_one({
                "candidate_id": candidate["id"],
                "status": {"$in": ["confirmed", "evaluated"]}
            }, {"_id": 0})
            
            interview_status = "not_assigned"
            if interview_booking:
                interview_status = "assigned" if interview_booking["status"] == "confirmed" else "evaluated"
            
            pending_interview.append({
                "result_id": result["id"],
                "exam_type_id": result["exam_type_id"],
                "exam_type_name": exam_type.get("name") if exam_type else "N/A",
                "written_score": result.get("percentage"),
                "interview_passed": False,
                "interview_status": interview_status,
                "reason": "Awaiting interview result" if interview_status != "not_assigned" else "Interview not yet assigned"
            })
    
    return {
        "eligible_for_certificate": eligible_for_certificate,
        "pending_interview": pending_interview
    }


# ============ INTERVIEW MODULE (Phase 7) ============

# Interview Session Management
class InterviewSessionCreate(BaseModel):
    exam_type_id: str
    session_date: str
    start_time: str
    end_time: str
    venue: str
    capacity: int = 10


@api_router.post("/staff/interview-sessions")
async def create_interview_session(
    data: InterviewSessionCreate,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Create a new interview session"""
    exam_type = await db.exam_types.find_one({"id": data.exam_type_id}, {"_id": 0})
    if not exam_type:
        raise HTTPException(status_code=404, detail="Exam type not found")
    
    session_id = generate_uuid()
    session = {
        "id": session_id,
        "exam_type_id": data.exam_type_id,
        "session_date": data.session_date,
        "start_time": data.start_time,
        "end_time": data.end_time,
        "venue": data.venue,
        "capacity": data.capacity,
        "booked_count": 0,
        "status": "open",  # open, full, in_progress, completed, cancelled
        "panel_members": [],
        "created_by": current_user.get("sub"),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.interview_sessions.insert_one(session)
    
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="interview",
        entity_type="interview_session",
        entity_id=session_id,
        new_value={"session_date": data.session_date, "venue": data.venue},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Created interview session for {data.session_date}"
    )
    
    return {"id": session_id, "message": "Interview session created"}


@api_router.get("/staff/interview-sessions")
async def list_interview_sessions(
    exam_type_id: Optional[str] = None,
    status: Optional[str] = None,
    from_date: Optional[str] = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff", "interviewer"]))
):
    """List interview sessions"""
    query = {}
    if exam_type_id:
        query["exam_type_id"] = exam_type_id
    if status:
        query["status"] = status
    if from_date:
        query["session_date"] = {"$gte": from_date}
    
    sessions = await db.interview_sessions.find(query, {"_id": 0}).sort("session_date", 1).to_list(100)
    
    # Enrich with exam type and panel info
    for session in sessions:
        exam_type = await db.exam_types.find_one({"id": session["exam_type_id"]}, {"_id": 0, "name": 1})
        session["exam_type_name"] = exam_type.get("name") if exam_type else "N/A"
        
        # Get panel member details
        panel_details = []
        for member_id in session.get("panel_members", []):
            interviewer = await db.interviewers.find_one({"id": member_id}, {"_id": 0})
            if interviewer:
                user = await db.users.find_one({"id": interviewer["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1})
                if user:
                    panel_details.append({
                        "id": member_id,
                        "name": f"{user.get('first_name', '')} {user.get('last_name', '')}".strip(),
                        "role": "Panel Member"
                    })
        session["panel_details"] = panel_details
    
    return {"sessions": sessions}


@api_router.get("/staff/interview-sessions/{session_id}")
async def get_interview_session_detail(
    session_id: str,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff", "interviewer"]))
):
    """Get interview session details"""
    session = await db.interview_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Enrich with exam type
    exam_type = await db.exam_types.find_one({"id": session["exam_type_id"]}, {"_id": 0})
    session["exam_type"] = exam_type
    
    # Get panel members with details
    panel_details = []
    for member_id in session.get("panel_members", []):
        interviewer = await db.interviewers.find_one({"id": member_id}, {"_id": 0})
        if interviewer:
            user = await db.users.find_one({"id": interviewer["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
            if user:
                panel_details.append({
                    "id": member_id,
                    "user_id": interviewer["user_id"],
                    "name": f"{user.get('first_name', '')} {user.get('last_name', '')}".strip(),
                    "email": user.get("email"),
                    "specialization": interviewer.get("specialization")
                })
    session["panel_details"] = panel_details
    
    # Get bookings for this session
    bookings = await db.interview_bookings.find({"interview_session_id": session_id}, {"_id": 0}).to_list(100)
    for booking in bookings:
        # FIX #1: Get candidate details directly from candidate_id (not interview_app_id)
        candidate_id = booking.get("candidate_id")
        if candidate_id:
            candidate = await db.candidates.find_one({"id": candidate_id}, {"_id": 0})
            user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1}) if candidate else None
            booking["candidate_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() if user else "N/A"
        else:
            booking["candidate_name"] = "N/A"
        
        # Get evaluations for this booking
        evaluations = await db.interview_evaluations.find({"booking_id": booking["id"]}, {"_id": 0}).to_list(10)
        booking["evaluations"] = evaluations
        booking["evaluation_count"] = len(evaluations)
    
    session["bookings"] = bookings
    
    # Available interviewers for panel assignment
    interviewers = await db.interviewers.find({"is_active": True}, {"_id": 0}).to_list(50)
    available_interviewers = []
    for interviewer in interviewers:
        if interviewer["id"] not in session.get("panel_members", []):
            user = await db.users.find_one({"id": interviewer["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1})
            if user:
                available_interviewers.append({
                    "id": interviewer["id"],
                    "name": f"{user.get('first_name', '')} {user.get('last_name', '')}".strip(),
                    "specialization": interviewer.get("specialization")
                })
    session["available_interviewers"] = available_interviewers
    
    return session


# Panel Assignment
class PanelAssignmentData(BaseModel):
    interviewer_ids: List[str]


@api_router.put("/staff/interview-sessions/{session_id}/panel")
async def assign_panel_members(
    session_id: str,
    data: PanelAssignmentData,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Assign interviewers to a session's panel"""
    session = await db.interview_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Validate all interviewer IDs exist
    for interviewer_id in data.interviewer_ids:
        interviewer = await db.interviewers.find_one({"id": interviewer_id}, {"_id": 0})
        if not interviewer:
            raise HTTPException(status_code=400, detail=f"Interviewer {interviewer_id} not found")
    
    await db.interview_sessions.update_one(
        {"id": session_id},
        {"$set": {"panel_members": data.interviewer_ids, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Create panel records
    for interviewer_id in data.interviewer_ids:
        existing_panel = await db.interview_panels.find_one({
            "interview_session_id": session_id,
            "interviewer_id": interviewer_id
        })
        if not existing_panel:
            panel_record = {
                "id": generate_uuid(),
                "interview_session_id": session_id,
                "interviewer_id": interviewer_id,
                "role": "member",
                "assigned_by": current_user.get("sub"),
                "assigned_at": datetime.now(timezone.utc).isoformat()
            }
            await db.interview_panels.insert_one(panel_record)
    
    # Remove unassigned panel members
    await db.interview_panels.delete_many({
        "interview_session_id": session_id,
        "interviewer_id": {"$nin": data.interviewer_ids}
    })
    
    return {"message": f"Assigned {len(data.interviewer_ids)} panel members"}


# Interviewer Management
@api_router.get("/admin/interviewers")
async def list_interviewers(
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """List all interviewers"""
    interviewers = await db.interviewers.find({}, {"_id": 0}).to_list(100)
    
    # Enrich with user details
    for interviewer in interviewers:
        user = await db.users.find_one({"id": interviewer["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
        if user:
            interviewer["name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()
            interviewer["email"] = user.get("email")
        
        # Get assigned sessions count
        interviewer["assigned_sessions"] = await db.interview_panels.count_documents({"interviewer_id": interviewer["id"]})
    
    return {"interviewers": interviewers}


# Candidate Interview Booking
@api_router.get("/candidate/interview-eligibility")
async def check_interview_eligibility(
    current_user: Dict = Depends(get_current_user)
):
    """
    FIX #1: Check interview eligibility with proper status sync.
    Returns empty if interview is already COMPLETED or has published result.
    """
    user_id = current_user.get("sub")
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    # FIX #1: Check if candidate already has a completed/published interview result
    published_result = await db.interview_results.find_one({
        "candidate_id": candidate["id"],
        "is_published": True
    }, {"_id": 0})
    
    if published_result:
        # Interview is COMPLETED - no more "awaiting assignment"
        return {"eligible_interviews": [], "interview_completed": True}
    
    # Check for assigned interview bookings
    assigned_booking = await db.interview_bookings.find_one({
        "candidate_id": candidate["id"],
        "status": {"$in": ["confirmed", "evaluated"]}
    }, {"_id": 0})
    
    if assigned_booking:
        # Already assigned - no "awaiting assignment"
        return {"eligible_interviews": [], "interview_assigned": True}
    
    # Get passed written exams that need interview assignment
    passed_results = await db.exam_results.find({
        "candidate_id": candidate["id"],
        "status": "pass",
        "is_published": True,
        "interview_assigned": {"$ne": True}
    }, {"_id": 0}).to_list(50)
    
    eligible_interviews = []
    for result in passed_results:
        # Skip if interview already assigned for this result
        existing_booking = await db.interview_bookings.find_one({
            "result_id": result["id"],
            "status": {"$nin": ["cancelled"]}
        })
        if existing_booking:
            continue
        
        exam_type = await db.exam_types.find_one({"id": result["exam_type_id"]}, {"_id": 0, "name": 1})
        eligible_interviews.append({
            "result_id": result["id"],
            "exam_type_id": result["exam_type_id"],
            "exam_type_name": exam_type.get("name") if exam_type else "N/A",
            "written_score": result.get("percentage")
        })
    
    return {"eligible_interviews": eligible_interviews}


@api_router.get("/candidate/interview-sessions")
async def list_available_interview_sessions(
    exam_type_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """List available interview sessions for booking"""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    sessions = await db.interview_sessions.find({
        "exam_type_id": exam_type_id,
        "status": "open",
        "session_date": {"$gte": today}
    }, {"_id": 0}).to_list(50)
    
    # Filter sessions with available capacity
    available_sessions = []
    for session in sessions:
        if session["booked_count"] < session["capacity"]:
            exam_type = await db.exam_types.find_one({"id": session["exam_type_id"]}, {"_id": 0, "name": 1})
            session["exam_type_name"] = exam_type.get("name") if exam_type else "N/A"
            session["available_slots"] = session["capacity"] - session["booked_count"]
            available_sessions.append(session)
    
    return {"sessions": available_sessions}


class InterviewBookingCreate(BaseModel):
    interview_app_id: str
    interview_session_id: str


# P0 FIX: REMOVED candidate self-booking endpoint - Interview assignment is now STAFF-ONLY
# The old /candidate/interview-bookings POST endpoint has been removed
# Staff now assigns candidates to interviews using /staff/interview-sessions/{id}/assign-candidate


class StaffAssignCandidateToInterview(BaseModel):
    candidate_id: str
    result_id: str  # FIX #1: Use result_id from Results section, not interview_app_id


@api_router.post("/staff/interview-sessions/{session_id}/assign-candidate")
async def staff_assign_candidate_to_interview(
    session_id: str,
    data: StaffAssignCandidateToInterview,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """
    FIX #1: STAFF-ONLY interview assignment from RESULTS section.
    Assigns a candidate who PASSED written exam to an interview session.
    """
    # Validate session
    session = await db.interview_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")
    
    if session["status"] not in ["open", "scheduled"]:
        raise HTTPException(status_code=400, detail="Session is not available for assignment")
    
    if session["booked_count"] >= session["capacity"]:
        raise HTTPException(status_code=400, detail="Session is full")
    
    # Validate candidate exists
    candidate = await db.candidates.find_one({"id": data.candidate_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    # FIX #1: Validate from exam_results (Results section is the source of truth)
    exam_result = await db.exam_results.find_one({
        "id": data.result_id,
        "candidate_id": data.candidate_id,
        "status": "pass",
        "is_published": True
    }, {"_id": 0})
    if not exam_result:
        raise HTTPException(status_code=404, detail="Passed exam result not found for this candidate. Only candidates with PASS results can be assigned to interviews.")
    
    # Verify exam type matches
    if exam_result.get("exam_type_id") != session.get("exam_type_id"):
        raise HTTPException(status_code=400, detail="Exam type mismatch. Candidate's result is for a different exam type.")
    
    # Check if already assigned to any interview
    existing_booking = await db.interview_bookings.find_one({
        "candidate_id": data.candidate_id,
        "status": {"$nin": ["cancelled"]}
    })
    if existing_booking:
        raise HTTPException(status_code=400, detail="Candidate is already assigned to an interview")
    
    # Create interview booking (staff assignment)
    booking_id = generate_uuid()
    booking = {
        "id": booking_id,
        "result_id": data.result_id,  # Link to exam result
        "application_id": exam_result.get("application_id"),
        "interview_session_id": session_id,
        "candidate_id": data.candidate_id,
        "exam_type_id": session.get("exam_type_id"),
        "status": "confirmed",
        "assigned_by": current_user.get("sub"),
        "assigned_at": datetime.now(timezone.utc).isoformat(),
        "booked_at": datetime.now(timezone.utc).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.interview_bookings.insert_one(booking)
    
    # Update session count
    new_count = session["booked_count"] + 1
    update_data = {"booked_count": new_count, "updated_at": datetime.now(timezone.utc).isoformat()}
    if new_count >= session["capacity"]:
        update_data["status"] = "full"
    await db.interview_sessions.update_one({"id": session_id}, {"$set": update_data})
    
    # Mark the exam result as interview_assigned
    await db.exam_results.update_one(
        {"id": data.result_id},
        {"$set": {"interview_assigned": True, "interview_booking_id": booking_id, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Also update the written application status
    await db.written_exam_applications.update_one(
        {"id": exam_result.get("application_id")},
        {"$set": {"interview_assigned": True, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Notify candidate of their assignment
    user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "id": 1})
    if user:
        exam_type = await db.exam_types.find_one({"id": session.get("exam_type_id")}, {"_id": 0, "name": 1})
        notification = {
            "id": generate_uuid(),
            "user_id": user["id"],
            "type": "interview_assigned",
            "subject": "Interview Assigned",
            "message": f"You have been assigned to an interview for {exam_type.get('name', 'the exam')} on {session['session_date']} at {session['start_time']}. Venue: {session['venue']}. Please arrive 15 minutes early.",
            "reference_type": "interview_booking",
            "reference_id": booking_id,
            "is_read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="interview",
        entity_type="interview_assignment",
        entity_id=booking_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Staff assigned candidate from Results section to interview session"
    )
    
    return {"id": booking_id, "message": "Candidate assigned to interview successfully"}


@api_router.get("/staff/interview-sessions/{session_id}/eligible-candidates")
async def get_eligible_candidates_for_session(
    session_id: str,
    include_fcc: bool = True,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """
    Get candidates eligible for interview (includes both normal and FCC candidates).
    Criteria for normal candidates:
    - Written Exam Result = PASS (status='pass', is_published=True)
    - Interview Status = NOT ASSIGNED (no interview booking exists)
    - Match Exam Type with the interview session
    
    Criteria for FCC candidates:
    - FCC application status = exam_completed
    - Not yet assigned to interview session
    """
    session = await db.interview_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    exam_type_id = session.get("exam_type_id")
    exam_type = await db.exam_types.find_one({"id": exam_type_id}, {"_id": 0})
    target_competency_class = exam_type.get("competency_class") if exam_type else None
    
    eligible_candidates = []
    
    # Get normal candidates from exam_results
    passed_results = await db.exam_results.find({
        "exam_type_id": exam_type_id,
        "status": "pass",
        "is_published": True
    }, {"_id": 0}).to_list(500)
    
    for result in passed_results:
        candidate_id = result.get("candidate_id")
        if not candidate_id:
            continue
        
        # Check if candidate already has interview booking
        existing_interview = await db.interview_bookings.find_one({
            "candidate_id": candidate_id,
            "status": {"$nin": ["cancelled"]}
        })
        
        existing_for_result = await db.interview_bookings.find_one({
            "result_id": result["id"],
            "status": {"$nin": ["cancelled"]}
        })
        
        if existing_interview or existing_for_result:
            continue
        
        candidate = await db.candidates.find_one({"id": candidate_id}, {"_id": 0})
        if not candidate:
            continue
            
        user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
        if not user:
            continue
        
        application = await db.written_exam_applications.find_one({"id": result.get("application_id")}, {"_id": 0, "application_number": 1, "is_fcc_application": 1})
        
        eligible_candidates.append({
            "candidate_id": candidate_id,
            "result_id": result["id"],
            "application_id": result.get("application_id"),
            "application_number": application.get("application_number") if application else "N/A",
            "name": f"{user.get('first_name', '')} {user.get('last_name', '')}".strip(),
            "email": user.get("email"),
            "written_score": result.get("percentage"),
            "exam_date": result.get("graded_at"),
            "source": "results",
            "candidate_type": "fcc" if application and application.get("is_fcc_application") else "normal",
            "is_fcc": bool(application and application.get("is_fcc_application"))
        })
    
    # Include FCC candidates with exam_completed status if requested
    if include_fcc and target_competency_class:
        fcc_apps = await db.fcc_applications.find({
            "status": "exam_completed",
            "target_competency_class": target_competency_class,
            "interview_session_id": {"$exists": False}
        }, {"_id": 0}).to_list(100)
        
        for fcc_app in fcc_apps:
            candidate = await db.candidates.find_one({"id": fcc_app.get("candidate_id")}, {"_id": 0})
            if not candidate:
                continue
            
            user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
            if not user:
                continue
            
            # Get exam result if available
            exam_result = None
            if fcc_app.get("booking_id"):
                exam_result = await db.exam_results.find_one({
                    "booking_id": fcc_app["booking_id"],
                    "status": "pass",
                    "is_published": True
                }, {"_id": 0, "percentage": 1, "graded_at": 1})
            
            eligible_candidates.append({
                "candidate_id": candidate["id"],
                "fcc_application_id": fcc_app["id"],
                "application_id": fcc_app.get("exam_application_id"),
                "application_number": fcc_app.get("application_number"),
                "name": f"{user.get('first_name', '')} {user.get('last_name', '')}".strip(),
                "email": user.get("email"),
                "written_score": exam_result.get("percentage") if exam_result else fcc_app.get("exam_score"),
                "exam_date": exam_result.get("graded_at") if exam_result else fcc_app.get("updated_at"),
                "source": "fcc_application",
                "candidate_type": "fcc",
                "is_fcc": True,
                "foreign_country": fcc_app.get("foreign_country"),
                "target_competency_class": fcc_app.get("target_competency_class")
            })
    
    return {"eligible_candidates": eligible_candidates}


@api_router.get("/candidate/interview-bookings")
async def list_candidate_interview_bookings(
    current_user: Dict = Depends(get_current_user)
):
    """List candidate's interview bookings"""
    user_id = current_user.get("sub")
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    bookings = await db.interview_bookings.find({"candidate_id": candidate["id"]}, {"_id": 0}).to_list(50)
    
    for booking in bookings:
        session = await db.interview_sessions.find_one({"id": booking["interview_session_id"]}, {"_id": 0})
        if session:
            booking["session_date"] = session.get("session_date")
            booking["start_time"] = session.get("start_time")
            booking["end_time"] = session.get("end_time")
            booking["venue"] = session.get("venue")
            
            exam_type = await db.exam_types.find_one({"id": session["exam_type_id"]}, {"_id": 0, "name": 1})
            booking["exam_type_name"] = exam_type.get("name") if exam_type else "N/A"
        
        # Get interview result if available
        interview_result = await db.interview_results.find_one({"booking_id": booking["id"]}, {"_id": 0})
        booking["result"] = interview_result
    
    return {"bookings": bookings}


# Interview Evaluation (Multi-criteria)
EVALUATION_CRITERIA = [
    {"id": "technical_knowledge", "name": "Technical Knowledge", "max_score": 10, "weight": 30},
    {"id": "communication", "name": "Communication Skills", "max_score": 10, "weight": 20},
    {"id": "safety_awareness", "name": "Safety Awareness", "max_score": 10, "weight": 30},
    {"id": "overall_impression", "name": "Overall Impression", "max_score": 10, "weight": 20}
]


@api_router.get("/interview/evaluation-criteria")
async def get_evaluation_criteria(
    current_user: Dict = Depends(require_role(["super_admin", "st_staff", "interviewer"]))
):
    """Get evaluation criteria configuration"""
    return {"criteria": EVALUATION_CRITERIA, "passing_score": 60}


class CriteriaScore(BaseModel):
    criteria_id: str
    score: int
    comment: Optional[str] = None


class InterviewEvaluationSubmit(BaseModel):
    criteria_scores: List[CriteriaScore]
    overall_comment: Optional[str] = None


@api_router.post("/interviewer/bookings/{booking_id}/evaluate")
async def submit_evaluation(
    booking_id: str,
    data: InterviewEvaluationSubmit,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff", "interviewer"]))
):
    """Submit multi-criteria evaluation for an interview"""
    # Get booking
    booking = await db.interview_bookings.find_one({"id": booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Get interviewer record
    user_id = current_user.get("sub")
    interviewer = await db.interviewers.find_one({"user_id": user_id}, {"_id": 0})
    interviewer_id = interviewer["id"] if interviewer else user_id
    
    # Check if already evaluated by this interviewer
    existing = await db.interview_evaluations.find_one({
        "booking_id": booking_id,
        "interviewer_id": interviewer_id
    })
    if existing:
        raise HTTPException(status_code=400, detail="You have already submitted an evaluation")
    
    # Calculate weighted score
    total_weighted_score = 0
    total_weight = 0
    criteria_details = []
    
    for score_data in data.criteria_scores:
        criteria = next((c for c in EVALUATION_CRITERIA if c["id"] == score_data.criteria_id), None)
        if criteria:
            weighted_score = (score_data.score / criteria["max_score"]) * criteria["weight"]
            total_weighted_score += weighted_score
            total_weight += criteria["weight"]
            criteria_details.append({
                "criteria_id": score_data.criteria_id,
                "criteria_name": criteria["name"],
                "score": score_data.score,
                "max_score": criteria["max_score"],
                "weight": criteria["weight"],
                "weighted_score": round(weighted_score, 2),
                "comment": score_data.comment
            })
    
    final_score = (total_weighted_score / total_weight * 100) if total_weight > 0 else 0
    
    # Create evaluation record
    evaluation_id = generate_uuid()
    evaluation = {
        "id": evaluation_id,
        "booking_id": booking_id,
        "interview_session_id": booking["interview_session_id"],
        "candidate_id": booking["candidate_id"],
        "interviewer_id": interviewer_id,
        "criteria_scores": criteria_details,
        "total_score": round(final_score, 2),
        "outcome": "pass" if final_score >= 60 else "fail",
        "overall_comment": data.overall_comment,
        "evaluation_date": datetime.now(timezone.utc).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.interview_evaluations.insert_one(evaluation)
    
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="interview",
        entity_type="evaluation",
        entity_id=evaluation_id,
        new_value={"score": final_score, "outcome": evaluation["outcome"]},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Submitted interview evaluation: {evaluation['outcome']}"
    )
    
    return {
        "id": evaluation_id,
        "total_score": round(final_score, 2),
        "outcome": evaluation["outcome"],
        "message": "Evaluation submitted"
    }


@api_router.get("/interviewer/bookings/{booking_id}/evaluations")
async def get_booking_evaluations(
    booking_id: str,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff", "interviewer"]))
):
    """Get all evaluations for a booking"""
    evaluations = await db.interview_evaluations.find({"booking_id": booking_id}, {"_id": 0}).to_list(20)
    
    for evaluation in evaluations:
        interviewer = await db.interviewers.find_one({"id": evaluation["interviewer_id"]}, {"_id": 0})
        if interviewer:
            user = await db.users.find_one({"id": interviewer["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1})
            evaluation["interviewer_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() if user else "N/A"
    
    return {"evaluations": evaluations}


# ============ STAFF INTERVIEW RESULTS (Requirement #2) ============
@api_router.get("/staff/interview-results")
async def list_interview_results(
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """List all interview bookings with evaluations for staff to review and set final result"""
    # Get all interview bookings with evaluations
    bookings = await db.interview_bookings.find(
        {"status": {"$in": ["confirmed", "evaluated"]}},
        {"_id": 0}
    ).to_list(500)
    
    results = []
    for booking in bookings:
        # Get candidate info
        candidate = await db.candidates.find_one({"id": booking["candidate_id"]}, {"_id": 0})
        user = None
        if candidate:
            user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1})
        
        # Get exam type
        session = await db.interview_sessions.find_one({"id": booking["interview_session_id"]}, {"_id": 0})
        exam_type = None
        if session:
            exam_type = await db.exam_types.find_one({"id": session.get("exam_type_id")}, {"_id": 0, "name": 1})
        
        # Get application number
        application = await db.written_exam_applications.find_one({"id": booking.get("application_id")}, {"_id": 0, "application_number": 1})
        
        # Get evaluations
        evaluations = await db.interview_evaluations.find({"booking_id": booking["id"]}, {"_id": 0}).to_list(20)
        
        # Get existing result if any
        existing_result = await db.interview_results.find_one({"booking_id": booking["id"]}, {"_id": 0})
        
        # Calculate average score
        avg_score = None
        if evaluations:
            total = sum(e.get("total_score", 0) for e in evaluations)
            avg_score = total / len(evaluations)
        
        results.append({
            "booking_id": booking["id"],
            "id": existing_result["id"] if existing_result else None,
            "candidate_id": booking["candidate_id"],
            "candidate_name": f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() if user else "N/A",
            "application_number": application.get("application_number") if application else None,
            "exam_type_name": exam_type.get("name") if exam_type else "N/A",
            "interview_session_id": booking["interview_session_id"],
            "interview_date": session.get("session_date") if session else None,
            "evaluations_count": len(evaluations),
            "average_score": round(avg_score, 2) if avg_score else None,
            "final_outcome": existing_result.get("final_outcome") if existing_result else None,
            "is_published": existing_result.get("is_published", False) if existing_result else False,
            "certificate_issued": existing_result.get("certificate_issued", False) if existing_result else False,
            "finalized_at": existing_result.get("finalized_at") if existing_result else None,
            "published_at": existing_result.get("published_at") if existing_result else None
        })
    
    # Sort by interview date (newest first)
    results.sort(key=lambda x: x.get("interview_date") or "", reverse=True)
    
    return {"results": results}


class SetFinalResultData(BaseModel):
    final_result: str  # 'pass' or 'fail'


@api_router.post("/staff/interview-bookings/{booking_id}/set-final-result")
async def set_final_interview_result(
    booking_id: str,
    data: SetFinalResultData,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Staff sets FINAL interview result (PASS/FAIL) - Requirement #2"""
    if data.final_result not in ["pass", "fail"]:
        raise HTTPException(status_code=400, detail="Invalid result. Must be 'pass' or 'fail'")
    
    booking = await db.interview_bookings.find_one({"id": booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Get evaluations
    evaluations = await db.interview_evaluations.find({"booking_id": booking_id}, {"_id": 0}).to_list(20)
    if not evaluations:
        raise HTTPException(status_code=400, detail="No evaluations found. Panel must submit scores first.")
    
    # Calculate average score
    total_score = sum(e.get("total_score", 0) for e in evaluations)
    avg_score = total_score / len(evaluations)
    
    # Check if result already exists
    existing = await db.interview_results.find_one({"booking_id": booking_id}, {"_id": 0})
    if existing:
        # Update existing result
        await db.interview_results.update_one(
            {"booking_id": booking_id},
            {"$set": {
                "final_outcome": data.final_result,
                "average_score": round(avg_score, 2),
                "evaluations_count": len(evaluations),
                "finalized_by": current_user.get("sub"),
                "finalized_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        result_id = existing["id"]
    else:
        # Create new result
        result_id = generate_uuid()
        interview_result = {
            "id": result_id,
            "booking_id": booking_id,
            "candidate_id": booking["candidate_id"],
            "interview_session_id": booking["interview_session_id"],
            "result_id": booking.get("result_id"),  # Link to written exam result
            "evaluations_count": len(evaluations),
            "average_score": round(avg_score, 2),
            "final_outcome": data.final_result,
            "finalized_by": current_user.get("sub"),
            "finalized_at": datetime.now(timezone.utc).isoformat(),
            "is_published": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.interview_results.insert_one(interview_result)
    
    # Update booking status
    await db.interview_bookings.update_one(
        {"id": booking_id},
        {"$set": {"status": "evaluated", "result_id": result_id, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="interview",
        entity_type="interview_result",
        entity_id=result_id,
        new_value={"final_outcome": data.final_result, "average_score": avg_score},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Staff set final interview result: {data.final_result.upper()}"
    )
    
    return {
        "id": result_id,
        "final_outcome": data.final_result,
        "average_score": round(avg_score, 2),
        "message": f"Interview result set to {data.final_result.upper()}"
    }


# Finalize Interview Result (legacy endpoint - kept for backward compatibility)
@api_router.post("/staff/interview-bookings/{booking_id}/finalize")
async def finalize_interview_result(
    booking_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Finalize interview result based on all evaluations"""
    booking = await db.interview_bookings.find_one({"id": booking_id}, {"_id": 0})
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    # Get all evaluations
    evaluations = await db.interview_evaluations.find({"booking_id": booking_id}, {"_id": 0}).to_list(20)
    if not evaluations:
        raise HTTPException(status_code=400, detail="No evaluations found")
    
    # Calculate average score
    total_score = sum(e["total_score"] for e in evaluations)
    avg_score = total_score / len(evaluations)
    final_outcome = "pass" if avg_score >= 60 else "fail"
    
    # Create interview result
    result_id = generate_uuid()
    interview_result = {
        "id": result_id,
        "booking_id": booking_id,
        "interview_app_id": booking["interview_app_id"],
        "candidate_id": booking["candidate_id"],
        "interview_session_id": booking["interview_session_id"],
        "evaluations_count": len(evaluations),
        "average_score": round(avg_score, 2),
        "final_outcome": final_outcome,
        "finalized_by": current_user.get("sub"),
        "finalized_at": datetime.now(timezone.utc).isoformat(),
        "is_published": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.interview_results.insert_one(interview_result)
    
    # Update booking status
    await db.interview_bookings.update_one(
        {"id": booking_id},
        {"$set": {"status": "evaluated", "result_id": result_id, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {
        "id": result_id,
        "average_score": round(avg_score, 2),
        "final_outcome": final_outcome,
        "evaluations_count": len(evaluations),
        "message": "Interview result finalized"
    }


@api_router.put("/staff/interview-results/{result_id}/publish")
async def publish_interview_result(
    result_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """
    Publish interview result to candidate - Requirement #3 & #4
    If PASS: Candidate becomes COMPETENT and eligible for certification
    """
    result = await db.interview_results.find_one({"id": result_id}, {"_id": 0})
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    
    if result.get("is_published"):
        raise HTTPException(status_code=400, detail="Result already published")
    
    # Update result
    await db.interview_results.update_one(
        {"id": result_id},
        {"$set": {
            "is_published": True, 
            "published_at": datetime.now(timezone.utc).isoformat(),
            "published_by": current_user.get("sub")
        }}
    )
    
    # Get booking to find linked written exam result
    booking = await db.interview_bookings.find_one({"id": result["booking_id"]}, {"_id": 0})
    
    # Requirement #3: If PASS, update candidate status to COMPETENT and enable certificate
    if result["final_outcome"] == "pass":
        # Update candidate to COMPETENT status
        await db.candidates.update_one(
            {"id": result["candidate_id"]},
            {"$set": {
                "interview_status": "passed",
                "competency_status": "competent",
                "interview_passed_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Mark written exam result as interview_passed (for certificate eligibility)
        if booking and booking.get("result_id"):
            await db.exam_results.update_one(
                {"id": booking["result_id"]},
                {"$set": {
                    "interview_passed": True,
                    "interview_result_id": result_id,
                    "certificate_eligible": True,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
        
        # Also update by candidate_id for any passed written exams
        await db.exam_results.update_one(
            {"candidate_id": result["candidate_id"], "status": "pass", "is_published": True},
            {"$set": {
                "interview_passed": True,
                "interview_result_id": result_id,
                "certificate_eligible": True,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
    else:
        # FAIL - update candidate status
        await db.candidates.update_one(
            {"id": result["candidate_id"]},
            {"$set": {
                "interview_status": "failed",
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
    
    # Notify candidate - Requirement #4
    candidate = await db.candidates.find_one({"id": result["candidate_id"]}, {"_id": 0})
    if candidate:
        message = f"Your interview result has been published. Score: {result['average_score']}%. Status: {result['final_outcome'].upper()}"
        if result["final_outcome"] == "pass":
            message += " Congratulations! You are now COMPETENT and eligible for certification. Please visit the Certificates page to download your certificate."
        
        notification = {
            "id": generate_uuid(),
            "user_id": candidate["user_id"],
            "type": "interview_result",
            "subject": f"Interview Result: {result['final_outcome'].upper()}",
            "message": message,
            "reference_type": "interview_result",
            "reference_id": result_id,
            "is_read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
    
    return {"message": "Interview result published", "outcome": result["final_outcome"]}


@api_router.post("/staff/interview-results/{result_id}/issue-certificate")
async def issue_certificate_from_interview(
    result_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """
    STAFF ONLY: Issue certificate after both Written=PASS and Interview=PASS
    - Updates candidate status to 'Competent'
    - Logs issuance in audit
    """
    interview_result = await db.interview_results.find_one({"id": result_id}, {"_id": 0})
    if not interview_result:
        raise HTTPException(status_code=404, detail="Interview result not found")
    
    if interview_result.get("final_outcome") != "pass":
        raise HTTPException(status_code=400, detail="Cannot issue certificate: Interview result is not PASS")
    
    if not interview_result.get("is_published"):
        raise HTTPException(status_code=400, detail="Cannot issue certificate: Interview result is not published yet")
    
    # Get candidate
    candidate = await db.candidates.find_one({"id": interview_result["candidate_id"]}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    # Get written exam result (must be PASS)
    written_result = await db.exam_results.find_one({
        "candidate_id": interview_result["candidate_id"],
        "status": "pass",
        "is_published": True
    }, {"_id": 0})
    
    if not written_result:
        raise HTTPException(status_code=400, detail="Cannot issue certificate: No passed written exam found")
    
    # Check if certificate already exists
    existing_cert = await db.certificates.find_one({
        "candidate_id": interview_result["candidate_id"],
        "result_id": written_result["id"]
    }, {"_id": 0})
    
    if existing_cert:
        raise HTTPException(status_code=400, detail="Certificate already issued for this candidate")
    
    # Get exam type and user
    exam_type = await db.exam_types.find_one({"id": written_result["exam_type_id"]}, {"_id": 0})
    user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0})
    
    # Get application for IC/passport info
    application = await db.written_exam_applications.find_one({"id": written_result.get("application_id")}, {"_id": 0})
    candidate_ic = application.get("applicant_details", {}).get("ic_passport") if application else None
    
    # Generate certificate
    cert_id = generate_uuid()
    cert_number = f"CERT-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{cert_id[:8].upper()}"
    
    certificate = {
        "id": cert_id,
        "certificate_number": cert_number,
        "candidate_id": interview_result["candidate_id"],
        "application_id": written_result.get("application_id"),
        "result_id": written_result["id"],
        "interview_result_id": result_id,
        "exam_type_id": written_result["exam_type_id"],
        "exam_type_name": exam_type.get("name") if exam_type else "N/A",
        "candidate_name": f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() if user else "N/A",
        "candidate_ic": candidate_ic,
        "competency_class": exam_type.get("competency_class") if exam_type else None,
        "score": written_result.get("percentage"),
        "interview_score": interview_result.get("average_score"),
        "status": "active",
        "issue_date": datetime.now(timezone.utc).isoformat(),
        "expiry_date": (datetime.now(timezone.utc) + timedelta(days=365*3)).isoformat(),  # 3 years validity
        "issued_by": current_user.get("sub"),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.certificates.insert_one(certificate)
    
    # Update candidate status to COMPETENT
    await db.candidates.update_one(
        {"id": interview_result["candidate_id"]},
        {"$set": {
            "competency_status": "competent",
            "certificate_id": cert_id,
            "certificate_issued_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Update interview result with certificate_issued flag
    await db.interview_results.update_one(
        {"id": result_id},
        {"$set": {"certificate_issued": True, "certificate_id": cert_id, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Notify candidate
    if candidate:
        notification = {
            "id": generate_uuid(),
            "user_id": candidate["user_id"],
            "type": "certificate_issued",
            "subject": "Certificate Issued",
            "message": f"Your competency certificate for {exam_type.get('name', 'the exam')} has been issued. Certificate Number: {cert_number}. You can download it from the Certificates section.",
            "reference_type": "certificate",
            "reference_id": cert_id,
            "is_read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
    
    # Log audit
    await log_audit(
        user_id=current_user.get("sub"),
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="certificate",
        entity_type="certificate",
        entity_id=cert_id,
        new_value={"certificate_number": cert_number, "candidate_id": interview_result["candidate_id"]},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Staff issued certificate {cert_number} after interview PASS"
    )
    
    return {
        "id": cert_id,
        "certificate_number": cert_number,
        "message": "Certificate issued successfully"
    }


# Interviewer Dashboard
@api_router.get("/interviewer/dashboard")
async def interviewer_dashboard(
    current_user: Dict = Depends(require_role(["interviewer"]))
):
    """Get interviewer dashboard data"""
    user_id = current_user.get("sub")
    interviewer = await db.interviewers.find_one({"user_id": user_id}, {"_id": 0})
    if not interviewer:
        raise HTTPException(status_code=404, detail="Interviewer profile not found")
    
    # Get assigned sessions
    panel_assignments = await db.interview_panels.find({"interviewer_id": interviewer["id"]}, {"_id": 0}).to_list(50)
    session_ids = [p["interview_session_id"] for p in panel_assignments]
    
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    # Upcoming sessions
    upcoming_sessions = await db.interview_sessions.find({
        "id": {"$in": session_ids},
        "session_date": {"$gte": today},
        "status": {"$in": ["open", "full", "in_progress"]}
    }, {"_id": 0}).sort("session_date", 1).to_list(20)
    
    for session in upcoming_sessions:
        exam_type = await db.exam_types.find_one({"id": session["exam_type_id"]}, {"_id": 0, "name": 1})
        session["exam_type_name"] = exam_type.get("name") if exam_type else "N/A"
    
    # Pending evaluations
    pending_bookings = []
    for session_id in session_ids:
        bookings = await db.interview_bookings.find({
            "interview_session_id": session_id,
            "status": "confirmed"
        }, {"_id": 0}).to_list(50)
        
        for booking in bookings:
            # Check if already evaluated by this interviewer
            existing_eval = await db.interview_evaluations.find_one({
                "booking_id": booking["id"],
                "interviewer_id": interviewer["id"]
            })
            if not existing_eval:
                # Get candidate name
                candidate = await db.candidates.find_one({"id": booking["candidate_id"]}, {"_id": 0})
                user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1}) if candidate else None
                booking["candidate_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() if user else "N/A"
                
                session = await db.interview_sessions.find_one({"id": booking["interview_session_id"]}, {"_id": 0, "session_date": 1, "start_time": 1})
                booking["session_date"] = session.get("session_date") if session else "N/A"
                booking["session_time"] = session.get("start_time") if session else "N/A"
                
                pending_bookings.append(booking)
    
    # Stats
    my_evaluations = await db.interview_evaluations.count_documents({"interviewer_id": interviewer["id"]})
    
    return {
        "interviewer": {
            "id": interviewer["id"],
            "specialization": interviewer.get("specialization"),
            "max_interviews_per_day": interviewer.get("max_interviews_per_day", 5)
        },
        "upcoming_sessions": upcoming_sessions,
        "pending_evaluations": pending_bookings,
        "stats": {
            "assigned_sessions": len(session_ids),
            "upcoming_count": len(upcoming_sessions),
            "pending_evaluations": len(pending_bookings),
            "completed_evaluations": my_evaluations
        }
    }


# Legacy endpoint kept for compatibility
class InterviewScheduleCreate(BaseModel):
    result_id: str  # Written exam result
    interview_date: str
    start_time: str
    end_time: str
    venue: str
    panel_members: List[str] = []  # List of interviewer user IDs


@api_router.post("/staff/interviews/schedule")
async def schedule_interview(
    data: InterviewScheduleCreate,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Schedule an interview for a passed written exam candidate"""
    result = await db.exam_results.find_one({"id": data.result_id}, {"_id": 0})
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    
    if result["status"] != "pass":
        raise HTTPException(status_code=400, detail="Interview can only be scheduled for passed candidates")
    
    # Check if interview already scheduled
    existing = await db.interview_schedules.find_one({"result_id": data.result_id}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Interview already scheduled for this result")
    
    application = await db.written_exam_applications.find_one({"id": result["application_id"]}, {"_id": 0})
    
    interview_id = generate_uuid()
    interview = {
        "id": interview_id,
        "result_id": data.result_id,
        "application_id": result["application_id"],
        "candidate_id": application["candidate_id"],
        "interview_date": data.interview_date,
        "start_time": data.start_time,
        "end_time": data.end_time,
        "venue": data.venue,
        "panel_members": data.panel_members,
        "status": "scheduled",  # scheduled, completed, cancelled, no_show
        "scheduled_by": current_user.get("sub"),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.interview_schedules.insert_one(interview)
    
    # Notify candidate
    candidate = await db.candidates.find_one({"id": application["candidate_id"]}, {"_id": 0})
    if candidate:
        notification = {
            "id": generate_uuid(),
            "user_id": candidate["user_id"],
            "type": "interview_scheduled",
            "subject": "Interview Scheduled",
            "message": f"Your interview has been scheduled for {data.interview_date} at {data.start_time}. Venue: {data.venue}",
            "reference_type": "interview",
            "reference_id": interview_id,
            "is_read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
    
    return {"id": interview_id, "message": "Interview scheduled successfully"}


@api_router.get("/staff/interviews")
async def list_interviews(
    status: Optional[str] = None,
    date: Optional[str] = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff", "interviewer"]))
):
    """List scheduled interviews"""
    query = {}
    if status:
        query["status"] = status
    if date:
        query["interview_date"] = date
    
    interviews = await db.interview_schedules.find(query, {"_id": 0}).sort("interview_date", 1).to_list(100)
    
    # Enrich with candidate details
    for interview in interviews:
        application = await db.written_exam_applications.find_one(
            {"id": interview["application_id"]},
            {"_id": 0, "applicant_details": 1, "application_number": 1}
        )
        if application:
            interview["candidate_name"] = application.get("applicant_details", {}).get("full_name")
            interview["application_number"] = application.get("application_number")
    
    return {"interviews": interviews}


class InterviewEvaluationCreate(BaseModel):
    score: int  # 1-10
    remarks: str
    recommendation: str  # pass, fail, re-interview


@api_router.post("/staff/interviews/{interview_id}/evaluate")
async def submit_interview_evaluation(
    interview_id: str,
    data: InterviewEvaluationCreate,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff", "interviewer"]))
):
    """Submit interview evaluation"""
    interview = await db.interview_schedules.find_one({"id": interview_id}, {"_id": 0})
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    
    evaluation_id = generate_uuid()
    evaluation = {
        "id": evaluation_id,
        "interview_id": interview_id,
        "evaluator_id": current_user.get("sub"),
        "score": data.score,
        "remarks": data.remarks,
        "recommendation": data.recommendation,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.interview_evaluations.insert_one(evaluation)
    
    # Update interview status
    await db.interview_schedules.update_one(
        {"id": interview_id},
        {"$set": {"status": "completed", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # If passed, update application for certificate eligibility
    if data.recommendation == "pass":
        await db.written_exam_applications.update_one(
            {"id": interview["application_id"]},
            {"$set": {"interview_status": "passed", "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
    
    return {"id": evaluation_id, "message": "Evaluation submitted"}


@api_router.get("/candidate/interviews")
async def list_candidate_interviews(
    current_user: Dict = Depends(get_current_user)
):
    """Get interviews for current candidate"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    interviews = await db.interview_schedules.find({"candidate_id": candidate["id"]}, {"_id": 0}).to_list(50)
    
    return {"interviews": interviews}


# ============ INSTITUTION ENDPOINTS ============

class InstitutionRegisterRequest(BaseModel):
    """Institution registration request"""
    name: str
    registration_number: str
    address: str
    phone: str
    email: EmailStr
    contact_person: str
    website: Optional[str] = None
    admin_email: Optional[EmailStr] = None
    admin_password: Optional[str] = None
    admin_first_name: Optional[str] = None
    admin_last_name: Optional[str] = None
    
    @validator('name')
    def name_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Institution name is required')
        return v.strip()
    
    @validator('registration_number')
    def reg_number_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Registration number is required')
        return v.strip()
    
    @validator('contact_person')
    def contact_person_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Contact person is required')
        return v.strip()
    
    @validator('admin_password')
    def password_strength(cls, v, values):
        if values.get('admin_email') and v:
            if len(v) < 8:
                raise ValueError('Password must be at least 8 characters')
        return v


@api_router.post("/institutions/register")
async def register_institution(
    data: InstitutionRegisterRequest,
    request: Request = None
):
    """Register a new institution (pending ST Staff approval)"""
    try:
        # Check if registration number exists
        existing = await db.institutions.find_one({"registration_number": data.registration_number})
        if existing:
            raise HTTPException(status_code=400, detail="Registration number already exists")
        
        # Check if institution name exists
        existing_name = await db.institutions.find_one({"name": {"$regex": f"^{data.name}$", "$options": "i"}})
        if existing_name:
            raise HTTPException(status_code=400, detail="Institution name already registered")
        
        # Check if institution email exists
        existing_email = await db.institutions.find_one({"email": data.email})
        if existing_email:
            raise HTTPException(status_code=400, detail="Institution email already registered")
        
        # Get or create institution_admin role
        institution_role = await db.roles.find_one({"role_type": "institution_admin"})
        if not institution_role:
            institution_role = {
                "id": generate_uuid(),
                "role_name": "Institution Admin",
                "role_type": "institution_admin",
                "description": "Institution administrator role - assigned after ST Staff approval",
                "permissions": [
                    {"module_name": "institution", "resource_type": "dashboard", "can_create": False, "can_read": True, "can_update": False, "can_delete": False, "can_approve": False, "can_export": True},
                    {"module_name": "accreditation", "resource_type": "application", "can_create": True, "can_read": True, "can_update": True, "can_delete": False, "can_approve": False, "can_export": True},
                    {"module_name": "students", "resource_type": "batch", "can_create": True, "can_read": True, "can_update": True, "can_delete": False, "can_approve": False, "can_export": True},
                    {"module_name": "audit", "resource_type": "corrective_action", "can_create": True, "can_read": True, "can_update": True, "can_delete": False, "can_approve": False, "can_export": False},
                ],
                "requires_mfa": False,
                "session_timeout_minutes": 30,
                "is_system_role": True,
                "is_active": True,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            await db.roles.insert_one(institution_role)
        
        # Create admin user if credentials provided (user is created but inactive until ST approval)
        user_id = None
        if data.admin_email and data.admin_password:
            existing_user = await db.users.find_one({"email": data.admin_email})
            if existing_user:
                raise HTTPException(status_code=400, detail="Admin email already registered")
            
            user_id = generate_uuid()
            user = {
                "id": user_id,
                "email": data.admin_email,
                "password_hash": hash_password(data.admin_password),
                "first_name": data.admin_first_name or data.contact_person.split()[0],
                "last_name": data.admin_last_name or (data.contact_person.split()[1] if len(data.contact_person.split()) > 1 else ""),
                "phone": data.phone,
                "mfa_enabled": False,
                "is_active": False,
                "is_verified": False,
                "failed_attempts": 0,
                "role_ids": [institution_role["id"]],
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            await db.users.insert_one(user)
        
        # Create institution (pending approval)
        institution_id = generate_uuid()
        institution_number = f"INST-{datetime.now().strftime('%Y%m%d')}-{generate_uuid()[:6].upper()}"
        institution = {
            "id": institution_id,
            "institution_id": institution_number,
            "user_id": user_id,
            "name": data.name,
            "registration_number": data.registration_number,
            "address": data.address,
            "phone": data.phone,
            "email": data.email,
            "website": data.website,
            "contact_person": data.contact_person,
            "accreditation_status": "pending",
            "is_active": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.institutions.insert_one(institution)
        
        # Notify ST Staff about new institution registration
        staff_roles = await db.roles.find({"role_type": {"$in": ["super_admin", "st_staff"]}}, {"_id": 0, "id": 1}).to_list(100)
        staff_role_ids = [r["id"] for r in staff_roles]
        staff_users = await db.users.find({"role_ids": {"$in": staff_role_ids}, "is_active": True}, {"_id": 0, "id": 1}).to_list(100)
        
        for staff in staff_users:
            notification = {
                "id": generate_uuid(),
                "user_id": staff["id"],
                "type": "institution_registration",
                "subject": "New Institution Registration",
                "message": f"New institution '{data.name}' has registered and is pending approval.",
                "reference_type": "institution",
                "reference_id": institution_id,
                "is_read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification)
        
        return {"institution_id": institution_number, "message": "Institution registered successfully. Pending ST Staff approval."}
    
    except HTTPException:
        raise
    except Exception as e:
        import logging
        logging.error(f"Institution registration error: {str(e)}")
        raise HTTPException(status_code=500, detail="An error occurred during registration. Please try again.")


@api_router.get("/institutions")
async def list_institutions(
    status: Optional[str] = None,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 20
):
    """List all institutions"""
    query = {}
    if status:
        query["accreditation_status"] = status
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"registration_number": {"$regex": search, "$options": "i"}}
        ]
    
    total = await db.institutions.count_documents(query)
    institutions = await db.institutions.find(query, {"_id": 0}).skip(skip).limit(limit).to_list(limit)
    
    return {"institutions": institutions, "total": total}


# Staff Institution Management endpoint
@api_router.get("/staff/institutions")
async def list_staff_institutions(
    status: Optional[str] = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """List all institutions for staff management"""
    query = {}
    if status and status != 'all':
        query["accreditation_status"] = status
    
    institutions = await db.institutions.find(query, {"_id": 0}).to_list(500)
    
    return {"institutions": institutions}


class AccreditationStatusUpdate(BaseModel):
    status: str  # pending, approved, rejected, suspended, revoked
    notes: Optional[str] = None


@api_router.put("/staff/institutions/{institution_id}/accreditation")
async def update_institution_accreditation(
    institution_id: str,
    data: AccreditationStatusUpdate,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Update institution accreditation status
    
    Workflow:
    1. pending -> active (account activation, can log in)
    2. active -> under_review (audit scheduled)
    3. under_review -> approved (accreditation approved after audit)
    4. approved -> accredited (certificate issued - done via issue-certificate endpoint)
    """
    user_id = current_user.get("sub")
    
    valid_statuses = ["pending", "active", "under_review", "approved", "rejected", "suspended", "revoked"]
    if data.status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    institution = await db.institutions.find_one({"id": institution_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    old_status = institution.get("accreditation_status")
    
    update_data = {
        "accreditation_status": data.status,
        "accreditation_notes": data.notes,
        "status_updated_by": user_id,
        "status_updated_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Handle different status transitions
    if data.status == "active":
        # Account activation - institution can now log in
        update_data["is_active"] = True
        update_data["activated_by"] = user_id
        update_data["activated_at"] = datetime.now(timezone.utc).isoformat()
    elif data.status == "approved":
        # Accreditation approved after audit
        update_data["is_active"] = True
        update_data["approved_by"] = user_id
        update_data["approved_at"] = datetime.now(timezone.utc).isoformat()
    elif data.status in ["suspended", "revoked", "rejected"]:
        update_data["is_active"] = False
    
    await db.institutions.update_one({"id": institution_id}, {"$set": update_data})
    
    # Activate/deactivate the admin user
    if institution.get("user_id"):
        if data.status in ["active", "under_review", "approved"]:
            await db.users.update_one(
                {"id": institution["user_id"]},
                {"$set": {"is_active": True, "is_verified": True, "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
        elif data.status in ["suspended", "revoked", "rejected"]:
            await db.users.update_one(
                {"id": institution["user_id"]},
                {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
        
        # Notify institution admin
        message_map = {
            "active": f"Your institution '{institution['name']}' account has been activated. You can now log in to the system. An audit will be scheduled before final accreditation.",
            "under_review": f"An audit has been scheduled for your institution '{institution['name']}'. Please prepare for the audit.",
            "approved": f"Your institution '{institution['name']}' has been approved for accreditation after successful audit. Your certificate will be issued shortly.",
            "rejected": f"Your institution accreditation application has been rejected. Reason: {data.notes or 'Not specified'}",
            "suspended": f"Your institution '{institution['name']}' has been suspended. Please contact ST Energy Commission for more information.",
            "revoked": f"Your institution accreditation has been revoked. Please contact ST Energy Commission for more information."
        }
        
        if data.status in message_map:
            notification = {
                "id": generate_uuid(),
                "user_id": institution["user_id"],
                "type": f"institution_{data.status}",
                "subject": f"Institution Status: {data.status.upper().replace('_', ' ')}",
                "message": message_map.get(data.status),
                "reference_type": "institution",
                "reference_id": institution_id,
                "is_read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification)
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="institutions",
        entity_type="institution_accreditation",
        entity_id=institution_id,
        old_value={"status": old_status},
        new_value={"status": data.status, "notes": data.notes},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Updated institution status: {old_status} -> {data.status}"
    )
    
    return {"message": f"Institution status updated to {data.status}"}


# ============ ST STAFF: INSTITUTION APPROVAL ============

@api_router.put("/staff/institutions/{institution_id}/approve")
async def approve_institution(
    institution_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """ST Staff approves an institution registration"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"id": institution_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    if institution.get("is_active"):
        raise HTTPException(status_code=400, detail="Institution is already approved")
    
    # Approve institution
    await db.institutions.update_one(
        {"id": institution_id},
        {
            "$set": {
                "is_active": True,
                "accreditation_status": "approved",
                "approved_by": user_id,
                "approved_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # Activate the admin user
    if institution.get("user_id"):
        await db.users.update_one(
            {"id": institution["user_id"]},
            {"$set": {"is_active": True, "is_verified": True, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        # Notify institution admin
        notification = {
            "id": generate_uuid(),
            "user_id": institution["user_id"],
            "type": "institution_approved",
            "subject": "Institution Registration Approved",
            "message": f"Your institution '{institution['name']}' has been approved. You can now log in and manage your institution.",
            "reference_type": "institution",
            "reference_id": institution_id,
            "is_read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="APPROVE",
        module="institutions",
        entity_type="institution",
        entity_id=institution_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Approved institution: {institution['name']}"
    )
    
    return {"message": "Institution approved successfully"}


@api_router.put("/staff/institutions/{institution_id}/reject")
async def reject_institution(
    institution_id: str,
    rejection_reason: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """ST Staff rejects an institution registration"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"id": institution_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    # Reject institution
    await db.institutions.update_one(
        {"id": institution_id},
        {
            "$set": {
                "accreditation_status": "rejected",
                "rejection_reason": rejection_reason,
                "rejected_by": user_id,
                "rejected_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # Notify institution admin
    if institution.get("user_id"):
        notification = {
            "id": generate_uuid(),
            "user_id": institution["user_id"],
            "type": "institution_rejected",
            "subject": "Institution Registration Rejected",
            "message": f"Your institution registration has been rejected. Reason: {rejection_reason}",
            "reference_type": "institution",
            "reference_id": institution_id,
            "is_read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
    
    return {"message": "Institution rejected"}


# ============ INSTITUTION ACCREDITATION CERTIFICATE ============

@api_router.post("/staff/institutions/{institution_id}/issue-accreditation-certificate")
async def issue_institution_accreditation_certificate(
    institution_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Issue accreditation certificate to institution after approval + audit"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"id": institution_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    if institution.get("accreditation_status") not in ["approved", "accredited"]:
        raise HTTPException(status_code=400, detail="Institution must be approved first")
    
    # Check if certificate already exists
    existing_cert = await db.institution_certificates.find_one(
        {"institution_id": institution_id, "status": "active"},
        {"_id": 0}
    )
    if existing_cert:
        raise HTTPException(status_code=400, detail="Active accreditation certificate already exists")
    
    # Check for completed audit with compliant status (optional but recommended)
    latest_audit = await db.audit_reports.find_one(
        {"institution_id": institution_id, "compliance_status": {"$in": ["compliant", "partial"]}},
        {"_id": 0},
        sort=[("created_at", -1)]
    )
    
    # Generate certificate
    cert_id = generate_uuid()
    cert_number = f"ACC-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{cert_id[:8].upper()}"
    issue_date = datetime.now(timezone.utc)
    expiry_date = issue_date + timedelta(days=365 * 3)  # 3 years validity
    
    certificate = {
        "id": cert_id,
        "certificate_number": cert_number,
        "institution_id": institution_id,
        "institution_name": institution["name"],
        "registration_number": institution.get("registration_number"),
        "issue_date": issue_date.isoformat(),
        "expiry_date": expiry_date.isoformat(),
        "issued_by": user_id,
        "audit_report_id": latest_audit["id"] if latest_audit else None,
        "audit_score": latest_audit.get("overall_score") if latest_audit else None,
        "status": "active",
        "created_at": issue_date.isoformat(),
        "updated_at": issue_date.isoformat()
    }
    await db.institution_certificates.insert_one(certificate)
    
    # Update institution
    await db.institutions.update_one(
        {"id": institution_id},
        {"$set": {
            "accreditation_status": "accredited",
            "accreditation_certificate_id": cert_id,
            "accreditation_certificate_number": cert_number,
            "accreditation_expiry": expiry_date.isoformat(),
            "updated_at": issue_date.isoformat()
        }}
    )
    
    # Notify institution
    if institution.get("user_id"):
        await create_notification(
            user_id=institution["user_id"],
            subject="Accreditation Certificate Issued",
            message=f"Your institution has been issued an accreditation certificate. Certificate Number: {cert_number}. Valid until: {expiry_date.strftime('%d %B %Y')}.",
            notification_type="in_app"
        )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="institution_certificates",
        entity_type="accreditation_certificate",
        entity_id=cert_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Issued accreditation certificate {cert_number} to {institution['name']}"
    )
    
    return {
        "certificate_id": cert_id,
        "certificate_number": cert_number,
        "expiry_date": expiry_date.isoformat(),
        "message": "Accreditation certificate issued successfully"
    }


@api_router.get("/institution/accreditation-certificate")
async def get_institution_accreditation_certificate(
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Get institution's accreditation certificate details"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    certificate = await db.institution_certificates.find_one(
        {"institution_id": institution["id"], "status": "active"},
        {"_id": 0}
    )
    
    return {"certificate": certificate, "institution": institution}


@api_router.get("/institution/accreditation-certificate/pdf")
async def download_institution_accreditation_certificate_pdf(
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Download institution accreditation certificate as PDF"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    certificate = await db.institution_certificates.find_one(
        {"institution_id": institution["id"], "status": "active"},
        {"_id": 0}
    )
    if not certificate:
        raise HTTPException(status_code=404, detail="No active accreditation certificate found")
    
    # Generate PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), topMargin=1*cm, bottomMargin=1*cm)
    elements = []
    styles = getSampleStyleSheet()
    
    # Certificate styles
    title_style = ParagraphStyle(
        'CertTitle',
        parent=styles['Heading1'],
        fontSize=28,
        alignment=1,
        spaceAfter=20,
        textColor=colors.HexColor('#1e3a5f')
    )
    subtitle_style = ParagraphStyle(
        'CertSubtitle',
        parent=styles['Normal'],
        fontSize=16,
        alignment=1,
        spaceAfter=30,
        textColor=colors.HexColor('#4a5568')
    )
    body_style = ParagraphStyle(
        'CertBody',
        parent=styles['Normal'],
        fontSize=14,
        alignment=1,
        spaceAfter=15
    )
    
    # Header
    elements.append(Spacer(1, 1*cm))
    elements.append(Paragraph("SURUHANJAYA TENAGA", title_style))
    elements.append(Paragraph("ENERGY COMMISSION OF MALAYSIA", subtitle_style))
    elements.append(Spacer(1, 0.5*cm))
    
    # Certificate title
    cert_title_style = ParagraphStyle(
        'CertMainTitle',
        parent=styles['Heading1'],
        fontSize=24,
        alignment=1,
        spaceAfter=20,
        textColor=colors.HexColor('#2d5016')
    )
    elements.append(Paragraph("CERTIFICATE OF ACCREDITATION", cert_title_style))
    elements.append(Spacer(1, 0.5*cm))
    
    # Certificate content
    elements.append(Paragraph("This is to certify that", body_style))
    elements.append(Spacer(1, 0.3*cm))
    
    inst_style = ParagraphStyle(
        'InstName',
        parent=styles['Heading2'],
        fontSize=20,
        alignment=1,
        spaceAfter=10,
        textColor=colors.HexColor('#1e3a5f')
    )
    elements.append(Paragraph(f"<b>{institution['name']}</b>", inst_style))
    elements.append(Paragraph(f"Registration No: {institution.get('registration_number', 'N/A')}", body_style))
    elements.append(Spacer(1, 0.5*cm))
    
    elements.append(Paragraph(
        "has been duly accredited as a Training Provider for Electrical Competency Certification",
        body_style
    ))
    elements.append(Paragraph(
        "in accordance with the regulations of the Energy Commission of Malaysia.",
        body_style
    ))
    elements.append(Spacer(1, 0.5*cm))
    
    # Certificate details
    details_style = ParagraphStyle(
        'Details',
        parent=styles['Normal'],
        fontSize=12,
        alignment=1,
        spaceAfter=8
    )
    elements.append(Paragraph(f"Certificate Number: <b>{certificate['certificate_number']}</b>", details_style))
    elements.append(Paragraph(f"Issue Date: <b>{certificate['issue_date'][:10]}</b>", details_style))
    elements.append(Paragraph(f"Valid Until: <b>{certificate['expiry_date'][:10]}</b>", details_style))
    
    # QR Code
    elements.append(Spacer(1, 0.5*cm))
    verification_url = f"{os.environ.get('REACT_APP_BACKEND_URL', '')}/verify/institution/{certificate['certificate_number']}"
    qr = qrcode.QRCode(version=1, box_size=4, border=2)
    qr.add_data(verification_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")
    qr_buffer = io.BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)
    elements.append(Image(qr_buffer, width=2*cm, height=2*cm))
    elements.append(Paragraph("Scan to verify", details_style))
    
    doc.build(elements)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=accreditation_certificate_{certificate['certificate_number']}.pdf"
        }
    )


@api_router.get("/verify/institution/{certificate_number}")
async def verify_institution_certificate(certificate_number: str):
    """Public endpoint to verify institution accreditation certificate"""
    certificate = await db.institution_certificates.find_one(
        {"certificate_number": certificate_number},
        {"_id": 0}
    )
    
    if not certificate:
        return {
            "valid": False,
            "message": "Certificate not found",
            "certificate_number": certificate_number
        }
    
    # Check expiry
    expiry = datetime.fromisoformat(certificate["expiry_date"].replace('Z', '+00:00'))
    is_expired = expiry < datetime.now(timezone.utc)
    
    institution = await db.institutions.find_one(
        {"id": certificate["institution_id"]},
        {"_id": 0, "name": 1, "registration_number": 1, "address": 1}
    )
    
    return {
        "valid": certificate["status"] == "active" and not is_expired,
        "certificate_number": certificate_number,
        "institution_name": certificate.get("institution_name"),
        "registration_number": certificate.get("registration_number"),
        "issue_date": certificate.get("issue_date"),
        "expiry_date": certificate.get("expiry_date"),
        "status": "expired" if is_expired else certificate["status"],
        "institution_address": institution.get("address") if institution else None
    }


# ============ INSTITUTION ADMIN: BATCH UPLOAD ============

def generate_batch_number():
    """Generate unique batch reference number"""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    random_part = uuid.uuid4().hex[:6].upper()
    return f"BATCH-{timestamp}-{random_part}"


@api_router.get("/institution/dashboard")
async def get_institution_dashboard(
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Get institution admin dashboard data"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    institution_id = institution["id"]
    
    # Get stats
    total_batches = await db.student_batches.count_documents({"institution_id": institution_id})
    pending_batches = await db.student_batches.count_documents({"institution_id": institution_id, "status": {"$in": ["submitted", "under_review"]}})
    approved_batches = await db.student_batches.count_documents({"institution_id": institution_id, "status": "approved"})
    total_students = await db.batch_students.count_documents({"institution_id": institution_id})
    
    return {
        "institution": institution,
        "stats": {
            "total_batches": total_batches,
            "pending_batches": pending_batches,
            "approved_batches": approved_batches,
            "total_students": total_students
        }
    }


@api_router.get("/institution/accreditation-applications")
async def list_institution_accreditation_applications(
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """List accreditation applications for the current institution"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    applications = await db.accreditation_applications.find(
        {"institution_id": institution["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    # Enrich with course names
    for app in applications:
        if app.get("course_id"):
            course = await db.courses.find_one({"id": app["course_id"]}, {"_id": 0, "name": 1})
            app["course_name"] = course.get("name") if course else "N/A"
    
    return {"applications": applications}


@api_router.post("/institution/batches")
async def create_student_batch(
    batch_name: str,
    exam_type_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Create a new student batch"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    if not institution.get("is_active"):
        raise HTTPException(status_code=403, detail="Institution is not active")
    
    # Verify exam type exists
    exam_type = await db.exam_types.find_one({"id": exam_type_id}, {"_id": 0})
    if not exam_type:
        raise HTTPException(status_code=404, detail="Exam type not found")
    
    batch_id = generate_uuid()
    batch = {
        "id": batch_id,
        "institution_id": institution["id"],
        "exam_type_id": exam_type_id,
        "batch_name": batch_name,
        "batch_number": generate_batch_number(),
        "student_count": 0,
        "status": "draft",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.student_batches.insert_one(batch)
    
    return {"id": batch_id, "batch_number": batch["batch_number"], "message": "Batch created successfully"}


@api_router.get("/institution/batches")
async def list_institution_batches(
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """List batches for the current institution"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    query = {"institution_id": institution["id"]}
    if status:
        query["status"] = status
    
    total = await db.student_batches.count_documents(query)
    batches = await db.student_batches.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Enrich with exam type names
    for batch in batches:
        exam_type = await db.exam_types.find_one({"id": batch["exam_type_id"]}, {"_id": 0, "name": 1})
        batch["exam_type_name"] = exam_type.get("name") if exam_type else "N/A"
    
    return {"batches": batches, "total": total}


@api_router.get("/institution/batches/{batch_id}")
async def get_batch_details(
    batch_id: str,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Get batch details with students"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    batch = await db.student_batches.find_one(
        {"id": batch_id, "institution_id": institution["id"]},
        {"_id": 0}
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    # Get exam type
    exam_type = await db.exam_types.find_one({"id": batch["exam_type_id"]}, {"_id": 0})
    batch["exam_type"] = exam_type
    
    # Get students
    students = await db.batch_students.find(
        {"batch_id": batch_id},
        {"_id": 0}
    ).to_list(1000)
    
    return {"batch": batch, "students": students}


class StudentUploadData(BaseModel):
    name: str
    email: EmailStr
    ic_number: str
    phone: Optional[str] = None


@api_router.post("/institution/batches/{batch_id}/students")
async def add_students_to_batch(
    batch_id: str,
    students: List[StudentUploadData],
    request: Request,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Add students to a batch (manual or from parsed CSV/Excel)"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    batch = await db.student_batches.find_one(
        {"id": batch_id, "institution_id": institution["id"]},
        {"_id": 0}
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    if batch["status"] not in ["draft", "amendment_required"]:
        raise HTTPException(status_code=400, detail="Cannot add students to a submitted batch")
    
    # Validate for duplicates within this batch and across institution
    errors = []
    valid_students = []
    
    for idx, student in enumerate(students):
        # Check duplicate email within batch
        existing_email = await db.batch_students.find_one({
            "batch_id": batch_id,
            "email": student.email
        })
        if existing_email:
            errors.append({"row": idx + 1, "field": "email", "error": f"Duplicate email: {student.email}"})
            continue
        
        # Check duplicate IC within batch
        existing_ic = await db.batch_students.find_one({
            "batch_id": batch_id,
            "ic_number": student.ic_number
        })
        if existing_ic:
            errors.append({"row": idx + 1, "field": "ic_number", "error": f"Duplicate IC: {student.ic_number}"})
            continue
        
        valid_students.append(student)
    
    # Insert valid students
    inserted_count = 0
    for student in valid_students:
        student_record = {
            "id": generate_uuid(),
            "batch_id": batch_id,
            "institution_id": institution["id"],
            "name": student.name,
            "email": student.email,
            "ic_number": student.ic_number,
            "phone": student.phone,
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.batch_students.insert_one(student_record)
        inserted_count += 1
    
    # Update batch student count
    total_students = await db.batch_students.count_documents({"batch_id": batch_id})
    await db.student_batches.update_one(
        {"id": batch_id},
        {"$set": {"student_count": total_students, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {
        "inserted": inserted_count,
        "errors": errors,
        "total_students": total_students,
        "message": f"Added {inserted_count} students to batch"
    }


@api_router.delete("/institution/batches/{batch_id}/students/{student_id}")
async def remove_student_from_batch(
    batch_id: str,
    student_id: str,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Remove a student from a batch"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    batch = await db.student_batches.find_one(
        {"id": batch_id, "institution_id": institution["id"]},
        {"_id": 0}
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    if batch["status"] not in ["draft", "amendment_required"]:
        raise HTTPException(status_code=400, detail="Cannot remove students from a submitted batch")
    
    result = await db.batch_students.delete_one({"id": student_id, "batch_id": batch_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Student not found")
    
    # Update count
    total_students = await db.batch_students.count_documents({"batch_id": batch_id})
    await db.student_batches.update_one(
        {"id": batch_id},
        {"$set": {"student_count": total_students, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return {"message": "Student removed", "total_students": total_students}


@api_router.post("/institution/batches/{batch_id}/submit")
async def submit_batch_for_review(
    batch_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Submit a batch for ST Staff review"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    batch = await db.student_batches.find_one(
        {"id": batch_id, "institution_id": institution["id"]},
        {"_id": 0}
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    if batch["status"] not in ["draft", "amendment_required"]:
        raise HTTPException(status_code=400, detail="Batch cannot be submitted in current status")
    
    if batch["student_count"] == 0:
        raise HTTPException(status_code=400, detail="Cannot submit empty batch")
    
    # Update status
    await db.student_batches.update_one(
        {"id": batch_id},
        {
            "$set": {
                "status": "submitted",
                "submitted_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # Notify ST Staff
    staff_roles = await db.roles.find({"role_type": {"$in": ["super_admin", "st_staff"]}}, {"_id": 0, "id": 1}).to_list(100)
    staff_role_ids = [r["id"] for r in staff_roles]
    staff_users = await db.users.find({"role_ids": {"$in": staff_role_ids}, "is_active": True}, {"_id": 0, "id": 1}).to_list(100)
    
    for staff in staff_users:
        notification = {
            "id": generate_uuid(),
            "user_id": staff["id"],
            "type": "batch_submitted",
            "subject": "New Student Batch Submitted",
            "message": f"Institution '{institution['name']}' has submitted batch '{batch['batch_name']}' with {batch['student_count']} students for review.",
            "reference_type": "batch",
            "reference_id": batch_id,
            "is_read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="SUBMIT",
        module="batches",
        entity_type="batch",
        entity_id=batch_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Submitted batch {batch['batch_number']} for review"
    )
    
    return {"message": "Batch submitted for review"}


class BatchStudentInput(BaseModel):
    name: str
    ic: str
    email: EmailStr


class BatchCreateWithStudents(BaseModel):
    batch_name: str
    exam_type_id: str
    students: List[BatchStudentInput]


@api_router.post("/institution/batches/with-students")
async def create_batch_with_students(
    data: BatchCreateWithStudents,
    request: Request,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Create a batch and add students in one call (manual entry)"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    if not institution.get("is_active"):
        raise HTTPException(status_code=403, detail="Institution is not active")
    
    # Verify exam type exists
    exam_type = await db.exam_types.find_one({"id": data.exam_type_id}, {"_id": 0})
    if not exam_type:
        raise HTTPException(status_code=404, detail="Exam type not found")
    
    if len(data.students) == 0:
        raise HTTPException(status_code=400, detail="At least one student is required")
    
    # Create batch
    batch_id = generate_uuid()
    batch = {
        "id": batch_id,
        "institution_id": institution["id"],
        "exam_type_id": data.exam_type_id,
        "batch_name": data.batch_name,
        "batch_number": generate_batch_number(),
        "student_count": 0,
        "status": "submitted",  # Auto-submit
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.student_batches.insert_one(batch)
    
    # Add students and generate candidate_ids
    inserted_count = 0
    errors = []
    
    for idx, student in enumerate(data.students):
        # Check duplicate IC
        existing_ic = await db.batch_students.find_one({
            "institution_id": institution["id"],
            "ic_number": student.ic
        })
        if existing_ic:
            errors.append({"row": idx + 1, "error": f"Duplicate IC: {student.ic}"})
            continue
        
        # Generate candidate_id
        candidate_id = f"CAND-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{generate_uuid()[:8].upper()}"
        
        student_record = {
            "id": generate_uuid(),
            "batch_id": batch_id,
            "institution_id": institution["id"],
            "candidate_id": candidate_id,
            "name": student.name,
            "email": student.email,
            "ic_number": student.ic,
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.batch_students.insert_one(student_record)
        inserted_count += 1
    
    # Update batch count
    await db.student_batches.update_one(
        {"id": batch_id},
        {"$set": {"student_count": inserted_count, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Notify ST Staff
    await notify_users_by_role(
        role_types=["super_admin", "st_staff"],
        subject="New Student Batch Submitted",
        message=f"Institution '{institution['name']}' has submitted batch '{data.batch_name}' with {inserted_count} students for review."
    )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="batches",
        entity_type="batch",
        entity_id=batch_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Created and submitted batch with {inserted_count} students"
    )
    
    return {
        "id": batch_id,
        "batch_number": batch["batch_number"],
        "inserted": inserted_count,
        "errors": errors,
        "message": f"Batch created with {inserted_count} students and submitted for review"
    }


@api_router.post("/institution/batches/upload")
async def upload_batch_csv(
    file: UploadFile = File(...),
    exam_type_id: str = Form(...),
    batch_name: str = Form(...),
    request: Request = None,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Upload a CSV/Excel file to create a batch with students"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    if not institution.get("is_active"):
        raise HTTPException(status_code=403, detail="Institution is not active")
    
    # Verify exam type
    exam_type = await db.exam_types.find_one({"id": exam_type_id}, {"_id": 0})
    if not exam_type:
        raise HTTPException(status_code=404, detail="Exam type not found")
    
    # Read and parse file
    content = await file.read()
    
    try:
        if file.filename.endswith('.csv'):
            import io
            import csv
            decoded = content.decode('utf-8')
            reader = csv.DictReader(io.StringIO(decoded))
            rows = list(reader)
        elif file.filename.endswith(('.xlsx', '.xls')):
            import io
            import openpyxl
            workbook = openpyxl.load_workbook(io.BytesIO(content))
            sheet = workbook.active
            headers = [cell.value.lower().strip() if cell.value else '' for cell in sheet[1]]
            rows = []
            for row in sheet.iter_rows(min_row=2, values_only=True):
                if any(row):
                    rows.append({headers[i]: row[i] for i in range(len(headers)) if i < len(row)})
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Use CSV or Excel.")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")
    
    if len(rows) == 0:
        raise HTTPException(status_code=400, detail="File contains no data")
    
    # Validate required columns
    sample = rows[0]
    required_cols = {'name', 'ic', 'email'}
    found_cols = set(k.lower().strip() for k in sample.keys() if k)
    
    missing = required_cols - found_cols
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {', '.join(missing)}")
    
    # Create batch
    batch_id = generate_uuid()
    batch = {
        "id": batch_id,
        "institution_id": institution["id"],
        "exam_type_id": exam_type_id,
        "batch_name": batch_name,
        "batch_number": generate_batch_number(),
        "student_count": 0,
        "status": "submitted",
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.student_batches.insert_one(batch)
    
    # Process students
    inserted_count = 0
    errors = []
    
    for idx, row in enumerate(rows):
        name = str(row.get('name', '')).strip()
        ic = str(row.get('ic', '')).strip()
        email = str(row.get('email', '')).strip()
        
        if not name or not ic or not email:
            errors.append({"row": idx + 2, "error": "Missing required field(s)"})
            continue
        
        # Validate email format
        if '@' not in email:
            errors.append({"row": idx + 2, "error": f"Invalid email: {email}"})
            continue
        
        # Check duplicate IC
        existing_ic = await db.batch_students.find_one({
            "institution_id": institution["id"],
            "ic_number": ic
        })
        if existing_ic:
            errors.append({"row": idx + 2, "error": f"Duplicate IC: {ic}"})
            continue
        
        # Generate candidate_id
        candidate_id = f"CAND-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{generate_uuid()[:8].upper()}"
        
        student_record = {
            "id": generate_uuid(),
            "batch_id": batch_id,
            "institution_id": institution["id"],
            "candidate_id": candidate_id,
            "name": name,
            "email": email,
            "ic_number": ic,
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.batch_students.insert_one(student_record)
        inserted_count += 1
    
    # Update batch count
    await db.student_batches.update_one(
        {"id": batch_id},
        {"$set": {"student_count": inserted_count, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Notify ST Staff
    await notify_users_by_role(
        role_types=["super_admin", "st_staff"],
        subject="New Student Batch Submitted",
        message=f"Institution '{institution['name']}' has submitted batch '{batch_name}' with {inserted_count} students for review."
    )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="UPLOAD",
        module="batches",
        entity_type="batch",
        entity_id=batch_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Uploaded batch CSV with {inserted_count} students"
    )
    
    return {
        "id": batch_id,
        "batch_number": batch["batch_number"],
        "inserted": inserted_count,
        "errors": errors,
        "message": f"Batch created with {inserted_count} students and submitted for review"
    }


@api_router.get("/institution/batches/{batch_id}/students")
async def list_batch_students(
    batch_id: str,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Get students in a batch"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    batch = await db.student_batches.find_one(
        {"id": batch_id, "institution_id": institution["id"]},
        {"_id": 0}
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    students = await db.batch_students.find(
        {"batch_id": batch_id},
        {"_id": 0}
    ).to_list(1000)
    
    return {"students": students, "total": len(students)}


# ============ ST STAFF: BATCH REVIEW ============

@api_router.get("/staff/batches")
async def list_batches_for_review(
    status: Optional[str] = "submitted",
    institution_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """List student batches for staff review"""
    query = {}
    if status:
        if status == "pending":
            query["status"] = {"$in": ["submitted", "under_review"]}
        else:
            query["status"] = status
    if institution_id:
        query["institution_id"] = institution_id
    
    total = await db.student_batches.count_documents(query)
    batches = await db.student_batches.find(query, {"_id": 0}).sort("submitted_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Enrich with institution and exam type names
    for batch in batches:
        institution = await db.institutions.find_one({"id": batch["institution_id"]}, {"_id": 0, "name": 1})
        exam_type = await db.exam_types.find_one({"id": batch["exam_type_id"]}, {"_id": 0, "name": 1})
        batch["institution_name"] = institution.get("name") if institution else "N/A"
        batch["exam_type_name"] = exam_type.get("name") if exam_type else "N/A"
    
    return {"batches": batches, "total": total}


@api_router.get("/staff/batches/{batch_id}")
async def get_batch_for_review(
    batch_id: str,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get batch details for staff review"""
    batch = await db.student_batches.find_one({"id": batch_id}, {"_id": 0})
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    # Enrich
    institution = await db.institutions.find_one({"id": batch["institution_id"]}, {"_id": 0})
    exam_type = await db.exam_types.find_one({"id": batch["exam_type_id"]}, {"_id": 0})
    batch["institution"] = institution
    batch["exam_type"] = exam_type
    
    # Get students
    students = await db.batch_students.find({"batch_id": batch_id}, {"_id": 0}).to_list(1000)
    
    return {"batch": batch, "students": students}


class BatchReviewData(BaseModel):
    status: str  # approved, rejected, amendment_required
    review_notes: Optional[str] = None
    amendment_notes: Optional[str] = None


@api_router.put("/staff/batches/{batch_id}/review")
async def review_batch(
    batch_id: str,
    review_data: BatchReviewData,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Review a student batch (approve/reject/request amendment)"""
    user_id = current_user.get("sub")
    
    batch = await db.student_batches.find_one({"id": batch_id}, {"_id": 0})
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    if batch["status"] not in ["submitted", "under_review"]:
        raise HTTPException(status_code=400, detail="Batch is not pending review")
    
    # Validate status
    if review_data.status not in ["approved", "rejected", "amendment_required"]:
        raise HTTPException(status_code=400, detail="Invalid review status")
    
    update_data = {
        "status": review_data.status,
        "reviewed_by": user_id,
        "review_date": datetime.now(timezone.utc).isoformat(),
        "review_notes": review_data.review_notes,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    if review_data.status == "amendment_required":
        update_data["amendment_notes"] = review_data.amendment_notes
    
    await db.student_batches.update_one({"id": batch_id}, {"$set": update_data})
    
    # Get institution for notification
    institution = await db.institutions.find_one({"id": batch["institution_id"]}, {"_id": 0})
    
    # If approved, create candidate records and applications
    if review_data.status == "approved":
        exam_type = await db.exam_types.find_one({"id": batch["exam_type_id"]}, {"_id": 0})
        students = await db.batch_students.find({"batch_id": batch_id}, {"_id": 0}).to_list(1000)
        
        # Calculate payment
        total_fee = (exam_type.get("exam_fee", 0) + exam_type.get("registration_fee", 0)) * len(students)
        
        await db.student_batches.update_one(
            {"id": batch_id},
            {"$set": {"payment_amount": total_fee, "payment_status": "pending"}}
        )
        
        # Process each student
        for student in students:
            try:
                # Create user account
                temp_password = f"Temp@{uuid.uuid4().hex[:8]}"
                new_user_id = generate_uuid()
                
                # Get candidate role
                candidate_role = await db.roles.find_one({"role_type": "candidate"}, {"_id": 0})
                if not candidate_role:
                    continue
                
                user = {
                    "id": new_user_id,
                    "email": student["email"],
                    "password_hash": hash_password(temp_password),
                    "first_name": student["name"].split()[0],
                    "last_name": " ".join(student["name"].split()[1:]) if len(student["name"].split()) > 1 else "",
                    "phone": student.get("phone"),
                    "mfa_enabled": False,
                    "is_active": True,
                    "is_verified": False,  # Will need to verify
                    "failed_attempts": 0,
                    "role_ids": [candidate_role["id"]],
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
                await db.users.insert_one(user)
                
                # Create candidate profile
                candidate_id = generate_uuid()
                candidate_profile = {
                    "id": candidate_id,
                    "user_id": new_user_id,
                    "institution_id": batch["institution_id"],
                    "batch_id": batch_id,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
                await db.candidates.insert_one(candidate_profile)
                
                # Create application
                application_id = generate_uuid()
                application = {
                    "id": application_id,
                    "candidate_id": candidate_id,
                    "exam_type_id": batch["exam_type_id"],
                    "application_number": generate_application_number(),
                    "status": "payment_pending",  # Batch applications start at payment_pending
                    "applicant_details": {
                        "full_name": student["name"],
                        "ic_number": student["ic_number"],
                        "email": student["email"],
                        "phone": student.get("phone")
                    },
                    "employer_details": {
                        "company_name": institution["name"],
                        "job_title": "Student",
                        "address": institution["address"]
                    },
                    "experience_details": [],
                    "documents": [],
                    "source": "institution_batch",
                    "batch_id": batch_id,
                    "institution_id": batch["institution_id"],
                    "payment_status": "pending",
                    "payment_amount": exam_type.get("exam_fee", 0) + exam_type.get("registration_fee", 0),
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
                await db.written_exam_applications.insert_one(application)
                
                # Update student record
                await db.batch_students.update_one(
                    {"id": student["id"]},
                    {
                        "$set": {
                            "user_id": new_user_id,
                            "candidate_id": candidate_id,
                            "application_id": application_id,
                            "status": "application_created",
                            "updated_at": datetime.now(timezone.utc).isoformat()
                        }
                    }
                )
                
            except Exception as e:
                # Log error for this student
                await db.batch_students.update_one(
                    {"id": student["id"]},
                    {
                        "$set": {
                            "status": "error",
                            "error_message": str(e),
                            "updated_at": datetime.now(timezone.utc).isoformat()
                        }
                    }
                )
    
    # Notify institution admin
    if institution and institution.get("user_id"):
        status_msg = {
            "approved": f"Your batch '{batch['batch_name']}' has been approved. Payment required for {batch['student_count']} students.",
            "rejected": f"Your batch '{batch['batch_name']}' has been rejected. Reason: {review_data.review_notes or 'N/A'}",
            "amendment_required": f"Amendment required for batch '{batch['batch_name']}'. Notes: {review_data.amendment_notes or 'N/A'}"
        }
        
        notification = {
            "id": generate_uuid(),
            "user_id": institution["user_id"],
            "type": f"batch_{review_data.status}",
            "subject": f"Batch Review: {review_data.status.replace('_', ' ').title()}",
            "message": status_msg.get(review_data.status),
            "reference_type": "batch",
            "reference_id": batch_id,
            "is_read": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.notifications.insert_one(notification)
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="REVIEW",
        module="batches",
        entity_type="batch",
        entity_id=batch_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Reviewed batch {batch['batch_number']}: {review_data.status}"
    )
    
    return {"message": f"Batch {review_data.status}"}


# ============ INSTITUTION: BATCH PAYMENT ============

@api_router.post("/institution/batches/{batch_id}/pay")
async def pay_for_batch(
    batch_id: str,
    payment_method: str = "mock",
    request: Request = None,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Process payment for an approved batch (per-candidate payment)"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    batch = await db.student_batches.find_one(
        {"id": batch_id, "institution_id": institution["id"]},
        {"_id": 0}
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    if batch["status"] != "approved":
        raise HTTPException(status_code=400, detail="Batch must be approved before payment")
    
    if batch.get("payment_status") == "completed":
        raise HTTPException(status_code=400, detail="Payment already completed")
    
    # Mock payment
    payment_ref = f"BPAY-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
    
    # Update batch payment
    await db.student_batches.update_one(
        {"id": batch_id},
        {
            "$set": {
                "payment_status": "completed",
                "payment_reference": payment_ref,
                "payment_date": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    # Update all student applications to payment_completed
    students = await db.batch_students.find({"batch_id": batch_id, "application_id": {"$ne": None}}, {"_id": 0}).to_list(1000)
    
    for student in students:
        if student.get("application_id"):
            await db.written_exam_applications.update_one(
                {"id": student["application_id"]},
                {
                    "$set": {
                        "status": "payment_completed",
                        "payment_status": "completed",
                        "payment_reference": payment_ref,
                        "payment_date": datetime.now(timezone.utc).isoformat(),
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="PAYMENT",
        module="batches",
        entity_type="batch",
        entity_id=batch_id,
        ip_address=get_client_ip(request) if request else None,
        user_agent=get_user_agent(request) if request else None,
        description=f"Paid for batch {batch['batch_number']}: {payment_ref}"
    )
    
    return {
        "payment_reference": payment_ref,
        "amount": batch.get("payment_amount", 0),
        "students_count": len(students),
        "message": "Payment successful. Students can now book exam sessions."
    }


# ============ INSTITUTION EXAM SESSION BOOKING ============

def generate_student_id():
    """Generate unique student ID for institution students"""
    return f"STU-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


def generate_hall_ticket_number_inst():
    """Generate unique hall ticket number for institution students"""
    return f"HT-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"


@api_router.get("/institution/batches/{batch_id}/available-sessions")
async def get_available_sessions_for_batch(
    batch_id: str,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Get available exam sessions for booking batch students"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    batch = await db.student_batches.find_one(
        {"id": batch_id, "institution_id": institution["id"]},
        {"_id": 0}
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    if batch.get("payment_status") != "completed":
        raise HTTPException(status_code=400, detail="Payment must be completed before booking sessions")
    
    # Get available exam sessions for this exam type
    now = datetime.now(timezone.utc)
    sessions = await db.exam_sessions.find({
        "exam_type_id": batch["exam_type_id"],
        "status": {"$in": ["scheduled", "open"]},
        "session_date": {"$gte": now.strftime("%Y-%m-%d")}
    }, {"_id": 0}).sort("session_date", 1).to_list(50)
    
    # Calculate available slots
    for session in sessions:
        current_bookings = await db.exam_bookings.count_documents({"exam_session_id": session["id"]})
        session["available_slots"] = max(0, session.get("capacity", 50) - current_bookings)
        session["current_bookings"] = current_bookings
    
    # Filter out sessions with no available slots
    available_sessions = [s for s in sessions if s["available_slots"] > 0]
    
    return {
        "batch_id": batch_id,
        "student_count": batch.get("student_count", 0),
        "exam_type_id": batch["exam_type_id"],
        "available_sessions": available_sessions
    }


@api_router.post("/institution/batches/{batch_id}/book-session")
async def book_exam_session_for_batch(
    batch_id: str,
    session_id: str = Form(...),
    request: Request = None,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Book exam session for all students in a paid batch"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    batch = await db.student_batches.find_one(
        {"id": batch_id, "institution_id": institution["id"]},
        {"_id": 0}
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    if batch.get("payment_status") != "completed":
        raise HTTPException(status_code=400, detail="Payment must be completed before booking sessions")
    
    if batch.get("session_booked"):
        raise HTTPException(status_code=400, detail="Session already booked for this batch")
    
    # Verify session exists and has capacity
    session = await db.exam_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Exam session not found")
    
    if session["status"] not in ["scheduled", "open"]:
        raise HTTPException(status_code=400, detail="Exam session is not available for booking")
    
    # Get students in batch
    students = await db.batch_students.find({"batch_id": batch_id}, {"_id": 0}).to_list(1000)
    
    # Check capacity
    current_bookings = await db.exam_bookings.count_documents({"exam_session_id": session_id})
    available_slots = session.get("capacity", 50) - current_bookings
    
    if len(students) > available_slots:
        raise HTTPException(
            status_code=400, 
            detail=f"Not enough slots. Available: {available_slots}, Required: {len(students)}"
        )
    
    now = datetime.now(timezone.utc).isoformat()
    exam_type = await db.exam_types.find_one({"id": session["exam_type_id"]}, {"_id": 0})
    
    booked_students = []
    
    for student in students:
        # Generate unique IDs
        student_unique_id = student.get("student_id") or generate_student_id()
        hall_ticket_number = generate_hall_ticket_number_inst()
        docket_number = f"DOC-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        
        # Create exam booking
        booking_id = generate_uuid()
        booking = {
            "id": booking_id,
            "exam_session_id": session_id,
            "batch_id": batch_id,
            "batch_student_id": student["id"],
            "candidate_id": student.get("candidate_id"),
            "application_id": student.get("application_id"),
            "institution_id": institution["id"],
            "student_name": student["name"],
            "student_email": student.get("email"),
            "student_ic": student.get("ic"),
            "student_id": student_unique_id,
            "hall_ticket_number": hall_ticket_number,
            "docket_number": docket_number,
            "booking_type": "institution_batch",
            "status": "confirmed",
            "exam_type_id": session["exam_type_id"],
            "exam_type_name": exam_type.get("name") if exam_type else None,
            "exam_centre": session.get("venue", "ST Energy Commission Hall"),
            "exam_date": session.get("session_date"),
            "exam_time": session.get("session_time", "09:00 AM"),
            "created_at": now,
            "updated_at": now
        }
        await db.exam_bookings.insert_one(booking)
        
        # Update batch student with booking details
        await db.batch_students.update_one(
            {"id": student["id"]},
            {
                "$set": {
                    "student_id": student_unique_id,
                    "booking_id": booking_id,
                    "hall_ticket_number": hall_ticket_number,
                    "docket_number": docket_number,
                    "exam_session_id": session_id,
                    "exam_centre": session.get("venue", "ST Energy Commission Hall"),
                    "exam_date": session.get("session_date"),
                    "exam_time": session.get("session_time", "09:00 AM"),
                    "status": "session_booked",
                    "updated_at": now
                }
            }
        )
        
        # Update application if exists
        if student.get("application_id"):
            await db.written_exam_applications.update_one(
                {"id": student["application_id"]},
                {
                    "$set": {
                        "status": "exam_booked",
                        "exam_session_id": session_id,
                        "booking_id": booking_id,
                        "hall_ticket_number": hall_ticket_number,
                        "docket_number": docket_number,
                        "updated_at": now
                    }
                }
            )
        
        booked_students.append({
            "student_id": student_unique_id,
            "student_name": student["name"],
            "exam_centre": session.get("venue", "ST Energy Commission Hall"),
            "exam_date": session.get("session_date"),
            "exam_type": exam_type.get("name") if exam_type else "N/A",
            "exam_time": session.get("session_time", "09:00 AM"),
            "hall_ticket_number": hall_ticket_number,
            "docket_number": docket_number
        })
    
    # Update batch status
    await db.student_batches.update_one(
        {"id": batch_id},
        {
            "$set": {
                "session_booked": True,
                "session_id": session_id,
                "session_date": session.get("session_date"),
                "session_time": session.get("session_time"),
                "exam_centre": session.get("venue"),
                "status": "session_booked",
                "hall_tickets_generated": True,
                "updated_at": now
            }
        }
    )
    
    # Update session booked count
    await db.exam_sessions.update_one(
        {"id": session_id},
        {"$inc": {"booked_count": len(students)}}
    )
    
    return {
        "message": f"Successfully booked exam session for {len(students)} students",
        "batch_id": batch_id,
        "session_id": session_id,
        "session_date": session.get("session_date"),
        "session_time": session.get("session_time"),
        "exam_centre": session.get("venue"),
        "students_booked": booked_students
    }


@api_router.get("/institution/batches/{batch_id}/session-summary")
async def get_batch_session_summary(
    batch_id: str,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Get session booking summary for a batch"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    batch = await db.student_batches.find_one(
        {"id": batch_id, "institution_id": institution["id"]},
        {"_id": 0}
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    # Get students with booking details
    students = await db.batch_students.find({"batch_id": batch_id}, {"_id": 0}).to_list(1000)
    
    # Get exam type
    exam_type = await db.exam_types.find_one({"id": batch.get("exam_type_id")}, {"_id": 0})
    
    student_summary = []
    for student in students:
        student_summary.append({
            "student_id": student.get("student_id", "Pending"),
            "student_name": student.get("name"),
            "email": student.get("email"),
            "exam_centre": student.get("exam_centre", "Pending"),
            "exam_date": student.get("exam_date", "Pending"),
            "exam_type": exam_type.get("name") if exam_type else "N/A",
            "exam_time": student.get("exam_time", "Pending"),
            "hall_ticket_number": student.get("hall_ticket_number"),
            "docket_number": student.get("docket_number"),
            "status": student.get("status", "pending")
        })
    
    return {
        "batch_id": batch_id,
        "batch_name": batch.get("batch_name"),
        "batch_number": batch.get("batch_number"),
        "session_booked": batch.get("session_booked", False),
        "payment_status": batch.get("payment_status"),
        "exam_date": batch.get("session_date"),
        "exam_time": batch.get("session_time"),
        "exam_centre": batch.get("exam_centre"),
        "students": student_summary,
        "total_students": len(students)
    }


@api_router.get("/institution/batches/{batch_id}/hall-tickets/bulk")
async def download_bulk_hall_tickets(
    batch_id: str,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Download all hall tickets for a batch as a single PDF"""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    import qrcode
    from io import BytesIO
    
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    batch = await db.student_batches.find_one(
        {"id": batch_id, "institution_id": institution["id"]},
        {"_id": 0}
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    if not batch.get("session_booked"):
        raise HTTPException(status_code=400, detail="Exam session must be booked before downloading hall tickets")
    
    # Get students
    students = await db.batch_students.find({"batch_id": batch_id}, {"_id": 0}).to_list(1000)
    
    if not students:
        raise HTTPException(status_code=404, detail="No students found in batch")
    
    # Get exam type
    exam_type = await db.exam_types.find_one({"id": batch.get("exam_type_id")}, {"_id": 0})
    
    # Generate PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=20*mm, bottomMargin=20*mm, leftMargin=15*mm, rightMargin=15*mm)
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=16, alignment=1, spaceAfter=10)
    subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'], fontSize=10, alignment=1, textColor=colors.grey)
    normal_style = ParagraphStyle('Normal', parent=styles['Normal'], fontSize=10)
    bold_style = ParagraphStyle('Bold', parent=styles['Normal'], fontSize=10, fontName='Helvetica-Bold')
    
    elements = []
    
    for idx, student in enumerate(students):
        if idx > 0:
            elements.append(Spacer(1, 20*mm))
        
        # Header
        elements.append(Paragraph("ST ENERGY COMMISSION", title_style))
        elements.append(Paragraph("EXAMINATION HALL TICKET", subtitle_style))
        elements.append(Spacer(1, 5*mm))
        
        # Generate QR code
        qr_data = f"HT:{student.get('hall_ticket_number')}|ID:{student.get('student_id')}|DOC:{student.get('docket_number')}"
        qr = qrcode.QRCode(version=1, box_size=3, border=1)
        qr.add_data(qr_data)
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black", back_color="white")
        qr_buffer = BytesIO()
        qr_img.save(qr_buffer, format='PNG')
        qr_buffer.seek(0)
        
        # Hall ticket details table
        data = [
            ["Hall Ticket No:", student.get("hall_ticket_number", "N/A")],
            ["Student ID:", student.get("student_id", "N/A")],
            ["Student Name:", student.get("name", "N/A")],
            ["Institution:", institution.get("name", "N/A")],
            ["Exam Centre:", student.get("exam_centre", "N/A")],
            ["Exam Date:", student.get("exam_date", "N/A")],
            ["Exam Time:", student.get("exam_time", "N/A")],
            ["Exam Type:", exam_type.get("name") if exam_type else "N/A"],
            ["Docket Number:", student.get("docket_number", "N/A")],
        ]
        
        table = Table(data, colWidths=[45*mm, 100*mm])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 5*mm))
        
        # QR Code
        qr_image = Image(qr_buffer, width=30*mm, height=30*mm)
        elements.append(qr_image)
        
        # Instructions
        elements.append(Spacer(1, 5*mm))
        elements.append(Paragraph("<b>Important Instructions:</b>", bold_style))
        instructions = [
            "1. Arrive at least 30 minutes before the exam time.",
            "2. Bring this hall ticket and valid ID (IC/Passport).",
            "3. Electronic devices are not permitted in the exam hall.",
            "4. Follow all instructions from the invigilator."
        ]
        for inst in instructions:
            elements.append(Paragraph(inst, normal_style))
        
        # Page break between students (except last)
        if idx < len(students) - 1:
            from reportlab.platypus import PageBreak
            elements.append(PageBreak())
    
    doc.build(elements)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=hall_tickets_batch_{batch.get('batch_number', batch_id)}.pdf"
        }
    )


@api_router.get("/institution/batches/{batch_id}/students/{student_id}/hall-ticket")
async def download_individual_hall_ticket(
    batch_id: str,
    student_id: str,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Download individual hall ticket for a student"""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    import qrcode
    from io import BytesIO
    
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    batch = await db.student_batches.find_one(
        {"id": batch_id, "institution_id": institution["id"]},
        {"_id": 0}
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    student = await db.batch_students.find_one({"id": student_id, "batch_id": batch_id}, {"_id": 0})
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    if not student.get("hall_ticket_number"):
        raise HTTPException(status_code=400, detail="Hall ticket not generated. Please book exam session first.")
    
    exam_type = await db.exam_types.find_one({"id": batch.get("exam_type_id")}, {"_id": 0})
    
    # Generate PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=20*mm, bottomMargin=20*mm, leftMargin=15*mm, rightMargin=15*mm)
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=18, alignment=1, spaceAfter=10)
    subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'], fontSize=12, alignment=1, textColor=colors.grey)
    normal_style = ParagraphStyle('Normal', parent=styles['Normal'], fontSize=11)
    bold_style = ParagraphStyle('Bold', parent=styles['Normal'], fontSize=11, fontName='Helvetica-Bold')
    
    elements = []
    
    # Header
    elements.append(Paragraph("ST ENERGY COMMISSION", title_style))
    elements.append(Paragraph("EXAMINATION HALL TICKET", subtitle_style))
    elements.append(Spacer(1, 10*mm))
    
    # Generate QR code
    qr_data = f"HT:{student.get('hall_ticket_number')}|ID:{student.get('student_id')}|DOC:{student.get('docket_number')}"
    qr = qrcode.QRCode(version=1, box_size=4, border=2)
    qr.add_data(qr_data)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)
    
    # Hall ticket details
    data = [
        ["Hall Ticket No:", student.get("hall_ticket_number", "N/A")],
        ["Student ID:", student.get("student_id", "N/A")],
        ["Student Name:", student.get("name", "N/A")],
        ["IC/Passport:", student.get("ic", "N/A")],
        ["Email:", student.get("email", "N/A")],
        ["Institution:", institution.get("name", "N/A")],
        ["Exam Centre:", student.get("exam_centre", "N/A")],
        ["Exam Date:", student.get("exam_date", "N/A")],
        ["Exam Time:", student.get("exam_time", "N/A")],
        ["Exam Type:", exam_type.get("name") if exam_type else "N/A"],
        ["Docket Number:", student.get("docket_number", "N/A")],
    ]
    
    table = Table(data, colWidths=[50*mm, 110*mm])
    table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ('BACKGROUND', (0, 0), (0, -1), colors.Color(0.95, 0.95, 0.95)),
    ]))
    
    elements.append(table)
    elements.append(Spacer(1, 10*mm))
    
    # QR Code
    qr_image = Image(qr_buffer, width=40*mm, height=40*mm)
    elements.append(qr_image)
    elements.append(Paragraph("Scan for verification", subtitle_style))
    
    # Instructions
    elements.append(Spacer(1, 10*mm))
    elements.append(Paragraph("<b>Important Instructions:</b>", bold_style))
    elements.append(Spacer(1, 3*mm))
    instructions = [
        "1. Arrive at least 30 minutes before the exam time.",
        "2. Bring this hall ticket and valid ID (IC/Passport).",
        "3. Electronic devices are not permitted in the exam hall.",
        "4. Follow all instructions from the invigilator.",
        "5. This hall ticket is valid only for the specified date and session."
    ]
    for inst in instructions:
        elements.append(Paragraph(inst, normal_style))
        elements.append(Spacer(1, 2*mm))
    
    doc.build(elements)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=hall_ticket_{student.get('student_id', student_id)}.pdf"
        }
    )


# ============ STUDENT PORTAL - VIEW EXAM DETAILS ============

@api_router.get("/student/exam-details")
async def get_student_exam_details(
    current_user: Dict = Depends(require_role(["candidate"]))
):
    """Get exam details for a student (from institution batch)"""
    user_id = current_user.get("sub")
    email = current_user.get("email")
    
    # Find student in batch_students by email or user_id
    student = await db.batch_students.find_one(
        {"$or": [{"email": email}, {"user_id": user_id}]},
        {"_id": 0}
    )
    
    if not student:
        return {
            "has_booking": False,
            "message": "No exam booking found for your account"
        }
    
    # Get batch and institution details
    batch = await db.student_batches.find_one({"id": student.get("batch_id")}, {"_id": 0})
    institution = await db.institutions.find_one({"id": batch.get("institution_id") if batch else None}, {"_id": 0})
    exam_type = await db.exam_types.find_one({"id": batch.get("exam_type_id") if batch else None}, {"_id": 0})
    
    return {
        "has_booking": bool(student.get("hall_ticket_number")),
        "student_id": student.get("student_id"),
        "student_name": student.get("name"),
        "institution_name": institution.get("name") if institution else "N/A",
        "exam_centre": student.get("exam_centre"),
        "exam_date": student.get("exam_date"),
        "exam_time": student.get("exam_time"),
        "exam_type": exam_type.get("name") if exam_type else "N/A",
        "hall_ticket_number": student.get("hall_ticket_number"),
        "docket_number": student.get("docket_number"),
        "status": {
            "payment_completed": batch.get("payment_status") == "completed" if batch else False,
            "session_booked": bool(student.get("exam_session_id")),
            "hall_ticket_generated": bool(student.get("hall_ticket_number"))
        }
    }


@api_router.get("/student/hall-ticket/download")
async def download_student_hall_ticket(
    current_user: Dict = Depends(require_role(["candidate"]))
):
    """Download hall ticket for logged-in student"""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    import qrcode
    from io import BytesIO
    
    user_id = current_user.get("sub")
    email = current_user.get("email")
    
    student = await db.batch_students.find_one(
        {"$or": [{"email": email}, {"user_id": user_id}]},
        {"_id": 0}
    )
    
    if not student:
        raise HTTPException(status_code=404, detail="No exam booking found for your account")
    
    if not student.get("hall_ticket_number"):
        raise HTTPException(status_code=400, detail="Hall ticket not yet generated. Please wait for session booking.")
    
    batch = await db.student_batches.find_one({"id": student.get("batch_id")}, {"_id": 0})
    institution = await db.institutions.find_one({"id": batch.get("institution_id") if batch else None}, {"_id": 0})
    exam_type = await db.exam_types.find_one({"id": batch.get("exam_type_id") if batch else None}, {"_id": 0})
    
    # Generate PDF (same logic as individual download)
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=20*mm, bottomMargin=20*mm, leftMargin=15*mm, rightMargin=15*mm)
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=18, alignment=1, spaceAfter=10)
    subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'], fontSize=12, alignment=1, textColor=colors.grey)
    normal_style = ParagraphStyle('Normal', parent=styles['Normal'], fontSize=11)
    bold_style = ParagraphStyle('Bold', parent=styles['Normal'], fontSize=11, fontName='Helvetica-Bold')
    
    elements = []
    
    elements.append(Paragraph("ST ENERGY COMMISSION", title_style))
    elements.append(Paragraph("EXAMINATION HALL TICKET", subtitle_style))
    elements.append(Spacer(1, 10*mm))
    
    # QR code
    qr_data = f"HT:{student.get('hall_ticket_number')}|ID:{student.get('student_id')}|DOC:{student.get('docket_number')}"
    qr = qrcode.QRCode(version=1, box_size=4, border=2)
    qr.add_data(qr_data)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")
    qr_buffer = BytesIO()
    qr_img.save(qr_buffer, format='PNG')
    qr_buffer.seek(0)
    
    data = [
        ["Hall Ticket No:", student.get("hall_ticket_number", "N/A")],
        ["Student ID:", student.get("student_id", "N/A")],
        ["Student Name:", student.get("name", "N/A")],
        ["IC/Passport:", student.get("ic", "N/A")],
        ["Email:", student.get("email", "N/A")],
        ["Institution:", institution.get("name") if institution else "N/A"],
        ["Exam Centre:", student.get("exam_centre", "N/A")],
        ["Exam Date:", student.get("exam_date", "N/A")],
        ["Exam Time:", student.get("exam_time", "N/A")],
        ["Exam Type:", exam_type.get("name") if exam_type else "N/A"],
        ["Docket Number:", student.get("docket_number", "N/A")],
    ]
    
    table = Table(data, colWidths=[50*mm, 110*mm])
    table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ('BACKGROUND', (0, 0), (0, -1), colors.Color(0.95, 0.95, 0.95)),
    ]))
    
    elements.append(table)
    elements.append(Spacer(1, 10*mm))
    elements.append(Image(qr_buffer, width=40*mm, height=40*mm))
    elements.append(Paragraph("Scan for verification", subtitle_style))
    
    elements.append(Spacer(1, 10*mm))
    elements.append(Paragraph("<b>Important Instructions:</b>", bold_style))
    instructions = [
        "1. Arrive at least 30 minutes before the exam time.",
        "2. Bring this hall ticket and valid ID (IC/Passport).",
        "3. Electronic devices are not permitted.",
        "4. Follow all invigilator instructions."
    ]
    for inst in instructions:
        elements.append(Paragraph(inst, normal_style))
    
    doc.build(elements)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=hall_ticket_{student.get('student_id')}.pdf"}
    )


# ============ PHASE 10: ENFORCEMENT & APPEALS ============

class EnforcementCreate(BaseModel):
    entity_type: str  # candidate, institution
    entity_id: str
    action_type: str  # suspension, cancellation, warning
    reason: str
    effective_date: str  # ISO date string
    end_date: Optional[str] = None  # For suspensions


@api_router.get("/staff/enforcements")
async def list_enforcements(
    entity_type: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """List all enforcement actions"""
    query = {}
    if entity_type:
        query["entity_type"] = entity_type
    if status:
        query["status"] = status
    
    total = await db.enforcements.count_documents(query)
    enforcements = await db.enforcements.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Enrich with entity details
    for e in enforcements:
        if e["entity_type"] == "candidate":
            candidate = await db.candidates.find_one({"id": e["entity_id"]}, {"_id": 0, "user_id": 1})
            if candidate:
                user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
                if user:
                    e["entity_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()
                    e["entity_email"] = user.get("email")
        elif e["entity_type"] == "institution":
            institution = await db.institutions.find_one({"id": e["entity_id"]}, {"_id": 0, "name": 1, "contact_email": 1})
            if institution:
                e["entity_name"] = institution.get("name")
                e["entity_email"] = institution.get("contact_email")
    
    return {"enforcements": enforcements, "total": total}


@api_router.post("/staff/enforcements")
async def create_enforcement(
    data: EnforcementCreate,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Create an enforcement action (suspend/cancel/warn)"""
    user_id = current_user.get("sub")
    
    valid_actions = ["suspension", "cancellation", "warning"]
    if data.action_type not in valid_actions:
        raise HTTPException(status_code=400, detail=f"Invalid action type. Must be one of: {valid_actions}")
    
    valid_entities = ["candidate", "institution"]
    if data.entity_type not in valid_entities:
        raise HTTPException(status_code=400, detail=f"Invalid entity type. Must be one of: {valid_entities}")
    
    # Verify entity exists
    if data.entity_type == "candidate":
        # First try to find by application_id (entity_id could be an application ID)
        application = await db.written_exam_applications.find_one({"id": data.entity_id}, {"_id": 0})
        if application:
            # Found application, get the candidate
            entity = await db.candidates.find_one({"id": application["candidate_id"]}, {"_id": 0})
            if not entity:
                raise HTTPException(status_code=404, detail="Candidate associated with this application not found")
            candidate_id = application["candidate_id"]
        else:
            # Try direct candidate ID lookup
            entity = await db.candidates.find_one({"id": data.entity_id}, {"_id": 0})
            if not entity:
                # Try by user_id as fallback
                entity = await db.candidates.find_one({"user_id": data.entity_id}, {"_id": 0})
                if not entity:
                    raise HTTPException(status_code=404, detail="No candidate or application found with this ID. Please provide a valid Application ID or Candidate ID.")
            candidate_id = entity["id"]
        
        # Use the resolved candidate_id for enforcement
        enforcement_entity_id = candidate_id
        
        # Suspend the candidate
        if data.action_type in ["suspension", "cancellation"]:
            await db.candidates.update_one(
                {"id": candidate_id},
                {"$set": {"is_suspended": True, "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
            
            # Suspend any active certificates
            await db.certificates.update_many(
                {"candidate_id": candidate_id, "status": "active"},
                {"$set": {"status": "suspended", "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
        
        # Notify candidate
        await create_notification(
            user_id=entity["user_id"],
            subject=f"Enforcement Action: {data.action_type.title()}",
            message=f"An enforcement action ({data.action_type}) has been issued against your account. Reason: {data.reason}",
            notification_type="in_app"
        )
        
    elif data.entity_type == "institution":
        # Try to find institution by institution_id (human-readable ID like INST-001)
        entity = await db.institutions.find_one({"institution_id": data.entity_id}, {"_id": 0})
        if not entity:
            # Try by internal id
            entity = await db.institutions.find_one({"id": data.entity_id}, {"_id": 0})
            if not entity:
                raise HTTPException(status_code=404, detail="Institution not found. Please provide a valid Institution ID (e.g., INST-001).")
        
        enforcement_entity_id = entity["id"]
        
        # Update institution status
        if data.action_type in ["suspension", "cancellation"]:
            new_status = "suspended" if data.action_type == "suspension" else "revoked"
            await db.institutions.update_one(
                {"id": entity["id"]},
                {"$set": {
                    "is_active": False,
                    "accreditation_status": new_status,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
        
        # Notify institution admin
        if entity.get("user_id"):
            await create_notification(
                user_id=entity["user_id"],
                subject=f"Enforcement Action: {data.action_type.title()}",
                message=f"An enforcement action ({data.action_type}) has been issued against your institution. Reason: {data.reason}",
                notification_type="in_app"
            )
    
    # Create enforcement record
    enforcement_id = generate_uuid()
    enforcement = {
        "id": enforcement_id,
        "entity_type": data.entity_type,
        "entity_id": enforcement_entity_id,
        "original_input_id": data.entity_id,  # Store original input for reference
        "action_type": data.action_type,
        "reason": data.reason,
        "evidence_docs": [],
        "action_date": datetime.now(timezone.utc).isoformat(),
        "actioned_by": user_id,
        "effective_date": data.effective_date,
        "end_date": data.end_date,
        "status": "active",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.enforcements.insert_one(enforcement)
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="enforcement",
        entity_type="enforcement",
        entity_id=enforcement_id,
        new_value={"action_type": data.action_type, "entity_type": data.entity_type, "entity_id": data.entity_id},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Created enforcement action: {data.action_type} on {data.entity_type}"
    )
    
    return {"id": enforcement_id, "message": f"Enforcement action ({data.action_type}) created successfully"}


@api_router.put("/staff/enforcements/{enforcement_id}/lift")
async def lift_enforcement(
    enforcement_id: str,
    notes: Optional[str] = None,
    request: Request = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Lift an active enforcement (reinstate)"""
    user_id = current_user.get("sub")
    
    enforcement = await db.enforcements.find_one({"id": enforcement_id}, {"_id": 0})
    if not enforcement:
        raise HTTPException(status_code=404, detail="Enforcement not found")
    
    if enforcement["status"] != "active":
        raise HTTPException(status_code=400, detail="Enforcement is not active")
    
    # Update enforcement
    await db.enforcements.update_one(
        {"id": enforcement_id},
        {"$set": {
            "status": "lifted",
            "lifted_by": user_id,
            "lifted_at": datetime.now(timezone.utc).isoformat(),
            "lift_notes": notes,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Reinstate entity
    if enforcement["entity_type"] == "candidate":
        await db.candidates.update_one(
            {"id": enforcement["entity_id"]},
            {"$set": {"is_suspended": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        # Reinstate certificates
        await db.certificates.update_many(
            {"candidate_id": enforcement["entity_id"], "status": "suspended"},
            {"$set": {"status": "active", "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        candidate = await db.candidates.find_one({"id": enforcement["entity_id"]}, {"_id": 0})
        if candidate:
            await create_notification(
                user_id=candidate["user_id"],
                subject="Enforcement Lifted",
                message="The enforcement action on your account has been lifted. Your access has been restored.",
                notification_type="in_app"
            )
        
    elif enforcement["entity_type"] == "institution":
        await db.institutions.update_one(
            {"id": enforcement["entity_id"]},
            {"$set": {
                "is_active": True,
                "accreditation_status": "approved",
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        institution = await db.institutions.find_one({"id": enforcement["entity_id"]}, {"_id": 0})
        if institution and institution.get("user_id"):
            await create_notification(
                user_id=institution["user_id"],
                subject="Enforcement Lifted",
                message="The enforcement action on your institution has been lifted. Your access has been restored.",
                notification_type="in_app"
            )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="enforcement",
        entity_type="enforcement",
        entity_id=enforcement_id,
        old_value={"status": "active"},
        new_value={"status": "lifted"},
        ip_address=get_client_ip(request) if request else None,
        user_agent=get_user_agent(request) if request else None,
        description=f"Lifted enforcement action"
    )
    
    return {"message": "Enforcement lifted successfully"}


# ============ APPEALS ============

class AppealCreate(BaseModel):
    enforcement_id: str
    reason: str


@api_router.get("/candidate/appeals")
async def list_candidate_appeals(
    current_user: Dict = Depends(get_current_user)
):
    """List appeals for current candidate"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    appeals = await db.appeals.find(
        {"appellant_id": candidate["id"], "appellant_type": "candidate"},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    
    # Enrich with enforcement details
    for appeal in appeals:
        enforcement = await db.enforcements.find_one({"id": appeal["enforcement_id"]}, {"_id": 0})
        if enforcement:
            appeal["enforcement"] = enforcement
    
    return {"appeals": appeals}


@api_router.post("/candidate/appeals")
async def create_candidate_appeal(
    data: AppealCreate,
    request: Request,
    current_user: Dict = Depends(get_current_user)
):
    """Candidate submits an appeal against enforcement"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    # Verify enforcement exists and is against this candidate
    enforcement = await db.enforcements.find_one(
        {"id": data.enforcement_id, "entity_id": candidate["id"], "entity_type": "candidate"},
        {"_id": 0}
    )
    if not enforcement:
        raise HTTPException(status_code=404, detail="Enforcement not found or not applicable to you")
    
    if enforcement["status"] != "active":
        raise HTTPException(status_code=400, detail="Can only appeal active enforcements")
    
    # Check for existing pending appeal
    existing_appeal = await db.appeals.find_one({
        "enforcement_id": data.enforcement_id,
        "status": {"$in": ["submitted", "under_review"]}
    })
    if existing_appeal:
        raise HTTPException(status_code=400, detail="You already have a pending appeal for this enforcement")
    
    # Create appeal
    appeal_id = generate_uuid()
    appeal = {
        "id": appeal_id,
        "enforcement_id": data.enforcement_id,
        "appellant_id": candidate["id"],
        "appellant_type": "candidate",
        "reason": data.reason,
        "supporting_docs": [],
        "status": "submitted",
        "reviewed_by": None,
        "review_date": None,
        "decision": None,
        "decision_notes": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.appeals.insert_one(appeal)
    
    # Update enforcement status to appealed
    await db.enforcements.update_one(
        {"id": data.enforcement_id},
        {"$set": {"status": "appealed", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Notify staff
    await notify_users_by_role(
        role_types=["super_admin", "st_staff"],
        subject="New Appeal Submitted",
        message=f"A new appeal has been submitted for enforcement action. Please review."
    )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="appeals",
        entity_type="appeal",
        entity_id=appeal_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Candidate submitted appeal for enforcement {data.enforcement_id}"
    )
    
    return {"id": appeal_id, "message": "Appeal submitted successfully"}


@api_router.get("/staff/appeals")
async def list_appeals(
    status: Optional[str] = None,
    appellant_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """List all appeals for staff review"""
    query = {}
    if status:
        query["status"] = status
    if appellant_type:
        query["appellant_type"] = appellant_type
    
    total = await db.appeals.count_documents(query)
    appeals = await db.appeals.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Enrich with appellant and enforcement details
    for appeal in appeals:
        enforcement = await db.enforcements.find_one({"id": appeal["enforcement_id"]}, {"_id": 0})
        if enforcement:
            appeal["enforcement"] = enforcement
        
        if appeal["appellant_type"] == "candidate":
            candidate = await db.candidates.find_one({"id": appeal["appellant_id"]}, {"_id": 0})
            if candidate:
                user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
                if user:
                    appeal["appellant_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()
                    appeal["appellant_email"] = user.get("email")
        elif appeal["appellant_type"] == "institution":
            institution = await db.institutions.find_one({"id": appeal["appellant_id"]}, {"_id": 0})
            if institution:
                appeal["appellant_name"] = institution.get("name")
                appeal["appellant_email"] = institution.get("contact_email")
    
    return {"appeals": appeals, "total": total}


class AppealDecision(BaseModel):
    decision: str  # approved, rejected
    decision_notes: Optional[str] = None


@api_router.put("/staff/appeals/{appeal_id}/decide")
async def decide_appeal(
    appeal_id: str,
    data: AppealDecision,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Staff decides on an appeal"""
    user_id = current_user.get("sub")
    
    if data.decision not in ["approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Decision must be 'approved' or 'rejected'")
    
    appeal = await db.appeals.find_one({"id": appeal_id}, {"_id": 0})
    if not appeal:
        raise HTTPException(status_code=404, detail="Appeal not found")
    
    if appeal["status"] not in ["submitted", "under_review"]:
        raise HTTPException(status_code=400, detail="Appeal has already been decided")
    
    # Update appeal
    await db.appeals.update_one(
        {"id": appeal_id},
        {"$set": {
            "status": data.decision,
            "reviewed_by": user_id,
            "review_date": datetime.now(timezone.utc).isoformat(),
            "decision": data.decision,
            "decision_notes": data.decision_notes,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Get enforcement
    enforcement = await db.enforcements.find_one({"id": appeal["enforcement_id"]}, {"_id": 0})
    
    if data.decision == "approved" and enforcement:
        # Lift the enforcement
        await db.enforcements.update_one(
            {"id": appeal["enforcement_id"]},
            {"$set": {
                "status": "lifted",
                "lifted_by": user_id,
                "lifted_at": datetime.now(timezone.utc).isoformat(),
                "lift_notes": f"Appeal approved: {data.decision_notes or 'No notes'}",
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Reinstate entity
        if enforcement["entity_type"] == "candidate":
            await db.candidates.update_one(
                {"id": enforcement["entity_id"]},
                {"$set": {"is_suspended": False, "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
            
            await db.certificates.update_many(
                {"candidate_id": enforcement["entity_id"], "status": "suspended"},
                {"$set": {"status": "active", "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
            
            candidate = await db.candidates.find_one({"id": enforcement["entity_id"]}, {"_id": 0})
            if candidate:
                await create_notification(
                    user_id=candidate["user_id"],
                    subject="Appeal Approved",
                    message="Your appeal has been approved. The enforcement action has been lifted and your access is restored.",
                    notification_type="in_app"
                )
                
        elif enforcement["entity_type"] == "institution":
            await db.institutions.update_one(
                {"id": enforcement["entity_id"]},
                {"$set": {
                    "is_active": True,
                    "accreditation_status": "approved",
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            
            institution = await db.institutions.find_one({"id": enforcement["entity_id"]}, {"_id": 0})
            if institution and institution.get("user_id"):
                await create_notification(
                    user_id=institution["user_id"],
                    subject="Appeal Approved",
                    message="Your institution's appeal has been approved. The enforcement action has been lifted.",
                    notification_type="in_app"
                )
    else:
        # Rejected - enforcement stays active
        await db.enforcements.update_one(
            {"id": appeal["enforcement_id"]},
            {"$set": {"status": "active", "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        # Notify appellant
        if appeal["appellant_type"] == "candidate":
            candidate = await db.candidates.find_one({"id": appeal["appellant_id"]}, {"_id": 0})
            if candidate:
                await create_notification(
                    user_id=candidate["user_id"],
                    subject="Appeal Decision",
                    message=f"Your appeal has been {data.decision}. {data.decision_notes or ''}",
                    notification_type="in_app"
                )
        elif appeal["appellant_type"] == "institution":
            institution = await db.institutions.find_one({"id": appeal["appellant_id"]}, {"_id": 0})
            if institution and institution.get("user_id"):
                await create_notification(
                    user_id=institution["user_id"],
                    subject="Appeal Decision",
                    message=f"Your institution's appeal has been {data.decision}. {data.decision_notes or ''}",
                    notification_type="in_app"
                )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="UPDATE",
        module="appeals",
        entity_type="appeal",
        entity_id=appeal_id,
        old_value={"status": appeal["status"]},
        new_value={"status": data.decision, "decision_notes": data.decision_notes},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Staff decided appeal: {data.decision}"
    )
    
    return {"message": f"Appeal {data.decision} successfully"}


# ============ CANDIDATE ENFORCEMENTS ============

@api_router.get("/candidate/enforcements")
async def list_candidate_enforcements(
    current_user: Dict = Depends(get_current_user)
):
    """List enforcements against current candidate"""
    user_id = current_user.get("sub")
    
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    enforcements = await db.enforcements.find(
        {"entity_id": candidate["id"], "entity_type": "candidate"},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    
    return {"enforcements": enforcements}


# ============ P06: AUDIT MANAGEMENT ============

# Default checklist templates
DEFAULT_CHECKLIST_SECTIONS = [
    {
        "section": "Facilities & Safety",
        "items": [
            {"id": "f1", "question": "Training rooms meet minimum space requirements", "category": "facilities"},
            {"id": "f2", "question": "Adequate ventilation and lighting", "category": "facilities"},
            {"id": "f3", "question": "Fire safety equipment available and maintained", "category": "safety"},
            {"id": "f4", "question": "Emergency exits clearly marked", "category": "safety"},
            {"id": "f5", "question": "First aid kit available and stocked", "category": "safety"}
        ]
    },
    {
        "section": "Trainer Qualification",
        "items": [
            {"id": "t1", "question": "All trainers have valid competency certificates", "category": "qualification"},
            {"id": "t2", "question": "Trainers have relevant work experience (min 3 years)", "category": "experience"},
            {"id": "t3", "question": "Training-to-trainer ratio meets standards", "category": "ratio"},
            {"id": "t4", "question": "Trainers maintain continuing professional development", "category": "cpd"}
        ]
    },
    {
        "section": "Equipment Availability",
        "items": [
            {"id": "e1", "question": "All required training equipment available", "category": "equipment"},
            {"id": "e2", "question": "Equipment calibrated and certified", "category": "calibration"},
            {"id": "e3", "question": "Safety equipment for practical sessions", "category": "safety"},
            {"id": "e4", "question": "Equipment maintenance records up to date", "category": "maintenance"}
        ]
    },
    {
        "section": "Record Keeping",
        "items": [
            {"id": "r1", "question": "Student attendance records maintained", "category": "attendance"},
            {"id": "r2", "question": "Assessment records properly documented", "category": "assessment"},
            {"id": "r3", "question": "Training materials version controlled", "category": "materials"},
            {"id": "r4", "question": "Complaint handling records maintained", "category": "complaints"}
        ]
    }
]


class AuditScheduleCreate(BaseModel):
    institution_id: str
    auditor_id: str
    audit_type: str = "routine"  # routine, follow_up, special
    scheduled_date: str  # ISO date
    notes: Optional[str] = None


class ChecklistItemResponse(BaseModel):
    item_id: str
    response: str  # yes, no, na
    remarks: Optional[str] = None
    evidence_url: Optional[str] = None


class AuditReportSubmit(BaseModel):
    checklist_responses: List[ChecklistItemResponse]
    overall_remarks: Optional[str] = None
    recommendations: Optional[str] = None


class CARCreate(BaseModel):
    non_compliance_description: str
    severity: str = "medium"  # low, medium, high, critical
    due_days: int = 30


class CARDecision(BaseModel):
    decision: str  # approved, rejected
    notes: Optional[str] = None


@api_router.get("/staff/audits")
async def list_audits(
    status: Optional[str] = None,
    institution_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """List all audit schedules"""
    query = {}
    if status:
        query["status"] = status
    if institution_id:
        query["institution_id"] = institution_id
    
    total = await db.audit_schedules.count_documents(query)
    audits = await db.audit_schedules.find(query, {"_id": 0}).sort("scheduled_date", -1).skip(skip).limit(limit).to_list(limit)
    
    # Enrich with institution and auditor names
    for audit in audits:
        institution = await db.institutions.find_one({"id": audit["institution_id"]}, {"_id": 0, "name": 1})
        audit["institution_name"] = institution.get("name") if institution else "N/A"
        
        auditor = await db.auditors.find_one({"id": audit["auditor_id"]}, {"_id": 0, "user_id": 1})
        if auditor:
            user = await db.users.find_one({"id": auditor["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1})
            audit["auditor_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() if user else "N/A"
        else:
            audit["auditor_name"] = "N/A"
    
    return {"audits": audits, "total": total}


@api_router.post("/staff/audits")
async def create_audit_schedule(
    data: AuditScheduleCreate,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Create a new audit schedule"""
    user_id = current_user.get("sub")
    
    # Verify institution exists and is active (ready for audit)
    institution = await db.institutions.find_one({"id": data.institution_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    if institution.get("accreditation_status") not in ["active", "under_review"]:
        raise HTTPException(status_code=400, detail="Institution must be active to schedule an audit")
    
    # Verify auditor exists
    auditor = await db.auditors.find_one({"id": data.auditor_id}, {"_id": 0})
    if not auditor:
        raise HTTPException(status_code=404, detail="Auditor not found")
    
    # Get auditor details for notification
    auditor_user = await db.users.find_one({"id": auditor.get("user_id")}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1, "phone": 1})
    auditor_name = f"{auditor_user.get('first_name', '')} {auditor_user.get('last_name', '')}".strip() if auditor_user else "Assigned Auditor"
    auditor_contact = auditor_user.get("email") if auditor_user else ""
    
    audit_id = generate_uuid()
    audit = {
        "id": audit_id,
        "institution_id": data.institution_id,
        "auditor_id": data.auditor_id,
        "audit_type": data.audit_type,
        "scheduled_date": data.scheduled_date,
        "checklist_template": DEFAULT_CHECKLIST_SECTIONS,
        "status": "scheduled",
        "notes": data.notes,
        "created_by": user_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.audit_schedules.insert_one(audit)
    
    # Update institution status to under_review
    await db.institutions.update_one(
        {"id": data.institution_id},
        {"$set": {
            "accreditation_status": "under_review",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Send comprehensive notification to institution via email and portal
    await send_institution_notification(
        institution_id=data.institution_id,
        subject="Audit Scheduled - Action Required",
        message=f"""Dear Institution Administrator,

An accreditation audit has been scheduled for {institution['name']}.

AUDIT DETAILS:
- Date: {data.scheduled_date}
- Type: {data.audit_type.replace('_', ' ').title()} Audit
- Auditor: {auditor_name}
- Contact: {auditor_contact}

PREPARATION REQUIREMENTS:
Please ensure the following are ready for inspection:
- Safety documentation and compliance records
- Staff training certificates
- Equipment maintenance logs
- Previous audit reports (if any)

{f'Additional Notes: {data.notes}' if data.notes else ''}

Please log in to your portal to view full audit details and checklist areas.

ST Energy Commission
Gas Safety Division""",
        event_type="audit_scheduled",
        reference_type="audit_schedule",
        reference_id=audit_id,
        send_email=True
    )
    
    # Notify auditor
    if auditor.get("user_id"):
        await create_notification(
            user_id=auditor["user_id"],
            subject="New Audit Assignment",
            message=f"You have been assigned to audit {institution['name']} on {data.scheduled_date}. Type: {data.audit_type.replace('_', ' ').title()}",
            notification_type="in_app",
            event_type="audit_assignment",
            reference_type="audit_schedule",
            reference_id=audit_id
        )
    
    # Log audit trail
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="audits",
        entity_type="audit_schedule",
        entity_id=audit_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Created audit schedule for institution {institution['name']}"
    )
    
    return {"id": audit_id, "message": "Audit scheduled successfully"}


@api_router.get("/staff/audits/{audit_id}")
async def get_audit_details(
    audit_id: str,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get audit schedule details"""
    audit = await db.audit_schedules.find_one({"id": audit_id}, {"_id": 0})
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
    
    # Enrich
    institution = await db.institutions.find_one({"id": audit["institution_id"]}, {"_id": 0})
    audit["institution"] = institution
    
    auditor = await db.auditors.find_one({"id": audit["auditor_id"]}, {"_id": 0})
    if auditor:
        user = await db.users.find_one({"id": auditor["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
        audit["auditor"] = {"id": auditor["id"], "user": user}
    
    # Get report if exists
    report = await db.audit_reports.find_one({"audit_schedule_id": audit_id}, {"_id": 0})
    audit["report"] = report
    
    # Get CARs if report exists
    if report:
        cars = await db.corrective_action_requests.find({"audit_report_id": report["id"]}, {"_id": 0}).to_list(100)
        audit["cars"] = cars
    
    return audit


@api_router.put("/staff/audits/{audit_id}/reschedule")
async def reschedule_audit(
    audit_id: str,
    new_date: str,
    reason: Optional[str] = None,
    request: Request = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Reschedule an audit"""
    user_id = current_user.get("sub")
    
    audit = await db.audit_schedules.find_one({"id": audit_id}, {"_id": 0})
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
    
    if audit["status"] not in ["scheduled"]:
        raise HTTPException(status_code=400, detail="Cannot reschedule audit in current status")
    
    old_date = audit["scheduled_date"]
    await db.audit_schedules.update_one(
        {"id": audit_id},
        {"$set": {
            "scheduled_date": new_date,
            "reschedule_reason": reason,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Notify institution
    institution = await db.institutions.find_one({"id": audit["institution_id"]}, {"_id": 0})
    if institution and institution.get("user_id"):
        await create_notification(
            user_id=institution["user_id"],
            subject="Audit Rescheduled",
            message=f"Your audit has been rescheduled from {old_date} to {new_date}. {reason or ''}",
            notification_type="in_app"
        )
    
    # Notify auditor
    auditor = await db.auditors.find_one({"id": audit["auditor_id"]}, {"_id": 0})
    if auditor and auditor.get("user_id"):
        await create_notification(
            user_id=auditor["user_id"],
            subject="Audit Rescheduled",
            message=f"Audit for {institution['name'] if institution else 'Unknown'} rescheduled to {new_date}.",
            notification_type="in_app"
        )
    
    return {"message": "Audit rescheduled successfully"}


@api_router.put("/staff/audits/{audit_id}/cancel")
async def cancel_audit(
    audit_id: str,
    reason: str,
    request: Request = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Cancel an audit"""
    user_id = current_user.get("sub")
    
    audit = await db.audit_schedules.find_one({"id": audit_id}, {"_id": 0})
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
    
    if audit["status"] not in ["scheduled"]:
        raise HTTPException(status_code=400, detail="Cannot cancel audit in current status")
    
    await db.audit_schedules.update_one(
        {"id": audit_id},
        {"$set": {
            "status": "cancelled",
            "cancellation_reason": reason,
            "cancelled_by": user_id,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Notify parties
    institution = await db.institutions.find_one({"id": audit["institution_id"]}, {"_id": 0})
    if institution and institution.get("user_id"):
        await create_notification(
            user_id=institution["user_id"],
            subject="Audit Cancelled",
            message=f"Your scheduled audit has been cancelled. Reason: {reason}",
            notification_type="in_app"
        )
    
    return {"message": "Audit cancelled"}


@api_router.get("/staff/auditors")
async def list_auditors(
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """List all auditors for assignment"""
    auditors = await db.auditors.find({}, {"_id": 0}).to_list(100)
    
    for auditor in auditors:
        user = await db.users.find_one({"id": auditor["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
        auditor["user"] = user
    
    return {"auditors": auditors}


# ============ AUDITOR ENDPOINTS ============

@api_router.get("/auditor/audits")
async def list_auditor_audits(
    status: Optional[str] = None,
    current_user: Dict = Depends(require_role(["auditor"]))
):
    """List audits assigned to current auditor"""
    user_id = current_user.get("sub")
    
    auditor = await db.auditors.find_one({"user_id": user_id}, {"_id": 0})
    if not auditor:
        raise HTTPException(status_code=404, detail="Auditor profile not found")
    
    query = {"auditor_id": auditor["id"]}
    if status:
        query["status"] = status
    
    audits = await db.audit_schedules.find(query, {"_id": 0}).sort("scheduled_date", 1).to_list(100)
    
    # Enrich with institution names
    for audit in audits:
        institution = await db.institutions.find_one({"id": audit["institution_id"]}, {"_id": 0, "name": 1, "address": 1})
        audit["institution"] = institution
    
    return {"audits": audits}


@api_router.get("/auditor/audits/{audit_id}")
async def get_auditor_audit_details(
    audit_id: str,
    current_user: Dict = Depends(require_role(["auditor"]))
):
    """Get audit details for auditor"""
    user_id = current_user.get("sub")
    
    auditor = await db.auditors.find_one({"user_id": user_id}, {"_id": 0})
    if not auditor:
        raise HTTPException(status_code=404, detail="Auditor profile not found")
    
    audit = await db.audit_schedules.find_one(
        {"id": audit_id, "auditor_id": auditor["id"]},
        {"_id": 0}
    )
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
    
    # Enrich
    institution = await db.institutions.find_one({"id": audit["institution_id"]}, {"_id": 0})
    audit["institution"] = institution
    
    # Get existing report if any
    report = await db.audit_reports.find_one({"audit_schedule_id": audit_id}, {"_id": 0})
    audit["report"] = report
    
    return audit


@api_router.put("/auditor/audits/{audit_id}/start")
async def start_audit(
    audit_id: str,
    current_user: Dict = Depends(require_role(["auditor"]))
):
    """Start an audit (change status to in_progress)"""
    user_id = current_user.get("sub")
    
    auditor = await db.auditors.find_one({"user_id": user_id}, {"_id": 0})
    if not auditor:
        raise HTTPException(status_code=404, detail="Auditor profile not found")
    
    audit = await db.audit_schedules.find_one(
        {"id": audit_id, "auditor_id": auditor["id"]},
        {"_id": 0}
    )
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
    
    if audit["status"] != "scheduled":
        raise HTTPException(status_code=400, detail="Audit cannot be started in current status")
    
    await db.audit_schedules.update_one(
        {"id": audit_id},
        {"$set": {
            "status": "in_progress",
            "started_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"message": "Audit started"}


@api_router.post("/auditor/audits/{audit_id}/submit-report")
async def submit_audit_report(
    audit_id: str,
    data: AuditReportSubmit,
    request: Request,
    current_user: Dict = Depends(require_role(["auditor"]))
):
    """Submit audit report with checklist responses"""
    user_id = current_user.get("sub")
    
    auditor = await db.auditors.find_one({"user_id": user_id}, {"_id": 0})
    if not auditor:
        raise HTTPException(status_code=404, detail="Auditor profile not found")
    
    audit = await db.audit_schedules.find_one(
        {"id": audit_id, "auditor_id": auditor["id"]},
        {"_id": 0}
    )
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
    
    if audit["status"] not in ["in_progress", "scheduled"]:
        raise HTTPException(status_code=400, detail="Cannot submit report for this audit")
    
    # Check for existing report
    existing_report = await db.audit_reports.find_one({"audit_schedule_id": audit_id})
    if existing_report:
        raise HTTPException(status_code=400, detail="Report already submitted")
    
    # Calculate compliance score
    responses = {r.item_id: r for r in data.checklist_responses}
    total_items = 0
    compliant_items = 0
    non_compliant_items = []
    
    for section in audit.get("checklist_template", DEFAULT_CHECKLIST_SECTIONS):
        for item in section["items"]:
            response = responses.get(item["id"])
            if response and response.response != "na":
                total_items += 1
                if response.response == "yes":
                    compliant_items += 1
                else:
                    non_compliant_items.append({
                        "item_id": item["id"],
                        "question": item["question"],
                        "section": section["section"],
                        "remarks": response.remarks
                    })
    
    score = (compliant_items / total_items * 100) if total_items > 0 else 0
    compliance_status = "compliant" if score >= 80 else "partial" if score >= 50 else "non_compliant"
    
    # Create report
    report_id = generate_uuid()
    report = {
        "id": report_id,
        "audit_schedule_id": audit_id,
        "institution_id": audit["institution_id"],
        "auditor_id": auditor["id"],
        "checklist_responses": [r.dict() for r in data.checklist_responses],
        "findings": non_compliant_items,
        "overall_score": round(score, 2),
        "compliance_status": compliance_status,
        "recommendations": data.recommendations,
        "overall_remarks": data.overall_remarks,
        "status": "submitted",
        "submitted_at": datetime.now(timezone.utc).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.audit_reports.insert_one(report)
    
    # Update audit status
    await db.audit_schedules.update_one(
        {"id": audit_id},
        {"$set": {
            "status": "completed",
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Notify staff
    await notify_users_by_role(
        role_types=["super_admin", "st_staff"],
        subject="Audit Report Submitted",
        message=f"An audit report has been submitted for review. Compliance: {compliance_status}, Score: {round(score, 2)}%"
    )
    
    return {
        "report_id": report_id,
        "compliance_status": compliance_status,
        "score": round(score, 2),
        "non_compliant_count": len(non_compliant_items),
        "message": "Audit report submitted successfully"
    }


# ============ CAR (CORRECTIVE ACTION REQUEST) ============

@api_router.post("/staff/audits/{audit_id}/car")
async def create_car(
    audit_id: str,
    data: CARCreate,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Create a Corrective Action Request for non-compliance"""
    user_id = current_user.get("sub")
    
    # Get audit report
    report = await db.audit_reports.find_one({"audit_schedule_id": audit_id}, {"_id": 0})
    if not report:
        raise HTTPException(status_code=404, detail="Audit report not found")
    
    # Create CAR
    car_id = generate_uuid()
    due_date = datetime.now(timezone.utc) + timedelta(days=data.due_days)
    
    car = {
        "id": car_id,
        "audit_report_id": report["id"],
        "institution_id": report["institution_id"],
        "non_compliance_description": data.non_compliance_description,
        "severity": data.severity,
        "issue_date": datetime.now(timezone.utc).isoformat(),
        "due_date": due_date.isoformat(),
        "status": "open",
        "created_by": user_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.corrective_action_requests.insert_one(car)
    
    # Notify institution
    institution = await db.institutions.find_one({"id": report["institution_id"]}, {"_id": 0})
    if institution and institution.get("user_id"):
        await create_notification(
            user_id=institution["user_id"],
            subject="Corrective Action Required",
            message=f"A corrective action request has been issued. Severity: {data.severity}. Due: {due_date.strftime('%d %b %Y')}. Please respond with evidence.",
            notification_type="in_app"
        )
    
    return {"id": car_id, "message": "Corrective Action Request created"}


@api_router.get("/institution/cars")
async def list_institution_cars(
    status: Optional[str] = None,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """List CARs for the institution"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    query = {"institution_id": institution["id"]}
    if status:
        query["status"] = status
    
    cars = await db.corrective_action_requests.find(query, {"_id": 0}).sort("created_at", -1).to_list(100)
    
    return {"cars": cars}


@api_router.post("/institution/cars/{car_id}/evidence")
async def submit_car_evidence(
    car_id: str,
    description: str,
    file: UploadFile,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Submit evidence for a CAR"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    car = await db.corrective_action_requests.find_one(
        {"id": car_id, "institution_id": institution["id"]},
        {"_id": 0}
    )
    if not car:
        raise HTTPException(status_code=404, detail="CAR not found")
    
    if car["status"] not in ["open", "evidence_submitted"]:
        raise HTTPException(status_code=400, detail="Cannot submit evidence for this CAR")
    
    # Save file
    file_ext = file.filename.split('.')[-1] if '.' in file.filename else 'pdf'
    file_name = f"car_{car_id}_{generate_uuid()[:8]}.{file_ext}"
    file_path = UPLOAD_DIR / "car_evidence" / file_name
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)
    
    # Create evidence record
    evidence_id = generate_uuid()
    evidence = {
        "id": evidence_id,
        "car_id": car_id,
        "description": description,
        "document_url": f"/uploads/car_evidence/{file_name}",
        "submitted_by": user_id,
        "submitted_date": datetime.now(timezone.utc).isoformat(),
        "acknowledged_by": None,
        "acknowledged_date": None
    }
    await db.car_evidence.insert_one(evidence)
    
    # Update CAR status
    await db.corrective_action_requests.update_one(
        {"id": car_id},
        {"$set": {
            "status": "evidence_submitted",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Notify auditor
    report = await db.audit_reports.find_one({"id": car["audit_report_id"]}, {"_id": 0})
    if report:
        auditor = await db.auditors.find_one({"id": report["auditor_id"]}, {"_id": 0})
        if auditor and auditor.get("user_id"):
            await create_notification(
                user_id=auditor["user_id"],
                subject="CAR Evidence Submitted",
                message=f"Institution has submitted evidence for corrective action. Please review.",
                notification_type="in_app"
            )
    
    return {"evidence_id": evidence_id, "message": "Evidence submitted successfully"}


@api_router.get("/auditor/cars/{car_id}/evidence")
async def get_car_evidence(
    car_id: str,
    current_user: Dict = Depends(require_role(["auditor", "super_admin", "st_staff"]))
):
    """Get evidence for a CAR"""
    evidence_list = await db.car_evidence.find({"car_id": car_id}, {"_id": 0}).to_list(50)
    return {"evidence": evidence_list}


@api_router.put("/auditor/cars/{car_id}/acknowledge")
async def acknowledge_car_evidence(
    car_id: str,
    current_user: Dict = Depends(require_role(["auditor"]))
):
    """Auditor acknowledges CAR evidence"""
    user_id = current_user.get("sub")
    
    auditor = await db.auditors.find_one({"user_id": user_id}, {"_id": 0})
    if not auditor:
        raise HTTPException(status_code=404, detail="Auditor profile not found")
    
    car = await db.corrective_action_requests.find_one({"id": car_id}, {"_id": 0})
    if not car:
        raise HTTPException(status_code=404, detail="CAR not found")
    
    # Update all evidence as acknowledged
    await db.car_evidence.update_many(
        {"car_id": car_id, "acknowledged_by": None},
        {"$set": {
            "acknowledged_by": user_id,
            "acknowledged_date": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Update CAR status
    await db.corrective_action_requests.update_one(
        {"id": car_id},
        {"$set": {
            "status": "under_review",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"message": "Evidence acknowledged"}


@api_router.put("/staff/cars/{car_id}/decide")
async def decide_car(
    car_id: str,
    data: CARDecision,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Staff decision on CAR closure"""
    user_id = current_user.get("sub")
    
    car = await db.corrective_action_requests.find_one({"id": car_id}, {"_id": 0})
    if not car:
        raise HTTPException(status_code=404, detail="CAR not found")
    
    new_status = "closed" if data.decision == "approved" else "reopened"
    
    await db.corrective_action_requests.update_one(
        {"id": car_id},
        {"$set": {
            "status": new_status,
            "decision": data.decision,
            "decision_notes": data.notes,
            "decided_by": user_id,
            "decided_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Notify institution
    institution = await db.institutions.find_one({"id": car["institution_id"]}, {"_id": 0})
    if institution and institution.get("user_id"):
        msg = f"Your corrective action evidence has been {data.decision}."
        if data.decision == "rejected":
            msg += " Please submit additional evidence."
        await create_notification(
            user_id=institution["user_id"],
            subject=f"CAR Decision: {data.decision.title()}",
            message=msg,
            notification_type="in_app"
        )
    
    return {"message": f"CAR {data.decision}"}


@api_router.put("/staff/audits/{audit_id}/jk-decision")
async def record_jk_decision(
    audit_id: str,
    decision: str,
    notes: Optional[str] = None,
    request: Request = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Record JK (Jawatankuasa) decision on audit"""
    user_id = current_user.get("sub")
    
    report = await db.audit_reports.find_one({"audit_schedule_id": audit_id}, {"_id": 0})
    if not report:
        raise HTTPException(status_code=404, detail="Audit report not found")
    
    await db.audit_reports.update_one(
        {"audit_schedule_id": audit_id},
        {"$set": {
            "jk_decision": decision,
            "jk_decision_notes": notes,
            "jk_decision_date": datetime.now(timezone.utc).isoformat(),
            "jk_decided_by": user_id,
            "status": "jk_reviewed",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Notify institution
    institution = await db.institutions.find_one({"id": report["institution_id"]}, {"_id": 0})
    if institution and institution.get("user_id"):
        await create_notification(
            user_id=institution["user_id"],
            subject="Audit JK Decision",
            message=f"The JK has reviewed your audit. Decision: {decision}. {notes or ''}",
            notification_type="in_app"
        )
    
    return {"message": "JK decision recorded"}


# ============ INSTITUTION AUDITS VIEW ============

@api_router.get("/institution/audits")
async def list_institution_audits(
    status: Optional[str] = None,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """List audits for the institution"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    query = {"institution_id": institution["id"]}
    if status:
        query["status"] = status
    
    audits = await db.audit_schedules.find(query, {"_id": 0}).sort("scheduled_date", -1).to_list(100)
    
    # Enrich with auditor names, contact info, and reports
    for audit in audits:
        auditor = await db.auditors.find_one({"id": audit["auditor_id"]}, {"_id": 0})
        if auditor:
            user = await db.users.find_one({"id": auditor["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1, "phone": 1})
            if user:
                audit["auditor_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()
                audit["auditor_email"] = user.get("email")
                audit["auditor_phone"] = user.get("phone")
            else:
                audit["auditor_name"] = "N/A"
        
        report = await db.audit_reports.find_one({"audit_schedule_id": audit["id"]}, {"_id": 0, "overall_score": 1, "compliance_status": 1})
        audit["report"] = report
    
    return {"audits": audits}


# ============ INSTITUTION ENFORCEMENTS & APPEALS ============

@api_router.get("/institution/enforcements")
async def list_institution_enforcements(
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """List enforcements against current institution"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    enforcements = await db.enforcements.find(
        {"entity_id": institution["id"], "entity_type": "institution"},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    
    return {"enforcements": enforcements}


@api_router.get("/institution/appeals")
async def list_institution_appeals(
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """List appeals submitted by current institution"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    appeals = await db.appeals.find(
        {"appellant_id": institution["id"], "appellant_type": "institution"},
        {"_id": 0}
    ).sort("created_at", -1).to_list(50)
    
    # Enrich with enforcement details
    for appeal in appeals:
        enforcement = await db.enforcements.find_one({"id": appeal["enforcement_id"]}, {"_id": 0})
        if enforcement:
            appeal["enforcement"] = enforcement
    
    return {"appeals": appeals}


@api_router.post("/institution/appeals")
async def create_institution_appeal(
    data: AppealCreate,
    request: Request,
    current_user: Dict = Depends(require_role(["institution_admin"]))
):
    """Institution submits an appeal against enforcement"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found")
    
    # Verify enforcement exists and is against this institution
    enforcement = await db.enforcements.find_one(
        {"id": data.enforcement_id, "entity_id": institution["id"], "entity_type": "institution"},
        {"_id": 0}
    )
    if not enforcement:
        raise HTTPException(status_code=404, detail="Enforcement not found or not applicable to your institution")
    
    if enforcement["status"] != "active":
        raise HTTPException(status_code=400, detail="Can only appeal active enforcements")
    
    # Check for existing pending appeal
    existing_appeal = await db.appeals.find_one({
        "enforcement_id": data.enforcement_id,
        "status": {"$in": ["submitted", "under_review"]}
    })
    if existing_appeal:
        raise HTTPException(status_code=400, detail="An appeal is already pending for this enforcement")
    
    # Create appeal
    appeal_id = generate_uuid()
    appeal = {
        "id": appeal_id,
        "enforcement_id": data.enforcement_id,
        "appellant_id": institution["id"],
        "appellant_type": "institution",
        "reason": data.reason,
        "supporting_docs": [],
        "status": "submitted",
        "reviewed_by": None,
        "review_date": None,
        "decision": None,
        "decision_notes": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.appeals.insert_one(appeal)
    
    # Update enforcement status
    await db.enforcements.update_one(
        {"id": data.enforcement_id},
        {"$set": {"status": "appealed", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Notify staff
    await notify_users_by_role(
        role_types=["super_admin", "st_staff"],
        subject="New Institution Appeal",
        message=f"Institution '{institution['name']}' has submitted an appeal against an enforcement action. Please review."
    )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="CREATE",
        module="appeals",
        entity_type="appeal",
        entity_id=appeal_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"Institution submitted appeal for enforcement {data.enforcement_id}"
    )
    
    return {"id": appeal_id, "message": "Appeal submitted successfully"}


# ============ CHECKLIST TEMPLATE MANAGEMENT ============

@api_router.get("/staff/checklist-templates")
async def get_checklist_templates(
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get configurable checklist templates"""
    templates = await db.checklist_templates.find({}, {"_id": 0}).to_list(100)
    
    if not templates:
        # Return default template
        return {"templates": [{"id": "default", "name": "Default Audit Checklist", "sections": DEFAULT_CHECKLIST_SECTIONS}]}
    
    return {"templates": templates}


@api_router.post("/staff/checklist-templates")
async def create_checklist_template(
    name: str,
    sections: List[dict],
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Create a new checklist template"""
    user_id = current_user.get("sub")
    
    template_id = generate_uuid()
    template = {
        "id": template_id,
        "name": name,
        "sections": sections,
        "version": 1,
        "is_active": True,
        "created_by": user_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.checklist_templates.insert_one(template)
    
    return {"id": template_id, "message": "Template created successfully"}


# ============ SUPER ADMIN VISIBILITY & NOTIFICATION LOGS ============

@api_router.get("/admin/notification-logs")
async def get_all_notification_logs(
    event_type: Optional[str] = None,
    delivery_status: Optional[str] = None,
    limit: int = 100,
    current_user: Dict = Depends(require_role(["super_admin"]))
):
    """Get all notification logs for Super Admin review"""
    query = {}
    if event_type:
        query["event_type"] = event_type
    if delivery_status:
        query["delivery_status"] = delivery_status
    
    logs = await db.notification_logs.find(query, {"_id": 0}).sort("created_at", -1).to_list(limit)
    
    # Enrich with user info
    for log in logs:
        if log.get("user_id"):
            user = await db.users.find_one({"id": log["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
            if user:
                log["user_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip()
                log["user_email"] = user.get("email")
    
    # Get stats
    stats = {
        "total": await db.notification_logs.count_documents({}),
        "delivered": await db.notification_logs.count_documents({"delivery_status": "delivered"}),
        "sent": await db.notification_logs.count_documents({"delivery_status": "sent"}),
        "failed": await db.notification_logs.count_documents({"delivery_status": "failed"})
    }
    
    return {"logs": logs, "stats": stats}


@api_router.get("/admin/system-overview")
async def get_system_overview(
    current_user: Dict = Depends(require_role(["super_admin"]))
):
    """Get comprehensive system overview for Super Admin"""
    overview = {
        # Users
        "users": {
            "total": await db.users.count_documents({}),
            "active": await db.users.count_documents({"is_active": True}),
            "inactive": await db.users.count_documents({"is_active": False}),
            "verified": await db.users.count_documents({"is_verified": True})
        },
        
        # Candidates
        "candidates": {
            "total": await db.candidates.count_documents({}),
            "applications": await db.written_exam_applications.count_documents({})
        },
        
        # Institutions
        "institutions": {
            "total": await db.institutions.count_documents({}),
            "pending": await db.institutions.count_documents({"accreditation_status": "pending"}),
            "active": await db.institutions.count_documents({"accreditation_status": "active"}),
            "under_review": await db.institutions.count_documents({"accreditation_status": "under_review"}),
            "accredited": await db.institutions.count_documents({"accreditation_status": {"$in": ["approved", "accredited"]}}),
            "suspended": await db.institutions.count_documents({"accreditation_status": "suspended"})
        },
        
        # Audits
        "audits": {
            "scheduled": await db.audit_schedules.count_documents({"status": "scheduled"}),
            "in_progress": await db.audit_schedules.count_documents({"status": "in_progress"}),
            "completed": await db.audit_schedules.count_documents({"status": "completed"}),
            "total": await db.audit_schedules.count_documents({})
        },
        
        # Certificates
        "certificates": {
            "candidate_certs": await db.certificates.count_documents({}),
            "institution_certs": await db.institution_certificates.count_documents({}),
            "valid": await db.certificates.count_documents({"status": "valid"})
        },
        
        # FCC
        "fcc": {
            "total": await db.fcc_applications.count_documents({}),
            "in_progress": await db.fcc_applications.count_documents({"status": {"$nin": ["failed", "approved", "archived"]}}),
            "approved": await db.fcc_applications.count_documents({"status": "approved"}),
            "failed": await db.fcc_applications.count_documents({"status": "failed"})
        },
        
        # Notifications
        "notifications": {
            "total": await db.notifications.count_documents({}),
            "unread": await db.notifications.count_documents({"is_read": False}),
            "delivery_logs": await db.notification_logs.count_documents({})
        },
        
        # Enforcements & Appeals
        "enforcements": {
            "active": await db.enforcements.count_documents({"status": "active"}),
            "total": await db.enforcements.count_documents({})
        },
        "appeals": {
            "pending": await db.appeals.count_documents({"status": "pending"}),
            "total": await db.appeals.count_documents({})
        }
    }
    
    return {"overview": overview}


@api_router.get("/admin/users")
async def get_all_users_admin(
    role_type: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    current_user: Dict = Depends(require_role(["super_admin"]))
):
    """Get all users for Super Admin with secure details (no passwords)"""
    query = {}
    
    if status == "active":
        query["is_active"] = True
    elif status == "inactive":
        query["is_active"] = False
    
    if search:
        query["$or"] = [
            {"email": {"$regex": search, "$options": "i"}},
            {"first_name": {"$regex": search, "$options": "i"}},
            {"last_name": {"$regex": search, "$options": "i"}}
        ]
    
    # Exclude password_hash and mfa_secret
    users = await db.users.find(
        query, 
        {"_id": 0, "password_hash": 0, "mfa_secret": 0}
    ).sort("created_at", -1).to_list(limit)
    
    # Enrich with role info
    for user in users:
        roles = []
        if user.get("role_ids"):
            user_roles = await db.roles.find(
                {"id": {"$in": user["role_ids"]}},
                {"_id": 0, "role_name": 1, "role_type": 1}
            ).to_list(10)
            roles = user_roles
        user["roles"] = roles
        
        # Filter by role_type if specified
        if role_type:
            if not any(r.get("role_type") == role_type for r in roles):
                users.remove(user)
    
    if role_type:
        users = [u for u in users if any(r.get("role_type") == role_type for r in u.get("roles", []))]
    
    return {"users": users, "total": len(users)}


@api_router.get("/admin/all-applications")
async def get_all_applications_admin(
    application_type: Optional[str] = None,
    current_user: Dict = Depends(require_role(["super_admin"]))
):
    """Get all applications (normal and FCC) for Super Admin monitoring"""
    result = {
        "normal_applications": [],
        "fcc_applications": []
    }
    
    if not application_type or application_type == "normal":
        normal_apps = await db.written_exam_applications.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
        for app in normal_apps:
            candidate = await db.candidates.find_one({"id": app.get("candidate_id")}, {"_id": 0})
            if candidate:
                user = await db.users.find_one({"id": candidate.get("user_id")}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
                app["candidate_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() if user else "N/A"
                app["candidate_email"] = user.get("email") if user else "N/A"
        result["normal_applications"] = normal_apps
    
    if not application_type or application_type == "fcc":
        fcc_apps = await db.fcc_applications.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
        for app in fcc_apps:
            candidate = await db.candidates.find_one({"id": app.get("candidate_id")}, {"_id": 0})
            if candidate:
                user = await db.users.find_one({"id": candidate.get("user_id")}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
                app["candidate_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() if user else "N/A"
                app["candidate_email"] = user.get("email") if user else "N/A"
        result["fcc_applications"] = fcc_apps
    
    result["stats"] = {
        "normal_total": len(result["normal_applications"]),
        "fcc_total": len(result["fcc_applications"])
    }
    
    return result


# ============ FOREIGN COMPETENCY CONVERSION (FCC) ============

# FCC Configuration
FCC_CONFIG = {
    "cooling_off_days": 90,  # Days before reapplication is allowed
    "passing_threshold": 60,  # Overall passing percentage
    "exam_weight": 40,  # Weight of exam in final score
    "interview_weight": 40,  # Weight of interview in final score
    "document_weight": 20,  # Weight of document verification
    "failure_reasons": {
        "written_exam": {
            "below_passing": "Score below passing threshold",
            "incomplete": "Examination not completed",
            "misconduct": "Examination misconduct detected"
        },
        "interview": {
            "below_passing": "Interview score below passing threshold",
            "no_show": "Candidate did not attend the interview",
            "insufficient_experience": "Demonstrated insufficient practical experience",
            "communication_issues": "Unable to demonstrate competency in technical communication"
        },
        "final_evaluation": {
            "below_threshold": "Overall score below threshold for competency conversion",
            "document_issues": "Foreign qualification documents could not be verified",
            "experience_gap": "Experience does not meet minimum requirements",
            "regulatory_concerns": "Does not meet regulatory requirements for competency class"
        }
    }
}


def generate_fcc_number():
    """Generate unique FCC application number"""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"FCC-{timestamp}-{random_part}"


def calculate_record_hash(data: dict) -> str:
    """Calculate immutable hash for audit compliance"""
    import hashlib
    import json
    sorted_data = json.dumps(data, sort_keys=True)
    return hashlib.sha256(sorted_data.encode()).hexdigest()


async def send_fcc_failure_notifications(
    application: dict,
    candidate: dict,
    failure_stage: str,
    failure_reason: str,
    reapplication_date: str
):
    """Send failure notifications via email, portal, and optionally SMS"""
    notification_results = {
        "email_sent": False,
        "portal_sent": False,
        "sms_sent": False
    }
    
    user = await db.users.find_one({"id": candidate.get("user_id")}, {"_id": 0})
    if not user:
        return notification_results
    
    # Create portal notification
    portal_notification = {
        "id": generate_uuid(),
        "user_id": user["id"],
        "type": "fcc_failure",
        "subject": "Foreign Competency Conversion Application - Outcome",
        "message": f"""Dear {user.get('first_name', 'Candidate')},

We regret to inform you that your Foreign Competency Conversion application (Reference: {application['application_number']}) has been unsuccessful.

Stage of Outcome: {failure_stage.replace('_', ' ').title()}
Reason: {failure_reason}

If you believe this decision was made in error, you may submit an appeal within 30 days of this notification.

You may submit a new application after: {reapplication_date}

For guidance on reapplication or to file an appeal, please visit the applicant portal or contact our support team.

ST Energy Commission
Gas Safety Division""",
        "reference_type": "fcc_application",
        "reference_id": application["id"],
        "is_read": False,
        "priority": "high",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.notifications.insert_one(portal_notification)
    notification_results["portal_sent"] = True
    
    # Email notification (mocked)
    notification_results["email_sent"] = True
    
    return notification_results


# ============ FCC PUBLIC REGISTRATION ============

class FCCRegistrationRequest(BaseModel):
    """Complete FCC registration request with user info and qualification details"""
    # User account fields
    email: EmailStr
    password: str
    first_name: str
    last_name: str
    phone: Optional[str] = None
    ic_number: Optional[str] = None
    
    # Foreign qualification fields
    foreign_country: str
    foreign_qualification: str
    foreign_institution: str
    qualification_date: Optional[str] = None
    years_of_experience: int = 0
    target_competency_class: str


@api_router.post("/fcc/register")
async def fcc_public_registration(
    data: FCCRegistrationRequest,
    request: Request
):
    """
    Public FCC Registration endpoint - creates user account, candidate profile, and FCC application atomically.
    This is a separate flow from normal candidate registration.
    """
    # Check if email exists
    existing = await db.users.find_one({"email": data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered. Please login to submit your FCC application.")
    
    # Validate target competency class
    valid_classes = ["gas_engineer", "gas_engineer_supervisor", "gas_fitter_i", "gas_fitter_ii", "gas_fitter_iii"]
    if data.target_competency_class not in valid_classes:
        raise HTTPException(status_code=400, detail="Invalid target competency class")
    
    # Get or create candidate role
    candidate_role = await db.roles.find_one({"role_type": "candidate"})
    if not candidate_role:
        candidate_role = {
            "id": generate_uuid(),
            "role_name": "Candidate",
            "role_type": "candidate",
            "description": "Default role for examination candidates",
            "permissions": [
                {"module_name": "exams", "resource_type": "application", "can_create": True, "can_read": True, "can_update": True, "can_delete": False, "can_approve": False, "can_export": True},
                {"module_name": "certificates", "resource_type": "certificate", "can_create": False, "can_read": True, "can_update": False, "can_delete": False, "can_approve": False, "can_export": True},
                {"module_name": "profile", "resource_type": "user", "can_create": False, "can_read": True, "can_update": True, "can_delete": False, "can_approve": False, "can_export": False},
            ],
            "requires_mfa": False,
            "session_timeout_minutes": 30,
            "is_system_role": True,
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.roles.insert_one(candidate_role)
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Step 1: Create user account
    user_id = generate_uuid()
    user = {
        "id": user_id,
        "email": data.email,
        "password_hash": hash_password(data.password),
        "first_name": data.first_name,
        "last_name": data.last_name,
        "phone": data.phone,
        "ic_number": data.ic_number,
        "mfa_enabled": False,
        "is_active": True,
        "is_verified": False,
        "failed_attempts": 0,
        "role_ids": [candidate_role["id"]],
        "registration_type": "fcc",  # Mark as FCC registration
        "created_at": now,
        "updated_at": now
    }
    
    # Step 2: Create candidate profile
    candidate_id = generate_uuid()
    candidate = {
        "id": candidate_id,
        "user_id": user_id,
        "competency_status": "none",
        "is_suspended": False,
        "experience_details": [],
        "documents": [],
        "ic_number": data.ic_number,
        "registration_type": "fcc",
        "created_at": now,
        "updated_at": now
    }
    
    # Step 3: Create FCC application
    fcc_app_id = generate_uuid()
    fcc_app_number = generate_fcc_number()
    fcc_application = {
        "id": fcc_app_id,
        "application_number": fcc_app_number,
        "candidate_id": candidate_id,
        "user_id": user_id,
        "foreign_country": data.foreign_country,
        "foreign_qualification": data.foreign_qualification,
        "foreign_institution": data.foreign_institution,
        "qualification_date": data.qualification_date or "",
        "years_of_experience": data.years_of_experience,
        "target_competency_class": data.target_competency_class,
        "status": "submitted",  # Auto-submit since info is provided
        "current_stage": "document_review",
        "is_locked": False,
        "submitted_at": now,
        "created_at": now,
        "updated_at": now
    }
    
    # Perform all inserts atomically
    try:
        await db.users.insert_one(user)
        await db.candidates.insert_one(candidate)
        await db.fcc_applications.insert_one(fcc_application)
    except Exception as e:
        # Rollback on failure
        await db.users.delete_one({"id": user_id})
        await db.candidates.delete_one({"id": candidate_id})
        await db.fcc_applications.delete_one({"id": fcc_app_id})
        logger.error(f"FCC registration failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Registration failed. Please try again.")
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=data.email,
        action_type="CREATE",
        module="fcc",
        entity_type="fcc_registration",
        entity_id=fcc_app_id,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"FCC registration: {data.email} - {fcc_app_number}"
    )
    
    # Create notification
    await create_notification(
        user_id=user_id,
        subject="FCC Application Submitted",
        message=f"Your Foreign Competency Conversion application ({fcc_app_number}) has been submitted successfully. Please upload your supporting documents to proceed with the review process.",
        event_type="fcc_application_submitted",
        reference_type="fcc_application",
        reference_id=fcc_app_id
    )
    
    # Notify staff about new FCC application
    await notify_users_by_role(
        role_types=["super_admin", "st_staff"],
        subject="New FCC Application",
        message=f"A new Foreign Competency Conversion application ({fcc_app_number}) has been submitted by {data.first_name} {data.last_name} and requires document review.",
        metadata={"fcc_application_id": fcc_app_id, "application_number": fcc_app_number}
    )
    
    return {
        "message": "Registration and FCC application submitted successfully",
        "user_id": user_id,
        "application_id": fcc_app_id,
        "application_number": fcc_app_number
    }


@api_router.post("/candidate/fcc/applications")
async def create_fcc_application(
    request: Request,
    current_user: Dict = Depends(require_role(["candidate"]))
):
    """Create a new Foreign Competency Conversion application"""
    user_id = current_user.get("sub")
    
    # Check if user is FCC registered
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "registration_type": 1})
    
    # Get candidate
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    # Verify FCC eligibility - must be registered as FCC candidate
    is_fcc = (user and user.get("registration_type") == "fcc") or \
             (candidate and candidate.get("registration_type") == "fcc")
    
    if not is_fcc:
        raise HTTPException(
            status_code=403, 
            detail="FCC applications can only be created by Foreign Competency Conversion registered candidates. Please register via the FCC registration page."
        )
    
    # Check for existing active application
    existing = await db.fcc_applications.find_one({
        "candidate_id": candidate["id"],
        "status": {"$nin": ["failed", "archived", "approved"]}
    }, {"_id": 0})
    
    if existing:
        raise HTTPException(status_code=400, detail="You already have an active FCC application")
    
    # Check reapplication eligibility
    last_failed = await db.fcc_applications.find_one({
        "candidate_id": candidate["id"],
        "status": "failed"
    }, {"_id": 0}, sort=[("failure_date", -1)])
    
    if last_failed and last_failed.get("reapplication_eligible_date"):
        eligible_date = datetime.fromisoformat(last_failed["reapplication_eligible_date"])
        if datetime.now(timezone.utc) < eligible_date:
            raise HTTPException(
                status_code=400,
                detail=f"Reapplication not allowed until {eligible_date.strftime('%Y-%m-%d')}. Cooling-off period in effect."
            )
    
    data = await request.json()
    
    app_id = generate_uuid()
    app_number = generate_fcc_number()
    now = datetime.now(timezone.utc).isoformat()
    
    application = {
        "id": app_id,
        "application_number": app_number,
        "candidate_id": candidate["id"],
        "user_id": user_id,
        "foreign_country": data.get("foreign_country", ""),
        "foreign_qualification": data.get("foreign_qualification", ""),
        "foreign_institution": data.get("foreign_institution", ""),
        "qualification_date": data.get("qualification_date", ""),
        "years_of_experience": data.get("years_of_experience", 0),
        "target_competency_class": data.get("target_competency_class", ""),
        "status": "draft",
        "current_stage": "application",
        "is_locked": False,
        "previous_application_id": last_failed["id"] if last_failed else None,
        "created_at": now,
        "updated_at": now
    }
    
    await db.fcc_applications.insert_one(application)
    
    return {"id": app_id, "application_number": app_number, "message": "FCC application created"}


@api_router.put("/candidate/fcc/applications/{app_id}/submit")
async def submit_fcc_application(
    app_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["candidate"]))
):
    """Submit FCC application for review"""
    user_id = current_user.get("sub")
    
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if application["is_locked"]:
        raise HTTPException(status_code=400, detail="Application is locked and cannot be modified")
    
    if application["status"] != "draft":
        raise HTTPException(status_code=400, detail="Only draft applications can be submitted")
    
    now = datetime.now(timezone.utc).isoformat()
    
    await db.fcc_applications.update_one(
        {"id": app_id},
        {"$set": {
            "status": "submitted",
            "current_stage": "document_review",
            "submitted_at": now,
            "updated_at": now
        }}
    )
    
    return {"message": "Application submitted successfully"}


@api_router.post("/candidate/fcc/applications/{app_id}/documents")
async def upload_fcc_document(
    app_id: str,
    request: Request,
    file: UploadFile = File(...),
    document_type: str = Form(...),
    current_user: Dict = Depends(get_current_user)
):
    """Upload mandatory documents for FCC application"""
    user_id = current_user.get("sub")
    
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Validate document type
    valid_types = ["foreign_certificate", "identity_proof", "employment_verification", "other"]
    if document_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"Invalid document type. Must be one of: {valid_types}")
    
    # Validate file type
    allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png']
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Invalid file type. Allowed: PDF, JPG, PNG")
    
    # Validate file size (5MB max)
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Maximum 5MB allowed.")
    
    # Generate unique filename
    doc_id = generate_uuid()
    stored_filename = f"fcc_{app_id}_{document_type}_{doc_id}{file_ext}"
    file_path = os.path.join(UPLOADS_DIR, stored_filename)
    
    # Save file
    with open(file_path, "wb") as f:
        f.write(content)
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Create document record
    document = {
        "id": doc_id,
        "document_type": document_type,
        "original_filename": file.filename,
        "stored_filename": stored_filename,
        "file_size": len(content),
        "mime_type": file.content_type,
        "uploaded_at": now,
        "uploaded_by": user_id
    }
    
    # Update FCC application with document
    await db.fcc_applications.update_one(
        {"id": app_id},
        {
            "$push": {"documents": document},
            "$set": {"updated_at": now}
        }
    )
    
    return {
        "message": "Document uploaded successfully",
        "document_id": doc_id,
        "document_type": document_type,
        "filename": file.filename
    }


@api_router.get("/candidate/fcc/applications/{app_id}/documents")
async def list_fcc_documents(
    app_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """List documents for FCC application"""
    user_id = current_user.get("sub")
    
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return {"documents": application.get("documents", [])}


@api_router.get("/candidate/fcc/applications")
async def get_candidate_fcc_applications(
    current_user: Dict = Depends(require_role(["candidate"]))
):
    """Get all FCC applications for the current candidate"""
    user_id = current_user.get("sub")
    
    # Check if user is FCC registered
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "registration_type": 1})
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    
    # Verify FCC eligibility
    is_fcc = (user and user.get("registration_type") == "fcc") or \
             (candidate and candidate.get("registration_type") == "fcc")
    
    if not is_fcc:
        raise HTTPException(
            status_code=403, 
            detail="This feature is only available for Foreign Competency Conversion candidates"
        )
    
    if not candidate:
        return {"applications": []}
    
    applications = await db.fcc_applications.find(
        {"candidate_id": candidate["id"]},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    return {"applications": applications}


@api_router.get("/candidate/fcc/applications/{app_id}")
async def get_fcc_application_detail(
    app_id: str,
    current_user: Dict = Depends(require_role(["candidate"]))
):
    """Get FCC application details"""
    user_id = current_user.get("sub")
    
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get failure log if failed
    failure_log = None
    if application["status"] == "failed":
        failure_log = await db.fcc_failure_logs.find_one(
            {"fcc_application_id": app_id},
            {"_id": 0}
        )
    
    # Get exam result if exists
    exam_result = None
    if application.get("written_exam_result_id"):
        exam_result = await db.exam_results.find_one(
            {"id": application["written_exam_result_id"]},
            {"_id": 0, "score": 1, "passed": 1, "result_date": 1}
        )
    
    # Get interview evaluation if exists
    interview_eval = None
    if application.get("interview_evaluation_id"):
        interview_eval = await db.interview_evaluations.find_one(
            {"id": application["interview_evaluation_id"]},
            {"_id": 0, "total_score": 1, "outcome": 1, "evaluation_date": 1}
        )
    
    return {
        "application": application,
        "failure_log": failure_log,
        "exam_result": exam_result,
        "interview_evaluation": interview_eval
    }


# Staff FCC Management Endpoints

@api_router.get("/staff/fcc/applications")
async def get_all_fcc_applications(
    status: Optional[str] = None,
    stage: Optional[str] = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get all FCC applications for staff review"""
    query = {}
    if status:
        query["status"] = status
    if stage:
        query["current_stage"] = stage
    
    applications = await db.fcc_applications.find(query, {"_id": 0}).sort("created_at", -1).to_list(500)
    
    # Enrich with candidate info
    for app in applications:
        candidate = await db.candidates.find_one({"id": app["candidate_id"]}, {"_id": 0})
        if candidate:
            user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
            app["candidate_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() if user else "N/A"
            app["candidate_email"] = user.get("email") if user else "N/A"
    
    return {"applications": applications}


@api_router.get("/staff/fcc/applications/{app_id}")
async def get_fcc_application_staff_detail(
    app_id: str,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get detailed FCC application for staff"""
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # Get candidate details
    candidate = await db.candidates.find_one({"id": application["candidate_id"]}, {"_id": 0})
    user = None
    if candidate:
        user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0})
    
    # Get all related records
    failure_log = await db.fcc_failure_logs.find_one({"fcc_application_id": app_id}, {"_id": 0})
    final_evaluation = await db.fcc_final_evaluations.find_one({"fcc_application_id": app_id}, {"_id": 0})
    
    return {
        "application": application,
        "candidate": candidate,
        "user": {k: v for k, v in (user or {}).items() if k not in ["password_hash", "mfa_secret"]} if user else None,
        "failure_log": failure_log,
        "final_evaluation": final_evaluation
    }


@api_router.get("/staff/fcc/applications/{app_id}/documents")
async def get_fcc_documents_staff(
    app_id: str,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get FCC application documents for staff review"""
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    documents = application.get("documents", [])
    
    # Add download URLs for each document
    for doc in documents:
        doc["download_url"] = f"/api/uploads/{doc.get('stored_filename', '')}"
    
    return {
        "application_id": app_id,
        "application_number": application.get("application_number"),
        "candidate_name": application.get("candidate_name", ""),
        "documents": documents
    }


@api_router.post("/staff/fcc/applications/{app_id}/process-failure")
async def process_fcc_failure(
    app_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Process FCC application failure - marks as failed, locks, and sends notifications"""
    user_id = current_user.get("sub")
    staff_user = await db.users.find_one({"id": user_id}, {"_id": 0})
    
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application["status"] == "failed":
        raise HTTPException(status_code=400, detail="Application is already marked as failed")
    
    if application["status"] == "approved":
        raise HTTPException(status_code=400, detail="Cannot fail an approved application")
    
    data = await request.json()
    failure_stage = data.get("failure_stage")  # written_exam, interview, final_evaluation
    failure_reason = data.get("failure_reason")
    failure_details = data.get("failure_details", "")
    
    if not failure_stage or not failure_reason:
        raise HTTPException(status_code=400, detail="failure_stage and failure_reason are required")
    
    valid_stages = ["written_exam", "interview", "final_evaluation", "document_verification"]
    if failure_stage not in valid_stages:
        raise HTTPException(status_code=400, detail=f"Invalid failure_stage. Must be one of: {valid_stages}")
    
    now = datetime.now(timezone.utc)
    cooling_off_days = FCC_CONFIG["cooling_off_days"]
    reapplication_date = (now + timedelta(days=cooling_off_days)).isoformat()
    
    # Update application - mark as failed and lock
    await db.fcc_applications.update_one(
        {"id": app_id},
        {"$set": {
            "status": "failed",
            "is_locked": True,
            "failure_stage": failure_stage,
            "failure_reason": failure_reason,
            "failure_date": now.isoformat(),
            "failure_decided_by": user_id,
            "reapplication_eligible_date": reapplication_date,
            "completed_at": now.isoformat(),
            "updated_at": now.isoformat()
        }}
    )
    
    # Get candidate for notifications
    candidate = await db.candidates.find_one({"id": application["candidate_id"]}, {"_id": 0})
    
    # Send notifications
    notification_results = await send_fcc_failure_notifications(
        application, candidate, failure_stage, failure_reason, 
        (now + timedelta(days=cooling_off_days)).strftime("%Y-%m-%d")
    )
    
    # Create immutable failure log for compliance
    failure_log_data = {
        "fcc_application_id": app_id,
        "application_number": application["application_number"],
        "candidate_id": application["candidate_id"],
        "failure_stage": failure_stage,
        "failure_reason": failure_reason,
        "failure_details": failure_details,
        "decided_by": user_id,
        "decision_authority": staff_user.get("email", "Unknown") if staff_user else "Unknown",
        "decision_timestamp": now.isoformat()
    }
    
    failure_log = {
        "id": generate_uuid(),
        **failure_log_data,
        "email_notification_sent": notification_results["email_sent"],
        "email_sent_at": now.isoformat() if notification_results["email_sent"] else None,
        "portal_notification_sent": notification_results["portal_sent"],
        "portal_sent_at": now.isoformat() if notification_results["portal_sent"] else None,
        "sms_notification_sent": notification_results["sms_sent"],
        "sms_sent_at": now.isoformat() if notification_results["sms_sent"] else None,
        "cooling_off_days": cooling_off_days,
        "reapplication_eligible_date": reapplication_date,
        "record_hash": calculate_record_hash(failure_log_data),
        "created_at": now.isoformat()
    }
    
    await db.fcc_failure_logs.insert_one(failure_log)
    
    # Log audit trail
    await log_audit(
        user_id=user_id,
        user_email=staff_user.get("email") if staff_user else None,
        action_type="FCC_FAILURE",
        module="fcc",
        entity_type="fcc_application",
        entity_id=app_id,
        new_value={"status": "failed", "failure_stage": failure_stage, "failure_reason": failure_reason},
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        description=f"FCC application {application['application_number']} marked as failed at {failure_stage} stage"
    )
    
    return {
        "message": "Application marked as failed",
        "failure_log_id": failure_log["id"],
        "reapplication_eligible_date": reapplication_date,
        "notifications_sent": notification_results
    }


@api_router.post("/staff/fcc/applications/{app_id}/final-evaluation")
async def submit_fcc_final_evaluation(
    app_id: str,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Submit final evaluation for FCC application - can approve or fail"""
    user_id = current_user.get("sub")
    
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application["is_locked"]:
        raise HTTPException(status_code=400, detail="Application is locked")
    
    if application["status"] in ["failed", "approved"]:
        raise HTTPException(status_code=400, detail="Application already has a final outcome")
    
    data = await request.json()
    now = datetime.now(timezone.utc).isoformat()
    
    # Calculate scores
    doc_score = data.get("document_verification_score", 0)
    qual_score = data.get("qualification_equivalency_score", 0)
    exp_score = data.get("experience_assessment_score", 0)
    exam_score = data.get("exam_performance_score", 0)
    interview_score = data.get("interview_performance_score", 0)
    
    total_score = (doc_score + qual_score + exp_score + exam_score + interview_score) // 5
    outcome = data.get("outcome", "pending")  # approved or failed
    
    eval_id = generate_uuid()
    evaluation = {
        "id": eval_id,
        "fcc_application_id": app_id,
        "evaluator_id": user_id,
        "document_verification_score": doc_score,
        "qualification_equivalency_score": qual_score,
        "experience_assessment_score": exp_score,
        "exam_performance_score": exam_score,
        "interview_performance_score": interview_score,
        "total_score": total_score,
        "outcome": outcome,
        "decision_reason": data.get("decision_reason", ""),
        "recommendations": data.get("recommendations"),
        "approved_competency_class": data.get("approved_competency_class") if outcome == "approved" else None,
        "conditions": data.get("conditions", []),
        "evaluation_date": now,
        "created_at": now
    }
    
    await db.fcc_final_evaluations.insert_one(evaluation)
    
    # Update application
    update_data = {
        "final_evaluation_id": eval_id,
        "current_stage": "completed",
        "updated_at": now
    }
    
    if outcome == "approved":
        update_data["status"] = "approved"
        update_data["completed_at"] = now
        
        # Create notification for approval
        candidate = await db.candidates.find_one({"id": application["candidate_id"]}, {"_id": 0})
        if candidate:
            await create_notification(
                user_id=candidate["user_id"],
                subject="FCC Application Approved",
                message=f"Congratulations! Your Foreign Competency Conversion application ({application['application_number']}) has been approved. Your competency certificate will be issued shortly.",
                notification_type="in_app"
            )
    elif outcome == "failed":
        # Use the failure processing endpoint logic
        await process_fcc_failure(
            app_id=app_id,
            request=request,
            current_user=current_user
        )
    
    await db.fcc_applications.update_one({"id": app_id}, {"$set": update_data})
    
    return {"evaluation_id": eval_id, "outcome": outcome, "total_score": total_score}


@api_router.post("/staff/fcc/auto-detect-failures")
async def auto_detect_fcc_failures(
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Automatically detect and process failures from exam/interview results"""
    user_id = current_user.get("sub")
    processed = []
    
    # Find FCC applications that have failed exam results
    fcc_apps = await db.fcc_applications.find({
        "status": {"$nin": ["failed", "approved", "archived"]},
        "is_locked": False
    }, {"_id": 0}).to_list(500)
    
    for app in fcc_apps:
        failure_detected = False
        failure_stage = None
        failure_reason = None
        
        # Check exam result
        if app.get("written_exam_result_id"):
            exam_result = await db.exam_results.find_one(
                {"id": app["written_exam_result_id"]},
                {"_id": 0}
            )
            if exam_result and exam_result.get("passed") == False:
                failure_detected = True
                failure_stage = "written_exam"
                failure_reason = FCC_CONFIG["failure_reasons"]["written_exam"]["below_passing"]
        
        # Check interview evaluation
        if not failure_detected and app.get("interview_evaluation_id"):
            interview_eval = await db.interview_evaluations.find_one(
                {"id": app["interview_evaluation_id"]},
                {"_id": 0}
            )
            if interview_eval and interview_eval.get("outcome") == "fail":
                failure_detected = True
                failure_stage = "interview"
                failure_reason = FCC_CONFIG["failure_reasons"]["interview"]["below_passing"]
        
        if failure_detected:
            # Process the failure
            now = datetime.now(timezone.utc)
            cooling_off_days = FCC_CONFIG["cooling_off_days"]
            reapplication_date = (now + timedelta(days=cooling_off_days)).isoformat()
            
            await db.fcc_applications.update_one(
                {"id": app["id"]},
                {"$set": {
                    "status": "failed",
                    "is_locked": True,
                    "failure_stage": failure_stage,
                    "failure_reason": failure_reason,
                    "failure_date": now.isoformat(),
                    "failure_decided_by": user_id,
                    "reapplication_eligible_date": reapplication_date,
                    "updated_at": now.isoformat()
                }}
            )
            
            # Create failure log
            failure_log = {
                "id": generate_uuid(),
                "fcc_application_id": app["id"],
                "application_number": app["application_number"],
                "candidate_id": app["candidate_id"],
                "failure_stage": failure_stage,
                "failure_reason": failure_reason,
                "failure_details": "Auto-detected from assessment results",
                "decided_by": user_id,
                "decision_authority": "System (Auto-Detection)",
                "decision_timestamp": now.isoformat(),
                "cooling_off_days": cooling_off_days,
                "reapplication_eligible_date": reapplication_date,
                "portal_notification_sent": True,
                "portal_sent_at": now.isoformat(),
                "created_at": now.isoformat()
            }
            await db.fcc_failure_logs.insert_one(failure_log)
            
            processed.append({
                "application_id": app["id"],
                "application_number": app["application_number"],
                "failure_stage": failure_stage
            })
    
    return {"processed_count": len(processed), "processed": processed}


@api_router.get("/staff/fcc/failure-logs")
async def get_fcc_failure_logs(
    export: bool = False,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get all FCC failure logs for compliance review"""
    logs = await db.fcc_failure_logs.find({}, {"_id": 0}).sort("decision_timestamp", -1).to_list(1000)
    
    # Enrich with candidate info
    for log in logs:
        candidate = await db.candidates.find_one({"id": log["candidate_id"]}, {"_id": 0})
        if candidate:
            user = await db.users.find_one({"id": candidate["user_id"]}, {"_id": 0, "first_name": 1, "last_name": 1})
            log["candidate_name"] = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() if user else "N/A"
    
    if export:
        # Return in exportable format
        return {
            "logs": logs,
            "export_metadata": {
                "exported_at": datetime.now(timezone.utc).isoformat(),
                "total_records": len(logs),
                "format": "json"
            }
        }
    
    return {"logs": logs}


@api_router.get("/staff/fcc/dashboard-stats")
async def get_fcc_dashboard_stats(
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get FCC dashboard statistics"""
    stats = {
        "total_applications": await db.fcc_applications.count_documents({}),
        "draft": await db.fcc_applications.count_documents({"status": "draft"}),
        "submitted": await db.fcc_applications.count_documents({"status": "submitted"}),
        "in_progress": await db.fcc_applications.count_documents({
            "status": {"$in": ["document_review", "exam_scheduled", "exam_completed", "interview_scheduled", "interview_completed", "final_review"]}
        }),
        "approved": await db.fcc_applications.count_documents({"status": "approved"}),
        "failed": await db.fcc_applications.count_documents({"status": "failed"}),
        "archived": await db.fcc_applications.count_documents({"status": "archived"}),
        
        # Failure breakdown
        "failed_at_exam": await db.fcc_applications.count_documents({"status": "failed", "failure_stage": "written_exam"}),
        "failed_at_interview": await db.fcc_applications.count_documents({"status": "failed", "failure_stage": "interview"}),
        "failed_at_final": await db.fcc_applications.count_documents({"status": "failed", "failure_stage": "final_evaluation"}),
        
        # Pending actions
        "pending_document_review": await db.fcc_applications.count_documents({"current_stage": "document_review", "status": "submitted"}),
        "pending_final_evaluation": await db.fcc_applications.count_documents({"current_stage": "final_review"})
    }
    
    return {"stats": stats}


# ============ FCC WORKFLOW MANAGEMENT ============

class FCCDocumentReviewRequest(BaseModel):
    """Request to approve/reject FCC document review"""
    decision: str  # approved, rejected, needs_revision
    review_notes: Optional[str] = None
    missing_documents: Optional[List[str]] = None


@api_router.put("/staff/fcc/applications/{app_id}/document-review")
async def review_fcc_documents(
    app_id: str,
    data: FCCDocumentReviewRequest,
    request: Request,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Staff reviews FCC applicant's foreign documents and approves eligibility"""
    user_id = current_user.get("sub")
    staff_user = await db.users.find_one({"id": user_id}, {"_id": 0})
    
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application.get("current_stage") != "document_review":
        raise HTTPException(status_code=400, detail="Application is not in document review stage")
    
    if application.get("is_locked"):
        raise HTTPException(status_code=400, detail="Application is locked")
    
    now = datetime.now(timezone.utc).isoformat()
    candidate = await db.candidates.find_one({"id": application["candidate_id"]}, {"_id": 0})
    user = await db.users.find_one({"id": application.get("user_id")}, {"_id": 0}) if application.get("user_id") else None
    
    if data.decision == "approved":
        # Move to eligibility_approved stage and auto-create exam application
        target_class = application.get("target_competency_class", "gas_engineer")
        
        # Find exam type for this competency class
        exam_type = await db.exam_types.find_one({
            "competency_class": target_class,
            "is_active": True
        }, {"_id": 0})
        
        # Auto-create written exam application with locked competency class
        exam_app_id = generate_uuid()
        exam_app_number = f"WEA-FCC-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        
        exam_application = {
            "id": exam_app_id,
            "application_number": exam_app_number,
            "candidate_id": application.get("candidate_id"),
            "user_id": application.get("user_id"),
            "fcc_application_id": app_id,
            "application_type": "fcc_conversion",
            "is_fcc_application": True,
            "competency_class": target_class,
            "competency_class_locked": True,  # Cannot be changed
            "exam_type_id": exam_type.get("id") if exam_type else None,
            "exam_type_name": exam_type.get("name") if exam_type else None,
            "status": "submitted",
            "photo_uploaded": False,
            "identity_verified": False,
            "created_at": now,
            "updated_at": now
        }
        await db.written_exam_applications.insert_one(exam_application)
        
        # Update FCC application
        await db.fcc_applications.update_one(
            {"id": app_id},
            {"$set": {
                "current_stage": "eligibility_approved",
                "status": "eligibility_approved",
                "document_review_status": "approved",
                "document_reviewed_by": user_id,
                "document_reviewed_at": now,
                "document_review_notes": data.review_notes,
                "exam_application_id": exam_app_id,
                "exam_application_number": exam_app_number,
                "updated_at": now
            }}
        )
        
        # Notify candidate about auto-created exam application
        if candidate:
            await create_notification(
                user_id=candidate["user_id"],
                subject="FCC Documents Approved - Exam Application Created",
                message=f"Your foreign qualification documents for FCC application ({application['application_number']}) have been verified and approved. An exam application ({exam_app_number}) has been automatically created for {target_class.replace('_', ' ').title()}. Please complete your photo upload and identity verification to proceed with payment and exam booking.",
                notification_type="in_app"
            )
        
        return {
            "message": "Documents approved. Exam application automatically created.", 
            "stage": "eligibility_approved",
            "exam_application_id": exam_app_id,
            "exam_application_number": exam_app_number,
            "competency_class": target_class
        }
    
    elif data.decision == "rejected":
        # Documents rejected - process as failure
        await db.fcc_applications.update_one(
            {"id": app_id},
            {"$set": {
                "status": "failed",
                "is_locked": True,
                "failure_stage": "document_verification",
                "failure_reason": data.review_notes or "Foreign qualification documents could not be verified",
                "failure_date": now,
                "document_reviewed_by": user_id,
                "document_reviewed_at": now,
                "updated_at": now
            }}
        )
        
        if candidate:
            await create_notification(
                user_id=candidate["user_id"],
                subject="FCC Application Rejected - Document Verification Failed",
                message=f"Your FCC application ({application['application_number']}) has been rejected due to document verification issues. Reason: {data.review_notes or 'Documents could not be verified'}",
                notification_type="in_app"
            )
        
        return {"message": "Application rejected due to document verification failure.", "stage": "failed"}
    
    elif data.decision == "needs_revision":
        # Request document revision
        await db.fcc_applications.update_one(
            {"id": app_id},
            {"$set": {
                "document_review_status": "needs_revision",
                "document_review_notes": data.review_notes,
                "missing_documents": data.missing_documents or [],
                "document_reviewed_by": user_id,
                "document_reviewed_at": now,
                "updated_at": now
            }}
        )
        
        missing_docs_text = ", ".join(data.missing_documents) if data.missing_documents else "additional documents"
        if candidate:
            await create_notification(
                user_id=candidate["user_id"],
                subject="FCC Application - Document Revision Required",
                message=f"Your FCC application ({application['application_number']}) requires document revision. Please upload: {missing_docs_text}. Notes: {data.review_notes or 'N/A'}",
                notification_type="in_app"
            )
        
        return {"message": "Document revision requested. Candidate notified.", "stage": "document_review"}
    
    raise HTTPException(status_code=400, detail="Invalid decision. Must be: approved, rejected, or needs_revision")


@api_router.post("/candidate/fcc/applications/{app_id}/apply-exam")
async def fcc_apply_for_exam(
    app_id: str,
    request: Request,
    current_user: Dict = Depends(get_current_user)
):
    """FCC candidate applies for written examination after eligibility approval"""
    user_id = current_user.get("sub")
    
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to access this application")
    
    if application.get("status") != "eligibility_approved":
        raise HTTPException(status_code=400, detail="You must have eligibility approved before applying for exam. Current status: " + application.get("status", "unknown"))
    
    data = await request.json()
    session_id = data.get("session_id")
    
    if not session_id:
        raise HTTPException(status_code=400, detail="Please select an exam session")
    
    # Verify session exists and has capacity
    session = await db.exam_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Exam session not found")
    
    if session.get("booked_count", 0) >= session.get("capacity", 0):
        raise HTTPException(status_code=400, detail="Selected exam session is full")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Get candidate
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    
    # Get exam type for fee calculation
    exam_type = await db.exam_types.find_one({"id": session.get("exam_type_id")}, {"_id": 0})
    exam_fee = (exam_type.get("exam_fee", 0) + exam_type.get("registration_fee", 0)) if exam_type else 300
    
    # Update application to payment pending
    await db.fcc_applications.update_one(
        {"id": app_id},
        {"$set": {
            "status": "payment_pending",
            "current_stage": "payment_pending",
            "selected_session_id": session_id,
            "exam_fee": exam_fee,
            "updated_at": now
        }}
    )
    
    return {
        "message": "Exam session selected. Please complete payment to confirm booking.",
        "session_id": session_id,
        "exam_fee": exam_fee,
        "stage": "payment_pending"
    }


@api_router.post("/candidate/fcc/applications/{app_id}/pay")
async def fcc_pay_for_exam(
    app_id: str,
    request: Request,
    current_user: Dict = Depends(get_current_user)
):
    """FCC candidate pays for examination"""
    user_id = current_user.get("sub")
    
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if application.get("status") != "payment_pending":
        raise HTTPException(status_code=400, detail="Application is not pending payment")
    
    now = datetime.now(timezone.utc).isoformat()
    session_id = application.get("selected_session_id")
    
    # Verify session still has capacity
    session = await db.exam_sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Exam session not found")
    
    if session.get("booked_count", 0) >= session.get("capacity", 0):
        raise HTTPException(status_code=400, detail="Selected exam session is now full. Please select another session.")
    
    # Generate payment reference (MOCKED)
    payment_ref = f"FCC-PAY-{datetime.now().strftime('%Y%m%d')}-{generate_uuid()[:8].upper()}"
    
    # Get candidate
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    
    # Create exam booking
    booking_id = generate_uuid()
    docket_number = f"FCC-DOC-{datetime.now().strftime('%Y%m%d')}-{generate_uuid()[:6].upper()}"
    
    booking = {
        "id": booking_id,
        "application_id": app_id,
        "candidate_id": candidate["id"] if candidate else None,
        "session_id": session_id,
        "docket_number": docket_number,
        "status": "confirmed",
        "booking_type": "fcc_exam",
        "attendance_status": None,
        "created_at": now,
        "updated_at": now
    }
    await db.exam_bookings.insert_one(booking)
    
    # Update session booked count
    await db.exam_sessions.update_one(
        {"id": session_id},
        {"$inc": {"booked_count": 1}}
    )
    
    # Update FCC application
    await db.fcc_applications.update_one(
        {"id": app_id},
        {"$set": {
            "status": "exam_scheduled",
            "current_stage": "exam_scheduled",
            "payment_status": "completed",
            "payment_reference": payment_ref,
            "payment_amount": application.get("exam_fee", 300),
            "payment_date": now,
            "booking_id": booking_id,
            "docket_number": docket_number,
            "updated_at": now
        }}
    )
    
    # Notify candidate
    if candidate:
        await create_notification(
            user_id=user_id,
            subject="FCC Exam Booking Confirmed",
            message=f"Your FCC examination booking is confirmed. Docket Number: {docket_number}. Session Date: {session.get('session_date')} at {session.get('session_time')}. Venue: {session.get('venue')}",
            notification_type="in_app"
        )
    
    # Notify staff
    await notify_users_by_role(
        role_types=["super_admin", "st_staff"],
        subject="New FCC Exam Booking",
        message=f"FCC candidate has booked examination for application {application['application_number']}. Docket: {docket_number}",
        metadata={"fcc_application_id": app_id, "booking_id": booking_id}
    )
    
    return {
        "message": "Payment successful. Exam booking confirmed.",
        "payment_reference": payment_ref,
        "booking_id": booking_id,
        "docket_number": docket_number,
        "stage": "exam_scheduled"
    }


@api_router.get("/candidate/fcc/applications/{app_id}/available-sessions")
async def get_fcc_available_sessions(
    app_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Get available exam sessions for FCC candidate"""
    user_id = current_user.get("sub")
    
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get target competency class exam type
    target_class = application.get("target_competency_class", "gas_engineer")
    exam_type = await db.exam_types.find_one({"competency_class": target_class, "is_active": True}, {"_id": 0})
    
    # Get available sessions (future dates with capacity)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    sessions = await db.exam_sessions.find({
        "status": "scheduled",
        "session_date": {"$gte": today}
    }, {"_id": 0}).sort("session_date", 1).to_list(50)
    
    # Add availability info
    available_sessions = []
    for session in sessions:
        remaining = session.get("capacity", 0) - session.get("booked_count", 0)
        if remaining > 0:
            session_exam_type = await db.exam_types.find_one({"id": session.get("exam_type_id")}, {"_id": 0, "name": 1})
            available_sessions.append({
                **session,
                "available_seats": remaining,
                "exam_type_name": session_exam_type.get("name") if session_exam_type else "N/A"
            })
    
    return {
        "sessions": available_sessions,
        "target_competency_class": target_class,
        "exam_fee": (exam_type.get("exam_fee", 0) + exam_type.get("registration_fee", 0)) if exam_type else 300
    }


# ============ FCC INTERVIEW SCHEDULING ============

@api_router.get("/candidate/fcc/dashboard")
async def get_fcc_candidate_dashboard(
    current_user: Dict = Depends(get_current_user)
):
    """Get comprehensive FCC candidate dashboard with all exam and interview details"""
    user_id = current_user.get("sub")
    
    # Get user's FCC applications
    fcc_applications = await db.fcc_applications.find(
        {"user_id": user_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(10)
    
    if not fcc_applications:
        return {
            "has_applications": False,
            "applications": [],
            "message": "No FCC applications found"
        }
    
    enriched_applications = []
    
    for app in fcc_applications:
        app_data = {
            "id": app["id"],
            "application_number": app.get("application_number"),
            "status": app.get("status"),
            "current_stage": app.get("current_stage"),
            "target_competency_class": app.get("target_competency_class"),
            "target_competency_class_locked": True,  # Always locked after registration
            "foreign_country": app.get("foreign_country"),
            "foreign_qualification": app.get("foreign_qualification"),
            "created_at": app.get("created_at"),
            
            # Status tracking
            "status_tracking": {
                "document_submitted": app.get("status") not in ["draft"],
                "document_reviewed": app.get("document_review_status") == "approved",
                "exam_application_created": bool(app.get("exam_application_id")),
                "payment_completed": app.get("status") in ["exam_scheduled", "exam_completed", "interview_scheduled", "interview_completed", "final_review", "approved"],
                "exam_scheduled": app.get("status") in ["exam_scheduled", "exam_completed", "interview_scheduled", "interview_completed", "final_review", "approved"],
                "exam_completed": app.get("status") in ["exam_completed", "interview_scheduled", "interview_completed", "final_review", "approved"],
                "interview_scheduled": app.get("status") in ["interview_scheduled", "interview_completed", "final_review", "approved"],
                "interview_completed": app.get("status") in ["interview_completed", "final_review", "approved"],
                "approved": app.get("status") == "approved"
            }
        }
        
        # Get exam application details if exists
        if app.get("exam_application_id"):
            exam_app = await db.written_exam_applications.find_one(
                {"id": app["exam_application_id"]}, 
                {"_id": 0}
            )
            if exam_app:
                app_data["exam_application"] = {
                    "id": exam_app["id"],
                    "application_number": exam_app.get("application_number"),
                    "status": exam_app.get("status"),
                    "competency_class": exam_app.get("competency_class"),
                    "competency_class_locked": exam_app.get("competency_class_locked", True),
                    "photo_uploaded": exam_app.get("photo_uploaded", False),
                    "identity_verified": exam_app.get("identity_verified", False)
                }
        
        # Get exam booking details if exists
        if app.get("booking_id"):
            booking = await db.exam_bookings.find_one({"id": app["booking_id"]}, {"_id": 0})
            if booking:
                session = await db.exam_sessions.find_one({"id": booking.get("exam_session_id")}, {"_id": 0})
                app_data["exam_details"] = {
                    "booking_id": booking["id"],
                    "docket_number": booking.get("docket_number") or app.get("docket_number"),
                    "hall_ticket_number": booking.get("hall_ticket_number") or app.get("hall_ticket_number"),
                    "exam_date": session.get("session_date") if session else None,
                    "exam_time": session.get("session_time") if session else None,
                    "exam_centre": session.get("venue") if session else None,
                    "exam_status": booking.get("status")
                }
                
                # Get exam result if available
                result = await db.exam_results.find_one({
                    "booking_id": app["booking_id"],
                    "is_published": True
                }, {"_id": 0})
                
                if result:
                    app_data["exam_result"] = {
                        "status": result.get("status"),
                        "score": result.get("percentage"),
                        "grade": result.get("grade"),
                        "passed": result.get("status") == "pass"
                    }
        
        # Get interview details if scheduled
        if app.get("interview_session_id"):
            interview_session = await db.interview_sessions.find_one(
                {"id": app["interview_session_id"]}, 
                {"_id": 0}
            )
            if interview_session:
                app_data["interview_details"] = {
                    "session_id": interview_session["id"],
                    "interview_date": interview_session.get("session_date"),
                    "interview_time": interview_session.get("session_time"),
                    "venue": interview_session.get("venue"),
                    "panel": interview_session.get("panel_members", []),
                    "status": "scheduled" if app.get("status") == "interview_scheduled" else "completed"
                }
                
                # Get interview result if completed
                if app.get("interview_result"):
                    app_data["interview_result"] = {
                        "result": app.get("interview_result"),
                        "score": app.get("interview_score"),
                        "notes": app.get("interview_notes"),
                        "passed": app.get("interview_result") == "pass"
                    }
        
        # Get final evaluation if available
        if app.get("status") == "approved":
            final_eval = await db.fcc_final_evaluations.find_one(
                {"fcc_application_id": app["id"]},
                {"_id": 0}
            )
            if final_eval:
                app_data["final_evaluation"] = {
                    "outcome": final_eval.get("outcome"),
                    "total_score": final_eval.get("total_score"),
                    "approved_competency_class": final_eval.get("approved_competency_class"),
                    "certificate_issued": bool(final_eval.get("certificate_id"))
                }
        
        enriched_applications.append(app_data)
    
    return {
        "has_applications": True,
        "applications": enriched_applications,
        "total": len(enriched_applications)
    }


@api_router.get("/candidate/fcc/applications/{app_id}/interview-eligibility")
async def check_fcc_interview_eligibility(
    app_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Check if FCC candidate is eligible for interview booking (passed written exam)"""
    user_id = current_user.get("sub")
    
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    
    if application.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Check if exam_completed status (passed written exam)
    if application.get("status") == "exam_completed":
        # Check for existing interview booking
        booking_id = application.get("booking_id")
        if booking_id:
            exam_booking = await db.exam_bookings.find_one({"id": booking_id}, {"_id": 0})
            if exam_booking:
                # Check exam result
                result = await db.exam_results.find_one({
                    "booking_id": booking_id,
                    "status": "pass",
                    "is_published": True
                }, {"_id": 0})
                
                if result:
                    return {
                        "eligible": True,
                        "status": "exam_completed",
                        "exam_score": result.get("score"),
                        "message": "You have passed the written examination. Please wait for staff to assign you to an interview session."
                    }
        
        return {
            "eligible": True,
            "status": "exam_completed",
            "message": "Your written exam has been completed. Please wait for staff to assign you to an interview session."
        }
    
    if application.get("status") == "interview_scheduled":
        return {
            "eligible": False,
            "status": "interview_scheduled",
            "message": "You have been assigned to an interview session. Please check your notifications for details."
        }
    
    if application.get("status") == "interview_completed":
        return {
            "eligible": False,
            "status": "interview_completed",
            "message": "Your interview has been completed. Please wait for the final evaluation."
        }
    
    return {
        "eligible": False,
        "status": application.get("status"),
        "message": "You must pass the written examination before interview scheduling."
    }


@api_router.get("/staff/fcc/interview-eligible")
async def get_fcc_interview_eligible_candidates(
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Get FCC candidates eligible for interview assignment (exam_completed status)"""
    
    # Get FCC applications in exam_completed status
    applications = await db.fcc_applications.find({
        "status": "exam_completed",
        "interview_session_id": {"$exists": False}
    }, {"_id": 0}).sort("updated_at", 1).to_list(100)
    
    eligible_candidates = []
    for app in applications:
        user = await db.users.find_one({"id": app.get("user_id")}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
        candidate = await db.candidates.find_one({"user_id": app.get("user_id")}, {"_id": 0, "id": 1, "candidate_id": 1})
        
        # Get exam result if available
        exam_result = None
        booking_id = app.get("booking_id")
        if booking_id:
            result = await db.exam_results.find_one({
                "booking_id": booking_id,
                "status": "pass",
                "is_published": True
            }, {"_id": 0, "score": 1, "grade": 1})
            exam_result = result
        
        eligible_candidates.append({
            "fcc_application_id": app.get("id"),
            "application_number": app.get("application_number"),
            "candidate_id": candidate.get("id") if candidate else None,
            "candidate_display_id": candidate.get("candidate_id") if candidate else None,
            "candidate_name": f"{user.get('first_name', '')} {user.get('last_name', '')}" if user else "Unknown",
            "candidate_email": user.get("email") if user else None,
            "target_competency_class": app.get("target_competency_class"),
            "foreign_country": app.get("foreign_country"),
            "exam_score": exam_result.get("score") if exam_result else None,
            "exam_grade": exam_result.get("grade") if exam_result else None,
            "exam_completed_at": app.get("updated_at")
        })
    
    return {
        "eligible_candidates": eligible_candidates,
        "count": len(eligible_candidates)
    }


@api_router.post("/staff/fcc/assign-interview")
async def assign_fcc_interview(
    fcc_application_id: str = Form(...),
    interview_session_id: str = Form(...),
    request: Request = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff"]))
):
    """Assign FCC candidate to an interview session"""
    staff_id = current_user.get("sub")
    
    # Get FCC application
    application = await db.fcc_applications.find_one({"id": fcc_application_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="FCC application not found")
    
    if application.get("status") != "exam_completed":
        raise HTTPException(status_code=400, detail="Candidate must have completed the written exam first")
    
    if application.get("interview_session_id"):
        raise HTTPException(status_code=400, detail="Candidate already assigned to an interview session")
    
    # Get interview session
    session = await db.interview_sessions.find_one({"id": interview_session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")
    
    if session.get("status") not in ["scheduled", "open"]:
        raise HTTPException(status_code=400, detail="Interview session is not open for booking")
    
    # Check capacity
    if session.get("booked_count", 0) >= session.get("capacity", 30):
        raise HTTPException(status_code=400, detail="Interview session is full")
    
    now = datetime.now(timezone.utc).isoformat()
    user_id = application.get("user_id")
    candidate = await db.candidates.find_one({"user_id": user_id}, {"_id": 0})
    
    # Create interview booking
    booking_id = generate_uuid()
    booking = {
        "id": booking_id,
        "session_id": interview_session_id,
        "candidate_id": candidate.get("id") if candidate else None,
        "fcc_application_id": fcc_application_id,
        "status": "confirmed",
        "booking_type": "fcc_interview",
        "created_at": now,
        "updated_at": now,
        "assigned_by": staff_id
    }
    await db.interview_bookings.insert_one(booking)
    
    # Update session booked count
    await db.interview_sessions.update_one(
        {"id": interview_session_id},
        {"$inc": {"booked_count": 1}}
    )
    
    # Update FCC application
    await db.fcc_applications.update_one(
        {"id": fcc_application_id},
        {"$set": {
            "status": "interview_scheduled",
            "current_stage": "interview",
            "interview_session_id": interview_session_id,
            "interview_booking_id": booking_id,
            "interview_assigned_at": now,
            "interview_assigned_by": staff_id,
            "updated_at": now
        }}
    )
    
    # Notify candidate
    await create_notification(
        user_id=user_id,
        subject="FCC Interview Scheduled",
        message=f"You have been assigned to an interview session for your Foreign Competency Conversion application ({application.get('application_number')}). Session Date: {session.get('session_date')} at {session.get('session_time')}. Venue: {session.get('venue', 'TBD')}. Please arrive 30 minutes early.",
        event_type="fcc_interview_scheduled",
        reference_type="fcc_application",
        reference_id=fcc_application_id
    )
    
    # Get user details for response
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "first_name": 1, "last_name": 1, "email": 1})
    
    return {
        "message": "Candidate assigned to interview session successfully",
        "booking_id": booking_id,
        "fcc_application_id": fcc_application_id,
        "application_number": application.get("application_number"),
        "candidate_name": f"{user.get('first_name', '')} {user.get('last_name', '')}" if user else "Unknown",
        "session_date": session.get("session_date"),
        "session_time": session.get("session_time"),
        "venue": session.get("venue")
    }


@api_router.post("/staff/fcc/applications/{app_id}/complete-interview")
async def complete_fcc_interview(
    app_id: str,
    passed: bool = Form(...),
    interview_score: int = Form(None),
    interview_notes: str = Form(None),
    request: Request = None,
    current_user: Dict = Depends(require_role(["super_admin", "st_staff", "interviewer"]))
):
    """Mark FCC interview as completed and record result"""
    staff_id = current_user.get("sub")
    
    application = await db.fcc_applications.find_one({"id": app_id}, {"_id": 0})
    if not application:
        raise HTTPException(status_code=404, detail="FCC application not found")
    
    if application.get("status") != "interview_scheduled":
        raise HTTPException(status_code=400, detail="Interview must be scheduled first")
    
    now = datetime.now(timezone.utc).isoformat()
    user_id = application.get("user_id")
    
    # Update interview booking
    if application.get("interview_booking_id"):
        await db.interview_bookings.update_one(
            {"id": application.get("interview_booking_id")},
            {"$set": {
                "status": "evaluated",
                "evaluation_result": "pass" if passed else "fail",
                "evaluation_score": interview_score,
                "evaluation_notes": interview_notes,
                "evaluated_at": now,
                "evaluated_by": staff_id,
                "updated_at": now
            }}
        )
    
    new_status = "interview_completed" if passed else "failed"
    new_stage = "final_review" if passed else "interview"
    
    update_data = {
        "status": new_status,
        "current_stage": new_stage,
        "interview_result": "pass" if passed else "fail",
        "interview_score": interview_score,
        "interview_notes": interview_notes,
        "interview_completed_at": now,
        "interview_evaluated_by": staff_id,
        "updated_at": now
    }
    
    if not passed:
        update_data["is_locked"] = True
        update_data["failure_stage"] = "interview"
        update_data["failure_date"] = now
        update_data["failure_reason"] = interview_notes or "Interview score below passing threshold"
        update_data["reapplication_eligible_date"] = (datetime.now(timezone.utc) + timedelta(days=90)).isoformat()
    
    await db.fcc_applications.update_one(
        {"id": app_id},
        {"$set": update_data}
    )
    
    # Notify candidate
    if passed:
        await create_notification(
            user_id=user_id,
            subject="FCC Interview Passed",
            message=f"Congratulations! You have passed the interview for your Foreign Competency Conversion application ({application.get('application_number')}). Your application is now under final review.",
            event_type="fcc_interview_passed",
            reference_type="fcc_application",
            reference_id=app_id
        )
    else:
        await create_notification(
            user_id=user_id,
            subject="FCC Interview Result",
            message=f"Unfortunately, your interview for the Foreign Competency Conversion application ({application.get('application_number')}) was not successful. You may reapply after 90 days.",
            event_type="fcc_interview_failed",
            reference_type="fcc_application",
            reference_id=app_id
        )
    
    return {
        "message": "Interview result recorded successfully",
        "fcc_application_id": app_id,
        "interview_result": "pass" if passed else "fail",
        "new_status": new_status
    }


# ============ AUDIT PAYMENT ============

@api_router.post("/institution/audits/{audit_id}/pay")
async def pay_for_audit(
    audit_id: str,
    request: Request,
    current_user: Dict = Depends(get_current_user)
):
    """Institution pays for scheduled audit"""
    user_id = current_user.get("sub")
    
    # Get institution
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=403, detail="Not authorized - Institution admin only")
    
    # Get audit
    audit = await db.audit_schedules.find_one({"id": audit_id, "institution_id": institution["id"]}, {"_id": 0})
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found or not associated with your institution")
    
    if audit.get("payment_status") == "completed":
        raise HTTPException(status_code=400, detail="Audit payment already completed")
    
    if audit.get("status") not in ["scheduled", "pending_payment"]:
        raise HTTPException(status_code=400, detail="Audit is not pending payment")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Calculate audit fee based on audit type
    audit_fees = {
        "initial": 2000,
        "annual": 1500,
        "follow_up": 500,
        "special": 1000
    }
    audit_fee = audit_fees.get(audit.get("audit_type", "annual"), 1500)
    
    # Generate payment reference (MOCKED)
    payment_ref = f"AUD-PAY-{datetime.now().strftime('%Y%m%d')}-{generate_uuid()[:8].upper()}"
    
    # Update audit with payment
    await db.audit_schedules.update_one(
        {"id": audit_id},
        {"$set": {
            "payment_status": "completed",
            "payment_reference": payment_ref,
            "payment_amount": audit_fee,
            "payment_date": now,
            "status": "scheduled" if audit.get("status") == "pending_payment" else audit.get("status"),
            "updated_at": now
        }}
    )
    
    # Log audit
    await log_audit(
        user_id=user_id,
        user_email=current_user.get("email"),
        action_type="PAYMENT",
        module="audits",
        entity_type="audit_schedule",
        entity_id=audit_id,
        description=f"Paid for audit: {payment_ref}, Amount: RM {audit_fee}"
    )
    
    # Notify institution
    await create_notification(
        user_id=user_id,
        subject="Audit Payment Confirmed",
        message=f"Your payment of RM {audit_fee} for the {audit.get('audit_type', 'annual')} audit has been received. Reference: {payment_ref}. Audit Date: {audit.get('scheduled_date')}",
        notification_type="in_app"
    )
    
    # Notify staff
    await notify_users_by_role(
        role_types=["super_admin", "st_staff"],
        subject="Audit Payment Received",
        message=f"Institution {institution.get('name')} has paid for their {audit.get('audit_type', 'annual')} audit. Reference: {payment_ref}",
        metadata={"audit_id": audit_id, "institution_id": institution["id"]}
    )
    
    return {
        "message": "Audit payment successful",
        "payment_reference": payment_ref,
        "amount": audit_fee
    }


@api_router.get("/institution/audits/{audit_id}/payment-details")
async def get_audit_payment_details(
    audit_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """Get audit payment details for institution"""
    user_id = current_user.get("sub")
    
    institution = await db.institutions.find_one({"user_id": user_id}, {"_id": 0})
    if not institution:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    audit = await db.audit_schedules.find_one({"id": audit_id, "institution_id": institution["id"]}, {"_id": 0})
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
    
    audit_fees = {
        "initial": 2000,
        "annual": 1500,
        "follow_up": 500,
        "special": 1000
    }
    
    return {
        "audit_id": audit_id,
        "audit_type": audit.get("audit_type"),
        "scheduled_date": audit.get("scheduled_date"),
        "fee": audit_fees.get(audit.get("audit_type", "annual"), 1500),
        "payment_status": audit.get("payment_status", "pending"),
        "payment_reference": audit.get("payment_reference"),
        "payment_date": audit.get("payment_date")
    }


# ============ SEED DATA ============

@api_router.post("/seed")
async def seed_data():
    """Seed initial data for the system"""
    # Create system roles
    roles_to_create = [
        {
            "id": generate_uuid(),
            "role_name": "Super Admin",
            "role_type": "super_admin",
            "description": "Full system access",
            "permissions": [
                {"module_name": "all", "resource_type": "all", "can_create": True, "can_read": True, "can_update": True, "can_delete": True, "can_approve": True, "can_export": True}
            ],
            "requires_mfa": True,
            "session_timeout_minutes": 15,
            "is_system_role": True,
            "is_active": True
        },
        {
            "id": generate_uuid(),
            "role_name": "ST Staff",
            "role_type": "st_staff",
            "description": "Internal staff with review permissions",
            "permissions": [
                {"module_name": "exams", "resource_type": "application", "can_create": False, "can_read": True, "can_update": True, "can_delete": False, "can_approve": True, "can_export": True},
                {"module_name": "certificates", "resource_type": "certificate", "can_create": True, "can_read": True, "can_update": True, "can_delete": False, "can_approve": True, "can_export": True},
                {"module_name": "institutions", "resource_type": "accreditation", "can_create": False, "can_read": True, "can_update": True, "can_delete": False, "can_approve": True, "can_export": True},
            ],
            "requires_mfa": True,
            "session_timeout_minutes": 15,
            "is_system_role": True,
            "is_active": True
        },
        {
            "id": generate_uuid(),
            "role_name": "Interviewer",
            "role_type": "interviewer",
            "description": "Interview panel member",
            "permissions": [
                {"module_name": "interviews", "resource_type": "evaluation", "can_create": True, "can_read": True, "can_update": True, "can_delete": False, "can_approve": False, "can_export": False}
            ],
            "requires_mfa": True,
            "session_timeout_minutes": 30,
            "is_system_role": True,
            "is_active": True
        },
        {
            "id": generate_uuid(),
            "role_name": "Auditor",
            "role_type": "auditor",
            "description": "Institution auditor",
            "permissions": [
                {"module_name": "audits", "resource_type": "audit", "can_create": True, "can_read": True, "can_update": True, "can_delete": False, "can_approve": False, "can_export": True}
            ],
            "requires_mfa": True,
            "session_timeout_minutes": 30,
            "is_system_role": True,
            "is_active": True
        }
    ]
    
    for role_data in roles_to_create:
        existing = await db.roles.find_one({"role_type": role_data["role_type"]})
        if not existing:
            role_data["created_at"] = datetime.now(timezone.utc).isoformat()
            role_data["updated_at"] = datetime.now(timezone.utc).isoformat()
            await db.roles.insert_one(role_data)
    
    # Create exam types based on Gas Supply Regulations 1997
    exam_types_to_create = [
        {
            "name": "Gas Engineer Examination",
            "competency_class": "gas_engineer",
            "description": "For candidates with Degree + PE + 2 years experience",
            "exam_fee": 150.0,
            "registration_fee": 150.0,
            "duration_minutes": 180,
            "passing_score": 60,
            "eligibility_requirements": "Degree in relevant engineering field, Professional Engineer (PE) certification, minimum 2 years experience"
        },
        {
            "name": "Gas Engineer Supervisor Examination",
            "competency_class": "gas_engineer_supervisor",
            "description": "For candidates with Degree/Diploma + 2 years experience",
            "exam_fee": 100.0,
            "registration_fee": 100.0,
            "duration_minutes": 150,
            "passing_score": 60,
            "eligibility_requirements": "Degree or Diploma in relevant field, minimum 2 years experience"
        },
        {
            "name": "Gas Fitter Class I Examination",
            "competency_class": "gas_fitter_i",
            "description": "For candidates with 2 years as Class II",
            "exam_fee": 50.0,
            "registration_fee": 50.0,
            "duration_minutes": 120,
            "passing_score": 60,
            "eligibility_requirements": "Minimum 2 years experience as Gas Fitter Class II"
        },
        {
            "name": "Gas Fitter Class II Examination",
            "competency_class": "gas_fitter_ii",
            "description": "For candidates with 2 years as Class III",
            "exam_fee": 50.0,
            "registration_fee": 50.0,
            "duration_minutes": 120,
            "passing_score": 60,
            "eligibility_requirements": "Minimum 2 years experience as Gas Fitter Class III"
        },
        {
            "name": "Gas Fitter Class III Examination",
            "competency_class": "gas_fitter_iii",
            "description": "Entry level gas fitter examination",
            "exam_fee": 50.0,
            "registration_fee": 50.0,
            "duration_minutes": 90,
            "passing_score": 60,
            "eligibility_requirements": "Minimum 1 year experience in gas-related work"
        }
    ]
    
    for exam_data in exam_types_to_create:
        existing = await db.exam_types.find_one({"competency_class": exam_data["competency_class"]})
        if not existing:
            exam_data["id"] = generate_uuid()
            exam_data["is_active"] = True
            exam_data["created_at"] = datetime.now(timezone.utc).isoformat()
            exam_data["updated_at"] = datetime.now(timezone.utc).isoformat()
            await db.exam_types.insert_one(exam_data)
    
    # Create courses
    courses_to_create = [
        {"name": "Gas Engineering Technology", "code": "GET-001", "duration_hours": 120, "competency_class": "gas_engineer"},
        {"name": "Gas Fitting Fundamentals", "code": "GFF-001", "duration_hours": 80, "competency_class": "gas_fitter_iii"},
        {"name": "Advanced Gas Fitting", "code": "AGF-001", "duration_hours": 100, "competency_class": "gas_fitter_i"},
    ]
    
    for course_data in courses_to_create:
        existing = await db.courses.find_one({"code": course_data["code"]})
        if not existing:
            course_data["id"] = generate_uuid()
            course_data["is_active"] = True
            course_data["created_at"] = datetime.now(timezone.utc).isoformat()
            course_data["updated_at"] = datetime.now(timezone.utc).isoformat()
            await db.courses.insert_one(course_data)
    
    # Create demo super admin
    admin_role = await db.roles.find_one({"role_type": "super_admin"})
    existing_admin = await db.users.find_one({"email": "admin@st-energy.gov.my"})
    if not existing_admin and admin_role:
        admin_id = generate_uuid()
        admin = {
            "id": admin_id,
            "email": "admin@st-energy.gov.my",
            "password_hash": hash_password("Admin@123"),
            "first_name": "System",
            "last_name": "Administrator",
            "mfa_enabled": False,
            "is_active": True,
            "is_verified": True,
            "failed_attempts": 0,
            "role_ids": [admin_role["id"]],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(admin)
    
    return {"message": "Seed data created successfully"}


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
