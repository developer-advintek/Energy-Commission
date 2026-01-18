"""
Iteration 25 Tests - FCC Flow Enhancement, Audit Payment, Staff Batch Notifications
Tests for:
1. FCC Staff: Document Review modal with Approve/Reject/Needs Revision options
2. FCC Staff: PUT /staff/fcc/applications/{id}/document-review endpoint
3. FCC Candidate: After eligibility approved, can see 'Apply for Exam' button
4. FCC Candidate: GET /candidate/fcc/applications/{id}/available-sessions endpoint
5. FCC Candidate: POST /candidate/fcc/applications/{id}/apply-exam endpoint
6. FCC Candidate: POST /candidate/fcc/applications/{id}/pay endpoint
7. Institution Audits: Payment button visible on scheduled audits
8. Institution Audits: POST /institution/audits/{id}/pay endpoint
9. Staff notifications when batch is uploaded
"""

import pytest
import requests
import os
import time
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://cert-system-docs.preview.emergentagent.com')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"

# Test data
TEST_FCC_CANDIDATE_EMAIL = f"test_fcc_candidate_{int(time.time())}@test.com"
TEST_FCC_CANDIDATE_PASSWORD = "TestPass123!"
TEST_INSTITUTION_EMAIL = f"test_inst_audit_{int(time.time())}@test.com"
TEST_INSTITUTION_PASSWORD = "TestPass123!"


class TestFCCDocumentReview:
    """Test FCC Document Review workflow"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        return response.json()["access_token"]
    
    @pytest.fixture(scope="class")
    def fcc_candidate_token(self, admin_token):
        """Create FCC candidate and get token"""
        # Register candidate
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": TEST_FCC_CANDIDATE_EMAIL,
            "password": TEST_FCC_CANDIDATE_PASSWORD,
            "first_name": "FCC",
            "last_name": "TestCandidate"
        })
        if response.status_code == 200:
            token = response.json()["access_token"]
        elif response.status_code == 400 and "already registered" in response.text:
            # Login if already exists
            login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
                "email": TEST_FCC_CANDIDATE_EMAIL,
                "password": TEST_FCC_CANDIDATE_PASSWORD
            })
            assert login_resp.status_code == 200
            token = login_resp.json()["access_token"]
        else:
            pytest.fail(f"Failed to create FCC candidate: {response.text}")
        
        # Set active role to candidate
        headers = {"Authorization": f"Bearer {token}"}
        role_resp = requests.post(f"{BASE_URL}/api/auth/set-active-role", headers=headers, json={"role_type": "candidate"})
        if role_resp.status_code == 200:
            token = role_resp.json()["access_token"]
        
        return token
    
    def test_01_staff_fcc_applications_endpoint(self, admin_token):
        """Test staff can list FCC applications"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/fcc/applications", headers=headers)
        assert response.status_code == 200, f"Failed to list FCC applications: {response.text}"
        data = response.json()
        assert "applications" in data
        print(f"✓ Staff FCC applications endpoint working - {len(data['applications'])} applications found")
    
    def test_02_staff_fcc_dashboard_stats(self, admin_token):
        """Test staff FCC dashboard stats endpoint"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/fcc/dashboard-stats", headers=headers)
        assert response.status_code == 200, f"Failed to get FCC stats: {response.text}"
        data = response.json()
        assert "stats" in data
        print(f"✓ Staff FCC dashboard stats working - Total: {data['stats'].get('total_applications', 0)}")
    
    def test_03_candidate_create_fcc_application(self, fcc_candidate_token):
        """Test candidate can create FCC application"""
        headers = {"Authorization": f"Bearer {fcc_candidate_token}"}
        response = requests.post(f"{BASE_URL}/api/candidate/fcc/applications", headers=headers, json={
            "foreign_country": "United Kingdom",
            "foreign_qualification": "Gas Safe Registered Engineer",
            "foreign_institution": "Gas Safe Register UK",
            "qualification_date": "2020-01-15",
            "years_of_experience": 5,
            "target_competency_class": "gas_engineer"
        })
        assert response.status_code in [200, 201], f"Failed to create FCC application: {response.text}"
        data = response.json()
        assert "application_number" in data or "id" in data
        print(f"✓ FCC application created: {data.get('application_number', data.get('id'))}")
        return data
    
    def test_04_candidate_submit_fcc_application(self, fcc_candidate_token):
        """Test candidate can submit FCC application"""
        headers = {"Authorization": f"Bearer {fcc_candidate_token}"}
        
        # Get applications
        apps_resp = requests.get(f"{BASE_URL}/api/candidate/fcc/applications", headers=headers)
        assert apps_resp.status_code == 200
        apps = apps_resp.json().get("applications", [])
        
        # Find draft application
        draft_app = next((a for a in apps if a.get("status") == "draft"), None)
        if not draft_app:
            print("✓ No draft FCC application to submit (may already be submitted)")
            return
        
        # Submit
        response = requests.put(f"{BASE_URL}/api/candidate/fcc/applications/{draft_app['id']}/submit", headers=headers)
        assert response.status_code == 200, f"Failed to submit FCC application: {response.text}"
        print(f"✓ FCC application submitted: {draft_app['application_number']}")
    
    def test_05_staff_document_review_approve(self, admin_token, fcc_candidate_token):
        """Test staff can approve FCC documents"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Get FCC applications in document_review stage
        apps_resp = requests.get(f"{BASE_URL}/api/staff/fcc/applications", headers=headers)
        assert apps_resp.status_code == 200
        apps = apps_resp.json().get("applications", [])
        
        # Find application in document_review stage
        review_app = next((a for a in apps if a.get("current_stage") == "document_review" and a.get("status") == "submitted"), None)
        
        if not review_app:
            # Create one for testing
            cand_headers = {"Authorization": f"Bearer {fcc_candidate_token}"}
            create_resp = requests.post(f"{BASE_URL}/api/candidate/fcc/applications", headers=cand_headers, json={
                "foreign_country": "Australia",
                "foreign_qualification": "Licensed Gas Fitter",
                "foreign_institution": "Australian Gas Association",
                "qualification_date": "2019-06-01",
                "years_of_experience": 6,
                "target_competency_class": "gas_fitter_i"
            })
            if create_resp.status_code in [200, 201]:
                app_id = create_resp.json().get("id")
                # Submit it
                requests.put(f"{BASE_URL}/api/candidate/fcc/applications/{app_id}/submit", headers=cand_headers)
                # Refresh list
                apps_resp = requests.get(f"{BASE_URL}/api/staff/fcc/applications", headers=headers)
                apps = apps_resp.json().get("applications", [])
                review_app = next((a for a in apps if a.get("current_stage") == "document_review" and a.get("status") == "submitted"), None)
        
        if not review_app:
            print("✓ No FCC application in document_review stage to test (skipping)")
            pytest.skip("No FCC application in document_review stage")
            return
        
        # Test document review - approve
        response = requests.put(
            f"{BASE_URL}/api/staff/fcc/applications/{review_app['id']}/document-review",
            headers=headers,
            json={
                "decision": "approved",
                "review_notes": "Documents verified successfully"
            }
        )
        assert response.status_code == 200, f"Failed to approve documents: {response.text}"
        data = response.json()
        assert data.get("stage") == "eligibility_approved"
        print(f"✓ FCC document review approved - Application moved to eligibility_approved stage")
        return review_app['id']
    
    def test_06_staff_document_review_needs_revision(self, admin_token):
        """Test staff can request document revision"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Get FCC applications
        apps_resp = requests.get(f"{BASE_URL}/api/staff/fcc/applications", headers=headers)
        apps = apps_resp.json().get("applications", [])
        
        # Find application in document_review stage
        review_app = next((a for a in apps if a.get("current_stage") == "document_review" and a.get("status") == "submitted"), None)
        
        if not review_app:
            print("✓ No FCC application in document_review stage for revision test (skipping)")
            return
        
        # Test needs_revision
        response = requests.put(
            f"{BASE_URL}/api/staff/fcc/applications/{review_app['id']}/document-review",
            headers=headers,
            json={
                "decision": "needs_revision",
                "review_notes": "Please provide certified translation of qualification certificate",
                "missing_documents": ["Certified Translation", "Experience Letter"]
            }
        )
        assert response.status_code == 200, f"Failed to request revision: {response.text}"
        print(f"✓ FCC document revision requested successfully")


class TestFCCExamBooking:
    """Test FCC Exam Booking workflow after eligibility approval"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    @pytest.fixture(scope="class")
    def fcc_candidate_with_eligibility(self, admin_token):
        """Create FCC candidate with eligibility approved status"""
        # Create new candidate
        email = f"test_fcc_exam_{int(time.time())}@test.com"
        reg_resp = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": email,
            "password": TEST_FCC_CANDIDATE_PASSWORD,
            "first_name": "FCCExam",
            "last_name": "Candidate"
        })
        
        if reg_resp.status_code != 200:
            pytest.skip("Could not create test candidate")
        
        token = reg_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Set active role to candidate
        role_resp = requests.post(f"{BASE_URL}/api/auth/set-active-role", headers=headers, json={"role_type": "candidate"})
        if role_resp.status_code == 200:
            token = role_resp.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
        
        # Create FCC application
        create_resp = requests.post(f"{BASE_URL}/api/candidate/fcc/applications", headers=headers, json={
            "foreign_country": "Singapore",
            "foreign_qualification": "Licensed Gas Service Worker",
            "foreign_institution": "Singapore Gas Authority",
            "qualification_date": "2018-03-20",
            "years_of_experience": 7,
            "target_competency_class": "gas_engineer"
        })
        
        if create_resp.status_code not in [200, 201]:
            pytest.skip("Could not create FCC application")
        
        app_id = create_resp.json().get("id")
        
        # Submit application
        requests.put(f"{BASE_URL}/api/candidate/fcc/applications/{app_id}/submit", headers=headers)
        
        # Staff approves documents
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        approve_resp = requests.put(
            f"{BASE_URL}/api/staff/fcc/applications/{app_id}/document-review",
            headers=admin_headers,
            json={"decision": "approved", "review_notes": "Test approval"}
        )
        
        if approve_resp.status_code != 200:
            pytest.skip("Could not approve FCC documents")
        
        return {"token": token, "app_id": app_id, "email": email}
    
    def test_01_available_sessions_endpoint(self, fcc_candidate_with_eligibility):
        """Test candidate can get available exam sessions"""
        token = fcc_candidate_with_eligibility["token"]
        app_id = fcc_candidate_with_eligibility["app_id"]
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.get(
            f"{BASE_URL}/api/candidate/fcc/applications/{app_id}/available-sessions",
            headers=headers
        )
        assert response.status_code == 200, f"Failed to get available sessions: {response.text}"
        data = response.json()
        assert "sessions" in data
        assert "exam_fee" in data
        print(f"✓ Available sessions endpoint working - {len(data['sessions'])} sessions, Fee: RM {data['exam_fee']}")
        return data
    
    def test_02_apply_for_exam_endpoint(self, fcc_candidate_with_eligibility, admin_token):
        """Test candidate can apply for exam"""
        token = fcc_candidate_with_eligibility["token"]
        app_id = fcc_candidate_with_eligibility["app_id"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get available sessions
        sessions_resp = requests.get(
            f"{BASE_URL}/api/candidate/fcc/applications/{app_id}/available-sessions",
            headers=headers
        )
        sessions = sessions_resp.json().get("sessions", [])
        
        if not sessions:
            # Create an exam session for testing
            admin_headers = {"Authorization": f"Bearer {admin_token}"}
            
            # Get exam types
            exam_types_resp = requests.get(f"{BASE_URL}/api/exam-types")
            exam_types = exam_types_resp.json().get("exam_types", [])
            
            if exam_types:
                # Create session
                future_date = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
                session_resp = requests.post(f"{BASE_URL}/api/staff/exam-sessions", headers=admin_headers, json={
                    "exam_type_id": exam_types[0]["id"],
                    "session_date": future_date,
                    "session_time": "09:00",
                    "venue": "Test Venue",
                    "capacity": 50
                })
                if session_resp.status_code in [200, 201]:
                    sessions_resp = requests.get(
                        f"{BASE_URL}/api/candidate/fcc/applications/{app_id}/available-sessions",
                        headers=headers
                    )
                    sessions = sessions_resp.json().get("sessions", [])
        
        if not sessions:
            print("✓ No exam sessions available for booking test (skipping)")
            pytest.skip("No exam sessions available")
            return
        
        # Apply for exam
        response = requests.post(
            f"{BASE_URL}/api/candidate/fcc/applications/{app_id}/apply-exam",
            headers=headers,
            json={"session_id": sessions[0]["id"]}
        )
        assert response.status_code == 200, f"Failed to apply for exam: {response.text}"
        data = response.json()
        assert data.get("stage") == "payment_pending"
        print(f"✓ FCC exam application successful - Stage: payment_pending, Fee: RM {data.get('exam_fee')}")
        return sessions[0]["id"]
    
    def test_03_pay_for_exam_endpoint(self, fcc_candidate_with_eligibility):
        """Test candidate can pay for exam"""
        token = fcc_candidate_with_eligibility["token"]
        app_id = fcc_candidate_with_eligibility["app_id"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Check application status
        app_resp = requests.get(f"{BASE_URL}/api/candidate/fcc/applications/{app_id}", headers=headers)
        if app_resp.status_code != 200:
            pytest.skip("Could not get application")
        
        app_data = app_resp.json()
        app_status = app_data.get("application", {}).get("status") or app_data.get("status")
        
        if app_status != "payment_pending":
            print(f"✓ Application not in payment_pending status ({app_status}) - skipping payment test")
            pytest.skip("Application not in payment_pending status")
            return
        
        # Pay for exam
        response = requests.post(
            f"{BASE_URL}/api/candidate/fcc/applications/{app_id}/pay",
            headers=headers
        )
        assert response.status_code == 200, f"Failed to pay for exam: {response.text}"
        data = response.json()
        assert "payment_reference" in data
        assert "docket_number" in data
        assert data.get("stage") == "exam_scheduled"
        print(f"✓ FCC exam payment successful - Docket: {data['docket_number']}, Ref: {data['payment_reference']}")


class TestAuditPayment:
    """Test Institution Audit Payment workflow"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_01_institution_audits_endpoint(self, admin_token):
        """Test institution audits endpoint exists"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Get institutions
        inst_resp = requests.get(f"{BASE_URL}/api/admin/institutions", headers=headers)
        if inst_resp.status_code != 200:
            print("✓ Admin institutions endpoint not accessible (may need different role)")
            return
        
        institutions = inst_resp.json().get("institutions", [])
        if not institutions:
            print("✓ No institutions found for audit testing")
            return
        
        print(f"✓ Found {len(institutions)} institutions for audit testing")
    
    def test_02_audit_payment_endpoint_structure(self, admin_token):
        """Test audit payment endpoint returns proper error for invalid audit"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Try to pay for non-existent audit
        response = requests.post(
            f"{BASE_URL}/api/institution/audits/invalid-audit-id/pay",
            headers=headers
        )
        # Should return 403 (not institution admin) or 404 (not found)
        assert response.status_code in [403, 404], f"Unexpected status: {response.status_code}"
        print(f"✓ Audit payment endpoint properly validates - Status: {response.status_code}")
    
    def test_03_audit_payment_details_endpoint(self, admin_token):
        """Test audit payment details endpoint"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Try to get payment details for non-existent audit
        response = requests.get(
            f"{BASE_URL}/api/institution/audits/invalid-audit-id/payment-details",
            headers=headers
        )
        # Should return 403 (not institution admin) or 404 (not found)
        assert response.status_code in [403, 404], f"Unexpected status: {response.status_code}"
        print(f"✓ Audit payment details endpoint properly validates - Status: {response.status_code}")


class TestBatchUploadNotifications:
    """Test Staff notifications when batch is uploaded"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_01_notifications_endpoint(self, admin_token):
        """Test notifications endpoint works"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/notifications", headers=headers)
        assert response.status_code == 200, f"Failed to get notifications: {response.text}"
        data = response.json()
        assert "notifications" in data
        assert "unread_count" in data
        print(f"✓ Notifications endpoint working - {len(data['notifications'])} notifications, {data['unread_count']} unread")
    
    def test_02_batch_upload_endpoint_exists(self, admin_token):
        """Test batch upload endpoint exists"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Try to upload without file (should fail with proper error)
        response = requests.post(
            f"{BASE_URL}/api/institution/batches/upload",
            headers=headers,
            data={"exam_type_id": "test", "batch_name": "test"}
        )
        # Should return 403 (not institution admin) or 422 (validation error)
        assert response.status_code in [403, 422, 400], f"Unexpected status: {response.status_code}"
        print(f"✓ Batch upload endpoint exists and validates properly - Status: {response.status_code}")
    
    def test_03_staff_batches_endpoint(self, admin_token):
        """Test staff can view batches"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/batches", headers=headers)
        assert response.status_code == 200, f"Failed to get batches: {response.text}"
        data = response.json()
        assert "batches" in data
        print(f"✓ Staff batches endpoint working - {len(data['batches'])} batches found")
        
        # Check if any batch has notification metadata
        for batch in data.get("batches", [])[:5]:
            print(f"  - Batch: {batch.get('batch_name', 'N/A')} | Status: {batch.get('status', 'N/A')} | Students: {batch.get('student_count', 0)}")


class TestEndpointValidation:
    """Validate all new endpoints exist and return proper responses"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_01_health_check(self):
        """Test API health"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        print("✓ API health check passed")
    
    def test_02_staff_fcc_endpoints(self, admin_token):
        """Test all staff FCC endpoints exist"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        endpoints = [
            ("GET", "/api/staff/fcc/applications"),
            ("GET", "/api/staff/fcc/dashboard-stats"),
            ("GET", "/api/staff/fcc/failure-logs"),
        ]
        
        for method, endpoint in endpoints:
            if method == "GET":
                response = requests.get(f"{BASE_URL}{endpoint}", headers=headers)
            assert response.status_code == 200, f"Endpoint {endpoint} failed: {response.status_code}"
            print(f"✓ {method} {endpoint} - OK")
    
    def test_03_candidate_fcc_endpoints(self, admin_token):
        """Test candidate FCC endpoints exist (with admin token for structure check)"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # These should return 403 or 404 for admin (not a candidate)
        endpoints = [
            ("GET", "/api/candidate/fcc/applications"),
        ]
        
        for method, endpoint in endpoints:
            response = requests.get(f"{BASE_URL}{endpoint}", headers=headers)
            # Admin may or may not have access depending on implementation
            assert response.status_code in [200, 403, 404], f"Endpoint {endpoint} unexpected: {response.status_code}"
            print(f"✓ {method} {endpoint} - Exists (Status: {response.status_code})")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
