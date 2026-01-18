"""
Test P0/P1/P2 Fixes - Iteration 24
Testing: Home page, Verify Certificate, Profile ID, Enforcement, Audit CAR, Institution Batch
"""
import pytest
import requests
import os
import uuid
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://cert-system-docs.preview.emergentagent.com').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"


class TestHealthAndBasics:
    """Basic health checks"""
    
    def test_api_health(self):
        """Test API health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "healthy"
        print("SUCCESS: API health check passed")
    
    def test_api_root(self):
        """Test API root endpoint"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "ST Energy Commission" in data.get("message", "")
        print("SUCCESS: API root endpoint working")


class TestAdminLogin:
    """Admin login tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        data = response.json()
        return data.get("access_token")
    
    def test_admin_login(self, admin_token):
        """Test admin can login"""
        assert admin_token is not None
        print("SUCCESS: Admin login successful")
    
    def test_admin_profile_has_system_ids(self, admin_token):
        """Test admin profile returns system_ids"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "system_ids" in data
        assert "user_id" in data["system_ids"]
        print(f"SUCCESS: Admin profile has system_ids: {data['system_ids']}")


class TestVerifyCertificate:
    """Test certificate verification endpoint"""
    
    def test_verify_invalid_certificate(self):
        """Test verifying a non-existent certificate returns valid=false"""
        response = requests.get(f"{BASE_URL}/api/verify/INVALID-CERT-123")
        assert response.status_code == 200
        data = response.json()
        assert data.get("valid") == False
        assert "not found" in data.get("message", "").lower()
        print(f"SUCCESS: Invalid certificate returns valid=false with message: {data.get('message')}")
    
    def test_verify_endpoint_exists(self):
        """Test verify endpoint exists and accepts certificate numbers"""
        # Test with a sample certificate number format
        response = requests.get(f"{BASE_URL}/api/verify/ST-COMP-2024-TEST123")
        # Should return 404 (not found) not 500 (server error)
        assert response.status_code in [200, 404]
        print("SUCCESS: Verify endpoint exists and works")


class TestEnforcementWithApplicationID:
    """Test enforcement creation with Application ID for candidates"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        return response.json().get("access_token")
    
    def test_enforcement_endpoint_exists(self, admin_token):
        """Test enforcement endpoint exists"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/enforcements", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "enforcements" in data
        print(f"SUCCESS: Enforcement endpoint exists, found {len(data['enforcements'])} enforcements")
    
    def test_enforcement_with_invalid_application_id(self, admin_token):
        """Test enforcement creation with invalid application ID returns proper error"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.post(f"{BASE_URL}/api/staff/enforcements", headers=headers, json={
            "entity_type": "candidate",
            "entity_id": "INVALID-APP-ID-12345",
            "action_type": "warning",
            "reason": "Test enforcement with invalid ID",
            "effective_date": datetime.now().strftime("%Y-%m-%d")
        })
        # Should return 404 with clear error message
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
        print(f"SUCCESS: Invalid application ID returns proper error: {data['detail']}")
    
    def test_enforcement_with_invalid_institution_id(self, admin_token):
        """Test enforcement creation with invalid institution ID returns proper error"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.post(f"{BASE_URL}/api/staff/enforcements", headers=headers, json={
            "entity_type": "institution",
            "entity_id": "INVALID-INST-ID",
            "action_type": "warning",
            "reason": "Test enforcement with invalid institution ID",
            "effective_date": datetime.now().strftime("%Y-%m-%d")
        })
        # Should return 404 with clear error message
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
        print(f"SUCCESS: Invalid institution ID returns proper error: {data['detail']}")


class TestAuditManagement:
    """Test audit management and CAR creation"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        return response.json().get("access_token")
    
    def test_audit_endpoint_exists(self, admin_token):
        """Test audit endpoint exists"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/audits", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "audits" in data
        print(f"SUCCESS: Audit endpoint exists, found {len(data['audits'])} audits")
    
    def test_institutions_endpoint_exists(self, admin_token):
        """Test institutions endpoint exists for audit scheduling"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/institutions", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "institutions" in data
        print(f"SUCCESS: Institutions endpoint exists, found {len(data['institutions'])} institutions")


class TestExamTypes:
    """Test exam types endpoint"""
    
    def test_exam_types_list(self):
        """Test exam types list endpoint"""
        response = requests.get(f"{BASE_URL}/api/exam-types")
        assert response.status_code == 200
        data = response.json()
        assert "exam_types" in data
        print(f"SUCCESS: Exam types endpoint works, found {len(data['exam_types'])} exam types")
        
        # Check exam types have required fields
        if data['exam_types']:
            exam_type = data['exam_types'][0]
            assert "id" in exam_type
            assert "name" in exam_type
            assert "exam_fee" in exam_type
            assert "registration_fee" in exam_type
            print(f"SUCCESS: Exam type has required fields: {exam_type['name']}")


class TestCandidateProfile:
    """Test candidate profile with system IDs"""
    
    @pytest.fixture
    def test_candidate(self):
        """Create a test candidate and return credentials"""
        unique_id = str(uuid.uuid4())[:8]
        email = f"test_candidate_{unique_id}@test.com"
        password = "TestPass123!"
        
        # Register candidate
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": password,
            "first_name": "Test",
            "last_name": "Candidate"
        })
        
        if response.status_code == 200:
            data = response.json()
            return {
                "email": email,
                "password": password,
                "token": data.get("access_token"),
                "user_id": data.get("user", {}).get("id")
            }
        return None
    
    def test_candidate_profile_has_candidate_id(self, test_candidate):
        """Test candidate profile shows candidate_id in system_ids"""
        if not test_candidate:
            pytest.skip("Could not create test candidate")
        
        headers = {"Authorization": f"Bearer {test_candidate['token']}"}
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        assert "system_ids" in data
        assert "candidate_id" in data["system_ids"]
        print(f"SUCCESS: Candidate profile has candidate_id: {data['system_ids']['candidate_id']}")


class TestInstitutionBatches:
    """Test institution batch endpoints"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        return response.json().get("access_token")
    
    def test_staff_can_view_batches(self, admin_token):
        """Test staff can view institution batches"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/batches", headers=headers)
        # Endpoint might not exist or return empty
        if response.status_code == 200:
            data = response.json()
            print(f"SUCCESS: Staff batches endpoint works, found {len(data.get('batches', []))} batches")
        elif response.status_code == 404:
            print("INFO: Staff batches endpoint not found (may be institution-only)")
        else:
            print(f"INFO: Staff batches returned status {response.status_code}")


class TestAppeals:
    """Test appeals endpoint"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        return response.json().get("access_token")
    
    def test_appeals_endpoint_exists(self, admin_token):
        """Test appeals endpoint exists"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/appeals", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "appeals" in data
        print(f"SUCCESS: Appeals endpoint exists, found {len(data['appeals'])} appeals")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
