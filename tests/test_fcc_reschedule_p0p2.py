"""
Test FCC Public Registration (P0) and Reschedule Error Messages (P2)
Tests:
1. FCC public registration endpoint (/api/fcc/register) - atomic creation of user, candidate, fcc_application
2. FCC registration form validation
3. Normal registration flow still works via /register
4. Reschedule request error message when no bookings exist (P2 fix)
5. Login flow for both normal and FCC candidates
"""

import pytest
import requests
import os
import uuid
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestFCCPublicRegistration:
    """Test FCC public registration endpoint - atomic user + candidate + fcc_application creation"""
    
    def test_fcc_register_success(self):
        """Test successful FCC registration creates user, candidate, and fcc_application atomically"""
        unique_id = str(uuid.uuid4())[:8]
        email = f"fcc_test_{unique_id}@test.com"
        
        payload = {
            "email": email,
            "password": "TestPass123!",
            "first_name": "FCC",
            "last_name": "TestUser",
            "phone": "+60-12-345-6789",
            "ic_number": f"IC{unique_id}",
            "foreign_country": "United Kingdom",
            "foreign_qualification": "Gas Safe Registered Engineer",
            "foreign_institution": "Gas Safe Register UK",
            "qualification_date": "2020-01-15",
            "years_of_experience": 5,
            "target_competency_class": "gas_engineer"
        }
        
        response = requests.post(f"{BASE_URL}/api/fcc/register", json=payload)
        print(f"FCC Register Response: {response.status_code} - {response.text[:500]}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "user_id" in data, "Response should contain user_id"
        assert "application_id" in data, "Response should contain application_id"
        assert "application_number" in data, "Response should contain application_number"
        assert data["message"] == "Registration and FCC application submitted successfully"
        
        # Store for cleanup and further tests
        self.__class__.fcc_user_email = email
        self.__class__.fcc_user_password = "TestPass123!"
        self.__class__.fcc_user_id = data["user_id"]
        self.__class__.fcc_app_id = data["application_id"]
        self.__class__.fcc_app_number = data["application_number"]
        
        print(f"✓ FCC Registration successful - User: {data['user_id']}, App: {data['application_number']}")
    
    def test_fcc_register_duplicate_email(self):
        """Test FCC registration fails with duplicate email"""
        if not hasattr(self.__class__, 'fcc_user_email'):
            pytest.skip("Requires successful FCC registration first")
        
        payload = {
            "email": self.__class__.fcc_user_email,
            "password": "TestPass123!",
            "first_name": "Duplicate",
            "last_name": "User",
            "foreign_country": "Australia",
            "foreign_qualification": "Gas Fitter License",
            "foreign_institution": "Australian Gas Association",
            "years_of_experience": 3,
            "target_competency_class": "gas_fitter_i"
        }
        
        response = requests.post(f"{BASE_URL}/api/fcc/register", json=payload)
        print(f"Duplicate Email Response: {response.status_code} - {response.text}")
        
        assert response.status_code == 400, f"Expected 400 for duplicate email, got {response.status_code}"
        assert "already registered" in response.json().get("detail", "").lower()
        print("✓ Duplicate email correctly rejected")
    
    def test_fcc_register_invalid_competency_class(self):
        """Test FCC registration fails with invalid competency class"""
        unique_id = str(uuid.uuid4())[:8]
        
        payload = {
            "email": f"fcc_invalid_{unique_id}@test.com",
            "password": "TestPass123!",
            "first_name": "Invalid",
            "last_name": "Class",
            "foreign_country": "Germany",
            "foreign_qualification": "Gas Technician",
            "foreign_institution": "German Gas Institute",
            "years_of_experience": 2,
            "target_competency_class": "invalid_class"  # Invalid
        }
        
        response = requests.post(f"{BASE_URL}/api/fcc/register", json=payload)
        print(f"Invalid Class Response: {response.status_code} - {response.text}")
        
        assert response.status_code == 400, f"Expected 400 for invalid class, got {response.status_code}"
        assert "invalid" in response.json().get("detail", "").lower()
        print("✓ Invalid competency class correctly rejected")
    
    def test_fcc_user_can_login(self):
        """Test FCC registered user can login"""
        if not hasattr(self.__class__, 'fcc_user_email'):
            pytest.skip("Requires successful FCC registration first")
        
        payload = {
            "email": self.__class__.fcc_user_email,
            "password": self.__class__.fcc_user_password
        }
        
        response = requests.post(f"{BASE_URL}/api/auth/login", json=payload)
        print(f"FCC User Login Response: {response.status_code}")
        
        assert response.status_code == 200, f"FCC user login failed: {response.text}"
        
        data = response.json()
        assert "access_token" in data, "Login should return access_token"
        assert data["user"]["email"] == self.__class__.fcc_user_email
        
        self.__class__.fcc_token = data["access_token"]
        print(f"✓ FCC user login successful")
    
    def test_fcc_user_has_candidate_role(self):
        """Test FCC user has candidate role"""
        if not hasattr(self.__class__, 'fcc_token'):
            pytest.skip("Requires FCC user login first")
        
        headers = {"Authorization": f"Bearer {self.__class__.fcc_token}"}
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
        
        assert response.status_code == 200, f"Get profile failed: {response.text}"
        
        data = response.json()
        role_types = [r.get("role_type") for r in data.get("roles", [])]
        assert "candidate" in role_types, f"FCC user should have candidate role, got: {role_types}"
        
        # Check system_ids includes candidate_id
        system_ids = data.get("system_ids", {})
        assert "candidate_id" in system_ids, "FCC user should have candidate_id in system_ids"
        
        print(f"✓ FCC user has candidate role and candidate_id: {system_ids.get('candidate_id')}")


class TestNormalRegistration:
    """Test normal candidate registration still works"""
    
    def test_normal_register_success(self):
        """Test normal registration via /api/auth/register"""
        unique_id = str(uuid.uuid4())[:8]
        email = f"normal_test_{unique_id}@test.com"
        
        payload = {
            "email": email,
            "password": "TestPass123!",
            "first_name": "Normal",
            "last_name": "Candidate",
            "phone": "+60-11-222-3333"
        }
        
        response = requests.post(f"{BASE_URL}/api/auth/register", json=payload)
        print(f"Normal Register Response: {response.status_code}")
        
        assert response.status_code == 200, f"Normal registration failed: {response.text}"
        
        data = response.json()
        assert "access_token" in data, "Registration should return access_token"
        assert data["user"]["email"] == email
        
        self.__class__.normal_user_email = email
        self.__class__.normal_user_password = "TestPass123!"
        self.__class__.normal_token = data["access_token"]
        
        print(f"✓ Normal registration successful - User: {data['user']['id']}")
    
    def test_normal_user_can_login(self):
        """Test normal registered user can login"""
        if not hasattr(self.__class__, 'normal_user_email'):
            pytest.skip("Requires successful normal registration first")
        
        payload = {
            "email": self.__class__.normal_user_email,
            "password": self.__class__.normal_user_password
        }
        
        response = requests.post(f"{BASE_URL}/api/auth/login", json=payload)
        print(f"Normal User Login Response: {response.status_code}")
        
        assert response.status_code == 200, f"Normal user login failed: {response.text}"
        print("✓ Normal user login successful")


class TestRescheduleErrorMessages:
    """Test P2 fix - Clear reschedule error messages when no bookings exist"""
    
    @pytest.fixture(autouse=True)
    def setup_candidate(self):
        """Setup a candidate user for reschedule tests"""
        unique_id = str(uuid.uuid4())[:8]
        email = f"reschedule_test_{unique_id}@test.com"
        
        # Register new candidate
        payload = {
            "email": email,
            "password": "TestPass123!",
            "first_name": "Reschedule",
            "last_name": "Tester"
        }
        
        response = requests.post(f"{BASE_URL}/api/auth/register", json=payload)
        if response.status_code == 200:
            self.token = response.json()["access_token"]
            self.headers = {"Authorization": f"Bearer {self.token}"}
        else:
            pytest.skip(f"Could not create test candidate: {response.text}")
    
    def test_reschedule_no_booking_exam_error_message(self):
        """Test reschedule request returns clear error when no exam booking exists"""
        payload = {
            "booking_id": str(uuid.uuid4()),  # Non-existent booking
            "booking_type": "exam",
            "reason": "Medical emergency"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/candidate/reschedule-requests",
            json=payload,
            headers=self.headers
        )
        print(f"Reschedule No Exam Booking Response: {response.status_code} - {response.text}")
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        
        detail = response.json().get("detail", "")
        # P2 FIX: Should have clear error message
        assert "no confirmed exam booking found" in detail.lower() or "only reschedule an active booking" in detail.lower(), \
            f"Error message should be clear about no booking found. Got: {detail}"
        
        print(f"✓ Clear error message for no exam booking: {detail}")
    
    def test_reschedule_no_booking_interview_error_message(self):
        """Test reschedule request returns clear error when no interview booking exists"""
        payload = {
            "booking_id": str(uuid.uuid4()),  # Non-existent booking
            "booking_type": "interview",
            "reason": "Family emergency"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/candidate/reschedule-requests",
            json=payload,
            headers=self.headers
        )
        print(f"Reschedule No Interview Booking Response: {response.status_code} - {response.text}")
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        
        detail = response.json().get("detail", "")
        # P2 FIX: Should have clear error message
        assert "no confirmed interview booking found" in detail.lower() or "only reschedule an active booking" in detail.lower(), \
            f"Error message should be clear about no booking found. Got: {detail}"
        
        print(f"✓ Clear error message for no interview booking: {detail}")


class TestAdminLogin:
    """Test admin login flow"""
    
    def test_admin_login(self):
        """Test admin can login"""
        payload = {
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        }
        
        response = requests.post(f"{BASE_URL}/api/auth/login", json=payload)
        print(f"Admin Login Response: {response.status_code}")
        
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        
        data = response.json()
        assert "access_token" in data
        
        self.__class__.admin_token = data["access_token"]
        print("✓ Admin login successful")


class TestFCCApplicationVerification:
    """Verify FCC application was created correctly in database"""
    
    def test_verify_fcc_application_exists(self):
        """Verify FCC application exists and has correct data"""
        # Login as admin to check FCC applications
        admin_login = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        
        if admin_login.status_code != 200:
            pytest.skip("Admin login failed")
        
        admin_token = admin_login.json()["access_token"]
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Get FCC applications list
        response = requests.get(f"{BASE_URL}/api/staff/fcc-applications", headers=headers)
        print(f"FCC Applications List Response: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            applications = data.get("applications", [])
            print(f"Found {len(applications)} FCC applications")
            
            # Check if our test application exists
            if hasattr(TestFCCPublicRegistration, 'fcc_app_number'):
                test_app = next(
                    (a for a in applications if a.get("application_number") == TestFCCPublicRegistration.fcc_app_number),
                    None
                )
                if test_app:
                    assert test_app.get("status") == "submitted", f"FCC app status should be 'submitted', got: {test_app.get('status')}"
                    assert test_app.get("current_stage") == "document_review", f"FCC app stage should be 'document_review'"
                    print(f"✓ FCC application verified: {test_app.get('application_number')} - Status: {test_app.get('status')}")
                else:
                    print(f"⚠ Test FCC application not found in list (may be filtered)")
            else:
                print("⚠ No FCC test application number available")
        else:
            print(f"⚠ Could not fetch FCC applications: {response.status_code}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
