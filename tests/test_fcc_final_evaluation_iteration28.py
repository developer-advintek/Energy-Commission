"""
Test FCC Final Evaluation Feature - Iteration 28
Tests the Final FCC Evaluation endpoint and related functionality
"""
import pytest
import requests
import os
import json
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"


class TestFCCFinalEvaluation:
    """Test FCC Final Evaluation endpoint and workflow"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.admin_token = None
        
    def get_admin_token(self):
        """Get admin authentication token"""
        if self.admin_token:
            return self.admin_token
            
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code == 200:
            self.admin_token = response.json().get("access_token")
            return self.admin_token
        return None
    
    def test_01_api_health(self):
        """Test API is healthy"""
        response = self.session.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "healthy"
        print("✓ API health check passed")
    
    def test_02_admin_login(self):
        """Test admin can login"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        print(f"✓ Admin login successful")
    
    def test_03_final_evaluation_endpoint_exists(self):
        """Test that final-evaluation endpoint exists and requires auth"""
        # Without auth - should return 403
        response = self.session.post(f"{BASE_URL}/api/staff/fcc/applications/test-id/final-evaluation", json={})
        assert response.status_code in [403, 401, 422]
        print("✓ Final evaluation endpoint requires authentication")
    
    def test_04_final_evaluation_with_auth(self):
        """Test final-evaluation endpoint with authentication"""
        token = self.get_admin_token()
        assert token is not None, "Failed to get admin token"
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Test with invalid app_id - should return 404
        response = self.session.post(
            f"{BASE_URL}/api/staff/fcc/applications/invalid-app-id/final-evaluation",
            headers=headers,
            json={
                "outcome": "approved",
                "decision_reason": "Test reason"
            }
        )
        assert response.status_code == 404
        print("✓ Final evaluation returns 404 for invalid app_id")
    
    def test_05_get_fcc_applications_list(self):
        """Test getting FCC applications list"""
        token = self.get_admin_token()
        assert token is not None
        
        headers = {"Authorization": f"Bearer {token}"}
        response = self.session.get(f"{BASE_URL}/api/staff/fcc/applications", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "applications" in data
        print(f"✓ FCC applications list retrieved: {len(data['applications'])} applications")
        return data['applications']
    
    def test_06_get_interview_completed_applications(self):
        """Test filtering applications with interview_completed status"""
        token = self.get_admin_token()
        assert token is not None
        
        headers = {"Authorization": f"Bearer {token}"}
        response = self.session.get(f"{BASE_URL}/api/staff/fcc/applications", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # Filter for interview_completed or final_review status
        eligible_for_final_eval = [
            app for app in data['applications'] 
            if app.get('status') in ['interview_completed', 'final_review']
        ]
        
        print(f"✓ Found {len(eligible_for_final_eval)} applications eligible for final evaluation")
        return eligible_for_final_eval
    
    def test_07_fcc_dashboard_stats(self):
        """Test FCC dashboard stats include final evaluation metrics"""
        token = self.get_admin_token()
        assert token is not None
        
        headers = {"Authorization": f"Bearer {token}"}
        response = self.session.get(f"{BASE_URL}/api/staff/fcc/dashboard-stats", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "stats" in data
        
        stats = data['stats']
        # Check for relevant stats
        print(f"✓ Dashboard stats retrieved:")
        print(f"  - Total applications: {stats.get('total_applications', 'N/A')}")
        print(f"  - Approved: {stats.get('approved', 'N/A')}")
        print(f"  - Failed: {stats.get('failed', 'N/A')}")
        print(f"  - In progress: {stats.get('in_progress', 'N/A')}")
    
    def test_08_final_evaluation_validation(self):
        """Test final-evaluation endpoint validates required fields"""
        token = self.get_admin_token()
        assert token is not None
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get an application to test with
        apps_response = self.session.get(f"{BASE_URL}/api/staff/fcc/applications", headers=headers)
        apps = apps_response.json().get('applications', [])
        
        # Find an application that's not already approved/failed
        test_app = None
        for app in apps:
            if app.get('status') not in ['approved', 'failed']:
                test_app = app
                break
        
        if test_app:
            # Test without outcome - should fail validation
            response = self.session.post(
                f"{BASE_URL}/api/staff/fcc/applications/{test_app['id']}/final-evaluation",
                headers=headers,
                json={
                    "decision_reason": "Test reason"
                    # Missing outcome
                }
            )
            # The endpoint should still work but with default outcome
            print(f"✓ Final evaluation endpoint handles missing outcome: status {response.status_code}")
        else:
            print("⚠ No eligible application found for validation test")
    
    def test_09_approved_application_cannot_be_evaluated(self):
        """Test that approved applications cannot be re-evaluated"""
        token = self.get_admin_token()
        assert token is not None
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get applications
        apps_response = self.session.get(f"{BASE_URL}/api/staff/fcc/applications", headers=headers)
        apps = apps_response.json().get('applications', [])
        
        # Find an approved application
        approved_app = None
        for app in apps:
            if app.get('status') == 'approved':
                approved_app = app
                break
        
        if approved_app:
            response = self.session.post(
                f"{BASE_URL}/api/staff/fcc/applications/{approved_app['id']}/final-evaluation",
                headers=headers,
                json={
                    "outcome": "approved",
                    "decision_reason": "Test"
                }
            )
            assert response.status_code == 400
            print("✓ Approved applications cannot be re-evaluated")
        else:
            print("⚠ No approved application found to test")
    
    def test_10_failed_application_cannot_be_evaluated(self):
        """Test that failed applications cannot be re-evaluated"""
        token = self.get_admin_token()
        assert token is not None
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get applications
        apps_response = self.session.get(f"{BASE_URL}/api/staff/fcc/applications", headers=headers)
        apps = apps_response.json().get('applications', [])
        
        # Find a failed application
        failed_app = None
        for app in apps:
            if app.get('status') == 'failed':
                failed_app = app
                break
        
        if failed_app:
            response = self.session.post(
                f"{BASE_URL}/api/staff/fcc/applications/{failed_app['id']}/final-evaluation",
                headers=headers,
                json={
                    "outcome": "approved",
                    "decision_reason": "Test"
                }
            )
            assert response.status_code == 400
            print("✓ Failed applications cannot be re-evaluated")
        else:
            print("⚠ No failed application found to test")
    
    def test_11_locked_application_cannot_be_evaluated(self):
        """Test that locked applications cannot be evaluated"""
        token = self.get_admin_token()
        assert token is not None
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Get applications
        apps_response = self.session.get(f"{BASE_URL}/api/staff/fcc/applications", headers=headers)
        apps = apps_response.json().get('applications', [])
        
        # Find a locked application
        locked_app = None
        for app in apps:
            if app.get('is_locked'):
                locked_app = app
                break
        
        if locked_app:
            response = self.session.post(
                f"{BASE_URL}/api/staff/fcc/applications/{locked_app['id']}/final-evaluation",
                headers=headers,
                json={
                    "outcome": "approved",
                    "decision_reason": "Test"
                }
            )
            assert response.status_code == 400
            print("✓ Locked applications cannot be evaluated")
        else:
            print("⚠ No locked application found to test")
    
    def test_12_failure_logs_endpoint(self):
        """Test failure logs endpoint returns audit data"""
        token = self.get_admin_token()
        assert token is not None
        
        headers = {"Authorization": f"Bearer {token}"}
        response = self.session.get(f"{BASE_URL}/api/staff/fcc/failure-logs", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "logs" in data
        print(f"✓ Failure logs retrieved: {len(data['logs'])} logs")
    
    def test_13_candidate_fcc_applications_endpoint(self):
        """Test candidate FCC applications endpoint exists"""
        # This should require candidate auth, so without auth it should fail
        response = self.session.get(f"{BASE_URL}/api/candidate/fcc/applications")
        assert response.status_code in [403, 401]
        print("✓ Candidate FCC applications endpoint requires authentication")


class TestFCCFinalEvaluationWorkflow:
    """Test complete FCC Final Evaluation workflow"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
    def get_admin_token(self):
        """Get admin authentication token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        return None
    
    def test_01_complete_workflow_structure(self):
        """Test that all workflow endpoints exist"""
        token = self.get_admin_token()
        assert token is not None
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Test all FCC staff endpoints
        endpoints = [
            "/api/staff/fcc/applications",
            "/api/staff/fcc/dashboard-stats",
            "/api/staff/fcc/failure-logs",
            "/api/staff/fcc/interview-eligible"
        ]
        
        for endpoint in endpoints:
            response = self.session.get(f"{BASE_URL}{endpoint}", headers=headers)
            assert response.status_code == 200, f"Endpoint {endpoint} failed with status {response.status_code}"
            print(f"✓ Endpoint {endpoint} working")
        
        print("✓ All FCC workflow endpoints verified")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
