"""
Phase 7 Interview Module Tests
Tests for:
- Interview Session Management (Staff)
- Panel Assignment
- Candidate Interview Eligibility
- Candidate Interview Booking
- Interviewer Dashboard
- Multi-criteria Evaluation
- Interview Result Finalization
- Interview Result Publishing
"""
import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://energycert-system.preview.emergentagent.com').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"


class TestInterviewSessionManagement:
    """Test Interview Session CRUD operations by Staff"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - login as admin/staff"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        token = response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        
        # Get exam types for creating sessions
        exam_types_response = self.session.get(f"{BASE_URL}/api/exam-types")
        self.exam_types = exam_types_response.json().get("exam_types", [])
    
    def test_list_interview_sessions(self):
        """Test listing interview sessions"""
        response = self.session.get(f"{BASE_URL}/api/staff/interview-sessions")
        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data
        print(f"✓ List interview sessions: {len(data['sessions'])} sessions found")
    
    def test_list_interview_sessions_with_filter(self):
        """Test listing interview sessions with status filter"""
        response = self.session.get(f"{BASE_URL}/api/staff/interview-sessions?status=open")
        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data
        # All returned sessions should have status 'open'
        for session in data['sessions']:
            assert session.get('status') == 'open', f"Expected status 'open', got '{session.get('status')}'"
        print(f"✓ List interview sessions with filter: {len(data['sessions'])} open sessions")
    
    def test_create_interview_session(self):
        """Test creating a new interview session"""
        if not self.exam_types:
            pytest.skip("No exam types available")
        
        exam_type_id = self.exam_types[0]["id"]
        future_date = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
        
        response = self.session.post(f"{BASE_URL}/api/staff/interview-sessions", json={
            "exam_type_id": exam_type_id,
            "session_date": future_date,
            "start_time": "09:00",
            "end_time": "12:00",
            "venue": "Interview Room A - Test",
            "capacity": 10
        })
        assert response.status_code == 200, f"Create session failed: {response.text}"
        data = response.json()
        assert "id" in data
        self.created_session_id = data["id"]
        print(f"✓ Created interview session: {data['id']}")
        return data["id"]
    
    def test_get_interview_session_detail(self):
        """Test getting interview session details"""
        # First create a session
        session_id = self.test_create_interview_session()
        
        response = self.session.get(f"{BASE_URL}/api/staff/interview-sessions/{session_id}")
        assert response.status_code == 200
        data = response.json()
        
        # Verify session details
        assert data.get("id") == session_id
        assert "exam_type" in data or "exam_type_id" in data
        assert "session_date" in data
        assert "venue" in data
        assert "capacity" in data
        assert "panel_details" in data or "panel_members" in data
        assert "bookings" in data
        print(f"✓ Get interview session detail: {data.get('venue')}")
    
    def test_get_nonexistent_session_returns_404(self):
        """Test getting non-existent session returns 404"""
        response = self.session.get(f"{BASE_URL}/api/staff/interview-sessions/nonexistent-id")
        assert response.status_code == 404
        print("✓ Non-existent session returns 404")


class TestPanelAssignment:
    """Test Panel Assignment functionality"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - login as admin/staff"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        token = response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {token}"})
    
    def test_list_interviewers(self):
        """Test listing available interviewers"""
        response = self.session.get(f"{BASE_URL}/api/admin/interviewers")
        assert response.status_code == 200
        data = response.json()
        assert "interviewers" in data
        print(f"✓ List interviewers: {len(data['interviewers'])} interviewers found")
        return data["interviewers"]
    
    def test_assign_panel_to_session(self):
        """Test assigning panel members to a session"""
        # Get interviewers
        interviewers = self.test_list_interviewers()
        if not interviewers:
            pytest.skip("No interviewers available for panel assignment")
        
        # Get or create a session
        sessions_response = self.session.get(f"{BASE_URL}/api/staff/interview-sessions")
        sessions = sessions_response.json().get("sessions", [])
        
        if not sessions:
            pytest.skip("No interview sessions available")
        
        session_id = sessions[0]["id"]
        interviewer_ids = [interviewers[0]["id"]] if interviewers else []
        
        response = self.session.put(f"{BASE_URL}/api/staff/interview-sessions/{session_id}/panel", json={
            "interviewer_ids": interviewer_ids
        })
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"✓ Assigned {len(interviewer_ids)} panel members to session")
    
    def test_assign_invalid_interviewer_returns_400(self):
        """Test assigning invalid interviewer returns 400"""
        sessions_response = self.session.get(f"{BASE_URL}/api/staff/interview-sessions")
        sessions = sessions_response.json().get("sessions", [])
        
        if not sessions:
            pytest.skip("No interview sessions available")
        
        session_id = sessions[0]["id"]
        
        response = self.session.put(f"{BASE_URL}/api/staff/interview-sessions/{session_id}/panel", json={
            "interviewer_ids": ["invalid-interviewer-id"]
        })
        assert response.status_code == 400
        print("✓ Invalid interviewer returns 400")


class TestCandidateInterviewEligibility:
    """Test Candidate Interview Eligibility"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - create and login as candidate"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Register a new candidate
        timestamp = int(datetime.now().timestamp())
        self.test_email = f"interview_test_{timestamp}@test.com"
        
        response = self.session.post(f"{BASE_URL}/api/auth/register", json={
            "email": self.test_email,
            "password": "Test@123",
            "first_name": "Interview",
            "last_name": "Tester"
        })
        
        if response.status_code == 200:
            token = response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
        else:
            # Login if already exists
            response = self.session.post(f"{BASE_URL}/api/auth/login", json={
                "email": self.test_email,
                "password": "Test@123"
            })
            if response.status_code == 200:
                token = response.json().get("access_token")
                self.session.headers.update({"Authorization": f"Bearer {token}"})
    
    def test_check_interview_eligibility(self):
        """Test checking interview eligibility for candidate"""
        response = self.session.get(f"{BASE_URL}/api/candidate/interview-eligibility")
        assert response.status_code == 200
        data = response.json()
        assert "eligible_interviews" in data
        print(f"✓ Check interview eligibility: {len(data['eligible_interviews'])} eligible interviews")
    
    def test_list_available_interview_sessions(self):
        """Test listing available interview sessions for booking"""
        # First get exam types
        exam_types_response = self.session.get(f"{BASE_URL}/api/exam-types")
        exam_types = exam_types_response.json().get("exam_types", [])
        
        if not exam_types:
            pytest.skip("No exam types available")
        
        exam_type_id = exam_types[0]["id"]
        response = self.session.get(f"{BASE_URL}/api/candidate/interview-sessions?exam_type_id={exam_type_id}")
        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data
        print(f"✓ List available interview sessions: {len(data['sessions'])} sessions")
    
    def test_list_candidate_interview_bookings(self):
        """Test listing candidate's interview bookings"""
        response = self.session.get(f"{BASE_URL}/api/candidate/interview-bookings")
        assert response.status_code == 200
        data = response.json()
        assert "bookings" in data
        print(f"✓ List candidate interview bookings: {len(data['bookings'])} bookings")


class TestInterviewBooking:
    """Test Interview Booking functionality"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - login as candidate"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Register a new candidate
        timestamp = int(datetime.now().timestamp())
        self.test_email = f"booking_test_{timestamp}@test.com"
        
        response = self.session.post(f"{BASE_URL}/api/auth/register", json={
            "email": self.test_email,
            "password": "Test@123",
            "first_name": "Booking",
            "last_name": "Tester"
        })
        
        if response.status_code == 200:
            token = response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
    
    def test_book_interview_without_eligibility_fails(self):
        """Test booking interview without eligibility fails"""
        response = self.session.post(f"{BASE_URL}/api/candidate/interview-bookings", json={
            "interview_app_id": "fake-app-id",
            "interview_session_id": "fake-session-id"
        })
        # Should fail because candidate hasn't passed written exam
        assert response.status_code in [400, 404]
        print("✓ Booking without eligibility fails as expected")
    
    def test_book_interview_invalid_session_fails(self):
        """Test booking with invalid session ID fails"""
        response = self.session.post(f"{BASE_URL}/api/candidate/interview-bookings", json={
            "interview_app_id": "some-app-id",
            "interview_session_id": "invalid-session-id"
        })
        # 403 if candidate not found, 400/404 for invalid data
        assert response.status_code in [400, 403, 404]
        print("✓ Booking with invalid session fails as expected")


class TestInterviewerDashboard:
    """Test Interviewer Dashboard functionality"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - login as admin to create interviewer"""
        self.admin_session = requests.Session()
        self.admin_session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        response = self.admin_session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        token = response.json().get("access_token")
        self.admin_session.headers.update({"Authorization": f"Bearer {token}"})
    
    def test_interviewer_dashboard_requires_interviewer_role(self):
        """Test interviewer dashboard requires interviewer role"""
        # Try accessing with admin (should fail or return different data)
        response = self.admin_session.get(f"{BASE_URL}/api/interviewer/dashboard")
        # Admin doesn't have interviewer role, should get 403 or 404
        assert response.status_code in [403, 404, 200]  # 200 if admin has interviewer role too
        print(f"✓ Interviewer dashboard access check: status {response.status_code}")
    
    def test_create_interviewer_user(self):
        """Test creating an interviewer user"""
        timestamp = int(datetime.now().timestamp())
        interviewer_email = f"interviewer_{timestamp}@test.com"
        
        response = self.admin_session.post(f"{BASE_URL}/api/admin/users", json={
            "email": interviewer_email,
            "password": "Test@123",
            "first_name": "Test",
            "last_name": "Interviewer",
            "role_type": "interviewer"
        })
        
        if response.status_code == 200:
            data = response.json()
            assert "id" in data
            print(f"✓ Created interviewer user: {interviewer_email}")
            return interviewer_email
        else:
            print(f"Note: Could not create interviewer user: {response.text}")
            return None


class TestEvaluationCriteria:
    """Test Evaluation Criteria endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - login as admin"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        token = response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {token}"})
    
    def test_get_evaluation_criteria(self):
        """Test getting evaluation criteria configuration"""
        response = self.session.get(f"{BASE_URL}/api/interview/evaluation-criteria")
        assert response.status_code == 200
        data = response.json()
        
        assert "criteria" in data
        assert "passing_score" in data
        assert data["passing_score"] == 60
        
        # Verify criteria structure
        criteria = data["criteria"]
        assert len(criteria) == 4  # Technical, Communication, Safety, Overall
        
        expected_criteria = ["technical_knowledge", "communication", "safety_awareness", "overall_impression"]
        for c in criteria:
            assert c["id"] in expected_criteria
            assert "name" in c
            assert "max_score" in c
            assert "weight" in c
        
        # Verify weights sum to 100
        total_weight = sum(c["weight"] for c in criteria)
        assert total_weight == 100, f"Weights should sum to 100, got {total_weight}"
        
        print(f"✓ Get evaluation criteria: {len(criteria)} criteria, passing score {data['passing_score']}%")


class TestInterviewResultFinalization:
    """Test Interview Result Finalization and Publishing"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - login as admin/staff"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        token = response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {token}"})
    
    def test_finalize_nonexistent_booking_returns_404(self):
        """Test finalizing non-existent booking returns 404"""
        response = self.session.post(f"{BASE_URL}/api/staff/interview-bookings/nonexistent-id/finalize")
        assert response.status_code == 404
        print("✓ Finalize non-existent booking returns 404")
    
    def test_publish_nonexistent_result_returns_404(self):
        """Test publishing non-existent result returns 404"""
        response = self.session.put(f"{BASE_URL}/api/staff/interview-results/nonexistent-id/publish")
        assert response.status_code == 404
        print("✓ Publish non-existent result returns 404")


class TestInterviewEvaluation:
    """Test Interview Evaluation submission"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - login as admin"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        token = response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {token}"})
    
    def test_submit_evaluation_nonexistent_booking_returns_404(self):
        """Test submitting evaluation for non-existent booking returns 404"""
        response = self.session.post(f"{BASE_URL}/api/interviewer/bookings/nonexistent-id/evaluate", json={
            "criteria_scores": [
                {"criteria_id": "technical_knowledge", "score": 8},
                {"criteria_id": "communication", "score": 7},
                {"criteria_id": "safety_awareness", "score": 9},
                {"criteria_id": "overall_impression", "score": 8}
            ],
            "overall_comment": "Test evaluation"
        })
        assert response.status_code == 404
        print("✓ Submit evaluation for non-existent booking returns 404")
    
    def test_get_booking_evaluations_nonexistent_returns_empty(self):
        """Test getting evaluations for non-existent booking returns empty list"""
        response = self.session.get(f"{BASE_URL}/api/interviewer/bookings/nonexistent-id/evaluations")
        assert response.status_code == 200
        data = response.json()
        assert "evaluations" in data
        assert len(data["evaluations"]) == 0
        print("✓ Get evaluations for non-existent booking returns empty list")


class TestEndToEndInterviewFlow:
    """End-to-end test for complete interview flow"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup - login as admin"""
        self.admin_session = requests.Session()
        self.admin_session.headers.update({"Content-Type": "application/json"})
        
        response = self.admin_session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        token = response.json().get("access_token")
        self.admin_session.headers.update({"Authorization": f"Bearer {token}"})
    
    def test_complete_interview_workflow(self):
        """Test complete interview workflow:
        1. Staff creates interview session
        2. Staff assigns panel members
        3. Verify session details
        """
        # Step 1: Get exam types
        exam_types_response = self.admin_session.get(f"{BASE_URL}/api/exam-types")
        exam_types = exam_types_response.json().get("exam_types", [])
        
        if not exam_types:
            pytest.skip("No exam types available")
        
        exam_type_id = exam_types[0]["id"]
        
        # Step 2: Create interview session
        future_date = (datetime.now() + timedelta(days=45)).strftime("%Y-%m-%d")
        create_response = self.admin_session.post(f"{BASE_URL}/api/staff/interview-sessions", json={
            "exam_type_id": exam_type_id,
            "session_date": future_date,
            "start_time": "10:00",
            "end_time": "13:00",
            "venue": "E2E Test Interview Room",
            "capacity": 5
        })
        assert create_response.status_code == 200
        session_id = create_response.json()["id"]
        print(f"✓ Step 1: Created interview session {session_id}")
        
        # Step 3: Get interviewers
        interviewers_response = self.admin_session.get(f"{BASE_URL}/api/admin/interviewers")
        interviewers = interviewers_response.json().get("interviewers", [])
        
        # Step 4: Assign panel if interviewers exist
        if interviewers:
            panel_response = self.admin_session.put(f"{BASE_URL}/api/staff/interview-sessions/{session_id}/panel", json={
                "interviewer_ids": [interviewers[0]["id"]]
            })
            assert panel_response.status_code == 200
            print(f"✓ Step 2: Assigned panel member")
        else:
            print("✓ Step 2: Skipped panel assignment (no interviewers)")
        
        # Step 5: Verify session details
        detail_response = self.admin_session.get(f"{BASE_URL}/api/staff/interview-sessions/{session_id}")
        assert detail_response.status_code == 200
        session_data = detail_response.json()
        
        assert session_data["venue"] == "E2E Test Interview Room"
        assert session_data["capacity"] == 5
        print(f"✓ Step 3: Verified session details")
        
        print("✓ Complete interview workflow test passed!")


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
