"""
ST Energy Commission - Backend API Tests
Tests for authentication, admin operations, exam management, and certificate verification
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://energycert-portal.preview.emergentagent.com')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"

class TestHealthEndpoints:
    """Health check and basic API tests"""
    
    def test_api_root(self):
        """Test API root endpoint"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert data["status"] == "operational"
        print(f"✓ API root: {data['message']}")
    
    def test_health_check(self):
        """Test health check endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        print(f"✓ Health check: {data['status']}")


class TestAuthentication:
    """Authentication flow tests"""
    
    def test_admin_login_success(self):
        """Test admin login with valid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        assert data["user"]["email"] == ADMIN_EMAIL
        assert data["requires_mfa"] == False
        assert len(data["user"]["roles"]) > 0
        assert data["user"]["roles"][0]["role_type"] == "super_admin"
        print(f"✓ Admin login successful: {data['user']['email']}")
        return data["access_token"]
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "invalid@test.com",
            "password": "wrongpassword"
        })
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        print(f"✓ Invalid login rejected: {data['detail']}")
    
    def test_register_new_candidate(self):
        """Test candidate registration"""
        unique_email = f"test_candidate_{int(time.time())}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": "TestPass123!",
            "first_name": "Test",
            "last_name": "Candidate",
            "phone": "+60123456789"
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        assert data["user"]["email"] == unique_email
        assert data["user"]["roles"][0]["role_type"] == "candidate"
        print(f"✓ Candidate registered: {unique_email}")
        return data["access_token"], data["user"]
    
    def test_register_duplicate_email(self):
        """Test registration with existing email"""
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": ADMIN_EMAIL,
            "password": "TestPass123!",
            "first_name": "Test",
            "last_name": "User"
        })
        assert response.status_code == 400
        data = response.json()
        assert "already registered" in data["detail"].lower()
        print(f"✓ Duplicate email rejected")
    
    def test_get_current_user(self):
        """Test getting current user profile"""
        # First login
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        token = login_response.json()["access_token"]
        
        # Get profile
        response = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == ADMIN_EMAIL
        assert "roles" in data
        assert "permissions" in data
        print(f"✓ Current user profile retrieved: {data['email']}")


class TestAdminUserManagement:
    """Admin user management tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_list_users(self, admin_token):
        """Test listing all users"""
        response = requests.get(f"{BASE_URL}/api/admin/users", headers={
            "Authorization": f"Bearer {admin_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "users" in data
        assert "total" in data
        assert isinstance(data["users"], list)
        print(f"✓ Users listed: {data['total']} total users")
    
    def test_list_users_with_role_filter(self, admin_token):
        """Test listing users filtered by role"""
        response = requests.get(f"{BASE_URL}/api/admin/users?role_type=candidate", headers={
            "Authorization": f"Bearer {admin_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "users" in data
        print(f"✓ Filtered users by role: {len(data['users'])} candidates")
    
    def test_create_user(self, admin_token):
        """Test creating a new user via admin"""
        unique_email = f"test_admin_created_{int(time.time())}@test.com"
        response = requests.post(f"{BASE_URL}/api/admin/users", 
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "email": unique_email,
                "password": "TestPass123!",
                "first_name": "Admin",
                "last_name": "Created",
                "phone": "+60123456789",
                "role_type": "candidate"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "message" in data
        print(f"✓ User created via admin: {unique_email}")
        return data["id"]
    
    def test_toggle_user_status(self, admin_token):
        """Test activating/deactivating a user"""
        # First create a user
        unique_email = f"test_toggle_{int(time.time())}@test.com"
        create_response = requests.post(f"{BASE_URL}/api/admin/users",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "email": unique_email,
                "password": "TestPass123!",
                "first_name": "Toggle",
                "last_name": "Test",
                "role_type": "candidate"
            }
        )
        user_id = create_response.json()["id"]
        
        # Deactivate user
        response = requests.put(f"{BASE_URL}/api/admin/users/{user_id}/status?is_active=false",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        print(f"✓ User status toggled: deactivated")
        
        # Reactivate user
        response = requests.put(f"{BASE_URL}/api/admin/users/{user_id}/status?is_active=true",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        print(f"✓ User status toggled: reactivated")


class TestRoleManagement:
    """Role management tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_list_roles(self, admin_token):
        """Test listing all roles"""
        response = requests.get(f"{BASE_URL}/api/admin/roles", headers={
            "Authorization": f"Bearer {admin_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "roles" in data
        assert len(data["roles"]) >= 1  # At least admin role
        print(f"✓ Roles listed: {len(data['roles'])} roles")
        
        # Verify role structure
        for role in data["roles"]:
            assert "id" in role
            assert "role_name" in role
            assert "role_type" in role
            assert "permissions" in role


class TestExamTypeManagement:
    """Exam type management tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_list_exam_types(self, admin_token):
        """Test listing exam types"""
        response = requests.get(f"{BASE_URL}/api/exam-types", headers={
            "Authorization": f"Bearer {admin_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "exam_types" in data
        print(f"✓ Exam types listed: {len(data['exam_types'])} types")
        
        # Verify exam type structure
        if len(data["exam_types"]) > 0:
            exam = data["exam_types"][0]
            assert "id" in exam
            assert "name" in exam
            assert "competency_class" in exam
            assert "exam_fee" in exam
    
    def test_create_exam_type(self, admin_token):
        """Test creating a new exam type"""
        response = requests.post(f"{BASE_URL}/api/admin/exam-types",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "name": f"Test Exam Type {int(time.time())}",
                "competency_class": "gas_fitter_iii",
                "description": "Test exam type for automated testing",
                "duration_minutes": 90,
                "passing_score": 65,
                "eligibility_requirements": "Test requirements"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "message" in data
        print(f"✓ Exam type created: {data['id']}")
        return data["id"]


class TestExamSessionManagement:
    """Exam session management tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_list_exam_sessions(self, admin_token):
        """Test listing exam sessions"""
        response = requests.get(f"{BASE_URL}/api/exam-sessions", headers={
            "Authorization": f"Bearer {admin_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data
        print(f"✓ Exam sessions listed: {len(data['sessions'])} sessions")
    
    def test_create_exam_session(self, admin_token):
        """Test creating a new exam session"""
        # First get an exam type
        exam_types_response = requests.get(f"{BASE_URL}/api/exam-types", headers={
            "Authorization": f"Bearer {admin_token}"
        })
        exam_types = exam_types_response.json()["exam_types"]
        
        if len(exam_types) == 0:
            pytest.skip("No exam types available")
        
        exam_type_id = exam_types[0]["id"]
        
        response = requests.post(f"{BASE_URL}/api/admin/exam-sessions",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "exam_type_id": exam_type_id,
                "session_date": "2026-03-15",
                "start_time": "09:00",
                "end_time": "12:00",
                "venue": "ST Training Center, Putrajaya",
                "capacity": 30
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "message" in data
        print(f"✓ Exam session created: {data['id']}")


class TestCertificateVerification:
    """Certificate verification tests (public endpoint)"""
    
    def test_verify_nonexistent_certificate(self):
        """Test verifying a non-existent certificate"""
        response = requests.get(f"{BASE_URL}/api/verify/INVALID-CERT-123")
        assert response.status_code == 200
        data = response.json()
        assert data["valid"] == False
        assert "not found" in data["message"].lower()
        print(f"✓ Non-existent certificate verification: {data['message']}")
    
    def test_verify_certificate_endpoint_accessible(self):
        """Test that certificate verification endpoint is publicly accessible"""
        response = requests.get(f"{BASE_URL}/api/verify/TEST-CERT")
        # Should return 200 even for invalid cert (returns valid: false)
        assert response.status_code == 200
        print(f"✓ Certificate verification endpoint is publicly accessible")


class TestDashboardStats:
    """Dashboard statistics tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_admin_dashboard_stats(self, admin_token):
        """Test admin dashboard statistics"""
        response = requests.get(f"{BASE_URL}/api/dashboard/stats", headers={
            "Authorization": f"Bearer {admin_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "stats" in data
        # Admin should have these stats
        stats = data["stats"]
        print(f"✓ Admin dashboard stats: {stats}")


class TestNotifications:
    """Notification tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_list_notifications(self, admin_token):
        """Test listing notifications"""
        response = requests.get(f"{BASE_URL}/api/notifications", headers={
            "Authorization": f"Bearer {admin_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "notifications" in data
        assert "total" in data
        assert "unread_count" in data
        print(f"✓ Notifications listed: {data['total']} total, {data['unread_count']} unread")


class TestAuditLogs:
    """Audit log tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json()["access_token"]
    
    def test_list_audit_logs(self, admin_token):
        """Test listing audit logs"""
        response = requests.get(f"{BASE_URL}/api/admin/audit-logs", headers={
            "Authorization": f"Bearer {admin_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "logs" in data
        assert "total" in data
        print(f"✓ Audit logs listed: {data['total']} total logs")


class TestSessionPersistence:
    """Session persistence tests - verify JWT token works after refresh"""
    
    def test_token_persistence_simulation(self):
        """Test that token can be used for multiple requests (simulating page refresh)"""
        # Login and get token
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        
        # First request with token
        response1 = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {token}"
        })
        assert response1.status_code == 200
        user1 = response1.json()
        
        # Simulate page refresh - use same token again
        time.sleep(1)  # Small delay to simulate refresh
        
        response2 = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {token}"
        })
        assert response2.status_code == 200
        user2 = response2.json()
        
        # Verify same user data
        assert user1["id"] == user2["id"]
        assert user1["email"] == user2["email"]
        print(f"✓ Token persistence verified: same user after simulated refresh")
    
    def test_token_works_for_protected_routes(self):
        """Test that token works for various protected routes"""
        # Login and get token
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Test multiple protected endpoints
        endpoints = [
            "/api/auth/me",
            "/api/admin/users",
            "/api/admin/roles",
            "/api/exam-types",
            "/api/dashboard/stats",
            "/api/notifications"
        ]
        
        for endpoint in endpoints:
            response = requests.get(f"{BASE_URL}{endpoint}", headers=headers)
            assert response.status_code == 200, f"Failed for {endpoint}"
            print(f"✓ Token works for {endpoint}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
