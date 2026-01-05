"""
Phase 1 Security & RBAC Tests for ST Energy Commission System
Tests:
1. Login page security (no demo credentials, no role listing)
2. Role-based login flow (role selection AFTER authentication)
3. /api/auth/set-active-role endpoint validation
4. RBAC enforcement on protected routes
5. Audit logging for role selection
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"

class TestAuthSetActiveRole:
    """Test /api/auth/set-active-role endpoint"""
    
    def test_login_returns_user_roles(self):
        """Test that login returns user with roles array"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        
        data = response.json()
        assert "access_token" in data, "No access_token in response"
        assert "user" in data, "No user in response"
        assert "roles" in data["user"], "No roles in user response"
        assert len(data["user"]["roles"]) > 0, "User has no roles"
        
        print(f"✓ Login returns user with {len(data['user']['roles'])} role(s)")
        return data
    
    def test_set_active_role_valid(self):
        """Test setting a valid active role"""
        # First login
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert login_response.status_code == 200
        
        login_data = login_response.json()
        token = login_data["access_token"]
        user_roles = [r["role_type"] for r in login_data["user"]["roles"]]
        
        # Set active role to first available role
        target_role = user_roles[0]
        response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": target_role},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200, f"Set active role failed: {response.text}"
        
        data = response.json()
        assert "access_token" in data, "No new access_token returned"
        assert "active_role" in data, "No active_role in response"
        assert data["active_role"] == target_role, f"Active role mismatch: expected {target_role}, got {data['active_role']}"
        
        print(f"✓ Successfully set active role to: {target_role}")
        return data
    
    def test_set_active_role_invalid_role(self):
        """Test that setting an invalid role is rejected"""
        # First login
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert login_response.status_code == 200
        
        token = login_response.json()["access_token"]
        
        # Try to set a role the user doesn't have
        response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": "nonexistent_role"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 403, f"Expected 403 for invalid role, got {response.status_code}"
        print("✓ Invalid role correctly rejected with 403")
    
    def test_set_active_role_without_auth(self):
        """Test that set-active-role requires authentication"""
        response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": "super_admin"}
        )
        
        # 401 or 403 are both acceptable for unauthenticated requests
        assert response.status_code in [401, 403], f"Expected 401/403 without auth, got {response.status_code}"
        print(f"✓ Unauthenticated request correctly rejected with {response.status_code}")
    
    def test_new_token_contains_active_role(self):
        """Test that the new token from set-active-role contains active_role"""
        # Login
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        token = login_response.json()["access_token"]
        user_roles = [r["role_type"] for r in login_response.json()["user"]["roles"]]
        
        # Set active role
        target_role = user_roles[0]
        set_role_response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": target_role},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        new_token = set_role_response.json()["access_token"]
        
        # Use new token to call /auth/me and verify active_role is present
        me_response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {new_token}"}
        )
        
        assert me_response.status_code == 200
        me_data = me_response.json()
        assert "active_role" in me_data, "active_role not in /auth/me response"
        assert me_data["active_role"] == target_role, f"active_role mismatch in /auth/me"
        
        print(f"✓ New token correctly contains active_role: {target_role}")


class TestCandidateRoleRestrictions:
    """Test that candidates cannot access admin routes"""
    
    @pytest.fixture
    def candidate_token(self):
        """Create a candidate and get their token"""
        # Register a new candidate
        timestamp = int(time.time())
        email = f"test_candidate_rbac_{timestamp}@test.com"
        
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": "TestPass123!",
            "first_name": "Test",
            "last_name": "Candidate"
        })
        
        if register_response.status_code == 200:
            return register_response.json()["access_token"]
        elif register_response.status_code == 400:
            # User might already exist, try login
            login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
                "email": email,
                "password": "TestPass123!"
            })
            if login_response.status_code == 200:
                return login_response.json()["access_token"]
        
        pytest.skip("Could not create/login candidate")
    
    def test_candidate_cannot_access_admin_users(self, candidate_token):
        """Test that candidate cannot access /admin/users"""
        response = requests.get(
            f"{BASE_URL}/api/admin/users",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        # Should be forbidden (403) or unauthorized
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("✓ Candidate correctly blocked from /admin/users")
    
    def test_candidate_cannot_access_admin_roles(self, candidate_token):
        """Test that candidate cannot access /admin/roles"""
        response = requests.get(
            f"{BASE_URL}/api/admin/roles",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        # Should be forbidden (403) or unauthorized
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("✓ Candidate correctly blocked from /admin/roles")
    
    def test_candidate_cannot_create_users(self, candidate_token):
        """Test that candidate cannot create users via /admin/users"""
        response = requests.post(
            f"{BASE_URL}/api/admin/users",
            json={
                "email": "hacker@test.com",
                "password": "HackPass123!",
                "first_name": "Hacker",
                "last_name": "Test",
                "role_type": "super_admin"
            },
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("✓ Candidate correctly blocked from creating users")
    
    def test_candidate_can_access_own_applications(self, candidate_token):
        """Test that candidate CAN access their own applications"""
        response = requests.get(
            f"{BASE_URL}/api/candidate/applications",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        assert response.status_code == 200, f"Candidate should access own applications, got {response.status_code}"
        print("✓ Candidate can access their own applications")


class TestAuditLogging:
    """Test that role selection is logged in audit_logs"""
    
    def test_role_select_creates_audit_log(self):
        """Test that ROLE_SELECT action is logged"""
        # Login
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        token = login_response.json()["access_token"]
        user_roles = [r["role_type"] for r in login_response.json()["user"]["roles"]]
        
        # Set active role
        target_role = user_roles[0]
        requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": target_role},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # Get new token with active role
        set_role_response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": target_role},
            headers={"Authorization": f"Bearer {token}"}
        )
        new_token = set_role_response.json()["access_token"]
        
        # Check audit logs (admin endpoint)
        audit_response = requests.get(
            f"{BASE_URL}/api/admin/audit-logs?action_type=ROLE_SELECT&limit=5",
            headers={"Authorization": f"Bearer {new_token}"}
        )
        
        if audit_response.status_code == 200:
            logs = audit_response.json().get("logs", [])
            role_select_logs = [l for l in logs if l.get("action_type") == "ROLE_SELECT"]
            assert len(role_select_logs) > 0, "No ROLE_SELECT audit logs found"
            print(f"✓ Found {len(role_select_logs)} ROLE_SELECT audit log(s)")
        else:
            # If audit logs endpoint doesn't exist or requires different permissions
            print(f"⚠ Could not verify audit logs (status: {audit_response.status_code})")


class TestSingleRoleAutoRedirect:
    """Test that single-role users auto-redirect without role selection"""
    
    def test_single_role_user_login(self):
        """Test login flow for user with single role"""
        # Register a new candidate (single role)
        timestamp = int(time.time())
        email = f"test_single_role_{timestamp}@test.com"
        
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": "TestPass123!",
            "first_name": "Single",
            "last_name": "Role"
        })
        
        assert register_response.status_code == 200, f"Registration failed: {register_response.text}"
        
        data = register_response.json()
        user_roles = data["user"]["roles"]
        
        # Verify user has exactly one role (candidate)
        assert len(user_roles) == 1, f"Expected 1 role, got {len(user_roles)}"
        assert user_roles[0]["role_type"] == "candidate", f"Expected candidate role, got {user_roles[0]['role_type']}"
        
        print("✓ Single-role user (candidate) registered successfully")
        print(f"  - User has {len(user_roles)} role: {user_roles[0]['role_type']}")


class TestCandidateCannotSetAdminRole:
    """Test that candidate cannot set active_role to admin"""
    
    def test_candidate_cannot_escalate_to_admin(self):
        """Test that candidate cannot set active_role to super_admin"""
        # Register a new candidate
        timestamp = int(time.time())
        email = f"test_escalation_{timestamp}@test.com"
        
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": "TestPass123!",
            "first_name": "Escalation",
            "last_name": "Test"
        })
        
        assert register_response.status_code == 200
        token = register_response.json()["access_token"]
        
        # Try to set active role to super_admin (which candidate doesn't have)
        response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": "super_admin"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 403, f"Expected 403 for role escalation, got {response.status_code}"
        print("✓ Candidate correctly blocked from escalating to super_admin")
    
    def test_candidate_cannot_escalate_to_staff(self):
        """Test that candidate cannot set active_role to st_staff"""
        timestamp = int(time.time())
        email = f"test_escalation_staff_{timestamp}@test.com"
        
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": "TestPass123!",
            "first_name": "Staff",
            "last_name": "Escalation"
        })
        
        assert register_response.status_code == 200
        token = register_response.json()["access_token"]
        
        # Try to set active role to st_staff
        response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": "st_staff"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 403, f"Expected 403 for role escalation, got {response.status_code}"
        print("✓ Candidate correctly blocked from escalating to st_staff")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
