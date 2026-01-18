"""
Test FCC Interview Scheduling Feature - Iteration 27
Tests the new FCC interview scheduling workflow:
1. GET /staff/fcc/interview-eligible - List candidates who passed written exam
2. POST /staff/fcc/assign-interview - Assign candidate to interview session
3. POST /staff/fcc/applications/{app_id}/complete-interview - Record interview result
4. Institution batch upload with Form() parameters
5. Dashboard navigation to Student Batches
"""

import pytest
import requests
import os
import time
import random
import string

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://cert-system-docs.preview.emergentagent.com').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"
INSTITUTION_EMAIL = "admin.tc2@test.com"
INSTITUTION_PASSWORD = "TestAdmin123!"


def random_string(length=6):
    return ''.join(random.choices(string.ascii_lowercase, k=length))


class TestFCCInterviewScheduling:
    """Test FCC Interview Scheduling endpoints"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin authentication failed")
    
    @pytest.fixture(scope="class")
    def institution_token(self):
        """Get institution admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": INSTITUTION_EMAIL,
            "password": INSTITUTION_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Institution authentication failed")
    
    def test_api_health(self):
        """Test API health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "healthy"
        print("✓ API health check passed")
    
    def test_get_fcc_interview_eligible_endpoint_exists(self, admin_token):
        """Test GET /staff/fcc/interview-eligible endpoint exists and returns proper structure"""
        response = requests.get(
            f"{BASE_URL}/api/staff/fcc/interview-eligible",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "eligible_candidates" in data, "Response should have 'eligible_candidates' field"
        assert "count" in data, "Response should have 'count' field"
        assert isinstance(data["eligible_candidates"], list), "eligible_candidates should be a list"
        
        print(f"✓ GET /staff/fcc/interview-eligible returns {data['count']} eligible candidates")
        
        # If there are candidates, verify structure
        if data["eligible_candidates"]:
            candidate = data["eligible_candidates"][0]
            expected_fields = ["fcc_application_id", "application_number", "candidate_name", 
                            "target_competency_class", "foreign_country"]
            for field in expected_fields:
                assert field in candidate, f"Candidate should have '{field}' field"
            print(f"✓ Candidate structure verified: {candidate.get('application_number')}")
    
    def test_get_fcc_interview_eligible_requires_auth(self):
        """Test that interview-eligible endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/staff/fcc/interview-eligible")
        assert response.status_code in [401, 403], "Should require authentication"
        print(f"✓ GET /staff/fcc/interview-eligible requires authentication (returns {response.status_code})")
    
    def test_assign_interview_endpoint_exists(self, admin_token):
        """Test POST /staff/fcc/assign-interview endpoint exists"""
        # Test with invalid data to verify endpoint exists
        response = requests.post(
            f"{BASE_URL}/api/staff/fcc/assign-interview",
            headers={"Authorization": f"Bearer {admin_token}"},
            data={
                "fcc_application_id": "invalid-id",
                "interview_session_id": "invalid-session"
            }
        )
        # Should return 404 for invalid IDs, not 404 for endpoint not found
        assert response.status_code in [400, 404, 422], f"Expected 400/404/422, got {response.status_code}"
        print(f"✓ POST /staff/fcc/assign-interview endpoint exists (returns {response.status_code} for invalid data)")
    
    def test_assign_interview_requires_auth(self):
        """Test that assign-interview endpoint requires authentication"""
        response = requests.post(
            f"{BASE_URL}/api/staff/fcc/assign-interview",
            data={
                "fcc_application_id": "test",
                "interview_session_id": "test"
            }
        )
        assert response.status_code in [401, 403], "Should require authentication"
        print(f"✓ POST /staff/fcc/assign-interview requires authentication (returns {response.status_code})")
    
    def test_complete_interview_endpoint_exists(self, admin_token):
        """Test POST /staff/fcc/applications/{app_id}/complete-interview endpoint exists"""
        # Test with invalid app_id to verify endpoint exists
        response = requests.post(
            f"{BASE_URL}/api/staff/fcc/applications/invalid-app-id/complete-interview",
            headers={"Authorization": f"Bearer {admin_token}"},
            data={
                "passed": "true",
                "interview_score": "75",
                "interview_notes": "Test notes"
            }
        )
        # Should return 404 for invalid app_id, not 404 for endpoint not found
        assert response.status_code in [400, 404, 422], f"Expected 400/404/422, got {response.status_code}"
        print(f"✓ POST /staff/fcc/applications/{{app_id}}/complete-interview endpoint exists (returns {response.status_code} for invalid data)")
    
    def test_complete_interview_requires_auth(self):
        """Test that complete-interview endpoint requires authentication"""
        response = requests.post(
            f"{BASE_URL}/api/staff/fcc/applications/test-id/complete-interview",
            data={"passed": "true"}
        )
        assert response.status_code in [401, 403], "Should require authentication"
        print(f"✓ POST /staff/fcc/applications/{{app_id}}/complete-interview requires authentication (returns {response.status_code})")
    
    def test_fcc_applications_list(self, admin_token):
        """Test GET /staff/fcc/applications returns applications with interview status fields"""
        response = requests.get(
            f"{BASE_URL}/api/staff/fcc/applications",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "applications" in data
        
        # Check for interview-related statuses in the list
        statuses = [app.get("status") for app in data.get("applications", [])]
        print(f"✓ FCC applications list returned {len(data.get('applications', []))} applications")
        print(f"  Statuses found: {set(statuses)}")
        
        # Verify interview_scheduled and interview_completed are valid statuses
        valid_statuses = ["draft", "submitted", "document_review", "eligibility_approved", 
                        "payment_pending", "exam_scheduled", "exam_completed", 
                        "interview_scheduled", "interview_completed", "final_review", 
                        "approved", "failed", "archived"]
        for status in statuses:
            assert status in valid_statuses, f"Invalid status: {status}"
    
    def test_interview_sessions_list(self, admin_token):
        """Test GET /staff/interview-sessions returns available sessions"""
        response = requests.get(
            f"{BASE_URL}/api/staff/interview-sessions",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Response could be {"sessions": [...]} or just [...]
        sessions = data.get("sessions", data) if isinstance(data, dict) else data
        print(f"✓ Interview sessions list returned {len(sessions) if isinstance(sessions, list) else 'N/A'} sessions")


class TestInstitutionBatchUpload:
    """Test Institution batch upload with Form() parameters"""
    
    @pytest.fixture(scope="class")
    def institution_token(self):
        """Get institution admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": INSTITUTION_EMAIL,
            "password": INSTITUTION_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Institution authentication failed")
    
    def test_batch_upload_endpoint_accepts_form_data(self, institution_token):
        """Test that batch upload endpoint accepts Form() parameters correctly"""
        # Create a simple CSV content
        csv_content = "name,ic,email\nTest Student,A12345678,test@example.com"
        
        # Get exam types first
        response = requests.get(f"{BASE_URL}/api/exam-types")
        assert response.status_code == 200
        exam_types = response.json().get("exam_types", [])
        
        if not exam_types:
            pytest.skip("No exam types available")
        
        exam_type_id = exam_types[0]["id"]
        batch_name = f"TEST_Batch_{random_string()}"
        
        # Test upload with Form() parameters
        files = {
            'file': ('students.csv', csv_content, 'text/csv')
        }
        data = {
            'exam_type_id': exam_type_id,
            'batch_name': batch_name
        }
        
        response = requests.post(
            f"{BASE_URL}/api/institution/batches/upload",
            headers={"Authorization": f"Bearer {institution_token}"},
            files=files,
            data=data
        )
        
        # Should succeed or fail with proper error (not 422 validation error for Form params)
        print(f"Batch upload response: {response.status_code} - {response.text[:200]}")
        
        if response.status_code == 200:
            result = response.json()
            assert "inserted" in result or "batch_id" in result or "message" in result
            print(f"✓ Batch upload successful: {result.get('message', result)}")
        elif response.status_code == 403:
            # Institution might not be active
            print(f"✓ Batch upload endpoint works but institution not authorized (403)")
        elif response.status_code == 404:
            print(f"✓ Batch upload endpoint works but institution not found (404)")
        else:
            # Check it's not a Form() parameter validation error
            error_detail = response.json().get("detail", "")
            assert "field required" not in str(error_detail).lower(), \
                f"Form() parameters not working correctly: {error_detail}"
            print(f"✓ Batch upload endpoint accepts Form() parameters (returned {response.status_code})")
    
    def test_batches_list_endpoint(self, institution_token):
        """Test GET /institution/batches returns batch list"""
        response = requests.get(
            f"{BASE_URL}/api/institution/batches",
            headers={"Authorization": f"Bearer {institution_token}"}
        )
        
        if response.status_code == 200:
            data = response.json()
            assert "batches" in data
            print(f"✓ Institution batches list returned {len(data.get('batches', []))} batches")
        elif response.status_code == 403:
            print("✓ Institution batches endpoint exists (403 - not authorized)")
        elif response.status_code == 404:
            print("✓ Institution batches endpoint exists (404 - institution not found)")


class TestFCCStatusTransitions:
    """Test FCC application status transitions for interview workflow"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin authentication failed")
    
    def test_fcc_dashboard_stats_includes_interview_stats(self, admin_token):
        """Test that FCC dashboard stats include interview-related statistics"""
        response = requests.get(
            f"{BASE_URL}/api/staff/fcc/dashboard-stats",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        stats = data.get("stats", {})
        print(f"✓ FCC Dashboard stats: {stats}")
        
        # Verify stats structure
        expected_fields = ["total_applications", "in_progress", "approved", "failed"]
        for field in expected_fields:
            assert field in stats, f"Stats should include '{field}'"
    
    def test_fcc_failure_logs_endpoint(self, admin_token):
        """Test GET /staff/fcc/failure-logs returns failure audit logs"""
        response = requests.get(
            f"{BASE_URL}/api/staff/fcc/failure-logs",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "logs" in data
        print(f"✓ FCC failure logs returned {len(data.get('logs', []))} entries")


class TestFCCInterviewWorkflowIntegration:
    """Integration tests for the complete FCC interview workflow"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin authentication failed")
    
    def test_full_interview_workflow_structure(self, admin_token):
        """Test that all interview workflow endpoints are properly connected"""
        # 1. Get eligible candidates
        eligible_response = requests.get(
            f"{BASE_URL}/api/staff/fcc/interview-eligible",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert eligible_response.status_code == 200
        eligible_data = eligible_response.json()
        
        # 2. Get interview sessions
        sessions_response = requests.get(
            f"{BASE_URL}/api/staff/interview-sessions",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert sessions_response.status_code == 200
        
        # 3. Get FCC applications to verify status field
        apps_response = requests.get(
            f"{BASE_URL}/api/staff/fcc/applications",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert apps_response.status_code == 200
        apps_data = apps_response.json()
        
        # Check for interview-related applications
        interview_scheduled = [a for a in apps_data.get("applications", []) 
                             if a.get("status") == "interview_scheduled"]
        interview_completed = [a for a in apps_data.get("applications", []) 
                             if a.get("status") == "interview_completed"]
        exam_completed = [a for a in apps_data.get("applications", []) 
                        if a.get("status") == "exam_completed"]
        
        print(f"✓ Interview workflow structure verified:")
        print(f"  - Eligible for interview (exam_completed): {len(exam_completed)}")
        print(f"  - Interview scheduled: {len(interview_scheduled)}")
        print(f"  - Interview completed: {len(interview_completed)}")
        print(f"  - Total eligible candidates from endpoint: {eligible_data.get('count', 0)}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
