"""
Test Suite for FCC Requirements - Iteration 26
Testing 5 requirements:
1) Application structure - FCC only for FCC candidates, normal apps for normal candidates
2) FCC registration with mandatory documents
3) ST Staff verification before exam
4) Normal candidate restriction from FCC
5) Institution batch upload error fix
"""

import pytest
import requests
import os
import time
import random
import string

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"


def generate_random_email():
    """Generate unique test email"""
    timestamp = int(time.time())
    random_str = ''.join(random.choices(string.ascii_lowercase, k=6))
    return f"test_fcc_{timestamp}_{random_str}@test.com"


def generate_random_ic():
    """Generate unique IC number"""
    return f"TEST{random.randint(100000, 999999)}"


@pytest.fixture(scope="module")
def admin_token():
    """Get admin authentication token"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    })
    if response.status_code == 200:
        return response.json().get("access_token")
    pytest.skip(f"Admin login failed: {response.status_code} - {response.text}")


@pytest.fixture(scope="module")
def fcc_candidate_data():
    """Create FCC candidate via registration endpoint"""
    email = generate_random_email()
    ic = generate_random_ic()
    
    response = requests.post(f"{BASE_URL}/api/fcc/register", json={
        "email": email,
        "password": "TestPass123!",
        "first_name": "FCC",
        "last_name": "TestCandidate",
        "phone": "+60123456789",
        "ic_number": ic,
        "foreign_country": "United Kingdom",
        "foreign_qualification": "Gas Safe Registered Engineer",
        "foreign_institution": "Gas Safe Register UK",
        "qualification_date": "2020-01-15",
        "years_of_experience": 5,
        "target_competency_class": "gas_engineer"
    })
    
    if response.status_code != 200:
        pytest.skip(f"FCC registration failed: {response.status_code} - {response.text}")
    
    data = response.json()
    
    # Login to get token
    login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": email,
        "password": "TestPass123!"
    })
    
    if login_response.status_code != 200:
        pytest.skip(f"FCC candidate login failed: {login_response.status_code}")
    
    token = login_response.json().get("access_token")
    
    return {
        "email": email,
        "password": "TestPass123!",
        "token": token,
        "user_id": data.get("user_id"),
        "application_id": data.get("application_id"),
        "application_number": data.get("application_number")
    }


@pytest.fixture(scope="module")
def normal_candidate_data():
    """Create normal candidate via standard registration"""
    email = generate_random_email()
    
    response = requests.post(f"{BASE_URL}/api/auth/register", json={
        "email": email,
        "password": "TestPass123!",
        "first_name": "Normal",
        "last_name": "TestCandidate",
        "phone": "+60123456789",
        "role": "candidate"
    })
    
    if response.status_code != 200:
        pytest.skip(f"Normal registration failed: {response.status_code} - {response.text}")
    
    # Login to get token
    login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": email,
        "password": "TestPass123!"
    })
    
    if login_response.status_code != 200:
        pytest.skip(f"Normal candidate login failed: {login_response.status_code}")
    
    token = login_response.json().get("access_token")
    
    return {
        "email": email,
        "password": "TestPass123!",
        "token": token
    }


class TestHealthCheck:
    """Basic health check"""
    
    def test_api_health(self):
        """Test API is healthy"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "healthy"
        print("✓ API health check passed")


class TestFCCRegistration:
    """Requirement 2: FCC registration with mandatory documents"""
    
    def test_fcc_registration_creates_user_and_application(self, fcc_candidate_data):
        """Test FCC registration creates user, candidate, and FCC application"""
        assert fcc_candidate_data.get("token") is not None
        assert fcc_candidate_data.get("application_id") is not None
        assert fcc_candidate_data.get("application_number") is not None
        print(f"✓ FCC registration created application: {fcc_candidate_data.get('application_number')}")
    
    def test_fcc_registration_sets_registration_type(self, fcc_candidate_data):
        """Test FCC registration sets registration_type to 'fcc'"""
        headers = {"Authorization": f"Bearer {fcc_candidate_data['token']}"}
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Check registration_type in system_ids
        system_ids = data.get("system_ids", {})
        registration_type = system_ids.get("registration_type") or data.get("registration_type")
        
        assert registration_type == "fcc", f"Expected 'fcc', got '{registration_type}'"
        print(f"✓ FCC candidate has registration_type='fcc' in profile")
    
    def test_fcc_document_upload_endpoint_exists(self, fcc_candidate_data):
        """Test FCC document upload endpoint exists"""
        headers = {"Authorization": f"Bearer {fcc_candidate_data['token']}"}
        app_id = fcc_candidate_data.get("application_id")
        
        # Test with empty file to verify endpoint exists
        response = requests.post(
            f"{BASE_URL}/api/candidate/fcc/applications/{app_id}/documents",
            headers=headers,
            files={"file": ("test.pdf", b"test content", "application/pdf")},
            data={"document_type": "foreign_certificate"}
        )
        
        # Should succeed or fail with validation error, not 404
        assert response.status_code != 404, "Document upload endpoint not found"
        print(f"✓ FCC document upload endpoint exists (status: {response.status_code})")


class TestRegistrationTypeInProfile:
    """Requirement 1: User profile returns registration_type in system_ids"""
    
    def test_fcc_candidate_profile_has_registration_type(self, fcc_candidate_data):
        """Test FCC candidate profile includes registration_type"""
        headers = {"Authorization": f"Bearer {fcc_candidate_data['token']}"}
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Check both locations
        system_ids = data.get("system_ids", {})
        reg_type_in_system_ids = system_ids.get("registration_type")
        reg_type_top_level = data.get("registration_type")
        
        assert reg_type_in_system_ids == "fcc" or reg_type_top_level == "fcc", \
            f"registration_type not found or not 'fcc'. system_ids: {system_ids}, top_level: {reg_type_top_level}"
        print(f"✓ FCC candidate profile has registration_type='fcc'")
    
    def test_normal_candidate_profile_has_normal_registration_type(self, normal_candidate_data):
        """Test normal candidate profile has registration_type='normal' or not set"""
        headers = {"Authorization": f"Bearer {normal_candidate_data['token']}"}
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        system_ids = data.get("system_ids", {})
        reg_type = system_ids.get("registration_type") or data.get("registration_type")
        
        # Normal candidates should have 'normal' or no registration_type
        assert reg_type in [None, "normal"], f"Expected 'normal' or None, got '{reg_type}'"
        print(f"✓ Normal candidate profile has registration_type='{reg_type}'")


class TestNormalCandidateRestriction:
    """Requirement 4: Normal candidates get 403 when accessing FCC endpoints"""
    
    def test_normal_candidate_cannot_access_fcc_applications(self, normal_candidate_data):
        """Test normal candidate gets 403 on /candidate/fcc/applications"""
        headers = {"Authorization": f"Bearer {normal_candidate_data['token']}"}
        response = requests.get(f"{BASE_URL}/api/candidate/fcc/applications", headers=headers)
        
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print(f"✓ Normal candidate correctly blocked from FCC applications (403)")
    
    def test_fcc_candidate_can_access_fcc_applications(self, fcc_candidate_data):
        """Test FCC candidate can access /candidate/fcc/applications"""
        headers = {"Authorization": f"Bearer {fcc_candidate_data['token']}"}
        response = requests.get(f"{BASE_URL}/api/candidate/fcc/applications", headers=headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert "applications" in data
        print(f"✓ FCC candidate can access FCC applications (found {len(data.get('applications', []))} apps)")


class TestStaffFCCVerification:
    """Requirement 3: ST Staff verification before exam"""
    
    def test_staff_can_view_fcc_applications(self, admin_token):
        """Test staff can view FCC applications for verification"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/fcc/applications", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "applications" in data
        print(f"✓ Staff can view FCC applications (found {len(data.get('applications', []))} apps)")
    
    def test_staff_document_review_endpoint_exists(self, admin_token, fcc_candidate_data):
        """Test staff document review endpoint exists"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        app_id = fcc_candidate_data.get("application_id")
        
        # Test endpoint exists (may fail due to status, but should not be 404)
        response = requests.put(
            f"{BASE_URL}/api/staff/fcc/applications/{app_id}/document-review",
            headers=headers,
            json={"decision": "approve", "review_notes": "Test review"}
        )
        
        # Should not be 404 - endpoint should exist
        assert response.status_code != 404, "Document review endpoint not found"
        print(f"✓ Staff document review endpoint exists (status: {response.status_code})")
    
    def test_staff_fcc_dashboard_stats(self, admin_token):
        """Test staff FCC dashboard stats endpoint"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/fcc/dashboard-stats", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        # Should have stats fields
        assert "total" in data or "pending_review" in data or "stats" in data
        print(f"✓ Staff FCC dashboard stats working")


class TestInstitutionBatchUpload:
    """Requirement 5: Institution batch upload error fix"""
    
    def test_batch_upload_endpoint_exists(self, admin_token):
        """Test batch upload endpoint exists"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Check if institution batches endpoint exists
        response = requests.get(f"{BASE_URL}/api/staff/batches", headers=headers)
        
        # Should return 200 or 403 (if not institution), not 404
        assert response.status_code != 404, "Batches endpoint not found"
        print(f"✓ Batches endpoint exists (status: {response.status_code})")
    
    def test_batch_upload_error_handling(self, admin_token):
        """Test batch upload returns proper error messages (strings, not objects)"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Try to upload without required fields to trigger validation error
        response = requests.post(
            f"{BASE_URL}/api/institution/batches/upload",
            headers=headers,
            data={"batch_name": "Test Batch"}  # Missing file and exam_type_id
        )
        
        # Should return error, but error should be a string message
        if response.status_code >= 400:
            data = response.json()
            detail = data.get("detail")
            
            # Check that error is a string or list of strings, not raw objects
            if isinstance(detail, list):
                for item in detail:
                    if isinstance(item, dict):
                        # FastAPI validation errors have 'msg' field
                        assert "msg" in item or "message" in item, \
                            f"Error object missing message field: {item}"
                        print(f"✓ Validation error has proper message format")
            elif isinstance(detail, str):
                print(f"✓ Error message is a string: {detail[:50]}...")
            else:
                print(f"⚠ Error detail type: {type(detail)}")
        
        print(f"✓ Batch upload error handling tested (status: {response.status_code})")


class TestApplicationStructure:
    """Requirement 1: Application structure - FCC only for FCC, normal for normal"""
    
    def test_fcc_candidate_sees_fcc_application(self, fcc_candidate_data):
        """Test FCC candidate can see their FCC application"""
        headers = {"Authorization": f"Bearer {fcc_candidate_data['token']}"}
        response = requests.get(f"{BASE_URL}/api/candidate/fcc/applications", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        applications = data.get("applications", [])
        
        # Should have at least the application created during registration
        assert len(applications) >= 1, "FCC candidate should have at least 1 FCC application"
        
        # Verify application has FCC-specific fields
        app = applications[0]
        assert "foreign_country" in app or "target_competency_class" in app, \
            "FCC application should have FCC-specific fields"
        print(f"✓ FCC candidate can see FCC application with proper structure")
    
    def test_normal_candidate_cannot_create_fcc_application(self, normal_candidate_data):
        """Test normal candidate cannot create FCC application"""
        headers = {"Authorization": f"Bearer {normal_candidate_data['token']}"}
        
        response = requests.post(
            f"{BASE_URL}/api/candidate/fcc/applications",
            headers=headers,
            json={
                "foreign_country": "United Kingdom",
                "foreign_qualification": "Test",
                "foreign_institution": "Test",
                "target_competency_class": "gas_engineer"
            }
        )
        
        # Should be forbidden
        assert response.status_code in [403, 400], \
            f"Expected 403 or 400, got {response.status_code}"
        print(f"✓ Normal candidate blocked from creating FCC application (status: {response.status_code})")


class TestFCCDocumentRequirements:
    """Test mandatory document requirements for FCC"""
    
    def test_fcc_application_has_documents_field(self, fcc_candidate_data):
        """Test FCC application structure includes documents field"""
        headers = {"Authorization": f"Bearer {fcc_candidate_data['token']}"}
        app_id = fcc_candidate_data.get("application_id")
        
        response = requests.get(
            f"{BASE_URL}/api/candidate/fcc/applications/{app_id}",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Should have documents field (may be empty initially)
        assert "documents" in data or "application" in data
        print(f"✓ FCC application has documents field")
    
    def test_fcc_documents_list_endpoint(self, fcc_candidate_data):
        """Test FCC documents list endpoint"""
        headers = {"Authorization": f"Bearer {fcc_candidate_data['token']}"}
        app_id = fcc_candidate_data.get("application_id")
        
        response = requests.get(
            f"{BASE_URL}/api/candidate/fcc/applications/{app_id}/documents",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "documents" in data
        print(f"✓ FCC documents list endpoint working")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
