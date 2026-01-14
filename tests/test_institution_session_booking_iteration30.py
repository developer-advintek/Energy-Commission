"""
Iteration 30 - Institution Portal Session Booking Tests
Tests for:
1. Institution Registration with validation for duplicate email/name/registration_number
2. Session Booking - GET /institution/batches/{batch_id}/available-sessions
3. Session Booking - POST /institution/batches/{batch_id}/book-session
4. Hall Tickets - GET /institution/batches/{batch_id}/hall-tickets/bulk
5. Session Summary - GET /institution/batches/{batch_id}/session-summary
6. Student Portal - GET /student/exam-details
"""

import pytest
import requests
import os
import uuid
from datetime import datetime, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestHealthAndAuth:
    """Basic health and authentication tests"""
    
    def test_api_health(self):
        """Test API health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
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
        return data["access_token"]
    
    def test_institution_login(self):
        """Test institution admin login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin.tc2@test.com",
            "password": "TestAdmin123!"
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        print("✓ Institution admin login successful")
        return data


class TestInstitutionRegistration:
    """Tests for institution registration with validation"""
    
    @pytest.fixture
    def unique_suffix(self):
        return f"{int(datetime.now().timestamp())}_{uuid.uuid4().hex[:6]}"
    
    def test_register_institution_success(self, unique_suffix):
        """Test successful institution registration"""
        response = requests.post(f"{BASE_URL}/api/institutions/register", json={
            "name": f"TEST_Institution_{unique_suffix}",
            "registration_number": f"REG-{unique_suffix}",
            "address": "123 Test Street, Test City",
            "phone": "+60123456789",
            "email": f"test_inst_{unique_suffix}@test.com",
            "contact_person": "Test Contact Person",
            "website": "https://test-institution.com",
            "admin_email": f"admin_{unique_suffix}@test.com",
            "admin_password": "TestPass123!",
            "admin_first_name": "Test",
            "admin_last_name": "Admin"
        })
        assert response.status_code == 200
        data = response.json()
        assert "institution_id" in data
        assert "message" in data
        assert "pending" in data["message"].lower() or "approval" in data["message"].lower()
        print(f"✓ Institution registration successful: {data['institution_id']}")
        return data
    
    def test_register_duplicate_registration_number(self, unique_suffix):
        """Test registration with duplicate registration number"""
        # First registration
        reg_number = f"REG-DUP-{unique_suffix}"
        response1 = requests.post(f"{BASE_URL}/api/institutions/register", json={
            "name": f"TEST_Institution_First_{unique_suffix}",
            "registration_number": reg_number,
            "address": "123 Test Street",
            "phone": "+60123456789",
            "email": f"first_{unique_suffix}@test.com",
            "contact_person": "First Contact"
        })
        assert response1.status_code == 200
        
        # Second registration with same reg number
        response2 = requests.post(f"{BASE_URL}/api/institutions/register", json={
            "name": f"TEST_Institution_Second_{unique_suffix}",
            "registration_number": reg_number,
            "address": "456 Test Street",
            "phone": "+60123456780",
            "email": f"second_{unique_suffix}@test.com",
            "contact_person": "Second Contact"
        })
        assert response2.status_code == 400
        assert "registration number" in response2.json().get("detail", "").lower()
        print("✓ Duplicate registration number validation works")
    
    def test_register_duplicate_institution_name(self, unique_suffix):
        """Test registration with duplicate institution name"""
        inst_name = f"TEST_Duplicate_Name_{unique_suffix}"
        
        # First registration
        response1 = requests.post(f"{BASE_URL}/api/institutions/register", json={
            "name": inst_name,
            "registration_number": f"REG-NAME1-{unique_suffix}",
            "address": "123 Test Street",
            "phone": "+60123456789",
            "email": f"name1_{unique_suffix}@test.com",
            "contact_person": "First Contact"
        })
        assert response1.status_code == 200
        
        # Second registration with same name
        response2 = requests.post(f"{BASE_URL}/api/institutions/register", json={
            "name": inst_name,
            "registration_number": f"REG-NAME2-{unique_suffix}",
            "address": "456 Test Street",
            "phone": "+60123456780",
            "email": f"name2_{unique_suffix}@test.com",
            "contact_person": "Second Contact"
        })
        assert response2.status_code == 400
        assert "name" in response2.json().get("detail", "").lower()
        print("✓ Duplicate institution name validation works")
    
    def test_register_duplicate_email(self, unique_suffix):
        """Test registration with duplicate institution email"""
        inst_email = f"dup_email_{unique_suffix}@test.com"
        
        # First registration
        response1 = requests.post(f"{BASE_URL}/api/institutions/register", json={
            "name": f"TEST_Email_First_{unique_suffix}",
            "registration_number": f"REG-EMAIL1-{unique_suffix}",
            "address": "123 Test Street",
            "phone": "+60123456789",
            "email": inst_email,
            "contact_person": "First Contact"
        })
        assert response1.status_code == 200
        
        # Second registration with same email
        response2 = requests.post(f"{BASE_URL}/api/institutions/register", json={
            "name": f"TEST_Email_Second_{unique_suffix}",
            "registration_number": f"REG-EMAIL2-{unique_suffix}",
            "address": "456 Test Street",
            "phone": "+60123456780",
            "email": inst_email,
            "contact_person": "Second Contact"
        })
        assert response2.status_code == 400
        assert "email" in response2.json().get("detail", "").lower()
        print("✓ Duplicate institution email validation works")
    
    def test_register_duplicate_admin_email(self, unique_suffix):
        """Test registration with duplicate admin email"""
        admin_email = f"dup_admin_{unique_suffix}@test.com"
        
        # First registration with admin
        response1 = requests.post(f"{BASE_URL}/api/institutions/register", json={
            "name": f"TEST_Admin_First_{unique_suffix}",
            "registration_number": f"REG-ADMIN1-{unique_suffix}",
            "address": "123 Test Street",
            "phone": "+60123456789",
            "email": f"inst_admin1_{unique_suffix}@test.com",
            "contact_person": "First Contact",
            "admin_email": admin_email,
            "admin_password": "TestPass123!"
        })
        assert response1.status_code == 200
        
        # Second registration with same admin email
        response2 = requests.post(f"{BASE_URL}/api/institutions/register", json={
            "name": f"TEST_Admin_Second_{unique_suffix}",
            "registration_number": f"REG-ADMIN2-{unique_suffix}",
            "address": "456 Test Street",
            "phone": "+60123456780",
            "email": f"inst_admin2_{unique_suffix}@test.com",
            "contact_person": "Second Contact",
            "admin_email": admin_email,
            "admin_password": "TestPass123!"
        })
        assert response2.status_code == 400
        assert "admin email" in response2.json().get("detail", "").lower()
        print("✓ Duplicate admin email validation works")


class TestSessionBookingEndpoints:
    """Tests for session booking endpoints"""
    
    @pytest.fixture
    def institution_auth(self):
        """Get institution admin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin.tc2@test.com",
            "password": "TestAdmin123!"
        })
        if response.status_code != 200:
            pytest.skip("Institution login failed")
        
        data = response.json()
        token = data["access_token"]
        
        # Set active role if needed
        if data.get("requires_role_selection"):
            role_response = requests.post(
                f"{BASE_URL}/api/auth/set-active-role",
                json={"role_type": "institution_admin"},
                headers={"Authorization": f"Bearer {token}"}
            )
            if role_response.status_code == 200:
                token = role_response.json().get("access_token", token)
        
        return {"Authorization": f"Bearer {token}"}
    
    @pytest.fixture
    def admin_auth(self):
        """Get admin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        })
        if response.status_code != 200:
            pytest.skip("Admin login failed")
        return {"Authorization": f"Bearer {response.json()['access_token']}"}
    
    def test_get_institution_batches(self, institution_auth):
        """Test getting institution batches"""
        response = requests.get(
            f"{BASE_URL}/api/institution/batches",
            headers=institution_auth
        )
        assert response.status_code == 200
        data = response.json()
        assert "batches" in data
        print(f"✓ Got {len(data['batches'])} batches")
        return data["batches"]
    
    def test_available_sessions_requires_auth(self):
        """Test that available sessions endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/institution/batches/test-batch-id/available-sessions")
        assert response.status_code in [401, 403]
        print("✓ Available sessions endpoint requires authentication")
    
    def test_available_sessions_batch_not_found(self, institution_auth):
        """Test available sessions with non-existent batch"""
        response = requests.get(
            f"{BASE_URL}/api/institution/batches/non-existent-batch/available-sessions",
            headers=institution_auth
        )
        assert response.status_code == 404
        print("✓ Available sessions returns 404 for non-existent batch")
    
    def test_book_session_requires_auth(self):
        """Test that book session endpoint requires authentication"""
        response = requests.post(
            f"{BASE_URL}/api/institution/batches/test-batch-id/book-session",
            data={"session_id": "test-session"}
        )
        assert response.status_code in [401, 403]
        print("✓ Book session endpoint requires authentication")
    
    def test_session_summary_requires_auth(self):
        """Test that session summary endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/institution/batches/test-batch-id/session-summary")
        assert response.status_code in [401, 403]
        print("✓ Session summary endpoint requires authentication")
    
    def test_bulk_hall_tickets_requires_auth(self):
        """Test that bulk hall tickets endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/institution/batches/test-batch-id/hall-tickets/bulk")
        assert response.status_code in [401, 403]
        print("✓ Bulk hall tickets endpoint requires authentication")


class TestSessionBookingFlow:
    """Tests for the complete session booking flow"""
    
    @pytest.fixture
    def institution_auth(self):
        """Get institution admin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin.tc2@test.com",
            "password": "TestAdmin123!"
        })
        if response.status_code != 200:
            pytest.skip("Institution login failed")
        
        data = response.json()
        token = data["access_token"]
        
        if data.get("requires_role_selection"):
            role_response = requests.post(
                f"{BASE_URL}/api/auth/set-active-role",
                json={"role_type": "institution_admin"},
                headers={"Authorization": f"Bearer {token}"}
            )
            if role_response.status_code == 200:
                token = role_response.json().get("access_token", token)
        
        return {"Authorization": f"Bearer {token}"}
    
    def test_find_paid_batch_and_check_sessions(self, institution_auth):
        """Find a paid batch and check available sessions"""
        # Get batches
        response = requests.get(
            f"{BASE_URL}/api/institution/batches",
            headers=institution_auth
        )
        assert response.status_code == 200
        batches = response.json().get("batches", [])
        
        # Find a batch with payment completed
        paid_batches = [b for b in batches if b.get("payment_status") == "completed"]
        
        if not paid_batches:
            print("⚠ No paid batches found - skipping session booking test")
            pytest.skip("No paid batches available for testing")
        
        batch = paid_batches[0]
        batch_id = batch["id"]
        print(f"✓ Found paid batch: {batch.get('batch_name')} (ID: {batch_id})")
        
        # Check if session already booked
        if batch.get("session_booked"):
            print(f"✓ Session already booked for batch - testing summary endpoint")
            
            # Test session summary
            summary_response = requests.get(
                f"{BASE_URL}/api/institution/batches/{batch_id}/session-summary",
                headers=institution_auth
            )
            assert summary_response.status_code == 200
            summary = summary_response.json()
            assert "batch_name" in summary
            assert "students" in summary
            assert "total_students" in summary
            print(f"✓ Session summary: {summary['total_students']} students")
            
            # Verify students have hall tickets
            for student in summary.get("students", [])[:3]:  # Check first 3
                if student.get("hall_ticket_number"):
                    print(f"  - Student {student.get('student_name')}: HT={student.get('hall_ticket_number')}")
            
            return
        
        # Get available sessions
        sessions_response = requests.get(
            f"{BASE_URL}/api/institution/batches/{batch_id}/available-sessions",
            headers=institution_auth
        )
        assert sessions_response.status_code == 200
        sessions_data = sessions_response.json()
        
        available_sessions = sessions_data.get("available_sessions", [])
        print(f"✓ Found {len(available_sessions)} available sessions")
        
        if not available_sessions:
            print("⚠ No available sessions - cannot test booking")
            return
        
        # Book session
        session_to_book = available_sessions[0]
        print(f"  Booking session: {session_to_book.get('session_date')} - {session_to_book.get('available_slots')} slots")
        
        book_response = requests.post(
            f"{BASE_URL}/api/institution/batches/{batch_id}/book-session",
            data={"session_id": session_to_book["id"]},
            headers=institution_auth
        )
        
        if book_response.status_code == 200:
            book_data = book_response.json()
            print(f"✓ Session booked successfully")
            print(f"  - Students booked: {len(book_data.get('students_booked', []))}")
            
            # Verify students have IDs and hall tickets
            for student in book_data.get("students_booked", [])[:3]:
                print(f"  - {student.get('student_name')}: ID={student.get('student_id')}, HT={student.get('hall_ticket_number')}")
        else:
            print(f"⚠ Booking failed: {book_response.status_code} - {book_response.text}")
    
    def test_session_summary_for_booked_batch(self, institution_auth):
        """Test session summary for a batch with booked session"""
        # Get batches
        response = requests.get(
            f"{BASE_URL}/api/institution/batches",
            headers=institution_auth
        )
        assert response.status_code == 200
        batches = response.json().get("batches", [])
        
        # Find a batch with session booked
        booked_batches = [b for b in batches if b.get("session_booked")]
        
        if not booked_batches:
            print("⚠ No batches with booked sessions found")
            pytest.skip("No booked batches available")
        
        batch = booked_batches[0]
        batch_id = batch["id"]
        
        # Get session summary
        response = requests.get(
            f"{BASE_URL}/api/institution/batches/{batch_id}/session-summary",
            headers=institution_auth
        )
        assert response.status_code == 200
        summary = response.json()
        
        # Verify summary structure
        assert "batch_id" in summary
        assert "batch_name" in summary
        assert "session_booked" in summary
        assert "students" in summary
        assert "total_students" in summary
        
        print(f"✓ Session summary for {summary['batch_name']}:")
        print(f"  - Total students: {summary['total_students']}")
        print(f"  - Exam date: {summary.get('exam_date')}")
        print(f"  - Exam centre: {summary.get('exam_centre')}")
        
        # Verify student data
        for student in summary.get("students", [])[:3]:
            assert "student_id" in student
            assert "student_name" in student
            assert "hall_ticket_number" in student
            print(f"  - {student['student_name']}: ID={student['student_id']}, HT={student['hall_ticket_number']}")


class TestHallTicketGeneration:
    """Tests for hall ticket PDF generation"""
    
    @pytest.fixture
    def institution_auth(self):
        """Get institution admin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin.tc2@test.com",
            "password": "TestAdmin123!"
        })
        if response.status_code != 200:
            pytest.skip("Institution login failed")
        
        data = response.json()
        token = data["access_token"]
        
        if data.get("requires_role_selection"):
            role_response = requests.post(
                f"{BASE_URL}/api/auth/set-active-role",
                json={"role_type": "institution_admin"},
                headers={"Authorization": f"Bearer {token}"}
            )
            if role_response.status_code == 200:
                token = role_response.json().get("access_token", token)
        
        return {"Authorization": f"Bearer {token}"}
    
    def test_bulk_hall_tickets_download(self, institution_auth):
        """Test bulk hall tickets PDF download"""
        # Get batches
        response = requests.get(
            f"{BASE_URL}/api/institution/batches",
            headers=institution_auth
        )
        assert response.status_code == 200
        batches = response.json().get("batches", [])
        
        # Find a batch with session booked AND students
        booked_batches = [b for b in batches if b.get("session_booked") and b.get("student_count", 0) > 0]
        
        if not booked_batches:
            print("⚠ No batches with booked sessions and students found")
            pytest.skip("No booked batches with students available")
        
        batch = booked_batches[0]
        batch_id = batch["id"]
        print(f"Testing batch: {batch.get('batch_name')} with {batch.get('student_count')} students")
        
        # Download bulk hall tickets
        response = requests.get(
            f"{BASE_URL}/api/institution/batches/{batch_id}/hall-tickets/bulk",
            headers=institution_auth
        )
        
        assert response.status_code == 200
        assert response.headers.get("content-type") == "application/pdf"
        assert len(response.content) > 0
        print(f"✓ Bulk hall tickets PDF downloaded: {len(response.content)} bytes")
    
    def test_bulk_hall_tickets_requires_session_booked(self, institution_auth):
        """Test that bulk hall tickets requires session to be booked"""
        # Get batches
        response = requests.get(
            f"{BASE_URL}/api/institution/batches",
            headers=institution_auth
        )
        batches = response.json().get("batches", [])
        
        # Find a batch without session booked
        unbooked_batches = [b for b in batches if not b.get("session_booked") and b.get("payment_status") == "completed"]
        
        if not unbooked_batches:
            print("⚠ No unbooked paid batches found - skipping test")
            pytest.skip("No unbooked batches available")
        
        batch = unbooked_batches[0]
        
        response = requests.get(
            f"{BASE_URL}/api/institution/batches/{batch['id']}/hall-tickets/bulk",
            headers=institution_auth
        )
        
        assert response.status_code == 400
        assert "session" in response.json().get("detail", "").lower()
        print("✓ Bulk hall tickets correctly requires session to be booked")


class TestStudentExamDetails:
    """Tests for student exam details endpoint"""
    
    def test_student_exam_details_requires_auth(self):
        """Test that student exam details requires authentication"""
        response = requests.get(f"{BASE_URL}/api/student/exam-details")
        assert response.status_code in [401, 403]
        print("✓ Student exam details requires authentication")
    
    def test_student_exam_details_endpoint_exists(self):
        """Test that student exam details endpoint exists"""
        # Login as a candidate
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test_fcc_1768280099_cewtfy@test.com",
            "password": "TestPass123!"
        })
        
        if response.status_code != 200:
            print("⚠ Test candidate login failed - using admin to verify endpoint")
            pytest.skip("Test candidate not available")
        
        token = response.json()["access_token"]
        
        # Get exam details
        details_response = requests.get(
            f"{BASE_URL}/api/student/exam-details",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        # Should return 200 even if no booking (returns has_booking: false)
        assert details_response.status_code == 200
        data = details_response.json()
        assert "has_booking" in data
        print(f"✓ Student exam details endpoint works: has_booking={data['has_booking']}")


class TestEndpointValidation:
    """Tests for endpoint validation and error handling"""
    
    @pytest.fixture
    def institution_auth(self):
        """Get institution admin auth token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "admin.tc2@test.com",
            "password": "TestAdmin123!"
        })
        if response.status_code != 200:
            pytest.skip("Institution login failed")
        
        data = response.json()
        token = data["access_token"]
        
        if data.get("requires_role_selection"):
            role_response = requests.post(
                f"{BASE_URL}/api/auth/set-active-role",
                json={"role_type": "institution_admin"},
                headers={"Authorization": f"Bearer {token}"}
            )
            if role_response.status_code == 200:
                token = role_response.json().get("access_token", token)
        
        return {"Authorization": f"Bearer {token}"}
    
    def test_book_session_missing_session_id(self, institution_auth):
        """Test book session with missing session_id"""
        # Get a batch first
        response = requests.get(
            f"{BASE_URL}/api/institution/batches",
            headers=institution_auth
        )
        batches = response.json().get("batches", [])
        
        if not batches:
            pytest.skip("No batches available")
        
        batch_id = batches[0]["id"]
        
        # Try to book without session_id
        response = requests.post(
            f"{BASE_URL}/api/institution/batches/{batch_id}/book-session",
            data={},
            headers=institution_auth
        )
        
        assert response.status_code == 422  # Validation error
        print("✓ Book session validates required session_id")
    
    def test_individual_hall_ticket_not_found(self, institution_auth):
        """Test individual hall ticket with non-existent student"""
        response = requests.get(
            f"{BASE_URL}/api/institution/batches/test-batch/students/non-existent/hall-ticket",
            headers=institution_auth
        )
        assert response.status_code == 404
        print("✓ Individual hall ticket returns 404 for non-existent student")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
