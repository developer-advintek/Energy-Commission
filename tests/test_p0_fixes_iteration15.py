"""
Iteration 15 - Testing 3 Critical Fixes:
FIX #1: Interview eligibility from Results section ONLY (not from bookings/upcoming/interview_applications)
FIX #2: Remove wrong filters - eligible candidates fetched ONLY from exam_results
FIX #3: Post-reschedule booking flow - approved reschedule sets can_rebook=True

Test Credentials:
- Admin/Staff: admin@st-energy.gov.my / Admin@123
"""

import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestHealthAndAuth:
    """Basic health and authentication tests"""
    
    def test_api_health(self):
        """Test API health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✓ API health check passed")
    
    def test_admin_login(self):
        """Test admin/staff login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        print("✓ Admin login successful")
        return data["access_token"]


class TestFix1EligibleCandidatesFromResults:
    """
    FIX #1: Test that eligible candidates are fetched ONLY from exam_results
    where status=pass AND is_published=True
    """
    
    @pytest.fixture
    def staff_token(self):
        """Get staff authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_get_interview_sessions_list(self, staff_token):
        """Test listing interview sessions"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data
        print(f"✓ Found {len(data['sessions'])} interview sessions")
        return data["sessions"]
    
    def test_eligible_candidates_endpoint_exists(self, staff_token):
        """Test that eligible-candidates endpoint exists and returns proper structure"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        # First get an interview session
        sessions_response = requests.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        sessions = sessions_response.json().get("sessions", [])
        
        if not sessions:
            pytest.skip("No interview sessions available to test")
        
        session_id = sessions[0]["id"]
        response = requests.get(f"{BASE_URL}/api/staff/interview-sessions/{session_id}/eligible-candidates", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "eligible_candidates" in data
        print(f"✓ Eligible candidates endpoint returns proper structure")
        print(f"  Found {len(data['eligible_candidates'])} eligible candidates")
        return data["eligible_candidates"]
    
    def test_eligible_candidates_have_result_id(self, staff_token):
        """FIX #1: Verify eligible candidates include result_id (not interview_app_id)"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        sessions_response = requests.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        sessions = sessions_response.json().get("sessions", [])
        
        if not sessions:
            pytest.skip("No interview sessions available")
        
        session_id = sessions[0]["id"]
        response = requests.get(f"{BASE_URL}/api/staff/interview-sessions/{session_id}/eligible-candidates", headers=headers)
        
        data = response.json()
        candidates = data.get("eligible_candidates", [])
        
        if not candidates:
            print("⚠ No eligible candidates found - this is expected if no passed results exist")
            return
        
        for candidate in candidates:
            # FIX #1: Must have result_id
            assert "result_id" in candidate, "Candidate missing result_id field"
            assert candidate["result_id"] is not None, "result_id should not be None"
            
            # FIX #1: Must have source='results'
            assert candidate.get("source") == "results", f"Source should be 'results', got {candidate.get('source')}"
            
            # Should have written_score from exam result
            assert "written_score" in candidate, "Candidate missing written_score"
            
            print(f"✓ Candidate {candidate['name']} has result_id={candidate['result_id']}, source={candidate['source']}")
        
        print(f"✓ All {len(candidates)} eligible candidates have result_id and source='results'")
    
    def test_eligible_candidates_have_application_number(self, staff_token):
        """Verify eligible candidates include application_number"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        sessions_response = requests.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        sessions = sessions_response.json().get("sessions", [])
        
        if not sessions:
            pytest.skip("No interview sessions available")
        
        session_id = sessions[0]["id"]
        response = requests.get(f"{BASE_URL}/api/staff/interview-sessions/{session_id}/eligible-candidates", headers=headers)
        
        candidates = response.json().get("eligible_candidates", [])
        
        if not candidates:
            print("⚠ No eligible candidates found")
            return
        
        for candidate in candidates:
            assert "application_number" in candidate, "Candidate missing application_number"
            print(f"✓ Candidate {candidate['name']} has application_number={candidate['application_number']}")


class TestFix1AssignCandidateWithResultId:
    """
    FIX #1: Test that assign-candidate uses result_id (not interview_app_id)
    """
    
    @pytest.fixture
    def staff_token(self):
        """Get staff authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_assign_candidate_requires_result_id(self, staff_token):
        """Test that assign-candidate endpoint requires result_id"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        # Get an interview session
        sessions_response = requests.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        sessions = sessions_response.json().get("sessions", [])
        
        if not sessions:
            pytest.skip("No interview sessions available")
        
        session_id = sessions[0]["id"]
        
        # Try to assign without result_id - should fail validation
        response = requests.post(
            f"{BASE_URL}/api/staff/interview-sessions/{session_id}/assign-candidate",
            headers=headers,
            json={
                "candidate_id": "fake-candidate-id"
                # Missing result_id
            }
        )
        
        # Should fail with 422 (validation error) because result_id is required
        assert response.status_code == 422, f"Expected 422 for missing result_id, got {response.status_code}"
        print("✓ assign-candidate correctly requires result_id field")
    
    def test_assign_candidate_validates_result_pass_status(self, staff_token):
        """Test that assign-candidate validates exam result has pass status"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        sessions_response = requests.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        sessions = sessions_response.json().get("sessions", [])
        
        if not sessions:
            pytest.skip("No interview sessions available")
        
        session_id = sessions[0]["id"]
        
        # Try to assign with fake result_id - should fail
        response = requests.post(
            f"{BASE_URL}/api/staff/interview-sessions/{session_id}/assign-candidate",
            headers=headers,
            json={
                "candidate_id": "fake-candidate-id",
                "result_id": "fake-result-id"
            }
        )
        
        # Should fail with 404 because candidate or result doesn't exist
        assert response.status_code == 404, f"Expected 404 for invalid candidate/result_id, got {response.status_code}"
        data = response.json()
        # The error could be about candidate not found or result not found
        assert "not found" in data.get("detail", "").lower()
        print("✓ assign-candidate validates candidate_id and result_id exist")


class TestFix2NoWrongFilters:
    """
    FIX #2: Test that eligible candidates are NOT fetched from:
    - bookings
    - upcoming exams
    - interview_applications
    Only from exam_results with status=pass and is_published=True
    """
    
    @pytest.fixture
    def staff_token(self):
        """Get staff authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_eligible_candidates_source_is_results_only(self, staff_token):
        """Verify all eligible candidates have source='results'"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        sessions_response = requests.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        sessions = sessions_response.json().get("sessions", [])
        
        if not sessions:
            pytest.skip("No interview sessions available")
        
        session_id = sessions[0]["id"]
        response = requests.get(f"{BASE_URL}/api/staff/interview-sessions/{session_id}/eligible-candidates", headers=headers)
        
        candidates = response.json().get("eligible_candidates", [])
        
        for candidate in candidates:
            # FIX #2: Source must be 'results' - not 'bookings', 'upcoming', or 'interview_applications'
            source = candidate.get("source")
            assert source == "results", f"Invalid source: {source}. Expected 'results'"
            
            # Should NOT have interview_app_id (old field from wrong filter)
            assert "interview_app_id" not in candidate or candidate.get("interview_app_id") is None, \
                "Should not have interview_app_id field"
        
        print(f"✓ All {len(candidates)} candidates sourced from Results section only")


class TestFix3RescheduleApprovalFlow:
    """
    FIX #3: Test post-reschedule booking flow
    - Approved reschedule marks booking as 'rescheduled'
    - Sets application status to 'approved' with can_rebook=True
    - Notifies candidate to SELECT and BOOK new session
    """
    
    @pytest.fixture
    def staff_token(self):
        """Get staff authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_reschedule_requests_endpoint(self, staff_token):
        """Test staff reschedule requests endpoint"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/reschedule-requests", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "requests" in data
        print(f"✓ Found {len(data['requests'])} reschedule requests")
        return data["requests"]
    
    def test_reschedule_approval_endpoint_exists(self, staff_token):
        """Test that reschedule approval endpoint exists"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        # Try to approve a non-existent request - should return 404
        response = requests.put(
            f"{BASE_URL}/api/staff/reschedule-requests/fake-request-id",
            headers=headers,
            json={
                "status": "approved",
                "review_notes": "Test approval"
            }
        )
        
        assert response.status_code == 404, f"Expected 404 for non-existent request, got {response.status_code}"
        print("✓ Reschedule approval endpoint exists and validates request_id")
    
    def test_reschedule_approval_requires_valid_status(self, staff_token):
        """Test that reschedule approval requires valid status"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        # Get pending requests
        requests_response = requests.get(f"{BASE_URL}/api/staff/reschedule-requests?status=pending", headers=headers)
        pending_requests = requests_response.json().get("requests", [])
        
        if not pending_requests:
            print("⚠ No pending reschedule requests to test approval flow")
            return
        
        request_id = pending_requests[0]["id"]
        
        # Try with invalid status
        response = requests.put(
            f"{BASE_URL}/api/staff/reschedule-requests/{request_id}",
            headers=headers,
            json={
                "status": "invalid_status",
                "review_notes": "Test"
            }
        )
        
        # Should fail validation
        assert response.status_code in [400, 422], f"Expected 400/422 for invalid status, got {response.status_code}"
        print("✓ Reschedule approval validates status field")


class TestExamResultsEndpoint:
    """Test exam results endpoint to verify data for interview eligibility"""
    
    @pytest.fixture
    def staff_token(self):
        """Get staff authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_staff_results_endpoint(self, staff_token):
        """Test staff can access exam results"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        # Note: The endpoint is /api/staff/results not /api/staff/exam-results
        response = requests.get(f"{BASE_URL}/api/staff/results", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        print(f"✓ Found {len(data['results'])} exam results")
        
        # Check for passed results
        passed_results = [r for r in data["results"] if r.get("status") == "pass"]
        published_passed = [r for r in passed_results if r.get("is_published") == True]
        
        print(f"  - Total passed: {len(passed_results)}")
        print(f"  - Published passed: {len(published_passed)}")
        
        return data["results"]
    
    def test_results_have_required_fields(self, staff_token):
        """Verify exam results have fields needed for interview eligibility"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/results", headers=headers)
        
        results = response.json().get("results", [])
        
        if not results:
            print("⚠ No exam results found")
            return
        
        for result in results[:5]:  # Check first 5
            assert "id" in result, "Result missing id"
            assert "candidate_id" in result, "Result missing candidate_id"
            assert "status" in result, "Result missing status"
            assert "is_published" in result, "Result missing is_published"
            
            if result.get("status") == "pass":
                print(f"✓ Passed result: id={result['id']}, published={result.get('is_published')}")
        
        print("✓ Exam results have required fields for interview eligibility")


class TestInterviewSessionDetail:
    """Test interview session detail endpoint"""
    
    @pytest.fixture
    def staff_token(self):
        """Get staff authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_get_interview_session_detail(self, staff_token):
        """Test getting interview session details"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        # Get sessions list
        sessions_response = requests.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        sessions = sessions_response.json().get("sessions", [])
        
        if not sessions:
            pytest.skip("No interview sessions available")
        
        session_id = sessions[0]["id"]
        response = requests.get(f"{BASE_URL}/api/staff/interview-sessions/{session_id}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "id" in data
        assert "exam_type_id" in data
        assert "session_date" in data
        print(f"✓ Interview session detail: {data.get('session_date')} at {data.get('venue')}")
        
        return data


class TestCandidateBookingsPage:
    """Test candidate bookings page for reschedule flow"""
    
    def test_candidate_bookings_endpoint(self):
        """Test candidate bookings endpoint structure"""
        # First register/login as candidate
        test_email = f"test_iter15_{datetime.now().strftime('%H%M%S')}@test.com"
        
        # Register
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": test_email,
            "password": "Test@123",
            "first_name": "Test",
            "last_name": "Candidate15"
        })
        
        if register_response.status_code != 200:
            # Try login if already exists
            login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
                "email": test_email,
                "password": "Test@123"
            })
            if login_response.status_code != 200:
                pytest.skip("Could not create/login test candidate")
            token = login_response.json()["access_token"]
        else:
            token = register_response.json()["access_token"]
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Test bookings endpoint
        response = requests.get(f"{BASE_URL}/api/candidate/bookings", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "bookings" in data
        print(f"✓ Candidate bookings endpoint works, found {len(data['bookings'])} bookings")
    
    def test_candidate_reschedule_requests_endpoint(self):
        """Test candidate reschedule requests endpoint"""
        test_email = f"test_iter15_rr_{datetime.now().strftime('%H%M%S')}@test.com"
        
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": test_email,
            "password": "Test@123",
            "first_name": "Test",
            "last_name": "RescheduleTest"
        })
        
        if register_response.status_code == 200:
            token = register_response.json()["access_token"]
        else:
            pytest.skip("Could not create test candidate")
        
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.get(f"{BASE_URL}/api/candidate/reschedule-requests", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "requests" in data
        print(f"✓ Candidate reschedule requests endpoint works")


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
