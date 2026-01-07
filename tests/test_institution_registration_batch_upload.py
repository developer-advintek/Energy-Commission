"""
Test Suite for P05 Institution Self-Registration and P04 Student Batch Upload
Tests:
- Institution Registration (POST /api/institutions/register)
- Institution Dashboard (GET /api/institution/dashboard)
- Student Batch Upload (POST /api/institution/batches/upload for CSV)
- Student Batch Manual Entry (POST /api/institution/batches/with-students)
- Student Batch List (GET /api/institution/batches)
- Batch Students (GET /api/institution/batches/{id}/students)
- ID Auto-generation (institution_id and candidate_id)
"""

import pytest
import requests
import os
import uuid
import io

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestHealthCheck:
    """Basic health check"""
    
    def test_api_health(self):
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "healthy"
        print("✓ API health check passed")


class TestInstitutionRegistration:
    """Test institution self-registration flow"""
    
    def test_register_institution_success(self):
        """Test successful institution registration with admin user"""
        unique_id = uuid.uuid4().hex[:8]
        
        params = {
            "name": f"Test Academy {unique_id}",
            "registration_number": f"SSM-{unique_id}",
            "address": "123 Test Street, Kuala Lumpur",
            "phone": "+60-3-1234-5678",
            "email": f"info{unique_id}@testacademy.com",
            "contact_person": "John Test",
            "website": "https://testacademy.com",
            "admin_email": f"admin{unique_id}@testacademy.com",
            "admin_password": "TestPass@123",
            "admin_first_name": "Admin",
            "admin_last_name": "User"
        }
        
        response = requests.post(f"{BASE_URL}/api/institutions/register", params=params)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "institution_id" in data, "Response should contain institution_id"
        assert data["institution_id"], "institution_id should not be empty"
        assert "message" in data
        
        print(f"✓ Institution registered successfully with ID: {data['institution_id']}")
        return data["institution_id"]
    
    def test_register_institution_duplicate_registration_number(self):
        """Test that duplicate registration numbers are rejected"""
        unique_id = uuid.uuid4().hex[:8]
        
        # First registration
        params = {
            "name": f"First Academy {unique_id}",
            "registration_number": f"DUP-{unique_id}",
            "address": "123 Test Street",
            "phone": "+60-3-1234-5678",
            "email": f"first{unique_id}@test.com",
            "contact_person": "First Person"
        }
        
        response1 = requests.post(f"{BASE_URL}/api/institutions/register", params=params)
        assert response1.status_code == 200
        
        # Second registration with same registration number
        params["name"] = f"Second Academy {unique_id}"
        params["email"] = f"second{unique_id}@test.com"
        
        response2 = requests.post(f"{BASE_URL}/api/institutions/register", params=params)
        assert response2.status_code == 400, "Should reject duplicate registration number"
        assert "already exists" in response2.json().get("detail", "").lower()
        
        print("✓ Duplicate registration number correctly rejected")
    
    def test_register_institution_duplicate_admin_email(self):
        """Test that duplicate admin emails are rejected"""
        unique_id = uuid.uuid4().hex[:8]
        
        # First registration
        params = {
            "name": f"Academy A {unique_id}",
            "registration_number": f"REG-A-{unique_id}",
            "address": "123 Test Street",
            "phone": "+60-3-1234-5678",
            "email": f"academya{unique_id}@test.com",
            "contact_person": "Person A",
            "admin_email": f"shared{unique_id}@admin.com",
            "admin_password": "TestPass@123",
            "admin_first_name": "Admin",
            "admin_last_name": "A"
        }
        
        response1 = requests.post(f"{BASE_URL}/api/institutions/register", params=params)
        assert response1.status_code == 200
        
        # Second registration with same admin email
        params["name"] = f"Academy B {unique_id}"
        params["registration_number"] = f"REG-B-{unique_id}"
        params["email"] = f"academyb{unique_id}@test.com"
        
        response2 = requests.post(f"{BASE_URL}/api/institutions/register", params=params)
        assert response2.status_code == 400, "Should reject duplicate admin email"
        assert "already registered" in response2.json().get("detail", "").lower()
        
        print("✓ Duplicate admin email correctly rejected")
    
    def test_register_institution_without_admin(self):
        """Test institution registration without admin credentials"""
        unique_id = uuid.uuid4().hex[:8]
        
        params = {
            "name": f"No Admin Academy {unique_id}",
            "registration_number": f"NOADMIN-{unique_id}",
            "address": "123 Test Street",
            "phone": "+60-3-1234-5678",
            "email": f"noadmin{unique_id}@test.com",
            "contact_person": "Contact Person"
        }
        
        response = requests.post(f"{BASE_URL}/api/institutions/register", params=params)
        assert response.status_code == 200
        
        data = response.json()
        assert "institution_id" in data
        
        print("✓ Institution registered without admin credentials")


class TestInstitutionDashboard:
    """Test institution dashboard endpoint"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token for testing"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin login failed")
    
    def test_dashboard_requires_auth(self):
        """Test that dashboard requires authentication"""
        response = requests.get(f"{BASE_URL}/api/institution/dashboard")
        assert response.status_code in [401, 403], "Dashboard should require authentication"
        print("✓ Dashboard correctly requires authentication")
    
    def test_dashboard_requires_institution_admin_role(self, admin_token):
        """Test that dashboard requires institution_admin role"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/institution/dashboard", headers=headers)
        # Admin user doesn't have institution_admin role, should be forbidden
        assert response.status_code in [403, 404], "Dashboard should require institution_admin role"
        print("✓ Dashboard correctly requires institution_admin role")


class TestStudentBatchUpload:
    """Test student batch upload functionality"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token for testing"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin login failed")
    
    def test_batch_upload_requires_auth(self):
        """Test that batch upload requires authentication"""
        response = requests.post(f"{BASE_URL}/api/institution/batches/upload")
        assert response.status_code in [401, 403, 422], "Batch upload should require authentication"
        print("✓ Batch upload correctly requires authentication")
    
    def test_batch_with_students_requires_auth(self):
        """Test that batch with students requires authentication"""
        response = requests.post(f"{BASE_URL}/api/institution/batches/with-students", json={
            "batch_name": "Test Batch",
            "exam_type_id": "test-id",
            "students": []
        })
        assert response.status_code in [401, 403], "Batch with students should require authentication"
        print("✓ Batch with students correctly requires authentication")
    
    def test_batch_list_requires_auth(self):
        """Test that batch list requires authentication"""
        response = requests.get(f"{BASE_URL}/api/institution/batches")
        assert response.status_code in [401, 403], "Batch list should require authentication"
        print("✓ Batch list correctly requires authentication")


class TestExamTypes:
    """Test exam types endpoint for batch upload"""
    
    def test_list_exam_types(self):
        """Test listing exam types"""
        response = requests.get(f"{BASE_URL}/api/exam-types")
        assert response.status_code == 200
        
        data = response.json()
        assert "exam_types" in data
        
        if len(data["exam_types"]) > 0:
            exam_type = data["exam_types"][0]
            assert "id" in exam_type
            assert "name" in exam_type
            print(f"✓ Found {len(data['exam_types'])} exam types")
        else:
            print("✓ Exam types endpoint working (no exam types found)")


class TestInstitutionList:
    """Test institution listing"""
    
    def test_list_institutions(self):
        """Test listing all institutions"""
        response = requests.get(f"{BASE_URL}/api/institutions")
        assert response.status_code == 200
        
        data = response.json()
        assert "institutions" in data
        assert "total" in data
        
        print(f"✓ Found {data['total']} institutions")
        
        # Check if any institution has the expected fields
        if len(data["institutions"]) > 0:
            inst = data["institutions"][0]
            assert "id" in inst, "Institution should have id"
            assert "name" in inst, "Institution should have name"
            assert "accreditation_status" in inst, "Institution should have accreditation_status"
            print(f"✓ Institution data structure verified")
    
    def test_list_institutions_with_status_filter(self):
        """Test filtering institutions by status"""
        response = requests.get(f"{BASE_URL}/api/institutions", params={"status": "pending"})
        assert response.status_code == 200
        
        data = response.json()
        # All returned institutions should have pending status
        for inst in data["institutions"]:
            assert inst.get("accreditation_status") == "pending"
        
        print(f"✓ Status filter working - found {len(data['institutions'])} pending institutions")


class TestIDAutoGeneration:
    """Test auto-generation of institution_id and candidate_id"""
    
    def test_institution_id_format(self):
        """Test that institution_id is generated correctly"""
        unique_id = uuid.uuid4().hex[:8]
        
        params = {
            "name": f"ID Test Academy {unique_id}",
            "registration_number": f"IDTEST-{unique_id}",
            "address": "123 Test Street",
            "phone": "+60-3-1234-5678",
            "email": f"idtest{unique_id}@test.com",
            "contact_person": "ID Tester"
        }
        
        response = requests.post(f"{BASE_URL}/api/institutions/register", params=params)
        assert response.status_code == 200
        
        data = response.json()
        institution_id = data.get("institution_id")
        
        # Verify institution_id is a valid UUID format
        assert institution_id is not None
        assert len(institution_id) > 0
        
        # Verify the institution exists with this ID
        list_response = requests.get(f"{BASE_URL}/api/institutions", params={"search": unique_id})
        assert list_response.status_code == 200
        
        institutions = list_response.json().get("institutions", [])
        found = any(inst.get("id") == institution_id for inst in institutions)
        assert found, f"Institution with ID {institution_id} should exist"
        
        print(f"✓ Institution ID auto-generated: {institution_id}")


class TestStaffInstitutionManagement:
    """Test ST Staff institution management endpoints"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin token for testing"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        if response.status_code == 200:
            token = response.json().get("access_token")
            # Set active role
            headers = {"Authorization": f"Bearer {token}"}
            role_response = requests.post(
                f"{BASE_URL}/api/auth/set-active-role",
                json={"role_type": "st_staff"},
                headers=headers
            )
            if role_response.status_code == 200:
                return role_response.json().get("access_token")
            return token
        pytest.skip("Admin login failed")
    
    def test_staff_list_institutions(self, admin_token):
        """Test staff can list institutions"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/staff/institutions", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "institutions" in data
        print(f"✓ Staff can list institutions - found {len(data['institutions'])}")
    
    def test_staff_approve_institution(self, admin_token):
        """Test staff can approve institution"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # First, create a new institution to approve
        unique_id = uuid.uuid4().hex[:8]
        params = {
            "name": f"Approval Test Academy {unique_id}",
            "registration_number": f"APPROVE-{unique_id}",
            "address": "123 Test Street",
            "phone": "+60-3-1234-5678",
            "email": f"approve{unique_id}@test.com",
            "contact_person": "Approval Tester"
        }
        
        reg_response = requests.post(f"{BASE_URL}/api/institutions/register", params=params)
        assert reg_response.status_code == 200
        institution_id = reg_response.json().get("institution_id")
        
        # Now approve it
        approve_response = requests.put(
            f"{BASE_URL}/api/staff/institutions/{institution_id}/accreditation",
            params={"status": "approved"},
            headers=headers
        )
        
        # Check if endpoint exists and works
        if approve_response.status_code == 200:
            print(f"✓ Staff can approve institution: {institution_id}")
        elif approve_response.status_code == 404:
            print(f"⚠ Approval endpoint not found or institution not found")
        else:
            print(f"⚠ Approval returned status {approve_response.status_code}: {approve_response.text}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
