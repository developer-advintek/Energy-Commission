"""
ST Energy Commission - Authentication Module
JWT Authentication with MFA support
"""
import os
import jwt
import pyotp
import bcrypt
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
from fastapi import HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# JWT Configuration
JWT_SECRET = os.environ.get("JWT_SECRET", "st-energy-commission-secret-key-2024")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

security = HTTPBearer()


def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def verify_password(password: str, hashed: str) -> bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token"""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(hours=JWT_EXPIRATION_HOURS))
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc)})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    """Decode and verify a JWT token"""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


def generate_mfa_secret() -> str:
    """Generate a new MFA secret"""
    return pyotp.random_base32()


def get_totp_uri(secret: str, email: str) -> str:
    """Get the TOTP URI for QR code generation"""
    return pyotp.totp.TOTP(secret).provisioning_uri(
        name=email,
        issuer_name="ST Energy Commission"
    )


def verify_mfa_code(secret: str, code: str) -> bool:
    """Verify an MFA code"""
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=1)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """Get the current user from the JWT token"""
    token = credentials.credentials
    payload = decode_token(token)
    return payload


def check_permission(user_permissions: list, module: str, action: str) -> bool:
    """Check if user has permission for a specific action on a module"""
    for perm in user_permissions:
        if perm.get("module_name") == module:
            action_key = f"can_{action}"
            return perm.get(action_key, False)
    return False


def require_permission(module: str, action: str):
    """Decorator to require specific permission"""
    async def permission_checker(
        current_user: Dict[str, Any] = Depends(get_current_user)
    ):
        permissions = current_user.get("permissions", [])
        if not check_permission(permissions, module, action):
            raise HTTPException(
                status_code=403,
                detail=f"Permission denied: {action} on {module}"
            )
        return current_user
    return permission_checker


def require_role(allowed_roles: list):
    """
    Dependency to require specific role(s) for accessing an endpoint.
    Checks the user's active_role from the JWT token.
    
    Usage:
        @router.get("/admin/users")
        async def list_users(current_user: Dict = Depends(require_role(['super_admin']))):
            ...
    """
    async def role_checker(
        current_user: Dict[str, Any] = Depends(get_current_user)
    ):
        # Get active_role from token (set during role selection at login)
        active_role = current_user.get("active_role")
        
        # If no active_role in token, fall back to checking role_ids
        if not active_role:
            # For backward compatibility, check role_ids
            # This should not happen in normal flow but handles edge cases
            raise HTTPException(
                status_code=403,
                detail="No active role selected. Please log in again."
            )
        
        # Check if the user's active role is in the allowed roles
        if active_role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail=f"Access denied. Required role: {', '.join(allowed_roles)}"
            )
        
        return current_user
    
    return role_checker


def get_client_ip(request: Request) -> str:
    """Get the client IP address from request"""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def get_user_agent(request: Request) -> str:
    """Get the user agent from request"""
    return request.headers.get("User-Agent", "unknown")
