"""
Test FCC Documents Endpoint and Document Review Feature - Iteration 29
Tests:
1. GET /staff/fcc/applications/{app_id}/documents endpoint returns uploaded documents
2. Document Review modal displays uploaded documents section with View buttons
3. Eligibility Approved status badge shows blue color (bg-blue-100 text-blue-700)
"""

import pytest
import requests
import os
import uuid
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestFCCDocumentsEndpoint:
    """Test FCC Documents endpoint for staff document review"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin authentication failed")
    
    @pytest.fixture(scope="class")
    def auth_headers(self, admin_token):
        """Get authenticated headers"""
        return {"Authorization": f"Bearer {admin_token}"}
    
    def test_health_check(self):
        """Test API health check"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "healthy"
        print("✓ API health check passed")
    
    def test_admin_login(self):
        """Test admin login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        print("✓ Admin login successful")
    
    def test_get_fcc_applications_list(self, auth_headers):
        """Test getting FCC applications list"""
        response = requests.get(f"{BASE_URL}/api/staff/fcc/applications", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "applications" in data
        print(f"✓ GET /staff/fcc/applications returned {len(data['applications'])} applications")
        return data.get("applications", [])
    
    def test_documents_endpoint_requires_auth(self):
        """Test that documents endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/staff/fcc/applications/test-id/documents")
        # 401 or 403 are both valid for unauthorized access
        assert response.status_code in [401, 403]
        print("✓ Documents endpoint requires authentication")
    
    def test_documents_endpoint_returns_404_for_invalid_app(self, auth_headers):
        """Test that documents endpoint returns 404 for invalid app_id"""
        response = requests.get(
            f"{BASE_URL}/api/staff/fcc/applications/invalid-app-id/documents",
            headers=auth_headers
        )
        assert response.status_code == 404
        print("✓ Documents endpoint returns 404 for invalid app_id")
    
    def test_documents_endpoint_returns_documents(self, auth_headers):
        """Test that documents endpoint returns documents for valid application"""
        # First get list of applications
        apps_response = requests.get(f"{BASE_URL}/api/staff/fcc/applications", headers=auth_headers)
        assert apps_response.status_code == 200
        applications = apps_response.json().get("applications", [])
        
        if not applications:
            pytest.skip("No FCC applications found to test documents endpoint")
        
        # Test documents endpoint for first application
        app_id = applications[0]["id"]
        response = requests.get(
            f"{BASE_URL}/api/staff/fcc/applications/{app_id}/documents",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "application_id" in data
        assert "application_number" in data
        assert "documents" in data
        assert isinstance(data["documents"], list)
        
        print(f"✓ Documents endpoint returned {len(data['documents'])} documents for app {data['application_number']}")
        
        # If documents exist, verify structure
        if data["documents"]:
            doc = data["documents"][0]
            assert "download_url" in doc
            print(f"  - Document has download_url: {doc['download_url']}")
    
    def test_documents_endpoint_response_structure(self, auth_headers):
        """Test documents endpoint response has correct structure"""
        # Get applications
        apps_response = requests.get(f"{BASE_URL}/api/staff/fcc/applications", headers=auth_headers)
        applications = apps_response.json().get("applications", [])
        
        if not applications:
            pytest.skip("No FCC applications found")
        
        app_id = applications[0]["id"]
        response = requests.get(
            f"{BASE_URL}/api/staff/fcc/applications/{app_id}/documents",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify all expected fields
        expected_fields = ["application_id", "application_number", "documents"]
        for field in expected_fields:
            assert field in data, f"Missing field: {field}"
        
        print("✓ Documents endpoint response has correct structure")


class TestFCCDashboardStats:
    """Test FCC Dashboard Stats endpoint"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin authentication failed")
    
    @pytest.fixture(scope="class")
    def auth_headers(self, admin_token):
        """Get authenticated headers"""
        return {"Authorization": f"Bearer {admin_token}"}
    
    def test_dashboard_stats_endpoint(self, auth_headers):
        """Test FCC dashboard stats endpoint"""
        response = requests.get(f"{BASE_URL}/api/staff/fcc/dashboard-stats", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "stats" in data
        print(f"✓ Dashboard stats: {data['stats']}")


class TestDocumentReviewWorkflow:
    """Test Document Review workflow for FCC applications"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin authentication failed")
    
    @pytest.fixture(scope="class")
    def auth_headers(self, admin_token):
        """Get authenticated headers"""
        return {"Authorization": f"Bearer {admin_token}"}
    
    def test_document_review_endpoint_exists(self, auth_headers):
        """Test that document review endpoint exists"""
        # Get applications
        apps_response = requests.get(f"{BASE_URL}/api/staff/fcc/applications", headers=auth_headers)
        applications = apps_response.json().get("applications", [])
        
        if not applications:
            pytest.skip("No FCC applications found")
        
        # Find an application in document_review stage
        doc_review_apps = [a for a in applications if a.get("current_stage") == "document_review"]
        
        if not doc_review_apps:
            # Test with any application - should return appropriate error
            app_id = applications[0]["id"]
            response = requests.put(
                f"{BASE_URL}/api/staff/fcc/applications/{app_id}/document-review",
                headers=auth_headers,
                json={"decision": "approved", "review_notes": "Test"}
            )
            # Should return 400 if not in correct stage, or 200 if it is
            assert response.status_code in [200, 400]
            print(f"✓ Document review endpoint exists (status: {response.status_code})")
        else:
            app_id = doc_review_apps[0]["id"]
            print(f"✓ Found application in document_review stage: {app_id}")


class TestStatusBadgeColors:
    """Test that status badges have correct colors"""
    
    def test_eligibility_approved_badge_color_in_candidate_page(self):
        """Verify eligibility_approved badge uses blue color in FCCApplications.js"""
        with open('/app/frontend/src/pages/candidate/FCCApplications.js', 'r') as f:
            content = f.read()
        
        # Check for blue color class for eligibility_approved
        assert "eligibility_approved: { class: 'bg-blue-100 text-blue-700'" in content
        print("✓ Candidate FCCApplications.js has blue badge for eligibility_approved")
    
    def test_eligibility_approved_badge_color_in_staff_page(self):
        """Verify eligibility_approved badge uses blue color in FCCManagement.js"""
        with open('/app/frontend/src/pages/staff/FCCManagement.js', 'r') as f:
            content = f.read()
        
        # Check for blue color class for eligibility_approved
        assert "eligibility_approved: { class: 'bg-blue-100 text-blue-700'" in content
        print("✓ Staff FCCManagement.js has blue badge for eligibility_approved")
    
    def test_document_review_modal_has_documents_section(self):
        """Verify Document Review modal has uploaded documents section"""
        with open('/app/frontend/src/pages/staff/FCCManagement.js', 'r') as f:
            content = f.read()
        
        # Check for documents section in review modal
        assert "Uploaded Documents" in content
        assert "candidateDocuments" in content
        assert "loadingDocuments" in content
        assert "getDocumentTypeLabel" in content
        print("✓ Document Review modal has uploaded documents section")
    
    def test_document_review_modal_has_view_buttons(self):
        """Verify Document Review modal has View buttons for documents"""
        with open('/app/frontend/src/pages/staff/FCCManagement.js', 'r') as f:
            content = f.read()
        
        # Check for View button in documents section
        assert "View" in content
        assert "download_url" in content
        print("✓ Document Review modal has View buttons for documents")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
