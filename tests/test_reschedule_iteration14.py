"""
Test Suite for P1 Reschedule Request Feature - Iteration 14
Tests:
1. Candidate reschedule request creation (POST /candidate/reschedule-requests)
2. Candidate reschedule request listing (GET /candidate/reschedule-requests)
3. Staff reschedule request listing (GET /staff/reschedule-requests)
4. Staff approve/reject reschedule (PUT /staff/reschedule-requests/{id})
"""

import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"

class TestRescheduleFeature:
    """Test reschedule request endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.admin_token = None
        self.candidate_token = None
        self.test_candidate_email = f"test_reschedule_{uuid.uuid4().hex[:8]}@test.com"
        self.test_candidate_password = "Test@123"
    
    def get_admin_token(self):
        """Get admin/staff token"""
        if self.admin_token:
            return self.admin_token
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code == 200:
            self.admin_token = response.json().get("access_token")
            return self.admin_token
        pytest.skip(f"Admin login failed: {response.status_code}")
    
    def create_test_candidate(self):
        """Create a test candidate and return token"""
        # Register
        register_response = self.session.post(f"{BASE_URL}/api/auth/register", json={
            "email": self.test_candidate_email,
            "password": self.test_candidate_password,
            "first_name": "Test",
            "last_name": "Reschedule",
            "ic_number": f"TEST{uuid.uuid4().hex[:8]}",
            "phone": "+60123456789"
        })
        
        if register_response.status_code in [200, 201]:
            # Login
            login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
                "email": self.test_candidate_email,
                "password": self.test_candidate_password
            })
            if login_response.status_code == 200:
                self.candidate_token = login_response.json().get("access_token")
                return self.candidate_token
        
        # Try login if already exists
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": self.test_candidate_email,
            "password": self.test_candidate_password
        })
        if login_response.status_code == 200:
            self.candidate_token = login_response.json().get("access_token")
            return self.candidate_token
        
        return None
    
    # ==================== API Health Check ====================
    def test_01_api_health(self):
        """Test API is accessible"""
        response = self.session.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200, f"Health check failed: {response.status_code}"
        print("✓ API health check passed")
    
    # ==================== Admin/Staff Login ====================
    def test_02_admin_login(self):
        """Test admin login"""
        token = self.get_admin_token()
        assert token is not None, "Admin login failed"
        print("✓ Admin login successful")
    
    # ==================== Staff Reschedule Endpoints ====================
    def test_03_staff_list_reschedule_requests(self):
        """Test staff can list reschedule requests"""
        token = self.get_admin_token()
        response = self.session.get(
            f"{BASE_URL}/api/staff/reschedule-requests",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Staff list reschedule failed: {response.status_code}"
        data = response.json()
        assert "requests" in data, "Response should contain 'requests' key"
        print(f"✓ Staff can list reschedule requests (found {len(data['requests'])} requests)")
    
    def test_04_staff_list_reschedule_with_status_filter(self):
        """Test staff can filter reschedule requests by status"""
        token = self.get_admin_token()
        
        # Test pending filter
        response = self.session.get(
            f"{BASE_URL}/api/staff/reschedule-requests?status=pending",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Filter by pending failed: {response.status_code}"
        
        # Test approved filter
        response = self.session.get(
            f"{BASE_URL}/api/staff/reschedule-requests?status=approved",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Filter by approved failed: {response.status_code}"
        
        # Test rejected filter
        response = self.session.get(
            f"{BASE_URL}/api/staff/reschedule-requests?status=rejected",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Filter by rejected failed: {response.status_code}"
        
        print("✓ Staff can filter reschedule requests by status")
    
    def test_05_staff_reschedule_response_structure(self):
        """Test staff reschedule response includes candidate info"""
        token = self.get_admin_token()
        response = self.session.get(
            f"{BASE_URL}/api/staff/reschedule-requests",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # If there are requests, verify structure
        if data["requests"]:
            req = data["requests"][0]
            # Check expected fields
            expected_fields = ["id", "booking_id", "booking_type", "candidate_id", "reason", "status", "created_at"]
            for field in expected_fields:
                assert field in req, f"Missing field: {field}"
            
            # Check candidate info enrichment
            assert "candidate_name" in req or "candidate_email" in req, "Should include candidate info"
            print(f"✓ Reschedule response structure verified with candidate info")
        else:
            print("✓ No reschedule requests to verify structure (empty list)")
    
    # ==================== Candidate Reschedule Endpoints ====================
    def test_06_candidate_list_reschedule_requests(self):
        """Test candidate can list their reschedule requests"""
        token = self.create_test_candidate()
        if not token:
            pytest.skip("Could not create test candidate")
        
        response = self.session.get(
            f"{BASE_URL}/api/candidate/reschedule-requests",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Candidate list reschedule failed: {response.status_code}"
        data = response.json()
        assert "requests" in data, "Response should contain 'requests' key"
        print(f"✓ Candidate can list reschedule requests (found {len(data['requests'])} requests)")
    
    def test_07_candidate_create_reschedule_without_booking(self):
        """Test candidate cannot create reschedule for non-existent booking"""
        token = self.create_test_candidate()
        if not token:
            pytest.skip("Could not create test candidate")
        
        response = self.session.post(
            f"{BASE_URL}/api/candidate/reschedule-requests",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "booking_id": "non-existent-booking-id",
                "booking_type": "exam",
                "reason": "Test reason for reschedule"
            }
        )
        # Should fail with 404 (booking not found)
        assert response.status_code == 404, f"Expected 404 for non-existent booking, got {response.status_code}"
        print("✓ Candidate cannot create reschedule for non-existent booking (404)")
    
    def test_08_candidate_create_reschedule_validation(self):
        """Test reschedule request validation"""
        token = self.create_test_candidate()
        if not token:
            pytest.skip("Could not create test candidate")
        
        # Test missing required fields
        response = self.session.post(
            f"{BASE_URL}/api/candidate/reschedule-requests",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "booking_type": "exam"
                # Missing booking_id and reason
            }
        )
        assert response.status_code == 422, f"Expected 422 for validation error, got {response.status_code}"
        print("✓ Reschedule request validation works (422 for missing fields)")
    
    # ==================== Staff Review Endpoints ====================
    def test_09_staff_review_nonexistent_request(self):
        """Test staff cannot review non-existent request"""
        token = self.get_admin_token()
        response = self.session.put(
            f"{BASE_URL}/api/staff/reschedule-requests/non-existent-id",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "status": "approved",
                "review_notes": "Test approval"
            }
        )
        assert response.status_code == 404, f"Expected 404 for non-existent request, got {response.status_code}"
        print("✓ Staff cannot review non-existent request (404)")
    
    def test_10_staff_review_validation(self):
        """Test staff review validation"""
        token = self.get_admin_token()
        
        # Test with invalid status
        response = self.session.put(
            f"{BASE_URL}/api/staff/reschedule-requests/some-id",
            headers={"Authorization": f"Bearer {token}"},
            json={
                # Missing status field
                "review_notes": "Test"
            }
        )
        assert response.status_code in [404, 422], f"Expected 404 or 422, got {response.status_code}"
        print("✓ Staff review validation works")
    
    # ==================== Authorization Tests ====================
    def test_11_candidate_cannot_access_staff_endpoints(self):
        """Test candidate cannot access staff reschedule endpoints"""
        token = self.create_test_candidate()
        if not token:
            pytest.skip("Could not create test candidate")
        
        # Try to access staff list
        response = self.session.get(
            f"{BASE_URL}/api/staff/reschedule-requests",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 403, f"Expected 403 for unauthorized access, got {response.status_code}"
        
        # Try to review a request
        response = self.session.put(
            f"{BASE_URL}/api/staff/reschedule-requests/some-id",
            headers={"Authorization": f"Bearer {token}"},
            json={"status": "approved"}
        )
        assert response.status_code == 403, f"Expected 403 for unauthorized review, got {response.status_code}"
        
        print("✓ Candidate cannot access staff reschedule endpoints (403)")
    
    def test_12_unauthenticated_access_denied(self):
        """Test unauthenticated users cannot access reschedule endpoints"""
        # Candidate endpoint - accepts 401 or 403 (both indicate access denied)
        response = self.session.get(f"{BASE_URL}/api/candidate/reschedule-requests")
        assert response.status_code in [401, 403], f"Expected 401/403 for unauthenticated, got {response.status_code}"
        
        # Staff endpoint
        response = self.session.get(f"{BASE_URL}/api/staff/reschedule-requests")
        assert response.status_code in [401, 403], f"Expected 401/403 for unauthenticated, got {response.status_code}"
        
        print("✓ Unauthenticated access denied (401/403)")
    
    # ==================== Candidate Bookings Endpoint ====================
    def test_13_candidate_bookings_endpoint(self):
        """Test candidate bookings endpoint works"""
        token = self.create_test_candidate()
        if not token:
            pytest.skip("Could not create test candidate")
        
        response = self.session.get(
            f"{BASE_URL}/api/candidate/bookings",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Candidate bookings failed: {response.status_code}"
        data = response.json()
        assert "bookings" in data, "Response should contain 'bookings' key"
        print(f"✓ Candidate bookings endpoint works (found {len(data['bookings'])} bookings)")


class TestRescheduleWorkflow:
    """Test complete reschedule workflow with existing data"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    def get_admin_token(self):
        """Get admin/staff token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        return None
    
    def test_14_verify_existing_reschedule_requests(self):
        """Verify existing reschedule requests in system"""
        token = self.get_admin_token()
        if not token:
            pytest.skip("Admin login failed")
        
        response = self.session.get(
            f"{BASE_URL}/api/staff/reschedule-requests",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        pending = [r for r in data["requests"] if r["status"] == "pending"]
        approved = [r for r in data["requests"] if r["status"] == "approved"]
        rejected = [r for r in data["requests"] if r["status"] == "rejected"]
        
        print(f"✓ Reschedule requests summary:")
        print(f"  - Total: {len(data['requests'])}")
        print(f"  - Pending: {len(pending)}")
        print(f"  - Approved: {len(approved)}")
        print(f"  - Rejected: {len(rejected)}")
    
    def test_15_process_pending_request_if_exists(self):
        """Test processing a pending request if one exists"""
        token = self.get_admin_token()
        if not token:
            pytest.skip("Admin login failed")
        
        # Get pending requests
        response = self.session.get(
            f"{BASE_URL}/api/staff/reschedule-requests?status=pending",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        if not data["requests"]:
            print("✓ No pending requests to process (skipping)")
            return
        
        # Get first pending request
        pending_request = data["requests"][0]
        request_id = pending_request["id"]
        
        print(f"  Found pending request: {request_id}")
        print(f"  Candidate: {pending_request.get('candidate_name', 'N/A')}")
        print(f"  Reason: {pending_request.get('reason', 'N/A')}")
        
        # Note: Not actually approving/rejecting to preserve test data
        print("✓ Pending request found and verified (not modifying to preserve data)")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
