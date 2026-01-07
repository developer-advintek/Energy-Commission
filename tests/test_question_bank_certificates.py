"""
Test Suite for Question Bank and Certificates Features
- Question Bank CRUD operations (Staff)
- Question CRUD operations (Staff)
- Certificates listing and download (Candidate)
"""
import pytest
import requests
import os
import uuid
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://energycert-system.preview.emergentagent.com').rstrip('/')

# Test data
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"


class TestQuestionBankFeatures:
    """Test Question Bank CRUD operations for Staff"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin and set active role
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert login_response.status_code == 200, f"Admin login failed: {login_response.text}"
        
        token = login_response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        
        # Set active role to super_admin (which has st_staff permissions)
        role_response = self.session.post(f"{BASE_URL}/api/auth/set-active-role", json={
            "role_type": "super_admin"
        })
        if role_response.status_code == 200:
            new_token = role_response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {new_token}"})
        
        yield
        self.session.close()
    
    def test_list_question_banks(self):
        """Test listing question banks"""
        response = self.session.get(f"{BASE_URL}/api/staff/question-banks")
        assert response.status_code == 200, f"Failed to list question banks: {response.text}"
        
        data = response.json()
        assert "question_banks" in data
        print(f"✓ Listed {len(data['question_banks'])} question banks")
    
    def test_create_question_bank(self):
        """Test creating a new question bank"""
        # First get exam types
        exam_types_response = self.session.get(f"{BASE_URL}/api/exam-types?active_only=false")
        assert exam_types_response.status_code == 200
        exam_types = exam_types_response.json().get("exam_types", [])
        
        if not exam_types:
            pytest.skip("No exam types available to create question bank")
        
        exam_type_id = exam_types[0]["id"]
        
        # Create question bank
        bank_data = {
            "name": f"TEST_Bank_{uuid.uuid4().hex[:8]}",
            "exam_type_id": exam_type_id,
            "version": "1.0"
        }
        
        response = self.session.post(f"{BASE_URL}/api/staff/question-banks", json=bank_data)
        assert response.status_code == 200, f"Failed to create question bank: {response.text}"
        
        data = response.json()
        assert "id" in data
        assert "message" in data
        print(f"✓ Created question bank: {data['id']}")
        
        # Store for cleanup
        self.created_bank_id = data["id"]
        return data["id"]
    
    def test_get_question_bank_details(self):
        """Test getting question bank details"""
        # First create a bank
        bank_id = self.test_create_question_bank()
        
        response = self.session.get(f"{BASE_URL}/api/staff/question-banks/{bank_id}")
        assert response.status_code == 200, f"Failed to get bank details: {response.text}"
        
        data = response.json()
        assert "bank" in data
        assert "questions" in data
        assert "stats" in data
        
        # Verify stats structure
        stats = data["stats"]
        assert "total" in stats
        assert "easy" in stats
        assert "medium" in stats
        assert "hard" in stats
        assert "active" in stats
        print(f"✓ Got bank details with stats: {stats}")
    
    def test_update_question_bank_status(self):
        """Test updating question bank status"""
        # First create a bank
        bank_id = self.test_create_question_bank()
        
        # Update status to approved
        response = self.session.put(f"{BASE_URL}/api/staff/question-banks/{bank_id}/status?status=approved")
        assert response.status_code == 200, f"Failed to update status: {response.text}"
        print("✓ Updated bank status to approved")
        
        # Update status to active
        response = self.session.put(f"{BASE_URL}/api/staff/question-banks/{bank_id}/status?status=active")
        assert response.status_code == 200, f"Failed to update status: {response.text}"
        print("✓ Updated bank status to active")
        
        # Verify status change
        details_response = self.session.get(f"{BASE_URL}/api/staff/question-banks/{bank_id}")
        assert details_response.status_code == 200
        bank = details_response.json()["bank"]
        assert bank["status"] == "active"
        assert bank["is_active"] == True
        print("✓ Verified bank status is active")
    
    def test_invalid_status_update(self):
        """Test that invalid status is rejected"""
        bank_id = self.test_create_question_bank()
        
        response = self.session.put(f"{BASE_URL}/api/staff/question-banks/{bank_id}/status?status=invalid_status")
        assert response.status_code == 400, f"Expected 400 for invalid status, got {response.status_code}"
        print("✓ Invalid status correctly rejected")


class TestQuestionCRUD:
    """Test Question CRUD operations"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login as admin
        login_response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert login_response.status_code == 200
        
        token = login_response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        
        # Set active role
        role_response = self.session.post(f"{BASE_URL}/api/auth/set-active-role", json={
            "role_type": "super_admin"
        })
        if role_response.status_code == 200:
            new_token = role_response.json().get("access_token")
            self.session.headers.update({"Authorization": f"Bearer {new_token}"})
        
        yield
        self.session.close()
    
    def _create_test_bank(self):
        """Helper to create a test question bank"""
        exam_types_response = self.session.get(f"{BASE_URL}/api/exam-types?active_only=false")
        exam_types = exam_types_response.json().get("exam_types", [])
        
        if not exam_types:
            pytest.skip("No exam types available")
        
        bank_data = {
            "name": f"TEST_QuestionBank_{uuid.uuid4().hex[:8]}",
            "exam_type_id": exam_types[0]["id"],
            "version": "1.0"
        }
        
        response = self.session.post(f"{BASE_URL}/api/staff/question-banks", json=bank_data)
        assert response.status_code == 200
        return response.json()["id"]
    
    def test_create_question(self):
        """Test creating a question in a bank"""
        bank_id = self._create_test_bank()
        
        question_data = {
            "question_text": "What is the primary safety concern when handling gas equipment?",
            "question_type": "mcq",
            "options": [
                {"id": "A", "text": "Cost efficiency", "is_correct": False},
                {"id": "B", "text": "Leak prevention", "is_correct": True},
                {"id": "C", "text": "Aesthetic appearance", "is_correct": False},
                {"id": "D", "text": "Brand selection", "is_correct": False}
            ],
            "correct_answer": "B",
            "difficulty": "easy",
            "category": "Safety",
            "marks": 1
        }
        
        response = self.session.post(f"{BASE_URL}/api/staff/question-banks/{bank_id}/questions", json=question_data)
        assert response.status_code == 200, f"Failed to create question: {response.text}"
        
        data = response.json()
        assert "id" in data
        print(f"✓ Created question: {data['id']}")
        return bank_id, data["id"]
    
    def test_update_question(self):
        """Test updating a question"""
        bank_id, question_id = self.test_create_question()
        
        update_data = {
            "question_text": "UPDATED: What is the primary safety concern when handling gas equipment?",
            "question_type": "mcq",
            "options": [
                {"id": "A", "text": "Cost efficiency", "is_correct": False},
                {"id": "B", "text": "Leak prevention and detection", "is_correct": True},
                {"id": "C", "text": "Aesthetic appearance", "is_correct": False},
                {"id": "D", "text": "Brand selection", "is_correct": False}
            ],
            "correct_answer": "B",
            "difficulty": "medium",
            "category": "Safety",
            "marks": 2
        }
        
        response = self.session.put(f"{BASE_URL}/api/staff/questions/{question_id}", json=update_data)
        assert response.status_code == 200, f"Failed to update question: {response.text}"
        print("✓ Updated question successfully")
        
        # Verify update
        bank_response = self.session.get(f"{BASE_URL}/api/staff/question-banks/{bank_id}")
        questions = bank_response.json()["questions"]
        updated_q = next((q for q in questions if q["id"] == question_id), None)
        assert updated_q is not None
        assert "UPDATED" in updated_q["question_text"]
        assert updated_q["difficulty"] == "medium"
        assert updated_q["marks"] == 2
        print("✓ Verified question update persisted")
    
    def test_toggle_question(self):
        """Test toggling question active status"""
        bank_id, question_id = self.test_create_question()
        
        # Toggle off
        response = self.session.put(f"{BASE_URL}/api/staff/questions/{question_id}/toggle")
        assert response.status_code == 200, f"Failed to toggle question: {response.text}"
        
        data = response.json()
        assert "is_active" in data
        print(f"✓ Toggled question, is_active: {data['is_active']}")
        
        # Toggle back on
        response = self.session.put(f"{BASE_URL}/api/staff/questions/{question_id}/toggle")
        assert response.status_code == 200
        print("✓ Toggled question back")
    
    def test_delete_question(self):
        """Test deleting a question"""
        bank_id, question_id = self.test_create_question()
        
        response = self.session.delete(f"{BASE_URL}/api/staff/questions/{question_id}")
        assert response.status_code == 200, f"Failed to delete question: {response.text}"
        print("✓ Deleted question")
        
        # Verify deletion
        bank_response = self.session.get(f"{BASE_URL}/api/staff/question-banks/{bank_id}")
        questions = bank_response.json()["questions"]
        deleted_q = next((q for q in questions if q["id"] == question_id), None)
        assert deleted_q is None
        print("✓ Verified question deleted from bank")
    
    def test_question_count_updates(self):
        """Test that question count updates correctly"""
        bank_id = self._create_test_bank()
        
        # Check initial count
        response = self.session.get(f"{BASE_URL}/api/staff/question-banks/{bank_id}")
        initial_count = response.json()["bank"]["question_count"]
        assert initial_count == 0
        
        # Add a question
        question_data = {
            "question_text": "Test question for count",
            "question_type": "mcq",
            "options": [
                {"id": "A", "text": "Option A", "is_correct": True},
                {"id": "B", "text": "Option B", "is_correct": False}
            ],
            "correct_answer": "A",
            "difficulty": "easy",
            "marks": 1
        }
        
        create_response = self.session.post(f"{BASE_URL}/api/staff/question-banks/{bank_id}/questions", json=question_data)
        assert create_response.status_code == 200
        question_id = create_response.json()["id"]
        
        # Check count increased
        response = self.session.get(f"{BASE_URL}/api/staff/question-banks/{bank_id}")
        new_count = response.json()["bank"]["question_count"]
        assert new_count == 1
        print("✓ Question count increased to 1")
        
        # Delete question
        self.session.delete(f"{BASE_URL}/api/staff/questions/{question_id}")
        
        # Check count decreased
        response = self.session.get(f"{BASE_URL}/api/staff/question-banks/{bank_id}")
        final_count = response.json()["bank"]["question_count"]
        assert final_count == 0
        print("✓ Question count decreased to 0 after deletion")


class TestCertificatesFeatures:
    """Test Certificates features for Candidates"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        yield
        self.session.close()
    
    def _register_candidate(self):
        """Helper to register a new candidate"""
        unique_id = uuid.uuid4().hex[:8]
        candidate_data = {
            "email": f"test_cert_{unique_id}@example.com",
            "password": "TestPass123!",
            "first_name": "Test",
            "last_name": "Candidate",
            "phone": "+60123456789"
        }
        
        response = self.session.post(f"{BASE_URL}/api/auth/register", json=candidate_data)
        assert response.status_code == 200, f"Registration failed: {response.text}"
        
        token = response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {token}"})
        return response.json()
    
    def test_list_certificates_empty(self):
        """Test listing certificates for new candidate (should be empty)"""
        self._register_candidate()
        
        response = self.session.get(f"{BASE_URL}/api/candidate/certificates")
        assert response.status_code == 200, f"Failed to list certificates: {response.text}"
        
        data = response.json()
        assert "certificates" in data
        assert isinstance(data["certificates"], list)
        print(f"✓ Listed certificates (count: {len(data['certificates'])})")
    
    def test_certificates_endpoint_requires_auth(self):
        """Test that certificates endpoint requires authentication"""
        # Don't set auth header
        session = requests.Session()
        response = session.get(f"{BASE_URL}/api/candidate/certificates")
        # Endpoint returns 401 or 403 for unauthenticated requests
        assert response.status_code in [401, 403], f"Expected 401 or 403, got {response.status_code}"
        print("✓ Certificates endpoint correctly requires authentication")
    
    def test_certificate_pdf_download_not_found(self):
        """Test PDF download for non-existent certificate"""
        self._register_candidate()
        
        fake_cert_id = str(uuid.uuid4())
        response = self.session.get(f"{BASE_URL}/api/candidate/certificates/{fake_cert_id}/pdf")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ PDF download correctly returns 404 for non-existent certificate")


class TestPublicCertificateVerification:
    """Test public certificate verification endpoint"""
    
    def test_verify_invalid_certificate(self):
        """Test verification of non-existent certificate"""
        response = requests.get(f"{BASE_URL}/api/verify/certificate/INVALID-CERT-123")
        assert response.status_code == 200  # Returns 200 with valid=false
        
        data = response.json()
        assert data["valid"] == False
        assert "message" in data
        print("✓ Invalid certificate verification returns valid=false")
    
    def test_verify_endpoint_no_auth_required(self):
        """Test that verification endpoint doesn't require auth"""
        response = requests.get(f"{BASE_URL}/api/verify/certificate/TEST-CERT")
        # Should not return 401
        assert response.status_code != 401
        print("✓ Verification endpoint is public (no auth required)")


class TestRBACForQuestionBank:
    """Test RBAC for Question Bank endpoints"""
    
    def test_candidate_cannot_access_question_banks(self):
        """Test that candidates cannot access question bank endpoints"""
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json"})
        
        # Register as candidate
        unique_id = uuid.uuid4().hex[:8]
        reg_response = session.post(f"{BASE_URL}/api/auth/register", json={
            "email": f"test_rbac_{unique_id}@example.com",
            "password": "TestPass123!",
            "first_name": "Test",
            "last_name": "RBAC"
        })
        assert reg_response.status_code == 200
        
        token = reg_response.json().get("access_token")
        session.headers.update({"Authorization": f"Bearer {token}"})
        
        # Try to access question banks
        response = session.get(f"{BASE_URL}/api/staff/question-banks")
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ Candidate correctly blocked from question banks (403)")
        
        session.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
