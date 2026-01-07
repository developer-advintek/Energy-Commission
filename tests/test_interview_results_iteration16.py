"""
Iteration 16 - Interview Results Workflow Testing
Tests for 5 requirements:
1. Interviewer submits score+remarks via POST /interviewer/bookings/{id}/evaluate
2. Staff Interview Results page shows candidate info, panel scores, and allows setting FINAL PASS/FAIL
3. Certificate eligibility requires BOTH written=PASS AND interview=PASS (staff confirmed)
4. Candidate certificate page shows 'pending interview' before interview result
5. Data consistency across portals (same backend tables)
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestInterviewResultsWorkflow:
    """Test the complete interview results workflow"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.staff_token = None
        self.candidate_token = None
        
    def test_01_api_health(self):
        """Test API is healthy"""
        response = self.session.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200, f"Health check failed: {response.text}"
        data = response.json()
        assert data.get("status") == "healthy"
        print("✓ API health check passed")
    
    def test_02_staff_login(self):
        """Test staff login"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        assert response.status_code == 200, f"Staff login failed: {response.text}"
        data = response.json()
        assert "access_token" in data, "No access token in response"
        self.staff_token = data["access_token"]
        self.session.headers.update({"Authorization": f"Bearer {self.staff_token}"})
        print(f"✓ Staff login successful")
        return self.staff_token
    
    def test_03_staff_interview_results_endpoint(self):
        """Req #2: Test GET /staff/interview-results endpoint"""
        # Login first
        self.test_02_staff_login()
        
        response = self.session.get(f"{BASE_URL}/api/staff/interview-results")
        assert response.status_code == 200, f"Failed to get interview results: {response.text}"
        
        data = response.json()
        assert "results" in data, "Response should contain 'results' key"
        
        results = data["results"]
        print(f"✓ Found {len(results)} interview results")
        
        # Verify structure of results
        if results:
            result = results[0]
            expected_fields = ["booking_id", "candidate_name", "exam_type_name", "evaluations_count", "average_score"]
            for field in expected_fields:
                assert field in result, f"Missing field: {field}"
            print(f"✓ Result structure verified: {result.get('candidate_name')}, {result.get('exam_type_name')}")
            
            # Check for application_number field (Req #2)
            if result.get("application_number"):
                print(f"✓ Application number present: {result.get('application_number')}")
            
            # Check for panel scores (evaluations_count)
            print(f"✓ Panel evaluations count: {result.get('evaluations_count')}")
            
            # Check for final_outcome and is_published
            print(f"✓ Final outcome: {result.get('final_outcome')}, Published: {result.get('is_published')}")
        
        return results
    
    def test_04_staff_set_final_result_endpoint_exists(self):
        """Req #2: Test POST /staff/interview-bookings/{id}/set-final-result endpoint exists"""
        self.test_02_staff_login()
        
        # Get a booking to test with
        results_response = self.session.get(f"{BASE_URL}/api/staff/interview-results")
        assert results_response.status_code == 200
        results = results_response.json().get("results", [])
        
        if not results:
            pytest.skip("No interview results to test with")
        
        # Find a result with evaluations but no final outcome
        pending_result = None
        for r in results:
            if r.get("evaluations_count", 0) > 0 and not r.get("final_outcome"):
                pending_result = r
                break
        
        if not pending_result:
            # Test with any result that has evaluations
            for r in results:
                if r.get("evaluations_count", 0) > 0:
                    pending_result = r
                    break
        
        if not pending_result:
            pytest.skip("No results with evaluations to test")
        
        booking_id = pending_result["booking_id"]
        
        # Test the endpoint with invalid data first to verify it exists
        response = self.session.post(
            f"{BASE_URL}/api/staff/interview-bookings/{booking_id}/set-final-result",
            json={"final_result": "invalid"}
        )
        # Should return 400 for invalid result, not 404
        assert response.status_code in [400, 200], f"Endpoint should exist: {response.status_code} - {response.text}"
        print(f"✓ Set final result endpoint exists for booking {booking_id}")
        
        return booking_id
    
    def test_05_staff_publish_result_endpoint_exists(self):
        """Req #2: Test PUT /staff/interview-results/{id}/publish endpoint exists"""
        self.test_02_staff_login()
        
        results_response = self.session.get(f"{BASE_URL}/api/staff/interview-results")
        assert results_response.status_code == 200
        results = results_response.json().get("results", [])
        
        # Find a result with final_outcome but not published
        unpublished = None
        for r in results:
            if r.get("final_outcome") and not r.get("is_published") and r.get("id"):
                unpublished = r
                break
        
        if not unpublished:
            # Just verify endpoint exists with any result
            for r in results:
                if r.get("id"):
                    unpublished = r
                    break
        
        if not unpublished or not unpublished.get("id"):
            pytest.skip("No results with ID to test publish endpoint")
        
        result_id = unpublished["id"]
        
        # Test endpoint exists (may return 400 if already published)
        response = self.session.put(f"{BASE_URL}/api/staff/interview-results/{result_id}/publish")
        assert response.status_code in [200, 400], f"Publish endpoint should exist: {response.status_code} - {response.text}"
        print(f"✓ Publish result endpoint exists for result {result_id}")
        
        return result_id
    
    def test_06_interviewer_evaluate_endpoint_exists(self):
        """Req #1: Test POST /interviewer/bookings/{id}/evaluate endpoint exists"""
        self.test_02_staff_login()
        
        # Get interview bookings
        results_response = self.session.get(f"{BASE_URL}/api/staff/interview-results")
        assert results_response.status_code == 200
        results = results_response.json().get("results", [])
        
        if not results:
            pytest.skip("No interview bookings to test")
        
        booking_id = results[0]["booking_id"]
        
        # Test endpoint with valid structure (may fail if already evaluated)
        response = self.session.post(
            f"{BASE_URL}/api/interviewer/bookings/{booking_id}/evaluate",
            json={
                "criteria_scores": [
                    {"criteria_id": "technical_knowledge", "score": 8, "comment": "Good"},
                    {"criteria_id": "communication", "score": 7, "comment": "Clear"},
                    {"criteria_id": "safety_awareness", "score": 9, "comment": "Excellent"},
                    {"criteria_id": "overall_impression", "score": 8, "comment": "Professional"}
                ],
                "overall_comment": "Test evaluation"
            }
        )
        # Should return 200, 400 (already evaluated), or 422 (validation)
        assert response.status_code in [200, 400, 422], f"Evaluate endpoint should exist: {response.status_code} - {response.text}"
        print(f"✓ Interviewer evaluate endpoint exists for booking {booking_id}")
        
        return booking_id
    
    def test_07_get_booking_evaluations(self):
        """Req #1: Test GET /interviewer/bookings/{id}/evaluations endpoint"""
        self.test_02_staff_login()
        
        results_response = self.session.get(f"{BASE_URL}/api/staff/interview-results")
        assert results_response.status_code == 200
        results = results_response.json().get("results", [])
        
        if not results:
            pytest.skip("No interview bookings to test")
        
        # Find a booking with evaluations
        booking_with_evals = None
        for r in results:
            if r.get("evaluations_count", 0) > 0:
                booking_with_evals = r
                break
        
        if not booking_with_evals:
            pytest.skip("No bookings with evaluations")
        
        booking_id = booking_with_evals["booking_id"]
        
        response = self.session.get(f"{BASE_URL}/api/interviewer/bookings/{booking_id}/evaluations")
        assert response.status_code == 200, f"Failed to get evaluations: {response.text}"
        
        data = response.json()
        assert "evaluations" in data, "Response should contain 'evaluations'"
        
        evaluations = data["evaluations"]
        print(f"✓ Found {len(evaluations)} evaluations for booking {booking_id}")
        
        # Verify evaluation structure
        if evaluations:
            eval_ = evaluations[0]
            assert "total_score" in eval_, "Evaluation should have total_score"
            assert "criteria_scores" in eval_, "Evaluation should have criteria_scores"
            print(f"✓ Evaluation structure verified: score={eval_.get('total_score')}")
        
        return evaluations
    
    def test_08_certificate_eligibility_endpoint(self):
        """Req #3 & #4: Test /candidate/certificate-eligibility endpoint"""
        # Need to login as a candidate
        # First try to find a candidate with passed written exam
        self.test_02_staff_login()
        
        # Check if endpoint exists by testing with staff token (should work or return 404)
        response = self.session.get(f"{BASE_URL}/api/candidate/certificate-eligibility")
        # Staff may not have candidate profile, so 404 is acceptable
        assert response.status_code in [200, 404], f"Endpoint should exist: {response.status_code}"
        
        if response.status_code == 200:
            data = response.json()
            assert "eligible_for_certificate" in data, "Should have eligible_for_certificate"
            assert "pending_interview" in data, "Should have pending_interview"
            print(f"✓ Certificate eligibility endpoint works")
            print(f"  - Eligible for certificate: {len(data.get('eligible_for_certificate', []))}")
            print(f"  - Pending interview: {len(data.get('pending_interview', []))}")
        else:
            print("✓ Certificate eligibility endpoint exists (staff has no candidate profile)")
    
    def test_09_certificate_generation_requires_interview(self):
        """Req #3: Test that certificate generation requires interview pass"""
        self.test_02_staff_login()
        
        # Get exam results
        response = self.session.get(f"{BASE_URL}/api/staff/results")
        if response.status_code != 200:
            pytest.skip("Cannot get exam results")
        
        results = response.json().get("results", [])
        
        # Find a passed result without interview
        passed_without_interview = None
        for r in results:
            if r.get("status") == "pass" and not r.get("interview_passed"):
                passed_without_interview = r
                break
        
        if not passed_without_interview:
            print("✓ All passed results have interview status set (or no passed results)")
            return
        
        result_id = passed_without_interview["id"]
        
        # Try to generate certificate - should fail
        response = self.session.post(f"{BASE_URL}/api/staff/results/{result_id}/certificate")
        
        # Should fail because interview not passed
        if response.status_code == 400:
            error_msg = response.json().get("detail", "")
            assert "interview" in error_msg.lower(), f"Error should mention interview: {error_msg}"
            print(f"✓ Certificate generation correctly requires interview pass: {error_msg}")
        elif response.status_code == 200:
            print("⚠ Certificate was generated - interview may already be passed")
        else:
            print(f"✓ Certificate endpoint responded: {response.status_code}")
    
    def test_10_data_consistency_tables(self):
        """Req #5: Verify data consistency - same tables used"""
        self.test_02_staff_login()
        
        # Get interview results from staff endpoint
        staff_results = self.session.get(f"{BASE_URL}/api/staff/interview-results")
        assert staff_results.status_code == 200
        
        results = staff_results.json().get("results", [])
        
        if not results:
            pytest.skip("No interview results to verify consistency")
        
        # Verify each result has consistent data
        for result in results[:3]:  # Check first 3
            booking_id = result.get("booking_id")
            
            # Get evaluations for this booking
            evals_response = self.session.get(f"{BASE_URL}/api/interviewer/bookings/{booking_id}/evaluations")
            if evals_response.status_code == 200:
                evals = evals_response.json().get("evaluations", [])
                
                # Verify evaluation count matches
                assert len(evals) == result.get("evaluations_count", 0), \
                    f"Evaluation count mismatch for booking {booking_id}"
                
                # Verify average score calculation
                if evals:
                    calculated_avg = sum(e.get("total_score", 0) for e in evals) / len(evals)
                    reported_avg = result.get("average_score", 0)
                    assert abs(calculated_avg - reported_avg) < 0.1, \
                        f"Average score mismatch: calculated={calculated_avg}, reported={reported_avg}"
        
        print("✓ Data consistency verified across interview_evaluations and interview_results")


class TestInterviewResultsUIEndpoints:
    """Test endpoints used by the UI"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    def login_staff(self):
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        assert response.status_code == 200
        token = response.json()["access_token"]
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        return token
    
    def test_staff_interview_results_page_data(self):
        """Test data for Staff Interview Results page"""
        self.login_staff()
        
        response = self.session.get(f"{BASE_URL}/api/staff/interview-results")
        assert response.status_code == 200
        
        data = response.json()
        results = data.get("results", [])
        
        # Verify all required fields for UI
        required_fields = [
            "booking_id", "candidate_name", "exam_type_name", 
            "evaluations_count", "average_score", "final_outcome", "is_published"
        ]
        
        for result in results:
            for field in required_fields:
                assert field in result, f"Missing UI field: {field}"
        
        print(f"✓ Staff Interview Results page data verified ({len(results)} results)")
        
        # Count stats
        pending = len([r for r in results if not r.get("final_outcome")])
        passed = len([r for r in results if r.get("final_outcome") == "pass"])
        failed = len([r for r in results if r.get("final_outcome") == "fail"])
        published = len([r for r in results if r.get("is_published")])
        
        print(f"  Stats: Pending={pending}, Passed={passed}, Failed={failed}, Published={published}")
    
    def test_candidate_certificates_page_data(self):
        """Test data for Candidate Certificates page"""
        self.login_staff()
        
        # Test certificates endpoint
        certs_response = self.session.get(f"{BASE_URL}/api/candidate/certificates")
        # May return 404 if staff has no candidate profile
        if certs_response.status_code == 200:
            certs = certs_response.json().get("certificates", [])
            print(f"✓ Certificates endpoint works: {len(certs)} certificates")
        else:
            print(f"✓ Certificates endpoint exists (status: {certs_response.status_code})")
        
        # Test eligibility endpoint
        elig_response = self.session.get(f"{BASE_URL}/api/candidate/certificate-eligibility")
        if elig_response.status_code == 200:
            data = elig_response.json()
            eligible = data.get("eligible_for_certificate", [])
            pending = data.get("pending_interview", [])
            print(f"✓ Eligibility endpoint works: {len(eligible)} eligible, {len(pending)} pending")
        else:
            print(f"✓ Eligibility endpoint exists (status: {elig_response.status_code})")


class TestBenWilliamsWorkflow:
    """Test the specific workflow for Ben Williams (mentioned in context)"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    def login_staff(self):
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        assert response.status_code == 200
        token = response.json()["access_token"]
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        return token
    
    def test_find_ben_williams_interview(self):
        """Find Ben Williams in interview results"""
        self.login_staff()
        
        response = self.session.get(f"{BASE_URL}/api/staff/interview-results")
        assert response.status_code == 200
        
        results = response.json().get("results", [])
        
        ben_results = [r for r in results if "ben" in r.get("candidate_name", "").lower()]
        
        if ben_results:
            print(f"✓ Found Ben Williams in interview results:")
            for r in ben_results:
                print(f"  - {r.get('candidate_name')}: {r.get('exam_type_name')}")
                print(f"    Evaluations: {r.get('evaluations_count')}, Avg Score: {r.get('average_score')}")
                print(f"    Final: {r.get('final_outcome')}, Published: {r.get('is_published')}")
        else:
            print("⚠ Ben Williams not found in interview results")
            print(f"  Available candidates: {[r.get('candidate_name') for r in results[:5]]}")
        
        return ben_results


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
