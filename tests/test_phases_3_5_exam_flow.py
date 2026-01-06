"""
Phases 3-5 End-to-End Exam Flow Tests for ST Energy Commission System

Phase 3: Application Submission & Staff Review
- Application submission creates notification for ST Staff only
- Staff can view and review applications via /staff/applications/:id
- Approve action changes status to payment_pending
- Amendment action adds amendment_notes and changes status

Phase 4: Payment Flow
- Payment only allowed when status is payment_pending
- After payment, status changes to payment_completed

Phase 5: Exam Booking
- Booking only allowed after payment_completed
- Booking generates docket number
- Session capacity decrements after booking
- Duplicate booking is prevented
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"


def get_admin_token():
    """Get admin token with active_role set to super_admin"""
    login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    })
    assert login_response.status_code == 200, f"Admin login failed: {login_response.text}"
    token = login_response.json()["access_token"]
    
    set_role_response = requests.post(
        f"{BASE_URL}/api/auth/set-active-role",
        json={"role_type": "super_admin"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert set_role_response.status_code == 200, f"Set role failed: {set_role_response.text}"
    return set_role_response.json()["access_token"]


def register_candidate(email_prefix="test_flow"):
    """Register a new candidate and return token with active_role"""
    timestamp = int(time.time())
    email = f"{email_prefix}_{timestamp}@test.com"
    
    register_response = requests.post(f"{BASE_URL}/api/auth/register", json={
        "email": email,
        "password": "TestPass123!",
        "first_name": "Test",
        "last_name": "Candidate"
    })
    
    if register_response.status_code != 200:
        return None, None, email
    
    token = register_response.json()["access_token"]
    user_id = register_response.json()["user"]["id"]
    
    # Set active role to candidate
    set_role_response = requests.post(
        f"{BASE_URL}/api/auth/set-active-role",
        json={"role_type": "candidate"},
        headers={"Authorization": f"Bearer {token}"}
    )
    
    if set_role_response.status_code == 200:
        return set_role_response.json()["access_token"], user_id, email
    return token, user_id, email


def get_or_create_exam_type(admin_token):
    """Get existing exam type or create one"""
    # First try to get existing exam types
    response = requests.get(f"{BASE_URL}/api/exam-types")
    if response.status_code == 200:
        exam_types = response.json().get("exam_types", [])
        if exam_types:
            return exam_types[0]["id"]
    
    # Create a new exam type
    response = requests.post(
        f"{BASE_URL}/api/admin/exam-types",
        json={
            "name": "Test Competency Exam",
            "competency_class": "G1",
            "description": "Test exam for automated testing",
            "duration_minutes": 120,
            "passing_score": 60,
            "eligibility_requirements": "None"
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    
    if response.status_code == 200:
        return response.json()["id"]
    return None


def get_or_create_exam_session(admin_token, exam_type_id):
    """Get existing exam session or create one"""
    # First try to get existing sessions
    response = requests.get(f"{BASE_URL}/api/exam-sessions?exam_type_id={exam_type_id}")
    if response.status_code == 200:
        sessions = response.json().get("sessions", [])
        for session in sessions:
            if session.get("status") == "open" and session.get("booked_count", 0) < session.get("capacity", 0):
                return session["id"], session.get("capacity", 0), session.get("booked_count", 0)
    
    # Create a new exam session
    response = requests.post(
        f"{BASE_URL}/api/admin/exam-sessions",
        json={
            "exam_type_id": exam_type_id,
            "session_date": "2026-02-15",
            "start_time": "09:00",
            "end_time": "12:00",
            "venue": "Test Center A",
            "capacity": 50
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    
    if response.status_code == 200:
        return response.json()["id"], 50, 0
    return None, 0, 0


class TestPhase3ApplicationSubmission:
    """Phase 3: Application Submission Tests"""
    
    def test_candidate_can_create_application(self):
        """Test that candidate can submit an application"""
        admin_token = get_admin_token()
        exam_type_id = get_or_create_exam_type(admin_token)
        assert exam_type_id, "Failed to get/create exam type"
        
        candidate_token, user_id, email = register_candidate("test_app_submit")
        assert candidate_token, "Failed to register candidate"
        
        # Create application
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications",
            json={
                "exam_type_id": exam_type_id,
                "applicant_details": {
                    "full_name": "Test Candidate",
                    "ic_number": "901234567890",
                    "address": "123 Test Street"
                },
                "employer_details": {
                    "company_name": "Test Company",
                    "company_address": "456 Company Road"
                },
                "experience_details": [
                    {"years": 3, "description": "Electrical work experience"}
                ]
            },
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        assert response.status_code == 200, f"Application creation failed: {response.text}"
        data = response.json()
        assert "id" in data, "Response should contain application id"
        assert "application_number" in data, "Response should contain application_number"
        print(f"✓ Application created: {data['application_number']}")
        
        return data["id"], candidate_token, user_id
    
    def test_application_creates_notification_for_candidate(self):
        """Test that application submission creates notification for candidate"""
        admin_token = get_admin_token()
        exam_type_id = get_or_create_exam_type(admin_token)
        
        candidate_token, user_id, email = register_candidate("test_notif")
        assert candidate_token, "Failed to register candidate"
        
        # Create application
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications",
            json={
                "exam_type_id": exam_type_id,
                "applicant_details": {"full_name": "Notif Test"},
                "employer_details": {"company_name": "Test Co"},
                "experience_details": []
            },
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert response.status_code == 200
        
        # Check notifications for candidate
        notif_response = requests.get(
            f"{BASE_URL}/api/notifications",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        assert notif_response.status_code == 200, f"Failed to get notifications: {notif_response.text}"
        notifications = notif_response.json().get("notifications", [])
        
        # Find application submitted notification
        app_notif = None
        for n in notifications:
            if "submitted" in n.get("subject", "").lower() or "submitted" in n.get("message", "").lower():
                app_notif = n
                break
        
        assert app_notif, "Application submission notification not found for candidate"
        print(f"✓ Notification created for candidate: {app_notif['subject']}")


class TestPhase3StaffReview:
    """Phase 3: Staff Review Tests"""
    
    @pytest.fixture
    def setup_application(self):
        """Setup: Create a candidate and application for review"""
        admin_token = get_admin_token()
        exam_type_id = get_or_create_exam_type(admin_token)
        
        candidate_token, user_id, email = register_candidate("test_review")
        assert candidate_token, "Failed to register candidate"
        
        # Create application
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications",
            json={
                "exam_type_id": exam_type_id,
                "applicant_details": {"full_name": "Review Test"},
                "employer_details": {"company_name": "Test Co"},
                "experience_details": []
            },
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert response.status_code == 200
        application_id = response.json()["id"]
        
        return {
            "admin_token": admin_token,
            "candidate_token": candidate_token,
            "application_id": application_id,
            "user_id": user_id
        }
    
    def test_staff_can_view_applications_list(self, setup_application):
        """Test that staff can view list of applications"""
        admin_token = setup_application["admin_token"]
        
        response = requests.get(
            f"{BASE_URL}/api/staff/applications",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200, f"Failed to get applications: {response.text}"
        data = response.json()
        assert "applications" in data, "Response should contain 'applications' key"
        print(f"✓ Staff can view applications list ({data.get('total', len(data['applications']))} total)")
    
    def test_staff_can_view_single_application(self, setup_application):
        """Test that staff can view a single application via /staff/applications/:id"""
        admin_token = setup_application["admin_token"]
        application_id = setup_application["application_id"]
        
        response = requests.get(
            f"{BASE_URL}/api/staff/applications/{application_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200, f"Failed to get application: {response.text}"
        data = response.json()
        assert data.get("id") == application_id, "Application ID mismatch"
        assert "candidate" in data, "Response should contain candidate info"
        assert "exam_type" in data, "Response should contain exam_type info"
        print(f"✓ Staff can view single application: {application_id}")
    
    def test_approve_action_changes_status_to_payment_pending(self, setup_application):
        """Test that approve action changes status to payment_pending"""
        admin_token = setup_application["admin_token"]
        application_id = setup_application["application_id"]
        
        # Approve the application
        response = requests.put(
            f"{BASE_URL}/api/staff/applications/{application_id}/review",
            json={
                "status": "approved",
                "review_notes": "Application approved for testing"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200, f"Review failed: {response.text}"
        
        # Verify status changed to payment_pending
        get_response = requests.get(
            f"{BASE_URL}/api/staff/applications/{application_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert get_response.status_code == 200
        data = get_response.json()
        assert data.get("status") == "payment_pending", f"Expected status 'payment_pending', got '{data.get('status')}'"
        print(f"✓ Approve action changed status to payment_pending")
    
    def test_amendment_action_adds_notes_and_changes_status(self):
        """Test that amendment action adds amendment_notes and changes status"""
        admin_token = get_admin_token()
        exam_type_id = get_or_create_exam_type(admin_token)
        
        candidate_token, user_id, email = register_candidate("test_amend")
        assert candidate_token, "Failed to register candidate"
        
        # Create application
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications",
            json={
                "exam_type_id": exam_type_id,
                "applicant_details": {"full_name": "Amendment Test"},
                "employer_details": {"company_name": "Test Co"},
                "experience_details": []
            },
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert response.status_code == 200
        application_id = response.json()["id"]
        
        # Request amendment
        amendment_notes = "Please provide additional experience documentation"
        response = requests.put(
            f"{BASE_URL}/api/staff/applications/{application_id}/review",
            json={
                "status": "amendment_required",
                "review_notes": "Documents incomplete",
                "amendment_notes": amendment_notes
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200, f"Amendment review failed: {response.text}"
        
        # Verify status and amendment_notes
        get_response = requests.get(
            f"{BASE_URL}/api/staff/applications/{application_id}",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert get_response.status_code == 200
        data = get_response.json()
        assert data.get("status") == "amendment_required", f"Expected status 'amendment_required', got '{data.get('status')}'"
        assert data.get("amendment_notes") == amendment_notes, "Amendment notes not saved"
        print(f"✓ Amendment action added notes and changed status to amendment_required")


class TestPhase4Payment:
    """Phase 4: Payment Flow Tests"""
    
    def test_payment_only_allowed_when_status_is_payment_pending(self):
        """Test that payment is only allowed when status is payment_pending"""
        admin_token = get_admin_token()
        exam_type_id = get_or_create_exam_type(admin_token)
        
        candidate_token, user_id, email = register_candidate("test_pay_status")
        assert candidate_token, "Failed to register candidate"
        
        # Create application (status will be 'submitted')
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications",
            json={
                "exam_type_id": exam_type_id,
                "applicant_details": {"full_name": "Payment Status Test"},
                "employer_details": {"company_name": "Test Co"},
                "experience_details": []
            },
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert response.status_code == 200
        application_id = response.json()["id"]
        
        # Try to pay before approval (should fail)
        pay_response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{application_id}/pay",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        assert pay_response.status_code == 400, f"Payment should fail for non-payment_pending status, got {pay_response.status_code}"
        assert "not pending payment" in pay_response.text.lower() or "payment_pending" in pay_response.text.lower(), f"Error message should mention payment status: {pay_response.text}"
        print(f"✓ Payment correctly blocked when status is not payment_pending")
    
    def test_payment_changes_status_to_payment_completed(self):
        """Test that after payment, status changes to payment_completed"""
        admin_token = get_admin_token()
        exam_type_id = get_or_create_exam_type(admin_token)
        
        candidate_token, user_id, email = register_candidate("test_pay_complete")
        assert candidate_token, "Failed to register candidate"
        
        # Create application
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications",
            json={
                "exam_type_id": exam_type_id,
                "applicant_details": {"full_name": "Payment Complete Test"},
                "employer_details": {"company_name": "Test Co"},
                "experience_details": []
            },
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert response.status_code == 200
        application_id = response.json()["id"]
        
        # Approve the application
        approve_response = requests.put(
            f"{BASE_URL}/api/staff/applications/{application_id}/review",
            json={"status": "approved", "review_notes": "Approved for payment test"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert approve_response.status_code == 200
        
        # Process payment
        pay_response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{application_id}/pay",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        assert pay_response.status_code == 200, f"Payment failed: {pay_response.text}"
        pay_data = pay_response.json()
        assert "payment_reference" in pay_data, "Response should contain payment_reference"
        print(f"✓ Payment processed: {pay_data['payment_reference']}")
        
        # Verify status changed to payment_completed
        get_response = requests.get(
            f"{BASE_URL}/api/candidate/applications/{application_id}",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        assert get_response.status_code == 200
        data = get_response.json()
        assert data.get("status") == "payment_completed", f"Expected status 'payment_completed', got '{data.get('status')}'"
        assert data.get("payment_status") == "completed", f"Expected payment_status 'completed', got '{data.get('payment_status')}'"
        print(f"✓ Status changed to payment_completed after payment")
        
        return application_id, candidate_token


class TestPhase5ExamBooking:
    """Phase 5: Exam Booking Tests"""
    
    def setup_paid_application(self):
        """Helper to create a paid application ready for booking"""
        admin_token = get_admin_token()
        exam_type_id = get_or_create_exam_type(admin_token)
        session_id, capacity, booked_count = get_or_create_exam_session(admin_token, exam_type_id)
        
        candidate_token, user_id, email = register_candidate("test_booking")
        assert candidate_token, "Failed to register candidate"
        
        # Create application
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications",
            json={
                "exam_type_id": exam_type_id,
                "applicant_details": {"full_name": "Booking Test"},
                "employer_details": {"company_name": "Test Co"},
                "experience_details": []
            },
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert response.status_code == 200
        application_id = response.json()["id"]
        
        # Approve
        requests.put(
            f"{BASE_URL}/api/staff/applications/{application_id}/review",
            json={"status": "approved", "review_notes": "Approved"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        # Pay
        requests.post(
            f"{BASE_URL}/api/candidate/applications/{application_id}/pay",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        return {
            "admin_token": admin_token,
            "candidate_token": candidate_token,
            "application_id": application_id,
            "session_id": session_id,
            "exam_type_id": exam_type_id,
            "initial_booked_count": booked_count
        }
    
    def test_booking_only_allowed_after_payment_completed(self):
        """Test that booking is only allowed after payment_completed"""
        admin_token = get_admin_token()
        exam_type_id = get_or_create_exam_type(admin_token)
        session_id, _, _ = get_or_create_exam_session(admin_token, exam_type_id)
        
        candidate_token, user_id, email = register_candidate("test_book_status")
        assert candidate_token, "Failed to register candidate"
        
        # Create application (not paid)
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications",
            json={
                "exam_type_id": exam_type_id,
                "applicant_details": {"full_name": "Booking Status Test"},
                "employer_details": {"company_name": "Test Co"},
                "experience_details": []
            },
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert response.status_code == 200
        application_id = response.json()["id"]
        
        # Try to book without payment (should fail)
        book_response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{application_id}/book",
            json={"session_id": session_id},
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        assert book_response.status_code == 400, f"Booking should fail without payment, got {book_response.status_code}"
        print(f"✓ Booking correctly blocked when payment not completed")
    
    def test_booking_generates_docket_number(self):
        """Test that booking generates a docket number"""
        setup = self.setup_paid_application()
        
        # Book the session
        book_response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{setup['application_id']}/book",
            json={"session_id": setup["session_id"]},
            headers={"Authorization": f"Bearer {setup['candidate_token']}"}
        )
        
        assert book_response.status_code == 200, f"Booking failed: {book_response.text}"
        data = book_response.json()
        
        assert "docket_number" in data, "Response should contain docket_number"
        assert data["docket_number"].startswith("DOCK-"), f"Docket number should start with 'DOCK-', got {data['docket_number']}"
        print(f"✓ Booking generated docket number: {data['docket_number']}")
        
        return setup, data["docket_number"]
    
    def test_session_capacity_decrements_after_booking(self):
        """Test that session capacity decrements after booking"""
        admin_token = get_admin_token()
        exam_type_id = get_or_create_exam_type(admin_token)
        
        # Create a fresh session to track capacity
        session_response = requests.post(
            f"{BASE_URL}/api/admin/exam-sessions",
            json={
                "exam_type_id": exam_type_id,
                "session_date": "2026-03-15",
                "start_time": "09:00",
                "end_time": "12:00",
                "venue": "Capacity Test Center",
                "capacity": 10
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert session_response.status_code == 200
        session_id = session_response.json()["id"]
        
        # Get initial booked count
        sessions_response = requests.get(f"{BASE_URL}/api/exam-sessions?status=open")
        initial_booked = 0
        for s in sessions_response.json().get("sessions", []):
            if s["id"] == session_id:
                initial_booked = s.get("booked_count", 0)
                break
        
        # Create and pay for application
        candidate_token, user_id, email = register_candidate("test_capacity")
        assert candidate_token, "Failed to register candidate"
        
        app_response = requests.post(
            f"{BASE_URL}/api/candidate/applications",
            json={
                "exam_type_id": exam_type_id,
                "applicant_details": {"full_name": "Capacity Test"},
                "employer_details": {"company_name": "Test Co"},
                "experience_details": []
            },
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert app_response.status_code == 200
        application_id = app_response.json()["id"]
        
        # Approve and pay
        requests.put(
            f"{BASE_URL}/api/staff/applications/{application_id}/review",
            json={"status": "approved"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        requests.post(
            f"{BASE_URL}/api/candidate/applications/{application_id}/pay",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        # Book
        book_response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{application_id}/book",
            json={"session_id": session_id},
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert book_response.status_code == 200
        
        # Check booked count increased
        sessions_response = requests.get(f"{BASE_URL}/api/exam-sessions?status=open")
        new_booked = 0
        for s in sessions_response.json().get("sessions", []):
            if s["id"] == session_id:
                new_booked = s.get("booked_count", 0)
                break
        
        assert new_booked == initial_booked + 1, f"Expected booked_count to increase from {initial_booked} to {initial_booked + 1}, got {new_booked}"
        print(f"✓ Session capacity decremented: booked_count {initial_booked} -> {new_booked}")
    
    def test_duplicate_booking_is_prevented(self):
        """Test that duplicate booking is prevented"""
        setup = self.setup_paid_application()
        
        # First booking
        book_response1 = requests.post(
            f"{BASE_URL}/api/candidate/applications/{setup['application_id']}/book",
            json={"session_id": setup["session_id"]},
            headers={"Authorization": f"Bearer {setup['candidate_token']}"}
        )
        assert book_response1.status_code == 200, f"First booking failed: {book_response1.text}"
        
        # Try duplicate booking
        book_response2 = requests.post(
            f"{BASE_URL}/api/candidate/applications/{setup['application_id']}/book",
            json={"session_id": setup["session_id"]},
            headers={"Authorization": f"Bearer {setup['candidate_token']}"}
        )
        
        assert book_response2.status_code == 400, f"Duplicate booking should fail, got {book_response2.status_code}"
        assert "already" in book_response2.text.lower(), f"Error should mention 'already': {book_response2.text}"
        print(f"✓ Duplicate booking correctly prevented")


class TestRBACForStaffEndpoints:
    """Test RBAC enforcement for staff review endpoints"""
    
    def test_candidate_cannot_access_staff_applications_detail(self):
        """Test that candidate cannot access /staff/applications/:id"""
        admin_token = get_admin_token()
        exam_type_id = get_or_create_exam_type(admin_token)
        
        candidate_token, user_id, email = register_candidate("test_rbac_staff")
        assert candidate_token, "Failed to register candidate"
        
        # Create application
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications",
            json={
                "exam_type_id": exam_type_id,
                "applicant_details": {"full_name": "RBAC Test"},
                "employer_details": {"company_name": "Test Co"},
                "experience_details": []
            },
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert response.status_code == 200
        application_id = response.json()["id"]
        
        # Try to access staff endpoint as candidate
        staff_response = requests.get(
            f"{BASE_URL}/api/staff/applications/{application_id}",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        assert staff_response.status_code == 403, f"Candidate should not access staff endpoint, got {staff_response.status_code}"
        print(f"✓ Candidate correctly blocked from /staff/applications/:id")
    
    def test_candidate_cannot_review_applications(self):
        """Test that candidate cannot review applications"""
        admin_token = get_admin_token()
        exam_type_id = get_or_create_exam_type(admin_token)
        
        candidate_token, user_id, email = register_candidate("test_rbac_review")
        assert candidate_token, "Failed to register candidate"
        
        # Create application
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications",
            json={
                "exam_type_id": exam_type_id,
                "applicant_details": {"full_name": "RBAC Review Test"},
                "employer_details": {"company_name": "Test Co"},
                "experience_details": []
            },
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert response.status_code == 200
        application_id = response.json()["id"]
        
        # Try to review as candidate
        review_response = requests.put(
            f"{BASE_URL}/api/staff/applications/{application_id}/review",
            json={"status": "approved", "review_notes": "Hacked approval"},
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        assert review_response.status_code == 403, f"Candidate should not review applications, got {review_response.status_code}"
        print(f"✓ Candidate correctly blocked from reviewing applications")


class TestEndToEndFlow:
    """Complete end-to-end flow test"""
    
    def test_complete_flow_register_to_booking(self):
        """Test complete flow: Register -> Apply -> Review -> Pay -> Book"""
        print("\n=== COMPLETE END-TO-END FLOW TEST ===")
        
        # Step 1: Setup
        admin_token = get_admin_token()
        exam_type_id = get_or_create_exam_type(admin_token)
        session_id, _, _ = get_or_create_exam_session(admin_token, exam_type_id)
        print(f"✓ Step 1: Setup complete (exam_type: {exam_type_id}, session: {session_id})")
        
        # Step 2: Register candidate
        candidate_token, user_id, email = register_candidate("test_e2e")
        assert candidate_token, "Failed to register candidate"
        print(f"✓ Step 2: Candidate registered ({email})")
        
        # Step 3: Create application
        app_response = requests.post(
            f"{BASE_URL}/api/candidate/applications",
            json={
                "exam_type_id": exam_type_id,
                "applicant_details": {"full_name": "E2E Test Candidate", "ic_number": "901234567890"},
                "employer_details": {"company_name": "E2E Test Company"},
                "experience_details": [{"years": 5, "description": "Electrical engineering"}]
            },
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert app_response.status_code == 200, f"Application failed: {app_response.text}"
        application_id = app_response.json()["id"]
        app_number = app_response.json()["application_number"]
        print(f"✓ Step 3: Application submitted ({app_number})")
        
        # Step 4: Staff reviews and approves
        review_response = requests.put(
            f"{BASE_URL}/api/staff/applications/{application_id}/review",
            json={"status": "approved", "review_notes": "E2E test approval"},
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert review_response.status_code == 200, f"Review failed: {review_response.text}"
        print(f"✓ Step 4: Application approved by staff")
        
        # Verify status is payment_pending
        app_check = requests.get(
            f"{BASE_URL}/api/candidate/applications/{application_id}",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert app_check.json().get("status") == "payment_pending"
        
        # Step 5: Process payment
        pay_response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{application_id}/pay",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert pay_response.status_code == 200, f"Payment failed: {pay_response.text}"
        payment_ref = pay_response.json()["payment_reference"]
        print(f"✓ Step 5: Payment completed ({payment_ref})")
        
        # Verify status is payment_completed
        app_check = requests.get(
            f"{BASE_URL}/api/candidate/applications/{application_id}",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert app_check.json().get("status") == "payment_completed"
        
        # Step 6: Book exam session
        book_response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{application_id}/book",
            json={"session_id": session_id},
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert book_response.status_code == 200, f"Booking failed: {book_response.text}"
        docket_number = book_response.json()["docket_number"]
        print(f"✓ Step 6: Exam session booked ({docket_number})")
        
        # Verify final status
        app_check = requests.get(
            f"{BASE_URL}/api/candidate/applications/{application_id}",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert app_check.json().get("status") == "booked"
        print(f"✓ Step 7: Final status verified (booked)")
        
        print("\n=== END-TO-END FLOW COMPLETED SUCCESSFULLY ===")
        return {
            "email": email,
            "application_number": app_number,
            "payment_reference": payment_ref,
            "docket_number": docket_number
        }


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
