"""
Test P0 Features - Iteration 22
- Certificate Verification at /verify
- Staff Batch Management at /staff/batches
- Institution Accreditation page (403 fix verified in iteration 21)
- Audit Scheduling filters institutions by accreditation status
- Institution Enforcements & Appeals
"""
import pytest
import requests
import os
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://energycert-system.preview.emergentagent.com')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"
INSTITUTION_EMAIL = "admin@testacademy.edu.my"
INSTITUTION_PASSWORD = "Admin@123"


class TestHealthCheck:
    """Basic health check"""
    
    def test_api_health(self):
        """Test API is healthy"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✓ API health check passed")


class TestCertificateVerification:
    """P0: Certificate Verification at /verify"""
    
    def test_verify_nonexistent_certificate(self):
        """Test verification of non-existent certificate returns valid=false"""
        response = requests.get(f"{BASE_URL}/api/verify/FAKE-CERT-12345")
        assert response.status_code == 200
        data = response.json()
        assert data["valid"] == False
        assert "not found" in data.get("message", "").lower() or data.get("certificate_number") == "FAKE-CERT-12345"
        print("✓ Non-existent certificate verification returns valid=false")
    
    def test_verify_endpoint_accessible(self):
        """Test verify endpoint is publicly accessible (no auth required)"""
        response = requests.get(f"{BASE_URL}/api/verify/TEST-CERT-001")
        # Should return 200 even for non-existent cert (not 401/403)
        assert response.status_code == 200
        print("✓ Verify endpoint is publicly accessible")


class TestStaffBatchManagement:
    """P0: Staff Batch Management at /staff/batches"""
    
    @pytest.fixture(scope="class")
    def staff_token(self):
        """Get staff authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code != 200:
            pytest.skip("Staff login failed - skipping batch tests")
        return response.json()["access_token"]
    
    def test_list_batches(self, staff_token):
        """Test GET /api/staff/batches lists student batches"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/batches", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "batches" in data
        assert isinstance(data["batches"], list)
        print(f"✓ Staff batches endpoint returns {len(data['batches'])} batches")
    
    def test_list_batches_with_status_filter(self, staff_token):
        """Test GET /api/staff/batches with status filter"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/batches?status=submitted", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "batches" in data
        # All returned batches should have submitted status
        for batch in data["batches"]:
            assert batch.get("status") == "submitted"
        print(f"✓ Staff batches filter by status works - {len(data['batches'])} submitted batches")
    
    def test_list_batches_all_status(self, staff_token):
        """Test GET /api/staff/batches with all status"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        # When status is not provided or empty, should return all
        response = requests.get(f"{BASE_URL}/api/staff/batches?status=", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "batches" in data
        print(f"✓ Staff batches returns all batches when no filter - {len(data['batches'])} total")


class TestInstitutionAccreditation:
    """P0: Institution Accreditation page shows status without 403"""
    
    @pytest.fixture(scope="class")
    def institution_token(self):
        """Get institution authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": INSTITUTION_EMAIL,
            "password": INSTITUTION_PASSWORD
        })
        if response.status_code != 200:
            pytest.skip("Institution login failed - skipping accreditation tests")
        return response.json()["access_token"]
    
    def test_institution_dashboard_accessible(self, institution_token):
        """Test institution dashboard is accessible"""
        headers = {"Authorization": f"Bearer {institution_token}"}
        response = requests.get(f"{BASE_URL}/api/institution/dashboard", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "institution" in data or "stats" in data
        print("✓ Institution dashboard accessible")
    
    def test_institution_accreditation_applications(self, institution_token):
        """Test institution can view accreditation applications"""
        headers = {"Authorization": f"Bearer {institution_token}"}
        response = requests.get(f"{BASE_URL}/api/institution/accreditation-applications", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "applications" in data
        print(f"✓ Institution accreditation applications accessible - {len(data['applications'])} applications")


class TestAuditSchedulingFilter:
    """P0: Audit Scheduling filters institutions by accreditation status"""
    
    @pytest.fixture(scope="class")
    def staff_token(self):
        """Get staff authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code != 200:
            pytest.skip("Staff login failed - skipping audit tests")
        return response.json()["access_token"]
    
    def test_list_institutions_for_audit(self, staff_token):
        """Test GET /api/staff/institutions returns institutions"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/institutions", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "institutions" in data
        print(f"✓ Staff institutions endpoint returns {len(data['institutions'])} institutions")
    
    def test_list_institutions_approved_only(self, staff_token):
        """Test GET /api/staff/institutions with approved status filter"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/institutions?status=approved", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "institutions" in data
        # All returned institutions should have approved accreditation status
        for inst in data["institutions"]:
            assert inst.get("accreditation_status") == "approved"
        print(f"✓ Staff institutions filter by approved status works - {len(data['institutions'])} approved")
    
    def test_list_auditors(self, staff_token):
        """Test GET /api/staff/auditors returns auditors"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/auditors", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "auditors" in data
        print(f"✓ Staff auditors endpoint returns {len(data['auditors'])} auditors")
    
    def test_list_audits(self, staff_token):
        """Test GET /api/staff/audits returns audit schedules"""
        headers = {"Authorization": f"Bearer {staff_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/audits", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "audits" in data
        print(f"✓ Staff audits endpoint returns {len(data['audits'])} audits")


class TestInstitutionEnforcementsAppeals:
    """P1: Institution Enforcements & Appeals"""
    
    @pytest.fixture(scope="class")
    def institution_token(self):
        """Get institution authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": INSTITUTION_EMAIL,
            "password": INSTITUTION_PASSWORD
        })
        if response.status_code != 200:
            pytest.skip("Institution login failed - skipping enforcement tests")
        return response.json()["access_token"]
    
    def test_list_enforcements(self, institution_token):
        """Test GET /api/institution/enforcements lists enforcements"""
        headers = {"Authorization": f"Bearer {institution_token}"}
        response = requests.get(f"{BASE_URL}/api/institution/enforcements", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "enforcements" in data
        assert isinstance(data["enforcements"], list)
        print(f"✓ Institution enforcements endpoint returns {len(data['enforcements'])} enforcements")
    
    def test_list_appeals(self, institution_token):
        """Test GET /api/institution/appeals lists appeals"""
        headers = {"Authorization": f"Bearer {institution_token}"}
        response = requests.get(f"{BASE_URL}/api/institution/appeals", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "appeals" in data
        assert isinstance(data["appeals"], list)
        print(f"✓ Institution appeals endpoint returns {len(data['appeals'])} appeals")


class TestExamTypes:
    """Verify exam types are available for batch upload dropdown"""
    
    def test_list_exam_types(self):
        """Test GET /api/exam-types returns exam types"""
        response = requests.get(f"{BASE_URL}/api/exam-types")
        assert response.status_code == 200
        data = response.json()
        assert "exam_types" in data
        assert len(data["exam_types"]) >= 5  # Should have at least 5 exam types
        print(f"✓ Exam types endpoint returns {len(data['exam_types'])} exam types")
        for et in data["exam_types"]:
            print(f"  - {et.get('name')}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
