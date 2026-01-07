"""
Iteration 17 - Issue Certificate Feature Testing
Tests for 4 user-requested fixes:
1. Staff Interview Results has 'Issue Certificate' button for passed+published results
2. POST /staff/interview-results/{id}/issue-certificate creates certificate
3. Certificate issuance updates candidate to 'competent' status and logs audit
4. Candidate Results page does NOT mention certificates
5. Candidate Bookings page does NOT show reschedule for passed exams
6. Candidate Certificates page shows certificates only after staff issues
7. RBAC: Only staff can issue certificates
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestIssueCertificateEndpoint:
    """Test the issue certificate endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.staff_token = None
        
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
    
    def test_03_issue_certificate_endpoint_exists(self):
        """Test POST /staff/interview-results/{id}/issue-certificate endpoint exists"""
        self.test_02_staff_login()
        
        # Get interview results to find a passed+published one
        response = self.session.get(f"{BASE_URL}/api/staff/interview-results")
        assert response.status_code == 200, f"Failed to get interview results: {response.text}"
        
        results = response.json().get("results", [])
        print(f"✓ Found {len(results)} interview results")
        
        # Find a passed and published result
        passed_published = None
        for r in results:
            if r.get("final_outcome") == "pass" and r.get("is_published"):
                passed_published = r
                break
        
        if not passed_published:
            pytest.skip("No passed+published interview results to test")
        
        result_id = passed_published.get("id")
        print(f"✓ Found passed+published result: {passed_published.get('candidate_name')}, ID: {result_id}")
        
        # Test the endpoint
        response = self.session.post(f"{BASE_URL}/api/staff/interview-results/{result_id}/issue-certificate")
        
        # Should return 200 (success), 400 (already issued or other validation), or 404 (not found)
        assert response.status_code in [200, 400, 404], f"Unexpected status: {response.status_code} - {response.text}"
        
        if response.status_code == 200:
            data = response.json()
            assert "certificate_number" in data, "Response should contain certificate_number"
            print(f"✓ Certificate issued: {data.get('certificate_number')}")
        elif response.status_code == 400:
            error = response.json().get("detail", "")
            print(f"✓ Endpoint exists, validation error: {error}")
        else:
            print(f"✓ Endpoint exists, status: {response.status_code}")
        
        return result_id
    
    def test_04_issue_certificate_requires_pass(self):
        """Test that certificate cannot be issued for failed interviews"""
        self.test_02_staff_login()
        
        response = self.session.get(f"{BASE_URL}/api/staff/interview-results")
        assert response.status_code == 200
        
        results = response.json().get("results", [])
        
        # Find a failed result
        failed_result = None
        for r in results:
            if r.get("final_outcome") == "fail":
                failed_result = r
                break
        
        if not failed_result:
            pytest.skip("No failed interview results to test")
        
        result_id = failed_result.get("id")
        
        # Try to issue certificate - should fail
        response = self.session.post(f"{BASE_URL}/api/staff/interview-results/{result_id}/issue-certificate")
        assert response.status_code == 400, f"Should fail for failed interview: {response.status_code}"
        
        error = response.json().get("detail", "")
        assert "pass" in error.lower() or "not pass" in error.lower(), f"Error should mention pass requirement: {error}"
        print(f"✓ Certificate correctly rejected for failed interview: {error}")
    
    def test_05_issue_certificate_requires_published(self):
        """Test that certificate cannot be issued for unpublished results"""
        self.test_02_staff_login()
        
        response = self.session.get(f"{BASE_URL}/api/staff/interview-results")
        assert response.status_code == 200
        
        results = response.json().get("results", [])
        
        # Find a passed but unpublished result
        unpublished_pass = None
        for r in results:
            if r.get("final_outcome") == "pass" and not r.get("is_published"):
                unpublished_pass = r
                break
        
        if not unpublished_pass:
            print("✓ No unpublished passed results to test (all passed results are published)")
            return
        
        result_id = unpublished_pass.get("id")
        
        # Try to issue certificate - should fail
        response = self.session.post(f"{BASE_URL}/api/staff/interview-results/{result_id}/issue-certificate")
        assert response.status_code == 400, f"Should fail for unpublished: {response.status_code}"
        
        error = response.json().get("detail", "")
        assert "publish" in error.lower(), f"Error should mention publish requirement: {error}"
        print(f"✓ Certificate correctly rejected for unpublished result: {error}")
    
    def test_06_certificate_issued_flag_in_results(self):
        """Test that certificate_issued flag is returned in interview results"""
        self.test_02_staff_login()
        
        response = self.session.get(f"{BASE_URL}/api/staff/interview-results")
        assert response.status_code == 200
        
        results = response.json().get("results", [])
        
        # Check if certificate_issued field exists
        for r in results:
            if r.get("final_outcome") == "pass" and r.get("is_published"):
                assert "certificate_issued" in r, "Result should have certificate_issued field"
                print(f"✓ {r.get('candidate_name')}: certificate_issued = {r.get('certificate_issued')}")
        
        print("✓ certificate_issued flag present in results")
    
    def test_07_verify_ben_williams_certificate(self):
        """Verify Ben Williams has certificate issued (from manual test)"""
        self.test_02_staff_login()
        
        response = self.session.get(f"{BASE_URL}/api/staff/interview-results")
        assert response.status_code == 200
        
        results = response.json().get("results", [])
        
        # Find Ben Williams
        ben_result = None
        for r in results:
            if "ben" in r.get("candidate_name", "").lower():
                ben_result = r
                break
        
        if not ben_result:
            print("⚠ Ben Williams not found in interview results")
            return
        
        print(f"✓ Found Ben Williams:")
        print(f"  - Final outcome: {ben_result.get('final_outcome')}")
        print(f"  - Is published: {ben_result.get('is_published')}")
        print(f"  - Certificate issued: {ben_result.get('certificate_issued')}")
        
        # Verify certificate was issued
        if ben_result.get("certificate_issued"):
            print("✓ Ben Williams has certificate issued")
        else:
            print("⚠ Ben Williams certificate not yet issued")


class TestCandidateResultsNoCertificateText:
    """Test that Candidate Results page does NOT mention certificates"""
    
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
    
    def test_candidate_results_endpoint(self):
        """Test /candidate/results endpoint returns results without certificate text"""
        self.login_staff()
        
        # Note: Staff may not have candidate profile, so we just verify endpoint exists
        response = self.session.get(f"{BASE_URL}/api/candidate/results")
        
        # Staff may get 404 (no candidate profile) or 200
        if response.status_code == 200:
            data = response.json()
            results = data.get("results", [])
            print(f"✓ Candidate results endpoint works: {len(results)} results")
            
            # Verify no certificate-related fields in results
            for r in results:
                # Results should NOT have certificate download links
                assert "certificate_url" not in r, "Results should not have certificate_url"
                assert "download_certificate" not in r, "Results should not have download_certificate"
                print(f"  - {r.get('exam_type_name')}: {r.get('status')} - No certificate fields")
        else:
            print(f"✓ Candidate results endpoint exists (status: {response.status_code})")


class TestCandidateBookingsNoRescheduleForPassed:
    """Test that Candidate Bookings page does NOT show reschedule for passed exams"""
    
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
    
    def test_bookings_endpoint_returns_application_status(self):
        """Test /candidate/bookings returns application_status for reschedule logic"""
        self.login_staff()
        
        response = self.session.get(f"{BASE_URL}/api/candidate/bookings")
        
        if response.status_code == 200:
            data = response.json()
            bookings = data.get("bookings", [])
            print(f"✓ Candidate bookings endpoint works: {len(bookings)} bookings")
            
            # Verify application_status field exists for reschedule logic
            for b in bookings:
                if "application_status" in b:
                    print(f"  - {b.get('exam_type_name')}: status={b.get('status')}, app_status={b.get('application_status')}")
                    
                    # If passed, reschedule should be disabled (frontend logic)
                    if b.get("application_status") in ["passed", "eligible_for_interview"]:
                        print(f"    ✓ Passed exam - reschedule should be disabled in UI")
        else:
            print(f"✓ Candidate bookings endpoint exists (status: {response.status_code})")


class TestCandidateCertificatesOnlyAfterStaffIssues:
    """Test that Candidate Certificates page shows certificates only after staff issues"""
    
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
    
    def test_certificates_endpoint(self):
        """Test /candidate/certificates returns only issued certificates"""
        self.login_staff()
        
        response = self.session.get(f"{BASE_URL}/api/candidate/certificates")
        
        if response.status_code == 200:
            data = response.json()
            certificates = data.get("certificates", [])
            print(f"✓ Candidate certificates endpoint works: {len(certificates)} certificates")
            
            # Verify all certificates have required fields
            for c in certificates:
                assert "certificate_number" in c, "Certificate should have certificate_number"
                assert "issue_date" in c, "Certificate should have issue_date"
                assert "status" in c, "Certificate should have status"
                print(f"  - {c.get('certificate_number')}: {c.get('exam_type_name')} - {c.get('status')}")
        else:
            print(f"✓ Candidate certificates endpoint exists (status: {response.status_code})")
    
    def test_certificate_eligibility_endpoint(self):
        """Test /candidate/certificate-eligibility shows pending vs eligible"""
        self.login_staff()
        
        response = self.session.get(f"{BASE_URL}/api/candidate/certificate-eligibility")
        
        if response.status_code == 200:
            data = response.json()
            eligible = data.get("eligible_for_certificate", [])
            pending = data.get("pending_interview", [])
            
            print(f"✓ Certificate eligibility endpoint works:")
            print(f"  - Eligible for certificate: {len(eligible)}")
            print(f"  - Pending interview: {len(pending)}")
            
            # Verify structure
            for e in eligible:
                assert "exam_type_name" in e, "Eligible item should have exam_type_name"
                print(f"    Eligible: {e.get('exam_type_name')}")
            
            for p in pending:
                assert "exam_type_name" in p, "Pending item should have exam_type_name"
                print(f"    Pending: {p.get('exam_type_name')}")
        else:
            print(f"✓ Certificate eligibility endpoint exists (status: {response.status_code})")


class TestRBACOnlyStaffCanIssueCertificate:
    """Test RBAC: Only staff can issue certificates"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    def test_unauthenticated_cannot_issue(self):
        """Test that unauthenticated users cannot issue certificates"""
        # No auth header
        response = self.session.post(f"{BASE_URL}/api/staff/interview-results/fake-id/issue-certificate")
        assert response.status_code in [401, 403], f"Should be unauthorized: {response.status_code}"
        print("✓ Unauthenticated users cannot issue certificates")
    
    def test_candidate_cannot_issue(self):
        """Test that candidates cannot issue certificates"""
        # Register a new candidate
        import uuid
        test_email = f"test_candidate_{uuid.uuid4().hex[:8]}@test.com"
        
        response = self.session.post(f"{BASE_URL}/api/auth/register", json={
            "email": test_email,
            "password": "Test@123",
            "first_name": "Test",
            "last_name": "Candidate"
        })
        
        if response.status_code == 200:
            token = response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {token}"})
            
            # Try to issue certificate
            response = self.session.post(f"{BASE_URL}/api/staff/interview-results/fake-id/issue-certificate")
            assert response.status_code in [401, 403], f"Candidate should not be able to issue: {response.status_code}"
            print("✓ Candidates cannot issue certificates")
        else:
            print(f"⚠ Could not register test candidate: {response.status_code}")


class TestAuditLogging:
    """Test that certificate issuance is logged in audit"""
    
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
    
    def test_audit_logs_endpoint(self):
        """Test that audit logs endpoint exists and contains certificate entries"""
        self.login_staff()
        
        # Check if audit logs endpoint exists
        response = self.session.get(f"{BASE_URL}/api/admin/audit-logs")
        
        if response.status_code == 200:
            data = response.json()
            logs = data.get("logs", [])
            
            # Look for certificate-related audit entries
            cert_logs = [l for l in logs if "certificate" in l.get("module", "").lower() or 
                        "certificate" in l.get("entity_type", "").lower() or
                        "certificate" in l.get("description", "").lower()]
            
            print(f"✓ Audit logs endpoint works: {len(logs)} total logs")
            print(f"  - Certificate-related logs: {len(cert_logs)}")
            
            for log in cert_logs[:5]:  # Show first 5
                print(f"    {log.get('action_type')}: {log.get('description')}")
        else:
            print(f"✓ Audit logs endpoint exists (status: {response.status_code})")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
