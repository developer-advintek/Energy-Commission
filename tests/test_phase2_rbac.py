"""
Phase 2 RBAC Tests for ST Energy Commission System
Tests:
1. Token without active_role cannot access protected endpoints
2. GET /admin/users requires active_role=super_admin (returns 403 otherwise)
3. POST /admin/users requires active_role=super_admin
4. GET /staff/applications requires active_role in [super_admin, st_staff]
5. Candidate cannot access any admin or staff endpoints
6. Audit logging for all actions
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"


class TestTokenWithoutActiveRole:
    """Test that token without active_role cannot access protected endpoints"""
    
    def test_token_without_active_role_blocked_from_admin(self):
        """Token from login (before set-active-role) should be blocked from admin endpoints"""
        # Login - this returns a token WITHOUT active_role
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert login_response.status_code == 200
        
        # This token does NOT have active_role set
        token_without_role = login_response.json()["access_token"]
        
        # Try to access admin endpoint with token that has no active_role
        response = requests.get(
            f"{BASE_URL}/api/admin/users",
            headers={"Authorization": f"Bearer {token_without_role}"}
        )
        
        # Should be 403 because no active_role is set
        assert response.status_code == 403, f"Expected 403 for token without active_role, got {response.status_code}: {response.text}"
        print("✓ Token without active_role correctly blocked from /admin/users")
    
    def test_token_without_active_role_blocked_from_staff(self):
        """Token from login (before set-active-role) should be blocked from staff endpoints"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert login_response.status_code == 200
        
        token_without_role = login_response.json()["access_token"]
        
        response = requests.get(
            f"{BASE_URL}/api/staff/applications",
            headers={"Authorization": f"Bearer {token_without_role}"}
        )
        
        assert response.status_code == 403, f"Expected 403 for token without active_role, got {response.status_code}"
        print("✓ Token without active_role correctly blocked from /staff/applications")


class TestAdminEndpointsRequireSuperAdmin:
    """Test that admin endpoints require active_role=super_admin"""
    
    @pytest.fixture
    def admin_token_with_role(self):
        """Get admin token with active_role set to super_admin"""
        # Login
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        
        # Set active role to super_admin
        set_role_response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": "super_admin"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert set_role_response.status_code == 200
        return set_role_response.json()["access_token"]
    
    @pytest.fixture
    def candidate_token_with_role(self):
        """Get candidate token with active_role set"""
        timestamp = int(time.time())
        email = f"test_rbac_candidate_{timestamp}@test.com"
        
        # Register new candidate
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": "TestPass123!",
            "first_name": "RBAC",
            "last_name": "Test"
        })
        
        if register_response.status_code != 200:
            pytest.skip(f"Could not register candidate: {register_response.text}")
        
        token = register_response.json()["access_token"]
        
        # Set active role to candidate
        set_role_response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": "candidate"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        if set_role_response.status_code == 200:
            return set_role_response.json()["access_token"]
        return token  # Return original token if set-role fails
    
    def test_get_admin_users_with_super_admin(self, admin_token_with_role):
        """GET /admin/users should work with super_admin role"""
        response = requests.get(
            f"{BASE_URL}/api/admin/users",
            headers={"Authorization": f"Bearer {admin_token_with_role}"}
        )
        
        assert response.status_code == 200, f"Expected 200 for super_admin, got {response.status_code}"
        data = response.json()
        assert "users" in data, "Response should contain 'users' key"
        print(f"✓ GET /admin/users works with super_admin (found {len(data['users'])} users)")
    
    def test_get_admin_users_with_candidate_returns_403(self, candidate_token_with_role):
        """GET /admin/users should return 403 for candidate"""
        response = requests.get(
            f"{BASE_URL}/api/admin/users",
            headers={"Authorization": f"Bearer {candidate_token_with_role}"}
        )
        
        assert response.status_code == 403, f"Expected 403 for candidate, got {response.status_code}"
        print("✓ GET /admin/users correctly returns 403 for candidate")
    
    def test_post_admin_users_with_super_admin(self, admin_token_with_role):
        """POST /admin/users should work with super_admin role"""
        timestamp = int(time.time())
        response = requests.post(
            f"{BASE_URL}/api/admin/users",
            json={
                "email": f"test_admin_create_{timestamp}@test.com",
                "password": "TestPass123!",
                "first_name": "Admin",
                "last_name": "Created",
                "role_type": "candidate"
            },
            headers={"Authorization": f"Bearer {admin_token_with_role}"}
        )
        
        assert response.status_code == 200, f"Expected 200 for super_admin creating user, got {response.status_code}: {response.text}"
        print("✓ POST /admin/users works with super_admin")
    
    def test_post_admin_users_with_candidate_returns_403(self, candidate_token_with_role):
        """POST /admin/users should return 403 for candidate"""
        timestamp = int(time.time())
        response = requests.post(
            f"{BASE_URL}/api/admin/users",
            json={
                "email": f"hacker_{timestamp}@test.com",
                "password": "HackPass123!",
                "first_name": "Hacker",
                "last_name": "Test",
                "role_type": "super_admin"
            },
            headers={"Authorization": f"Bearer {candidate_token_with_role}"}
        )
        
        assert response.status_code == 403, f"Expected 403 for candidate creating user, got {response.status_code}"
        print("✓ POST /admin/users correctly returns 403 for candidate")
    
    def test_get_admin_roles_with_super_admin(self, admin_token_with_role):
        """GET /admin/roles should work with super_admin role"""
        response = requests.get(
            f"{BASE_URL}/api/admin/roles",
            headers={"Authorization": f"Bearer {admin_token_with_role}"}
        )
        
        assert response.status_code == 200, f"Expected 200 for super_admin, got {response.status_code}"
        print("✓ GET /admin/roles works with super_admin")
    
    def test_get_admin_roles_with_candidate_returns_403(self, candidate_token_with_role):
        """GET /admin/roles should return 403 for candidate"""
        response = requests.get(
            f"{BASE_URL}/api/admin/roles",
            headers={"Authorization": f"Bearer {candidate_token_with_role}"}
        )
        
        assert response.status_code == 403, f"Expected 403 for candidate, got {response.status_code}"
        print("✓ GET /admin/roles correctly returns 403 for candidate")


class TestStaffEndpointsRequireStaffOrAdmin:
    """Test that staff endpoints require active_role in [super_admin, st_staff]"""
    
    @pytest.fixture
    def admin_token_with_role(self):
        """Get admin token with active_role set to super_admin"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        
        set_role_response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": "super_admin"},
            headers={"Authorization": f"Bearer {token}"}
        )
        assert set_role_response.status_code == 200
        return set_role_response.json()["access_token"]
    
    @pytest.fixture
    def candidate_token_with_role(self):
        """Get candidate token with active_role set"""
        timestamp = int(time.time())
        email = f"test_staff_rbac_{timestamp}@test.com"
        
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": "TestPass123!",
            "first_name": "Staff",
            "last_name": "RBAC"
        })
        
        if register_response.status_code != 200:
            pytest.skip(f"Could not register candidate: {register_response.text}")
        
        token = register_response.json()["access_token"]
        
        set_role_response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": "candidate"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        if set_role_response.status_code == 200:
            return set_role_response.json()["access_token"]
        return token
    
    def test_get_staff_applications_with_super_admin(self, admin_token_with_role):
        """GET /staff/applications should work with super_admin role"""
        response = requests.get(
            f"{BASE_URL}/api/staff/applications",
            headers={"Authorization": f"Bearer {admin_token_with_role}"}
        )
        
        assert response.status_code == 200, f"Expected 200 for super_admin, got {response.status_code}"
        print("✓ GET /staff/applications works with super_admin")
    
    def test_get_staff_applications_with_candidate_returns_403(self, candidate_token_with_role):
        """GET /staff/applications should return 403 for candidate"""
        response = requests.get(
            f"{BASE_URL}/api/staff/applications",
            headers={"Authorization": f"Bearer {candidate_token_with_role}"}
        )
        
        assert response.status_code == 403, f"Expected 403 for candidate, got {response.status_code}"
        print("✓ GET /staff/applications correctly returns 403 for candidate")


class TestAuditLogging:
    """Test that all actions are logged"""
    
    def test_audit_logs_accessible_by_admin(self):
        """Admin should be able to access audit logs"""
        # Login and set role
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        token = login_response.json()["access_token"]
        
        set_role_response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": "super_admin"},
            headers={"Authorization": f"Bearer {token}"}
        )
        admin_token = set_role_response.json()["access_token"]
        
        # Access audit logs
        response = requests.get(
            f"{BASE_URL}/api/admin/audit-logs?limit=10",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200, f"Expected 200 for admin accessing audit logs, got {response.status_code}"
        data = response.json()
        assert "logs" in data, "Response should contain 'logs' key"
        print(f"✓ Admin can access audit logs (found {len(data['logs'])} logs)")
    
    def test_audit_logs_blocked_for_candidate(self):
        """Candidate should NOT be able to access audit logs"""
        timestamp = int(time.time())
        email = f"test_audit_rbac_{timestamp}@test.com"
        
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": "TestPass123!",
            "first_name": "Audit",
            "last_name": "Test"
        })
        
        if register_response.status_code != 200:
            pytest.skip("Could not register candidate")
        
        token = register_response.json()["access_token"]
        
        # Set active role
        set_role_response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": "candidate"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        candidate_token = set_role_response.json()["access_token"] if set_role_response.status_code == 200 else token
        
        # Try to access audit logs
        response = requests.get(
            f"{BASE_URL}/api/admin/audit-logs",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        assert response.status_code == 403, f"Expected 403 for candidate accessing audit logs, got {response.status_code}"
        print("✓ Candidate correctly blocked from audit logs")


class TestCandidateCannotAccessAnyAdminOrStaffEndpoints:
    """Comprehensive test that candidate cannot access ANY admin or staff endpoints"""
    
    @pytest.fixture
    def candidate_token(self):
        """Get candidate token with active_role set"""
        timestamp = int(time.time())
        email = f"test_comprehensive_{timestamp}@test.com"
        
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": "TestPass123!",
            "first_name": "Comprehensive",
            "last_name": "Test"
        })
        
        if register_response.status_code != 200:
            pytest.skip("Could not register candidate")
        
        token = register_response.json()["access_token"]
        
        set_role_response = requests.post(
            f"{BASE_URL}/api/auth/set-active-role",
            json={"role_type": "candidate"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        return set_role_response.json()["access_token"] if set_role_response.status_code == 200 else token
    
    def test_candidate_blocked_from_all_admin_endpoints(self, candidate_token):
        """Test candidate is blocked from all admin endpoints"""
        admin_endpoints = [
            ("GET", "/api/admin/users"),
            ("GET", "/api/admin/roles"),
            ("GET", "/api/admin/audit-logs"),
        ]
        
        blocked_count = 0
        for method, endpoint in admin_endpoints:
            if method == "GET":
                response = requests.get(
                    f"{BASE_URL}{endpoint}",
                    headers={"Authorization": f"Bearer {candidate_token}"}
                )
            
            if response.status_code == 403:
                blocked_count += 1
                print(f"  ✓ {method} {endpoint} - blocked (403)")
            else:
                print(f"  ✗ {method} {endpoint} - NOT blocked (got {response.status_code})")
        
        assert blocked_count == len(admin_endpoints), f"Only {blocked_count}/{len(admin_endpoints)} admin endpoints blocked"
        print(f"✓ Candidate blocked from all {len(admin_endpoints)} admin endpoints")
    
    def test_candidate_blocked_from_staff_endpoints(self, candidate_token):
        """Test candidate is blocked from staff endpoints"""
        staff_endpoints = [
            ("GET", "/api/staff/applications"),
        ]
        
        blocked_count = 0
        for method, endpoint in staff_endpoints:
            if method == "GET":
                response = requests.get(
                    f"{BASE_URL}{endpoint}",
                    headers={"Authorization": f"Bearer {candidate_token}"}
                )
            
            if response.status_code == 403:
                blocked_count += 1
                print(f"  ✓ {method} {endpoint} - blocked (403)")
            else:
                print(f"  ✗ {method} {endpoint} - NOT blocked (got {response.status_code})")
        
        assert blocked_count == len(staff_endpoints), f"Only {blocked_count}/{len(staff_endpoints)} staff endpoints blocked"
        print(f"✓ Candidate blocked from all {len(staff_endpoints)} staff endpoints")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
