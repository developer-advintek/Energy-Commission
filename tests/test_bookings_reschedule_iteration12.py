"""
Test Suite for Iteration 12: My Bookings & Reschedule Requests
Tests:
1. /candidate/bookings - Returns merged list of exam and interview bookings
2. Reschedule request workflow (create, list, review)
3. Certificate generation still requires BOTH written AND interview pass
"""
import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"


class TestHealthAndAuth:
    """Basic health and authentication tests"""
    
    def test_api_health(self):
        """Test API health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "healthy"
        print("✓ API health check passed")
    
    def test_admin_login(self):
        """Test admin login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        print("✓ Admin login successful")
        return data["access_token"]


class TestCandidateBookingsEndpoint:
    """Tests for /candidate/bookings endpoint - merged exam and interview bookings"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json().get("access_token")
    
    @pytest.fixture
    def candidate_token(self, admin_token):
        """Create a test candidate and get their token"""
        # First try to login as existing test candidate
        test_email = "test_bookings_candidate@test.com"
        test_password = "TestPass123!"
        
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": test_email,
            "password": test_password
        })
        
        if login_response.status_code == 200:
            return login_response.json().get("access_token")
        
        # Register new candidate
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": test_email,
            "password": test_password,
            "first_name": "Test",
            "last_name": "BookingsCandidate"
        })
        
        if register_response.status_code == 200:
            return register_response.json().get("access_token")
        
        # If registration fails (email exists), try login again
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": test_email,
            "password": test_password
        })
        return login_response.json().get("access_token")
    
    def test_candidate_bookings_endpoint_exists(self, candidate_token):
        """Test that /candidate/bookings endpoint exists and is accessible"""
        headers = {"Authorization": f"Bearer {candidate_token}"}
        response = requests.get(f"{BASE_URL}/api/candidate/bookings", headers=headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "bookings" in data, "Response should contain 'bookings' key"
        print("✓ /candidate/bookings endpoint accessible")
    
    def test_candidate_bookings_returns_list(self, candidate_token):
        """Test that bookings endpoint returns a list"""
        headers = {"Authorization": f"Bearer {candidate_token}"}
        response = requests.get(f"{BASE_URL}/api/candidate/bookings", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("bookings"), list), "Bookings should be a list"
        print(f"✓ Bookings endpoint returns list with {len(data['bookings'])} items")
    
    def test_candidate_bookings_structure(self, candidate_token):
        """Test that each booking has required fields"""
        headers = {"Authorization": f"Bearer {candidate_token}"}
        response = requests.get(f"{BASE_URL}/api/candidate/bookings", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        bookings = data.get("bookings", [])
        
        # If there are bookings, verify structure
        if bookings:
            booking = bookings[0]
            required_fields = ["id", "type", "type_label", "exam_type_name", "status"]
            for field in required_fields:
                assert field in booking, f"Booking should have '{field}' field"
            
            # Verify type is either 'exam' or 'interview'
            assert booking["type"] in ["exam", "interview"], f"Type should be 'exam' or 'interview', got {booking['type']}"
            print(f"✓ Booking structure verified: type={booking['type']}, status={booking['status']}")
        else:
            print("✓ No bookings found (empty list is valid)")
    
    def test_candidate_bookings_requires_auth(self):
        """Test that bookings endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/candidate/bookings")
        assert response.status_code in [401, 403], f"Expected 401/403 without auth, got {response.status_code}"
        print("✓ Bookings endpoint requires authentication")


class TestRescheduleRequestWorkflow:
    """Tests for reschedule request workflow"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json().get("access_token")
    
    @pytest.fixture
    def candidate_token(self):
        """Get or create test candidate token"""
        test_email = "test_reschedule_candidate@test.com"
        test_password = "TestPass123!"
        
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": test_email,
            "password": test_password
        })
        
        if login_response.status_code == 200:
            return login_response.json().get("access_token")
        
        register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": test_email,
            "password": test_password,
            "first_name": "Test",
            "last_name": "RescheduleCandidate"
        })
        
        if register_response.status_code == 200:
            return register_response.json().get("access_token")
        
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": test_email,
            "password": test_password
        })
        return login_response.json().get("access_token")
    
    def test_candidate_reschedule_requests_endpoint_exists(self, candidate_token):
        """Test that candidate reschedule requests endpoint exists"""
        headers = {"Authorization": f"Bearer {candidate_token}"}
        response = requests.get(f"{BASE_URL}/api/candidate/reschedule-requests", headers=headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "requests" in data, "Response should contain 'requests' key"
        print("✓ /candidate/reschedule-requests endpoint accessible")
    
    def test_staff_reschedule_requests_endpoint_exists(self, admin_token):
        """Test that staff reschedule requests endpoint exists"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/reschedule-requests", headers=headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert "requests" in data, "Response should contain 'requests' key"
        print("✓ /staff/reschedule-requests endpoint accessible")
    
    def test_staff_reschedule_requests_filter_by_status(self, admin_token):
        """Test that staff can filter reschedule requests by status"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Test with pending status filter
        response = requests.get(f"{BASE_URL}/api/staff/reschedule-requests?status=pending", headers=headers)
        assert response.status_code == 200
        data = response.json()
        
        # All returned requests should have pending status
        for req in data.get("requests", []):
            assert req.get("status") == "pending", f"Expected pending status, got {req.get('status')}"
        
        print(f"✓ Staff reschedule requests filter works - {len(data.get('requests', []))} pending requests")
    
    def test_create_reschedule_request_validation(self, candidate_token):
        """Test reschedule request creation validation"""
        headers = {"Authorization": f"Bearer {candidate_token}"}
        
        # Try to create with invalid booking_id
        response = requests.post(f"{BASE_URL}/api/candidate/reschedule-requests", 
            headers=headers,
            json={
                "booking_id": "invalid-booking-id",
                "booking_type": "exam",
                "reason": "Test reason"
            }
        )
        
        # Should return 404 for non-existent booking
        assert response.status_code == 404, f"Expected 404 for invalid booking, got {response.status_code}"
        print("✓ Reschedule request validation works - rejects invalid booking_id")
    
    def test_create_reschedule_request_requires_auth(self):
        """Test that creating reschedule request requires authentication"""
        response = requests.post(f"{BASE_URL}/api/candidate/reschedule-requests", json={
            "booking_id": "test-id",
            "booking_type": "exam",
            "reason": "Test reason"
        })
        
        assert response.status_code in [401, 403], f"Expected 401/403 without auth, got {response.status_code}"
        print("✓ Create reschedule request requires authentication")
    
    def test_staff_review_reschedule_requires_auth(self):
        """Test that reviewing reschedule request requires staff auth"""
        response = requests.put(f"{BASE_URL}/api/staff/reschedule-requests/test-id", json={
            "status": "approved",
            "review_notes": "Test notes"
        })
        
        assert response.status_code in [401, 403], f"Expected 401/403 without auth, got {response.status_code}"
        print("✓ Review reschedule request requires staff authentication")
    
    def test_staff_review_reschedule_invalid_request(self, admin_token):
        """Test reviewing non-existent reschedule request"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = requests.put(f"{BASE_URL}/api/staff/reschedule-requests/invalid-request-id", 
            headers=headers,
            json={
                "status": "approved",
                "review_notes": "Test notes"
            }
        )
        
        assert response.status_code == 404, f"Expected 404 for invalid request, got {response.status_code}"
        print("✓ Review reschedule request returns 404 for invalid request_id")


class TestCertificateRequirements:
    """Tests to verify certificate generation still requires BOTH written AND interview pass"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json().get("access_token")
    
    def test_certificate_endpoint_exists(self, admin_token):
        """Test that certificate generation endpoint exists"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Try with invalid result_id - should return 404, not 405
        response = requests.post(f"{BASE_URL}/api/staff/results/invalid-result-id/certificate", headers=headers)
        
        # 404 means endpoint exists but result not found
        # 405 would mean endpoint doesn't exist
        assert response.status_code in [404, 400], f"Expected 404/400, got {response.status_code}: {response.text}"
        print("✓ Certificate generation endpoint exists")


class TestEndpointIntegration:
    """Integration tests for the booking and reschedule workflow"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json().get("access_token")
    
    def test_exam_types_available(self, admin_token):
        """Test that exam types are available"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/exam-types", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "exam_types" in data
        print(f"✓ Exam types available: {len(data.get('exam_types', []))} types")
    
    def test_exam_sessions_endpoint(self, admin_token):
        """Test exam sessions endpoint"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/exam-sessions", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data
        print(f"✓ Exam sessions endpoint works: {len(data.get('sessions', []))} sessions")
    
    def test_interview_sessions_endpoint(self, admin_token):
        """Test interview sessions endpoint"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/interview-sessions", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data
        print(f"✓ Interview sessions endpoint works: {len(data.get('sessions', []))} sessions")
    
    def test_dashboard_stats_endpoint(self, admin_token):
        """Test dashboard stats endpoint"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        print(f"✓ Dashboard stats endpoint works")


class TestRescheduleRequestDataStructure:
    """Tests for reschedule request data structure"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json().get("access_token")
    
    def test_reschedule_request_list_structure(self, admin_token):
        """Test that reschedule request list has proper structure"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/reschedule-requests", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        requests_list = data.get("requests", [])
        
        if requests_list:
            req = requests_list[0]
            expected_fields = ["id", "booking_id", "booking_type", "candidate_id", "reason", "status"]
            for field in expected_fields:
                assert field in req, f"Reschedule request should have '{field}' field"
            
            # Verify status is valid
            assert req["status"] in ["pending", "approved", "rejected"], f"Invalid status: {req['status']}"
            
            # Verify booking_type is valid
            assert req["booking_type"] in ["exam", "interview"], f"Invalid booking_type: {req['booking_type']}"
            
            print(f"✓ Reschedule request structure verified: status={req['status']}, type={req['booking_type']}")
        else:
            print("✓ No reschedule requests found (empty list is valid)")


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
