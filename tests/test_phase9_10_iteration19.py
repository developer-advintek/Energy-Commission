"""
Test Suite for Phase 9 (Institution Accreditation) and Phase 10 (Enforcement & Appeals)
Also tests P0 fix for Certificate PDF Download
Iteration 19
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
    
    def test_health_check(self):
        """Test API health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✓ Health check passed")
    
    def test_admin_login(self):
        """Test admin login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        print(f"✓ Admin login successful: {data['user']['email']}")
        return data["access_token"]


class TestPhase9InstitutionAccreditation:
    """Phase 9: Institution Accreditation Tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code != 200:
            pytest.skip("Admin login failed")
        return response.json()["access_token"]
    
    def test_list_institutions(self, admin_token):
        """GET /api/staff/institutions - List all institutions"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/institutions", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "institutions" in data
        assert isinstance(data["institutions"], list)
        print(f"✓ Listed {len(data['institutions'])} institutions")
        return data["institutions"]
    
    def test_list_institutions_with_status_filter(self, admin_token):
        """GET /api/staff/institutions with status filter"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Test with 'all' status
        response = requests.get(f"{BASE_URL}/api/staff/institutions?status=all", headers=headers)
        assert response.status_code == 200
        
        # Test with 'pending' status
        response = requests.get(f"{BASE_URL}/api/staff/institutions?status=pending", headers=headers)
        assert response.status_code == 200
        
        # Test with 'approved' status
        response = requests.get(f"{BASE_URL}/api/staff/institutions?status=approved", headers=headers)
        assert response.status_code == 200
        
        print("✓ Institution status filters work correctly")
    
    def test_update_institution_accreditation_invalid_status(self, admin_token):
        """PUT /api/staff/institutions/{id}/accreditation - Invalid status"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # First get an institution
        response = requests.get(f"{BASE_URL}/api/staff/institutions", headers=headers)
        institutions = response.json().get("institutions", [])
        
        if not institutions:
            pytest.skip("No institutions available for testing")
        
        inst_id = institutions[0]["id"]
        
        # Try invalid status
        response = requests.put(
            f"{BASE_URL}/api/staff/institutions/{inst_id}/accreditation",
            headers=headers,
            json={"status": "invalid_status"}
        )
        assert response.status_code == 400
        print("✓ Invalid status correctly rejected")
    
    def test_update_institution_accreditation_not_found(self, admin_token):
        """PUT /api/staff/institutions/{id}/accreditation - Institution not found"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = requests.put(
            f"{BASE_URL}/api/staff/institutions/nonexistent-id/accreditation",
            headers=headers,
            json={"status": "approved"}
        )
        assert response.status_code == 404
        print("✓ Non-existent institution correctly returns 404")


class TestPhase10Enforcement:
    """Phase 10: Enforcement Tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code != 200:
            pytest.skip("Admin login failed")
        return response.json()["access_token"]
    
    def test_list_enforcements(self, admin_token):
        """GET /api/staff/enforcements - List all enforcements"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/enforcements", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "enforcements" in data
        assert "total" in data
        assert isinstance(data["enforcements"], list)
        print(f"✓ Listed {len(data['enforcements'])} enforcements (total: {data['total']})")
        return data["enforcements"]
    
    def test_list_enforcements_with_filters(self, admin_token):
        """GET /api/staff/enforcements with filters"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Test with entity_type filter
        response = requests.get(f"{BASE_URL}/api/staff/enforcements?entity_type=candidate", headers=headers)
        assert response.status_code == 200
        
        # Test with status filter
        response = requests.get(f"{BASE_URL}/api/staff/enforcements?status=active", headers=headers)
        assert response.status_code == 200
        
        print("✓ Enforcement filters work correctly")
    
    def test_create_enforcement_invalid_action_type(self, admin_token):
        """POST /api/staff/enforcements - Invalid action type"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/staff/enforcements",
            headers=headers,
            json={
                "entity_type": "candidate",
                "entity_id": "test-id",
                "action_type": "invalid_action",
                "reason": "Test reason",
                "effective_date": datetime.now().isoformat()
            }
        )
        assert response.status_code == 400
        assert "Invalid action type" in response.json().get("detail", "")
        print("✓ Invalid action type correctly rejected")
    
    def test_create_enforcement_invalid_entity_type(self, admin_token):
        """POST /api/staff/enforcements - Invalid entity type"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/staff/enforcements",
            headers=headers,
            json={
                "entity_type": "invalid_entity",
                "entity_id": "test-id",
                "action_type": "warning",
                "reason": "Test reason",
                "effective_date": datetime.now().isoformat()
            }
        )
        assert response.status_code == 400
        assert "Invalid entity type" in response.json().get("detail", "")
        print("✓ Invalid entity type correctly rejected")
    
    def test_create_enforcement_entity_not_found(self, admin_token):
        """POST /api/staff/enforcements - Entity not found"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/staff/enforcements",
            headers=headers,
            json={
                "entity_type": "candidate",
                "entity_id": "nonexistent-candidate-id",
                "action_type": "warning",
                "reason": "Test reason",
                "effective_date": datetime.now().isoformat()
            }
        )
        assert response.status_code == 404
        print("✓ Non-existent entity correctly returns 404")
    
    def test_lift_enforcement_not_found(self, admin_token):
        """PUT /api/staff/enforcements/{id}/lift - Enforcement not found"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = requests.put(
            f"{BASE_URL}/api/staff/enforcements/nonexistent-id/lift",
            headers=headers
        )
        assert response.status_code == 404
        print("✓ Non-existent enforcement correctly returns 404")


class TestPhase10Appeals:
    """Phase 10: Appeals Tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code != 200:
            pytest.skip("Admin login failed")
        return response.json()["access_token"]
    
    def test_list_appeals(self, admin_token):
        """GET /api/staff/appeals - List all appeals"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/appeals", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "appeals" in data
        assert "total" in data
        assert isinstance(data["appeals"], list)
        print(f"✓ Listed {len(data['appeals'])} appeals (total: {data['total']})")
        return data["appeals"]
    
    def test_list_appeals_with_filters(self, admin_token):
        """GET /api/staff/appeals with filters"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Test with status filter
        response = requests.get(f"{BASE_URL}/api/staff/appeals?status=submitted", headers=headers)
        assert response.status_code == 200
        
        # Test with appellant_type filter
        response = requests.get(f"{BASE_URL}/api/staff/appeals?appellant_type=candidate", headers=headers)
        assert response.status_code == 200
        
        print("✓ Appeal filters work correctly")
    
    def test_decide_appeal_not_found(self, admin_token):
        """PUT /api/staff/appeals/{id}/decide - Appeal not found"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = requests.put(
            f"{BASE_URL}/api/staff/appeals/nonexistent-id/decide",
            headers=headers,
            json={"decision": "approved", "decision_notes": "Test"}
        )
        assert response.status_code == 404
        print("✓ Non-existent appeal correctly returns 404")
    
    def test_decide_appeal_invalid_decision(self, admin_token):
        """PUT /api/staff/appeals/{id}/decide - Invalid decision"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # First get an appeal if any exists
        response = requests.get(f"{BASE_URL}/api/staff/appeals", headers=headers)
        appeals = response.json().get("appeals", [])
        
        if not appeals:
            # Test with fake ID - should return 404 first
            response = requests.put(
                f"{BASE_URL}/api/staff/appeals/fake-id/decide",
                headers=headers,
                json={"decision": "invalid_decision"}
            )
            # Either 400 (invalid decision) or 404 (not found) is acceptable
            assert response.status_code in [400, 404]
            print("✓ Invalid decision handling verified")
            return
        
        # Find a pending appeal
        pending_appeals = [a for a in appeals if a.get("status") in ["submitted", "under_review"]]
        if not pending_appeals:
            pytest.skip("No pending appeals to test")
        
        appeal_id = pending_appeals[0]["id"]
        response = requests.put(
            f"{BASE_URL}/api/staff/appeals/{appeal_id}/decide",
            headers=headers,
            json={"decision": "invalid_decision"}
        )
        assert response.status_code == 400
        print("✓ Invalid decision correctly rejected")


class TestCandidateEnforcementsAndAppeals:
    """Test candidate-side enforcement and appeals endpoints"""
    
    @pytest.fixture
    def candidate_token(self):
        """Get or create a candidate token"""
        # Try to login with test candidate
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "williamsb@gmail.com",
            "password": "Test@123"
        })
        if response.status_code == 200:
            return response.json()["access_token"]
        
        # Try registering a new test candidate
        test_email = f"test_candidate_{datetime.now().strftime('%Y%m%d%H%M%S')}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": test_email,
            "password": "Test@123",
            "first_name": "Test",
            "last_name": "Candidate",
            "phone": "0123456789"
        })
        if response.status_code == 200:
            return response.json()["access_token"]
        
        pytest.skip("Could not get candidate token")
    
    def test_list_candidate_enforcements(self, candidate_token):
        """GET /api/candidate/enforcements - List enforcements for candidate"""
        headers = {"Authorization": f"Bearer {candidate_token}"}
        response = requests.get(f"{BASE_URL}/api/candidate/enforcements", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "enforcements" in data
        assert isinstance(data["enforcements"], list)
        print(f"✓ Candidate has {len(data['enforcements'])} enforcements")
    
    def test_list_candidate_appeals(self, candidate_token):
        """GET /api/candidate/appeals - List appeals for candidate"""
        headers = {"Authorization": f"Bearer {candidate_token}"}
        response = requests.get(f"{BASE_URL}/api/candidate/appeals", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "appeals" in data
        assert isinstance(data["appeals"], list)
        print(f"✓ Candidate has {len(data['appeals'])} appeals")
    
    def test_create_appeal_enforcement_not_found(self, candidate_token):
        """POST /api/candidate/appeals - Enforcement not found"""
        headers = {"Authorization": f"Bearer {candidate_token}"}
        
        response = requests.post(
            f"{BASE_URL}/api/candidate/appeals",
            headers=headers,
            json={
                "enforcement_id": "nonexistent-enforcement-id",
                "reason": "Test appeal reason"
            }
        )
        assert response.status_code == 404
        print("✓ Non-existent enforcement correctly returns 404")


class TestCertificatePDFDownload:
    """P0 Fix: Certificate PDF Download Tests"""
    
    @pytest.fixture
    def candidate_token(self):
        """Get candidate token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "williamsb@gmail.com",
            "password": "Test@123"
        })
        if response.status_code == 200:
            return response.json()["access_token"]
        pytest.skip("Could not get candidate token")
    
    def test_list_candidate_certificates(self, candidate_token):
        """GET /api/candidate/certificates - List certificates"""
        headers = {"Authorization": f"Bearer {candidate_token}"}
        response = requests.get(f"{BASE_URL}/api/candidate/certificates", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "certificates" in data
        print(f"✓ Candidate has {len(data['certificates'])} certificates")
        return data["certificates"]
    
    def test_download_certificate_pdf(self, candidate_token):
        """GET /api/candidate/certificates/{id}/pdf - Download PDF"""
        headers = {"Authorization": f"Bearer {candidate_token}"}
        
        # First get certificates
        response = requests.get(f"{BASE_URL}/api/candidate/certificates", headers=headers)
        certificates = response.json().get("certificates", [])
        
        if not certificates:
            pytest.skip("No certificates available for PDF download test")
        
        cert_id = certificates[0]["id"]
        
        # Try to download PDF
        response = requests.get(
            f"{BASE_URL}/api/candidate/certificates/{cert_id}/pdf",
            headers=headers
        )
        
        assert response.status_code == 200
        assert response.headers.get("content-type") == "application/pdf"
        assert len(response.content) > 0
        print(f"✓ Certificate PDF downloaded successfully ({len(response.content)} bytes)")
    
    def test_download_certificate_pdf_not_found(self, candidate_token):
        """GET /api/candidate/certificates/{id}/pdf - Certificate not found"""
        headers = {"Authorization": f"Bearer {candidate_token}"}
        
        response = requests.get(
            f"{BASE_URL}/api/candidate/certificates/nonexistent-cert-id/pdf",
            headers=headers
        )
        assert response.status_code == 404
        print("✓ Non-existent certificate correctly returns 404")


class TestUnauthorizedAccess:
    """Test unauthorized access to protected endpoints"""
    
    def test_enforcements_unauthorized(self):
        """Staff enforcements endpoint requires auth"""
        response = requests.get(f"{BASE_URL}/api/staff/enforcements")
        assert response.status_code in [401, 403]
        print("✓ Enforcements endpoint requires authentication")
    
    def test_appeals_unauthorized(self):
        """Staff appeals endpoint requires auth"""
        response = requests.get(f"{BASE_URL}/api/staff/appeals")
        assert response.status_code in [401, 403]
        print("✓ Appeals endpoint requires authentication")
    
    def test_institutions_unauthorized(self):
        """Staff institutions endpoint requires auth"""
        response = requests.get(f"{BASE_URL}/api/staff/institutions")
        assert response.status_code in [401, 403]
        print("✓ Institutions endpoint requires authentication")
    
    def test_candidate_enforcements_unauthorized(self):
        """Candidate enforcements endpoint requires auth"""
        response = requests.get(f"{BASE_URL}/api/candidate/enforcements")
        assert response.status_code in [401, 403]
        print("✓ Candidate enforcements endpoint requires authentication")
    
    def test_candidate_appeals_unauthorized(self):
        """Candidate appeals endpoint requires auth"""
        response = requests.get(f"{BASE_URL}/api/candidate/appeals")
        assert response.status_code in [401, 403]
        print("✓ Candidate appeals endpoint requires authentication")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
