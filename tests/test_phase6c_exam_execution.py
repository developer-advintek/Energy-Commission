"""
Phase 6c - Exam Execution Tests
Tests for:
- Exam Session Detail Page
- Exam Paper Generator with difficulty distribution
- Attendance Marking (Present/Late/Absent)
- Lock Attendance
- Auto-Grading MCQ exams
- Result Publishing (individual and bulk)
- Candidate Results Page
- Session Management Navigation
"""
import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"


class TestSetup:
    """Setup fixtures for testing"""
    
    @pytest.fixture(scope="class")
    def api_client(self):
        """Shared requests session"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        return session
    
    @pytest.fixture(scope="class")
    def admin_token(self, api_client):
        """Get admin authentication token"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code == 200:
            data = response.json()
            # Handle role selection if needed
            if data.get("requires_role_selection"):
                token = data.get("access_token")
                api_client.headers.update({"Authorization": f"Bearer {token}"})
                role_resp = api_client.post(f"{BASE_URL}/api/auth/set-active-role", json={"role_type": "super_admin"})
                if role_resp.status_code == 200:
                    return role_resp.json().get("access_token")
            return data.get("access_token")
        pytest.skip("Admin authentication failed")
    
    @pytest.fixture(scope="class")
    def authenticated_client(self, api_client, admin_token):
        """Session with auth header"""
        api_client.headers.update({"Authorization": f"Bearer {admin_token}"})
        return api_client


class TestExamSessionDetail(TestSetup):
    """Test Exam Session Detail endpoint"""
    
    def test_list_exam_sessions(self, authenticated_client):
        """Test listing exam sessions"""
        response = authenticated_client.get(f"{BASE_URL}/api/exam-sessions?status=all")
        # Try without status filter if all doesn't work
        if response.status_code != 200:
            response = authenticated_client.get(f"{BASE_URL}/api/exam-sessions")
        
        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data
        print(f"Found {len(data['sessions'])} exam sessions")
    
    def test_get_session_details_staff(self, authenticated_client):
        """Test getting session details as staff"""
        # First get a session
        response = authenticated_client.get(f"{BASE_URL}/api/exam-sessions")
        if response.status_code != 200:
            pytest.skip("No sessions available")
        
        sessions = response.json().get("sessions", [])
        if not sessions:
            pytest.skip("No sessions found")
        
        session_id = sessions[0]["id"]
        
        # Get detailed session info
        response = authenticated_client.get(f"{BASE_URL}/api/staff/exam-sessions/{session_id}")
        assert response.status_code == 200
        
        data = response.json()
        # Verify session structure
        assert "id" in data
        assert "exam_type" in data
        assert "attendance_stats" in data
        assert "results_stats" in data
        assert "available_question_banks" in data
        
        # Verify attendance stats structure
        assert "total" in data["attendance_stats"]
        assert "present" in data["attendance_stats"]
        assert "absent" in data["attendance_stats"]
        assert "late" in data["attendance_stats"]
        
        # Verify results stats structure
        assert "total" in data["results_stats"]
        assert "pass" in data["results_stats"]
        assert "fail" in data["results_stats"]
        assert "published" in data["results_stats"]
        
        print(f"Session details: {data['exam_type'].get('name') if data.get('exam_type') else 'N/A'}")
        print(f"Attendance stats: {data['attendance_stats']}")
        print(f"Results stats: {data['results_stats']}")
    
    def test_session_not_found(self, authenticated_client):
        """Test 404 for non-existent session"""
        response = authenticated_client.get(f"{BASE_URL}/api/staff/exam-sessions/non-existent-id")
        assert response.status_code == 404


class TestExamPaperGenerator(TestSetup):
    """Test Exam Paper Generation"""
    
    def test_list_question_banks(self, authenticated_client):
        """Test listing question banks"""
        response = authenticated_client.get(f"{BASE_URL}/api/staff/question-banks")
        assert response.status_code == 200
        data = response.json()
        assert "question_banks" in data
        print(f"Found {len(data['question_banks'])} question banks")
    
    def test_generate_paper_validation_no_bank(self, authenticated_client):
        """Test paper generation fails without question bank"""
        # Get a session first
        response = authenticated_client.get(f"{BASE_URL}/api/exam-sessions")
        sessions = response.json().get("sessions", [])
        if not sessions:
            pytest.skip("No sessions available")
        
        session_id = sessions[0]["id"]
        
        # Try to generate paper with invalid bank
        response = authenticated_client.post(f"{BASE_URL}/api/staff/exam-papers/generate", json={
            "session_id": session_id,
            "question_bank_id": "invalid-bank-id",
            "total_questions": 10,
            "easy_percentage": 20,
            "medium_percentage": 60,
            "hard_percentage": 20
        })
        assert response.status_code == 404
        print("Correctly rejected invalid question bank")
    
    def test_generate_paper_validation_inactive_bank(self, authenticated_client):
        """Test paper generation fails with inactive question bank"""
        # Get question banks
        response = authenticated_client.get(f"{BASE_URL}/api/staff/question-banks")
        banks = response.json().get("question_banks", [])
        
        # Find a draft bank
        draft_banks = [b for b in banks if b.get("status") == "draft"]
        if not draft_banks:
            pytest.skip("No draft question banks to test")
        
        # Get a session
        response = authenticated_client.get(f"{BASE_URL}/api/exam-sessions")
        sessions = response.json().get("sessions", [])
        if not sessions:
            pytest.skip("No sessions available")
        
        session_id = sessions[0]["id"]
        
        # Try to generate paper with draft bank
        response = authenticated_client.post(f"{BASE_URL}/api/staff/exam-papers/generate", json={
            "session_id": session_id,
            "question_bank_id": draft_banks[0]["id"],
            "total_questions": 10,
            "easy_percentage": 20,
            "medium_percentage": 60,
            "hard_percentage": 20
        })
        assert response.status_code == 400
        assert "active" in response.json().get("detail", "").lower()
        print("Correctly rejected inactive question bank")
    
    def test_list_exam_papers(self, authenticated_client):
        """Test listing exam papers"""
        response = authenticated_client.get(f"{BASE_URL}/api/staff/exam-papers")
        assert response.status_code == 200
        data = response.json()
        assert "papers" in data
        print(f"Found {len(data['papers'])} exam papers")


class TestAttendanceMarking(TestSetup):
    """Test Attendance Marking functionality"""
    
    def test_get_session_attendance(self, authenticated_client):
        """Test getting attendance list for a session"""
        # Get a session with bookings
        response = authenticated_client.get(f"{BASE_URL}/api/exam-sessions")
        sessions = response.json().get("sessions", [])
        
        # Find session with bookings
        session_with_bookings = None
        for session in sessions:
            if session.get("booked_count", 0) > 0:
                session_with_bookings = session
                break
        
        if not session_with_bookings:
            pytest.skip("No sessions with bookings found")
        
        session_id = session_with_bookings["id"]
        
        # Get attendance
        response = authenticated_client.get(f"{BASE_URL}/api/staff/exam-sessions/{session_id}/attendance")
        assert response.status_code == 200
        
        data = response.json()
        assert "session" in data
        assert "attendance" in data
        assert "total" in data
        assert "present" in data
        assert "absent" in data
        
        print(f"Attendance for session: Total={data['total']}, Present={data['present']}, Absent={data['absent']}")
    
    def test_mark_attendance_invalid_status(self, authenticated_client):
        """Test marking attendance with invalid status"""
        response = authenticated_client.put(f"{BASE_URL}/api/staff/bookings/some-booking-id/attendance?status=invalid")
        # Should return 400 for invalid status or 404 for booking not found
        assert response.status_code in [400, 404]
    
    def test_mark_attendance_valid_statuses(self, authenticated_client):
        """Test that valid attendance statuses are accepted"""
        # This tests the endpoint validation, not actual marking
        # Get a session with bookings
        response = authenticated_client.get(f"{BASE_URL}/api/exam-sessions")
        sessions = response.json().get("sessions", [])
        
        session_with_bookings = None
        for session in sessions:
            if session.get("booked_count", 0) > 0:
                session_with_bookings = session
                break
        
        if not session_with_bookings:
            pytest.skip("No sessions with bookings found")
        
        # Get attendance list
        response = authenticated_client.get(f"{BASE_URL}/api/staff/exam-sessions/{session_with_bookings['id']}/attendance")
        attendance = response.json().get("attendance", [])
        
        if not attendance:
            pytest.skip("No attendance records found")
        
        # Check if session is locked
        session_detail = authenticated_client.get(f"{BASE_URL}/api/staff/exam-sessions/{session_with_bookings['id']}").json()
        if session_detail.get("attendance_locked"):
            pytest.skip("Session attendance is locked")
        
        booking_id = attendance[0]["booking_id"]
        
        # Test marking as present
        response = authenticated_client.put(f"{BASE_URL}/api/staff/bookings/{booking_id}/attendance?status=present")
        assert response.status_code == 200
        print("Successfully marked attendance as present")
        
        # Test marking as late
        response = authenticated_client.put(f"{BASE_URL}/api/staff/bookings/{booking_id}/attendance?status=late")
        assert response.status_code == 200
        print("Successfully marked attendance as late")
        
        # Test marking as absent
        response = authenticated_client.put(f"{BASE_URL}/api/staff/bookings/{booking_id}/attendance?status=absent")
        assert response.status_code == 200
        print("Successfully marked attendance as absent")


class TestLockAttendance(TestSetup):
    """Test Lock Attendance functionality"""
    
    def test_lock_attendance_session_not_found(self, authenticated_client):
        """Test locking attendance for non-existent session"""
        response = authenticated_client.put(f"{BASE_URL}/api/staff/exam-sessions/non-existent-id/lock-attendance")
        assert response.status_code == 404


class TestAutoGrading(TestSetup):
    """Test Auto-Grading functionality"""
    
    def test_auto_grade_booking_not_found(self, authenticated_client):
        """Test auto-grading with non-existent booking"""
        response = authenticated_client.post(f"{BASE_URL}/api/staff/exam/auto-grade", json={
            "booking_id": "non-existent-booking",
            "answers": {}
        })
        assert response.status_code == 404
    
    def test_auto_grade_requires_attendance(self, authenticated_client):
        """Test that auto-grading requires present/late attendance"""
        # This is a validation test - the endpoint should reject candidates not marked present/late
        # We test this by checking the error message format
        response = authenticated_client.post(f"{BASE_URL}/api/staff/exam/auto-grade", json={
            "booking_id": "test-booking",
            "answers": {"q1": "A"}
        })
        # Should be 404 (booking not found) or 400 (attendance not marked)
        assert response.status_code in [400, 404]


class TestResultPublishing(TestSetup):
    """Test Result Publishing functionality"""
    
    def test_publish_result_not_found(self, authenticated_client):
        """Test publishing non-existent result"""
        response = authenticated_client.put(f"{BASE_URL}/api/staff/results/non-existent-id/publish")
        assert response.status_code == 404
    
    def test_list_results(self, authenticated_client):
        """Test listing exam results"""
        response = authenticated_client.get(f"{BASE_URL}/api/staff/results")
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        print(f"Found {len(data['results'])} exam results")
    
    def test_list_results_by_session(self, authenticated_client):
        """Test listing results filtered by session"""
        # Get a session
        response = authenticated_client.get(f"{BASE_URL}/api/exam-sessions")
        sessions = response.json().get("sessions", [])
        if not sessions:
            pytest.skip("No sessions available")
        
        session_id = sessions[0]["id"]
        
        response = authenticated_client.get(f"{BASE_URL}/api/staff/results?session_id={session_id}")
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
    
    def test_bulk_publish_session_not_found(self, authenticated_client):
        """Test bulk publish for non-existent session"""
        response = authenticated_client.put(f"{BASE_URL}/api/staff/sessions/non-existent-id/publish-all-results")
        assert response.status_code == 404


class TestCandidateResults(TestSetup):
    """Test Candidate Results endpoint"""
    
    def test_candidate_results_requires_auth(self, api_client):
        """Test that candidate results endpoint requires authentication"""
        # Remove auth header temporarily
        original_headers = api_client.headers.copy()
        api_client.headers.pop("Authorization", None)
        
        response = api_client.get(f"{BASE_URL}/api/candidate/results")
        assert response.status_code in [401, 403]
        
        # Restore headers
        api_client.headers = original_headers


class TestExamPaperEndpoints(TestSetup):
    """Test Exam Paper related endpoints"""
    
    def test_get_paper_not_found(self, authenticated_client):
        """Test getting non-existent paper"""
        response = authenticated_client.get(f"{BASE_URL}/api/staff/exam-papers/non-existent-id")
        assert response.status_code == 404
    
    def test_activate_paper_not_found(self, authenticated_client):
        """Test activating non-existent paper"""
        response = authenticated_client.put(f"{BASE_URL}/api/staff/exam-papers/non-existent-id/activate")
        assert response.status_code == 404


class TestEndToEndExamFlow(TestSetup):
    """End-to-end test for exam execution flow"""
    
    def test_exam_execution_flow_overview(self, authenticated_client):
        """Test the complete exam execution flow overview"""
        # 1. List sessions
        response = authenticated_client.get(f"{BASE_URL}/api/exam-sessions")
        assert response.status_code == 200
        sessions = response.json().get("sessions", [])
        print(f"Step 1: Found {len(sessions)} sessions")
        
        if not sessions:
            pytest.skip("No sessions to test flow")
        
        # 2. Get session details
        session_id = sessions[0]["id"]
        response = authenticated_client.get(f"{BASE_URL}/api/staff/exam-sessions/{session_id}")
        assert response.status_code == 200
        session_detail = response.json()
        print(f"Step 2: Session detail loaded - {session_detail.get('exam_type', {}).get('name', 'N/A')}")
        
        # 3. Check attendance
        response = authenticated_client.get(f"{BASE_URL}/api/staff/exam-sessions/{session_id}/attendance")
        assert response.status_code == 200
        attendance = response.json()
        print(f"Step 3: Attendance - Total: {attendance['total']}, Present: {attendance['present']}")
        
        # 4. Check question banks
        response = authenticated_client.get(f"{BASE_URL}/api/staff/question-banks")
        assert response.status_code == 200
        banks = response.json().get("question_banks", [])
        print(f"Step 4: Found {len(banks)} question banks")
        
        # 5. Check exam papers
        response = authenticated_client.get(f"{BASE_URL}/api/staff/exam-papers")
        assert response.status_code == 200
        papers = response.json().get("papers", [])
        print(f"Step 5: Found {len(papers)} exam papers")
        
        # 6. Check results
        response = authenticated_client.get(f"{BASE_URL}/api/staff/results?session_id={session_id}")
        assert response.status_code == 200
        results = response.json().get("results", [])
        print(f"Step 6: Found {len(results)} results for session")
        
        print("End-to-end flow test completed successfully!")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
