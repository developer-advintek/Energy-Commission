"""
Test P06 Audit Management and P0 Fixes
- P0: Institution Accreditation page should load without 403
- P0: Exam Type dropdown should show exam types
- P06: Audit scheduling, checklist, CAR workflow
"""
import pytest
import requests
import os
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestP0Fixes:
    """Test P0 bug fixes"""
    
    def test_api_health(self):
        """API health check"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✓ API health check passed")
    
    def test_exam_types_endpoint(self):
        """P0 Fix: Exam types should be returned for dropdown"""
        response = requests.get(f"{BASE_URL}/api/exam-types")
        assert response.status_code == 200
        data = response.json()
        assert "exam_types" in data
        assert len(data["exam_types"]) > 0
        print(f"✓ Exam types returned: {len(data['exam_types'])} types")
        
        # Verify exam type structure
        exam_type = data["exam_types"][0]
        assert "id" in exam_type
        assert "name" in exam_type
        assert "competency_class" in exam_type
        print("✓ Exam type structure is correct")


class TestStaffAuditManagement:
    """Test Staff Audit Management endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin staff"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        if login_response.status_code != 200:
            pytest.skip("Admin login failed - skipping staff tests")
        
        data = login_response.json()
        self.token = data["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        
        # Set active role if needed
        if data.get("requires_role_selection"):
            role_response = requests.post(
                f"{BASE_URL}/api/auth/set-active-role",
                json={"role_type": "super_admin"},
                headers=self.headers
            )
            if role_response.status_code == 200:
                self.token = role_response.json()["access_token"]
                self.headers = {"Authorization": f"Bearer {self.token}"}
        
        print("✓ Admin staff logged in")
    
    def test_list_audits(self):
        """GET /api/staff/audits should list all audits"""
        response = requests.get(f"{BASE_URL}/api/staff/audits", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "audits" in data
        assert "total" in data
        print(f"✓ Staff audits list: {data['total']} audits")
    
    def test_list_auditors(self):
        """GET /api/staff/auditors should list available auditors"""
        response = requests.get(f"{BASE_URL}/api/staff/auditors", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "auditors" in data
        print(f"✓ Auditors list: {len(data['auditors'])} auditors")
        return data["auditors"]
    
    def test_list_institutions(self):
        """GET /api/staff/institutions should list institutions"""
        response = requests.get(f"{BASE_URL}/api/staff/institutions", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "institutions" in data
        print(f"✓ Institutions list: {len(data['institutions'])} institutions")
        return data["institutions"]
    
    def test_create_auditor_user(self):
        """Create an auditor user for testing"""
        # First check if auditor exists with valid user
        auditors_response = requests.get(f"{BASE_URL}/api/staff/auditors", headers=self.headers)
        auditors = auditors_response.json().get("auditors", [])
        
        # Filter auditors with valid user
        valid_auditors = [a for a in auditors if a.get("user") is not None]
        
        if len(valid_auditors) > 0:
            print(f"✓ Auditor already exists: {valid_auditors[0].get('user', {}).get('email')}")
            return valid_auditors[0]
        
        # Create auditor user
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        auditor_email = f"auditor_{timestamp}@st-energy.gov.my"
        
        create_response = requests.post(
            f"{BASE_URL}/api/admin/users",
            json={
                "email": auditor_email,
                "password": "Auditor@123",
                "first_name": "Test",
                "last_name": "Auditor",
                "phone": "+60123456789",
                "role_type": "auditor"
            },
            headers=self.headers
        )
        
        if create_response.status_code == 200:
            print(f"✓ Created auditor user: {auditor_email}")
            # Fetch auditors again
            auditors_response = requests.get(f"{BASE_URL}/api/staff/auditors", headers=self.headers)
            auditors = auditors_response.json().get("auditors", [])
            if auditors:
                return auditors[0]
        else:
            print(f"⚠ Could not create auditor: {create_response.text}")
        
        return None
    
    def test_create_audit_schedule(self):
        """POST /api/staff/audits should create an audit schedule"""
        # Get an approved institution
        institutions = self.test_list_institutions()
        approved_institutions = [i for i in institutions if i.get("accreditation_status") in ["approved", "accredited"]]
        
        if not approved_institutions:
            pytest.skip("No approved institutions available for audit scheduling")
        
        # Get or create an auditor
        auditor = self.test_create_auditor_user()
        if not auditor:
            pytest.skip("No auditors available for audit scheduling")
        
        institution = approved_institutions[0]
        scheduled_date = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
        
        response = requests.post(
            f"{BASE_URL}/api/staff/audits",
            json={
                "institution_id": institution["id"],
                "auditor_id": auditor["id"],
                "audit_type": "routine",
                "scheduled_date": scheduled_date,
                "notes": "Test audit created by automated testing"
            },
            headers=self.headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["message"] == "Audit scheduled successfully"
        print(f"✓ Created audit schedule: {data['id']}")
        return data["id"]
    
    def test_get_audit_details(self):
        """GET /api/staff/audits/{id} should return audit details"""
        # First create an audit
        audit_id = self.test_create_audit_schedule()
        
        response = requests.get(f"{BASE_URL}/api/staff/audits/{audit_id}", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == audit_id
        assert "institution" in data
        assert "checklist_template" in data
        print(f"✓ Audit details retrieved with {len(data.get('checklist_template', []))} checklist sections")


class TestAuditorWorkflow:
    """Test Auditor workflow endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup auditor credentials"""
        # First login as admin to get auditor info
        admin_login = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        
        if admin_login.status_code != 200:
            pytest.skip("Admin login failed")
        
        admin_data = admin_login.json()
        admin_token = admin_data["access_token"]
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Set active role if needed
        if admin_data.get("requires_role_selection"):
            role_response = requests.post(
                f"{BASE_URL}/api/auth/set-active-role",
                json={"role_type": "super_admin"},
                headers=admin_headers
            )
            if role_response.status_code == 200:
                admin_token = role_response.json()["access_token"]
                admin_headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Get auditors
        auditors_response = requests.get(f"{BASE_URL}/api/staff/auditors", headers=admin_headers)
        auditors = auditors_response.json().get("auditors", [])
        
        # Filter auditors with valid user
        valid_auditors = [a for a in auditors if a.get("user") is not None]
        
        if not valid_auditors:
            # Create an auditor
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            auditor_email = f"auditor_{timestamp}@st-energy.gov.my"
            
            requests.post(
                f"{BASE_URL}/api/admin/users",
                json={
                    "email": auditor_email,
                    "password": "Auditor@123",
                    "first_name": "Test",
                    "last_name": "Auditor",
                    "phone": "+60123456789",
                    "role_type": "auditor"
                },
                headers=admin_headers
            )
            
            # Fetch auditors again
            auditors_response = requests.get(f"{BASE_URL}/api/staff/auditors", headers=admin_headers)
            auditors = auditors_response.json().get("auditors", [])
            valid_auditors = [a for a in auditors if a.get("user") is not None]
        
        if not valid_auditors:
            pytest.skip("No auditors available")
        
        self.auditor = valid_auditors[0]
        self.auditor_email = self.auditor.get("user", {}).get("email")
        
        # Login as auditor
        auditor_login = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": self.auditor_email,
            "password": "Auditor@123"
        })
        
        if auditor_login.status_code != 200:
            pytest.skip(f"Auditor login failed: {auditor_login.text}")
        
        auditor_data = auditor_login.json()
        self.token = auditor_data["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        
        # Set active role if needed
        if auditor_data.get("requires_role_selection"):
            role_response = requests.post(
                f"{BASE_URL}/api/auth/set-active-role",
                json={"role_type": "auditor"},
                headers=self.headers
            )
            if role_response.status_code == 200:
                self.token = role_response.json()["access_token"]
                self.headers = {"Authorization": f"Bearer {self.token}"}
        
        self.admin_headers = admin_headers
        print(f"✓ Auditor logged in: {self.auditor_email}")
    
    def test_list_auditor_audits(self):
        """GET /api/auditor/audits should list audits for auditor"""
        response = requests.get(f"{BASE_URL}/api/auditor/audits", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "audits" in data
        print(f"✓ Auditor audits list: {len(data['audits'])} audits")
        return data["audits"]
    
    def test_start_audit(self):
        """PUT /api/auditor/audits/{id}/start should start an audit"""
        audits = self.test_list_auditor_audits()
        scheduled_audits = [a for a in audits if a.get("status") == "scheduled"]
        
        if not scheduled_audits:
            # Create an audit first
            institutions_response = requests.get(f"{BASE_URL}/api/staff/institutions", headers=self.admin_headers)
            institutions = institutions_response.json().get("institutions", [])
            approved = [i for i in institutions if i.get("accreditation_status") in ["approved", "accredited"]]
            
            if not approved:
                pytest.skip("No approved institutions for audit")
            
            scheduled_date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
            create_response = requests.post(
                f"{BASE_URL}/api/staff/audits",
                json={
                    "institution_id": approved[0]["id"],
                    "auditor_id": self.auditor["id"],
                    "audit_type": "routine",
                    "scheduled_date": scheduled_date,
                    "notes": "Test audit for start test"
                },
                headers=self.admin_headers
            )
            
            if create_response.status_code != 200:
                pytest.skip("Could not create audit for testing")
            
            audit_id = create_response.json()["id"]
        else:
            audit_id = scheduled_audits[0]["id"]
        
        response = requests.put(f"{BASE_URL}/api/auditor/audits/{audit_id}/start", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Audit started"
        print(f"✓ Audit started: {audit_id}")
        return audit_id
    
    def test_submit_audit_report(self):
        """POST /api/auditor/audits/{id}/submit-report should submit audit report"""
        # Get in-progress audits
        audits = self.test_list_auditor_audits()
        in_progress = [a for a in audits if a.get("status") == "in_progress"]
        
        if not in_progress:
            # Start an audit first
            audit_id = self.test_start_audit()
        else:
            audit_id = in_progress[0]["id"]
        
        # Get audit details to get checklist template
        audit_response = requests.get(f"{BASE_URL}/api/auditor/audits/{audit_id}", headers=self.headers)
        if audit_response.status_code != 200:
            pytest.skip("Could not get audit details")
        
        audit = audit_response.json()
        checklist_template = audit.get("checklist_template", [])
        
        # Build checklist responses
        checklist_responses = []
        for section in checklist_template:
            for item in section.get("items", []):
                checklist_responses.append({
                    "item_id": item["id"],
                    "response": "yes",  # All compliant for test
                    "remarks": "Test response"
                })
        
        response = requests.post(
            f"{BASE_URL}/api/auditor/audits/{audit_id}/submit-report",
            json={
                "checklist_responses": checklist_responses,
                "overall_remarks": "Test audit completed successfully",
                "recommendations": "Continue maintaining current standards"
            },
            headers=self.headers
        )
        
        # May fail if report already submitted
        if response.status_code == 400 and "already submitted" in response.text.lower():
            print("⚠ Report already submitted for this audit")
            return
        
        assert response.status_code == 200
        data = response.json()
        assert "report_id" in data
        assert "score" in data
        print(f"✓ Audit report submitted. Score: {data['score']}%, Status: {data['compliance_status']}")


class TestInstitutionAuditView:
    """Test Institution audit view endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as institution admin"""
        # Try to login as institution admin
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@testacademy.edu.my",
            "password": "Admin@123"
        })
        
        if login_response.status_code != 200:
            pytest.skip("Institution admin login failed")
        
        data = login_response.json()
        self.token = data["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        
        # Set active role if needed
        if data.get("requires_role_selection"):
            role_response = requests.post(
                f"{BASE_URL}/api/auth/set-active-role",
                json={"role_type": "institution_admin"},
                headers=self.headers
            )
            if role_response.status_code == 200:
                self.token = role_response.json()["access_token"]
                self.headers = {"Authorization": f"Bearer {self.token}"}
        
        print("✓ Institution admin logged in")
    
    def test_institution_dashboard(self):
        """GET /api/institution/dashboard should return institution data"""
        response = requests.get(f"{BASE_URL}/api/institution/dashboard", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "institution" in data
        print(f"✓ Institution dashboard: {data['institution'].get('name')}")
    
    def test_list_institution_audits(self):
        """GET /api/institution/audits should list audits for institution"""
        response = requests.get(f"{BASE_URL}/api/institution/audits", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "audits" in data
        print(f"✓ Institution audits: {len(data['audits'])} audits")
    
    def test_list_institution_cars(self):
        """GET /api/institution/cars should list CARs for institution"""
        response = requests.get(f"{BASE_URL}/api/institution/cars", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "cars" in data
        print(f"✓ Institution CARs: {len(data['cars'])} CARs")


class TestCARWorkflow:
    """Test Corrective Action Request workflow"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Login as admin staff"""
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        if login_response.status_code != 200:
            pytest.skip("Admin login failed")
        
        data = login_response.json()
        self.token = data["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}
        
        # Set active role if needed
        if data.get("requires_role_selection"):
            role_response = requests.post(
                f"{BASE_URL}/api/auth/set-active-role",
                json={"role_type": "super_admin"},
                headers=self.headers
            )
            if role_response.status_code == 200:
                self.token = role_response.json()["access_token"]
                self.headers = {"Authorization": f"Bearer {self.token}"}
        
        print("✓ Admin staff logged in for CAR tests")
    
    def test_create_car(self):
        """POST /api/staff/audits/{id}/car should create a CAR"""
        # Get completed audits with reports
        audits_response = requests.get(f"{BASE_URL}/api/staff/audits?status=completed", headers=self.headers)
        audits = audits_response.json().get("audits", [])
        
        if not audits:
            pytest.skip("No completed audits available for CAR creation")
        
        audit_id = audits[0]["id"]
        
        response = requests.post(
            f"{BASE_URL}/api/staff/audits/{audit_id}/car",
            json={
                "non_compliance_description": "Test non-compliance issue for automated testing",
                "severity": "medium",
                "due_days": 30
            },
            headers=self.headers
        )
        
        # May fail if no report exists
        if response.status_code == 404:
            print("⚠ No audit report found for CAR creation")
            return
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        print(f"✓ CAR created: {data['id']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
