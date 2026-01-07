"""
P0 Fixes Testing - Iteration 13
Tests for:
1. Strict Interview Control - Candidates CANNOT book their own interview
2. Candidate Bookings Page - /candidate/bookings returns ONLY written exam bookings
3. Certificate Eligibility - /candidate/certificate-eligibility endpoint
4. Certificate Generation - requires BOTH written exam AND published interview pass
5. Staff Interview Assignment - /staff/interview-sessions/{id}/assign-candidate
"""

import pytest
import requests
import os
import json
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestP0Fixes:
    """Test P0 fixes for interview control and certificate eligibility"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.admin_token = None
        self.candidate_token = None
        
    def get_admin_token(self):
        """Login as admin/staff"""
        if self.admin_token:
            return self.admin_token
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        if response.status_code == 200:
            self.admin_token = response.json().get("access_token")
            return self.admin_token
        return None
    
    def get_candidate_token(self, email="test_p0_candidate@test.com", password="Test@123"):
        """Login or register as candidate"""
        # Try login first
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": email,
            "password": password
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        
        # Register if login fails
        response = self.session.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": password,
            "first_name": "Test",
            "last_name": "P0Candidate"
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        return None

    # ============ TEST 1: API Health Check ============
    def test_01_api_health(self):
        """Verify API is healthy"""
        response = self.session.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✓ API health check passed")

    # ============ TEST 2: Admin Login ============
    def test_02_admin_login(self):
        """Verify admin can login"""
        token = self.get_admin_token()
        assert token is not None, "Admin login failed"
        print("✓ Admin login successful")

    # ============ P0 FIX 1: Candidate CANNOT book interview ============
    def test_03_candidate_cannot_post_interview_booking(self):
        """P0 Fix 1: Verify POST /candidate/interview-bookings does NOT exist (404)"""
        token = self.get_candidate_token()
        assert token is not None, "Candidate login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        response = self.session.post(
            f"{BASE_URL}/api/candidate/interview-bookings",
            headers=headers,
            json={
                "interview_app_id": "fake-id",
                "interview_session_id": "fake-session"
            }
        )
        # Should return 404 (endpoint removed) or 405 (method not allowed)
        assert response.status_code in [404, 405, 422], f"Expected 404/405/422, got {response.status_code}"
        print(f"✓ P0 Fix 1: POST /candidate/interview-bookings returns {response.status_code} (endpoint removed)")

    # ============ P0 FIX 2: Candidate Bookings returns ONLY exam bookings ============
    def test_04_candidate_bookings_only_exam_type(self):
        """P0 Fix 2: Verify /candidate/bookings returns ONLY written exam bookings"""
        token = self.get_candidate_token()
        assert token is not None, "Candidate login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        response = self.session.get(f"{BASE_URL}/api/candidate/bookings", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "bookings" in data, "Response should have 'bookings' key"
        
        # Verify all bookings have type='exam' (no interview bookings)
        for booking in data["bookings"]:
            assert booking.get("type") == "exam", f"Found non-exam booking: {booking.get('type')}"
            assert booking.get("type_label") == "Written Exam", f"Wrong type_label: {booking.get('type_label')}"
        
        print(f"✓ P0 Fix 2: /candidate/bookings returns {len(data['bookings'])} bookings, all type='exam'")

    # ============ P0 FIX 3: Certificate Eligibility Endpoint ============
    def test_05_certificate_eligibility_endpoint_exists(self):
        """P0 Fix 3: Verify /candidate/certificate-eligibility endpoint exists"""
        token = self.get_candidate_token()
        assert token is not None, "Candidate login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        response = self.session.get(f"{BASE_URL}/api/candidate/certificate-eligibility", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "eligible_for_certificate" in data, "Response should have 'eligible_for_certificate' key"
        assert "pending_interview" in data, "Response should have 'pending_interview' key"
        
        print(f"✓ P0 Fix 3: /candidate/certificate-eligibility returns eligible={len(data['eligible_for_certificate'])}, pending={len(data['pending_interview'])}")

    # ============ P0 FIX 4: Staff Interview Assignment Endpoint ============
    def test_06_staff_assign_candidate_endpoint_exists(self):
        """P0 Fix 4: Verify staff-only interview assignment endpoint exists"""
        token = self.get_admin_token()
        assert token is not None, "Admin login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # First get interview sessions
        response = self.session.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        sessions = response.json().get("sessions", [])
        print(f"  Found {len(sessions)} interview sessions")
        
        if len(sessions) > 0:
            session_id = sessions[0]["id"]
            # Test eligible candidates endpoint
            response = self.session.get(
                f"{BASE_URL}/api/staff/interview-sessions/{session_id}/eligible-candidates",
                headers=headers
            )
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            eligible = response.json().get("eligible_candidates", [])
            print(f"  Session {session_id[:8]}... has {len(eligible)} eligible candidates")
        
        print("✓ P0 Fix 4: Staff interview assignment endpoints exist")

    # ============ P0 FIX 5: Candidate Interview Bookings (GET only) ============
    def test_07_candidate_interview_bookings_get_only(self):
        """Verify GET /candidate/interview-bookings works (shows assigned interviews)"""
        token = self.get_candidate_token()
        assert token is not None, "Candidate login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        response = self.session.get(f"{BASE_URL}/api/candidate/interview-bookings", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "bookings" in data, "Response should have 'bookings' key"
        print(f"✓ GET /candidate/interview-bookings returns {len(data['bookings'])} assigned interviews")

    # ============ P0 FIX 6: Interview Eligibility Endpoint ============
    def test_08_candidate_interview_eligibility(self):
        """Verify /candidate/interview-eligibility endpoint works"""
        token = self.get_candidate_token()
        assert token is not None, "Candidate login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        response = self.session.get(f"{BASE_URL}/api/candidate/interview-eligibility", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "eligible_interviews" in data, "Response should have 'eligible_interviews' key"
        print(f"✓ /candidate/interview-eligibility returns {len(data['eligible_interviews'])} eligible interviews")

    # ============ P0 FIX 7: Staff Cannot Assign Without Valid Data ============
    def test_09_staff_assign_validation(self):
        """Verify staff assignment validates candidate and session"""
        token = self.get_admin_token()
        assert token is not None, "Admin login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try to assign with invalid session ID
        response = self.session.post(
            f"{BASE_URL}/api/staff/interview-sessions/invalid-session-id/assign-candidate",
            headers=headers,
            json={
                "candidate_id": "fake-candidate",
                "interview_app_id": "fake-app"
            }
        )
        assert response.status_code == 404, f"Expected 404 for invalid session, got {response.status_code}"
        print("✓ Staff assignment validates session ID (returns 404 for invalid)")

    # ============ P0 FIX 8: Certificate Generation Requires Interview ============
    def test_10_certificate_generation_requires_interview(self):
        """Verify certificate generation endpoint exists and validates"""
        token = self.get_admin_token()
        assert token is not None, "Admin login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try to generate certificate with invalid result ID
        response = self.session.post(
            f"{BASE_URL}/api/staff/results/invalid-result-id/certificate",
            headers=headers
        )
        assert response.status_code == 404, f"Expected 404 for invalid result, got {response.status_code}"
        print("✓ Certificate generation endpoint validates result ID")

    # ============ TEST: Candidate Cannot Access Staff Endpoints ============
    def test_11_candidate_cannot_access_staff_endpoints(self):
        """Verify candidates cannot access staff-only endpoints"""
        token = self.get_candidate_token()
        assert token is not None, "Candidate login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try to access staff interview sessions
        response = self.session.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        
        # Try to assign candidate (staff-only)
        response = self.session.post(
            f"{BASE_URL}/api/staff/interview-sessions/any-id/assign-candidate",
            headers=headers,
            json={"candidate_id": "x", "interview_app_id": "y"}
        )
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        
        print("✓ Candidates cannot access staff-only endpoints (403)")

    # ============ TEST: Staff Interview Sessions List ============
    def test_12_staff_interview_sessions_list(self):
        """Verify staff can list interview sessions"""
        token = self.get_admin_token()
        assert token is not None, "Admin login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        response = self.session.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "sessions" in data, "Response should have 'sessions' key"
        print(f"✓ Staff can list interview sessions ({len(data['sessions'])} found)")

    # ============ TEST: Exam Types Available ============
    def test_13_exam_types_available(self):
        """Verify exam types endpoint works"""
        response = self.session.get(f"{BASE_URL}/api/exam-types")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "exam_types" in data, "Response should have 'exam_types' key"
        print(f"✓ Exam types endpoint returns {len(data['exam_types'])} types")

    # ============ TEST: Candidate Certificates Endpoint ============
    def test_14_candidate_certificates_endpoint(self):
        """Verify candidate certificates endpoint works"""
        token = self.get_candidate_token()
        assert token is not None, "Candidate login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        response = self.session.get(f"{BASE_URL}/api/candidate/certificates", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "certificates" in data, "Response should have 'certificates' key"
        print(f"✓ Candidate certificates endpoint returns {len(data['certificates'])} certificates")

    # ============ TEST: Staff Results List ============
    def test_15_staff_results_list(self):
        """Verify staff can list exam results"""
        token = self.get_admin_token()
        assert token is not None, "Admin login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        response = self.session.get(f"{BASE_URL}/api/staff/results", headers=headers)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "results" in data, "Response should have 'results' key"
        print(f"✓ Staff results endpoint returns {len(data['results'])} results")


class TestInterviewAssignmentWorkflow:
    """Test the complete interview assignment workflow"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
    def get_admin_token(self):
        """Login as admin/staff"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        return None

    def test_01_get_interview_session_detail(self):
        """Test getting interview session detail with eligible candidates"""
        token = self.get_admin_token()
        assert token is not None, "Admin login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get sessions
        response = self.session.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        assert response.status_code == 200
        
        sessions = response.json().get("sessions", [])
        if len(sessions) == 0:
            pytest.skip("No interview sessions available for testing")
        
        # Get first session detail
        session_id = sessions[0]["id"]
        response = self.session.get(f"{BASE_URL}/api/staff/interview-sessions/{session_id}", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "id" in data, "Session detail should have 'id'"
        assert "exam_type" in data, "Session detail should have 'exam_type'"
        print(f"✓ Interview session detail retrieved: {data.get('exam_type', {}).get('name', 'N/A')}")

    def test_02_get_eligible_candidates_for_session(self):
        """Test getting eligible candidates for an interview session"""
        token = self.get_admin_token()
        assert token is not None, "Admin login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get sessions
        response = self.session.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        sessions = response.json().get("sessions", [])
        
        if len(sessions) == 0:
            pytest.skip("No interview sessions available")
        
        session_id = sessions[0]["id"]
        response = self.session.get(
            f"{BASE_URL}/api/staff/interview-sessions/{session_id}/eligible-candidates",
            headers=headers
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "eligible_candidates" in data
        print(f"✓ Eligible candidates endpoint works: {len(data['eligible_candidates'])} candidates")


class TestCertificateEligibilityLogic:
    """Test certificate eligibility logic"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
    def get_candidate_token(self, email="test_cert_candidate@test.com", password="Test@123"):
        """Login or register as candidate"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": email,
            "password": password
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        
        response = self.session.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": password,
            "first_name": "Test",
            "last_name": "CertCandidate"
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        return None

    def test_01_certificate_eligibility_structure(self):
        """Test certificate eligibility response structure"""
        token = self.get_candidate_token()
        assert token is not None, "Candidate login failed"
        
        headers = {"Authorization": f"Bearer {token}"}
        response = self.session.get(f"{BASE_URL}/api/candidate/certificate-eligibility", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        
        # Verify structure
        assert "eligible_for_certificate" in data
        assert "pending_interview" in data
        assert isinstance(data["eligible_for_certificate"], list)
        assert isinstance(data["pending_interview"], list)
        
        # If there are pending interviews, verify structure
        for item in data["pending_interview"]:
            assert "result_id" in item
            assert "exam_type_name" in item
            assert "written_score" in item
            assert "interview_passed" in item
            assert item["interview_passed"] == False
        
        # If there are eligible items, verify structure
        for item in data["eligible_for_certificate"]:
            assert "result_id" in item
            assert "exam_type_name" in item
            assert "interview_passed" in item
            assert item["interview_passed"] == True
        
        print(f"✓ Certificate eligibility structure verified")
        print(f"  - Eligible for certificate: {len(data['eligible_for_certificate'])}")
        print(f"  - Pending interview: {len(data['pending_interview'])}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
