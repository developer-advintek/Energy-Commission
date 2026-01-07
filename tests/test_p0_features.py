"""
ST Energy Commission - P0 Features Tests (Iteration 4)
Tests for:
- User-specific notifications
- Document upload for exam applications
- Mock payment flow
- Payment slip download
- Application summary download
"""
import pytest
import requests
import os
import time
import io

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://energycert-system.preview.emergentagent.com')

# Test credentials
ADMIN_EMAIL = "admin@st-energy.gov.my"
ADMIN_PASSWORD = "Admin@123"


class TestUserSpecificNotifications:
    """P0: Test that notifications are user-specific"""
    
    def test_admin_notifications_are_user_specific(self):
        """Test admin only sees their own notifications"""
        # Login as admin
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        admin_token = response.json()["access_token"]
        admin_user_id = response.json()["user"]["id"]
        
        # Get admin notifications
        response = requests.get(f"{BASE_URL}/api/notifications", headers={
            "Authorization": f"Bearer {admin_token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "notifications" in data
        assert "unread_count" in data
        
        # Verify all notifications belong to admin
        for notif in data["notifications"]:
            assert notif["user_id"] == admin_user_id, f"Notification {notif['id']} belongs to different user"
        
        print(f"✓ Admin notifications are user-specific: {len(data['notifications'])} notifications")
    
    def test_candidate_notifications_are_user_specific(self):
        """Test candidate only sees their own notifications"""
        # Register a new candidate
        unique_email = f"test_notif_candidate_{int(time.time())}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": "TestPass123!",
            "first_name": "Notif",
            "last_name": "Test",
            "phone": "+60123456789"
        })
        assert response.status_code == 200
        candidate_token = response.json()["access_token"]
        candidate_user_id = response.json()["user"]["id"]
        
        # Get candidate notifications
        response = requests.get(f"{BASE_URL}/api/notifications", headers={
            "Authorization": f"Bearer {candidate_token}"
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify all notifications belong to candidate
        for notif in data["notifications"]:
            assert notif["user_id"] == candidate_user_id, f"Notification {notif['id']} belongs to different user"
        
        print(f"✓ Candidate notifications are user-specific: {len(data['notifications'])} notifications")
    
    def test_notifications_not_cross_user(self):
        """Test that users cannot see each other's notifications"""
        # Create two candidates
        candidate1_email = f"test_notif_c1_{int(time.time())}@test.com"
        response1 = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": candidate1_email,
            "password": "TestPass123!",
            "first_name": "Candidate",
            "last_name": "One"
        })
        assert response1.status_code == 200
        c1_token = response1.json()["access_token"]
        c1_user_id = response1.json()["user"]["id"]
        
        time.sleep(1)  # Ensure different timestamp
        
        candidate2_email = f"test_notif_c2_{int(time.time())}@test.com"
        response2 = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": candidate2_email,
            "password": "TestPass123!",
            "first_name": "Candidate",
            "last_name": "Two"
        })
        assert response2.status_code == 200
        c2_token = response2.json()["access_token"]
        c2_user_id = response2.json()["user"]["id"]
        
        # Get notifications for both
        notifs1 = requests.get(f"{BASE_URL}/api/notifications", headers={
            "Authorization": f"Bearer {c1_token}"
        }).json()
        
        notifs2 = requests.get(f"{BASE_URL}/api/notifications", headers={
            "Authorization": f"Bearer {c2_token}"
        }).json()
        
        # Verify no cross-user notifications
        for n in notifs1["notifications"]:
            assert n["user_id"] != c2_user_id, "Candidate 1 sees Candidate 2's notifications"
        
        for n in notifs2["notifications"]:
            assert n["user_id"] != c1_user_id, "Candidate 2 sees Candidate 1's notifications"
        
        print(f"✓ Notifications are not cross-user")


class TestDocumentUpload:
    """P0: Test document upload for exam applications"""
    
    @pytest.fixture
    def candidate_with_application(self, request):
        """Create a candidate with an application - unique per test"""
        # Use test name to ensure unique email
        test_name = request.node.name
        unique_email = f"test_doc_{test_name}_{int(time.time())}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": "TestPass123!",
            "first_name": "Doc",
            "last_name": "Upload"
        })
        assert response.status_code == 200, f"Registration failed: {response.json()}"
        token = response.json()["access_token"]
        
        # Get exam types
        exam_types = requests.get(f"{BASE_URL}/api/exam-types", headers={
            "Authorization": f"Bearer {token}"
        }).json()["exam_types"]
        
        if not exam_types:
            pytest.skip("No exam types available")
        
        # Create application
        app_response = requests.post(f"{BASE_URL}/api/candidate/applications", 
            headers={"Authorization": f"Bearer {token}"},
            json={
                "exam_type_id": exam_types[0]["id"],
                "applicant_details": {
                    "full_name": "Doc Upload Test",
                    "ic_passport": "901234-56-7890",
                    "email": unique_email
                },
                "employer_details": {
                    "company_name": "Test Company"
                },
                "experience_details": [
                    {"employer": "Test Employer", "position": "Engineer", "period_from": "2020-01", "period_to": "2024-01"}
                ]
            }
        )
        assert app_response.status_code == 200, f"Application creation failed: {app_response.json()}"
        app_id = app_response.json()["id"]
        
        return {"token": token, "application_id": app_id}
    
    def test_upload_pdf_document(self, candidate_with_application):
        """Test uploading a PDF document"""
        token = candidate_with_application["token"]
        app_id = candidate_with_application["application_id"]
        
        # Create a mock PDF file
        pdf_content = b"%PDF-1.4 mock pdf content for testing"
        files = {"file": ("test_document.pdf", io.BytesIO(pdf_content), "application/pdf")}
        
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{app_id}/documents?document_type=degree",
            headers={"Authorization": f"Bearer {token}"},
            files=files
        )
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["document_type"] == "degree"
        print(f"✓ PDF document uploaded: {data['id']}")
        return data["id"]
    
    def test_upload_jpg_document(self, candidate_with_application):
        """Test uploading a JPG document"""
        token = candidate_with_application["token"]
        app_id = candidate_with_application["application_id"]
        
        # Create a mock JPG file (minimal JPEG header)
        jpg_content = b'\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00'
        files = {"file": ("test_image.jpg", io.BytesIO(jpg_content), "image/jpeg")}
        
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{app_id}/documents?document_type=experience",
            headers={"Authorization": f"Bearer {token}"},
            files=files
        )
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["document_type"] == "experience"
        print(f"✓ JPG document uploaded: {data['id']}")
    
    def test_upload_png_document(self, candidate_with_application):
        """Test uploading a PNG document"""
        token = candidate_with_application["token"]
        app_id = candidate_with_application["application_id"]
        
        # Create a mock PNG file (minimal PNG header)
        png_content = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde'
        files = {"file": ("test_image.png", io.BytesIO(png_content), "image/png")}
        
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{app_id}/documents?document_type=certificate",
            headers={"Authorization": f"Bearer {token}"},
            files=files
        )
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["document_type"] == "certificate"
        print(f"✓ PNG document uploaded: {data['id']}")
    
    def test_reject_invalid_file_type(self, candidate_with_application):
        """Test that invalid file types are rejected"""
        token = candidate_with_application["token"]
        app_id = candidate_with_application["application_id"]
        
        # Try to upload an invalid file type
        files = {"file": ("test.exe", io.BytesIO(b"invalid content"), "application/octet-stream")}
        
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{app_id}/documents?document_type=other",
            headers={"Authorization": f"Bearer {token}"},
            files=files
        )
        assert response.status_code == 400
        assert "invalid file type" in response.json()["detail"].lower()
        print(f"✓ Invalid file type rejected")
    
    def test_list_documents(self, candidate_with_application):
        """Test listing documents for an application"""
        token = candidate_with_application["token"]
        app_id = candidate_with_application["application_id"]
        
        # First upload a document
        pdf_content = b"%PDF-1.4 mock pdf content"
        files = {"file": ("test.pdf", io.BytesIO(pdf_content), "application/pdf")}
        requests.post(
            f"{BASE_URL}/api/candidate/applications/{app_id}/documents?document_type=degree",
            headers={"Authorization": f"Bearer {token}"},
            files=files
        )
        
        # List documents
        response = requests.get(
            f"{BASE_URL}/api/candidate/applications/{app_id}/documents",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "documents" in data
        assert len(data["documents"]) >= 1
        print(f"✓ Documents listed: {len(data['documents'])} documents")
    
    def test_delete_document(self, candidate_with_application):
        """Test deleting a document"""
        token = candidate_with_application["token"]
        app_id = candidate_with_application["application_id"]
        
        # Upload a document
        pdf_content = b"%PDF-1.4 mock pdf content"
        files = {"file": ("test_delete.pdf", io.BytesIO(pdf_content), "application/pdf")}
        upload_response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{app_id}/documents?document_type=other",
            headers={"Authorization": f"Bearer {token}"},
            files=files
        )
        doc_id = upload_response.json()["id"]
        
        # Delete document
        response = requests.delete(
            f"{BASE_URL}/api/candidate/applications/{app_id}/documents/{doc_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        print(f"✓ Document deleted: {doc_id}")


class TestMockPaymentFlow:
    """P0: Test mock payment flow"""
    
    @pytest.fixture
    def approved_application(self):
        """Create an approved application ready for payment"""
        # Register candidate
        unique_email = f"test_payment_{int(time.time())}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": "TestPass123!",
            "first_name": "Payment",
            "last_name": "Test"
        })
        assert response.status_code == 200
        candidate_token = response.json()["access_token"]
        
        # Get exam types
        exam_types = requests.get(f"{BASE_URL}/api/exam-types", headers={
            "Authorization": f"Bearer {candidate_token}"
        }).json()["exam_types"]
        
        if not exam_types:
            pytest.skip("No exam types available")
        
        # Create application
        app_response = requests.post(f"{BASE_URL}/api/candidate/applications", 
            headers={"Authorization": f"Bearer {candidate_token}"},
            json={
                "exam_type_id": exam_types[0]["id"],
                "applicant_details": {
                    "full_name": "Payment Test",
                    "ic_passport": "901234-56-7890",
                    "email": unique_email
                },
                "employer_details": {
                    "company_name": "Test Company"
                },
                "experience_details": [
                    {"employer": "Test Employer", "position": "Engineer", "period_from": "2020-01", "period_to": "2024-01"}
                ]
            }
        )
        assert app_response.status_code == 200
        app_id = app_response.json()["id"]
        
        # Login as admin to approve
        admin_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        admin_token = admin_response.json()["access_token"]
        
        # Approve application (sets status to payment_pending)
        review_response = requests.put(
            f"{BASE_URL}/api/staff/applications/{app_id}/review",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"status": "approved", "review_notes": "Approved for testing"}
        )
        assert review_response.status_code == 200
        
        return {"candidate_token": candidate_token, "application_id": app_id}
    
    def test_payment_for_pending_application(self, approved_application):
        """Test processing payment for payment_pending application"""
        token = approved_application["candidate_token"]
        app_id = approved_application["application_id"]
        
        # Process payment
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{app_id}/pay?payment_method=online",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "payment_reference" in data
        assert data["payment_reference"].startswith("PAY-")
        print(f"✓ Payment processed: {data['payment_reference']}")
        return data["payment_reference"]
    
    def test_payment_rejected_for_non_pending(self):
        """Test that payment is rejected for non-payment_pending applications"""
        # Register candidate
        unique_email = f"test_pay_reject_{int(time.time())}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": "TestPass123!",
            "first_name": "Pay",
            "last_name": "Reject"
        })
        candidate_token = response.json()["access_token"]
        
        # Get exam types
        exam_types = requests.get(f"{BASE_URL}/api/exam-types", headers={
            "Authorization": f"Bearer {candidate_token}"
        }).json()["exam_types"]
        
        if not exam_types:
            pytest.skip("No exam types available")
        
        # Create application (status: submitted, not payment_pending)
        app_response = requests.post(f"{BASE_URL}/api/candidate/applications", 
            headers={"Authorization": f"Bearer {candidate_token}"},
            json={
                "exam_type_id": exam_types[0]["id"],
                "applicant_details": {
                    "full_name": "Pay Reject Test",
                    "ic_passport": "901234-56-7890",
                    "email": unique_email
                },
                "employer_details": {"company_name": "Test Company"},
                "experience_details": [{"employer": "Test", "position": "Test"}]
            }
        )
        app_id = app_response.json()["id"]
        
        # Try to pay (should fail - not payment_pending)
        response = requests.post(
            f"{BASE_URL}/api/candidate/applications/{app_id}/pay",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert response.status_code == 400
        assert "not pending payment" in response.json()["detail"].lower()
        print(f"✓ Payment rejected for non-pending application")


class TestPaymentSlipDownload:
    """P0: Test payment slip download"""
    
    @pytest.fixture
    def paid_application(self):
        """Create a paid application"""
        # Register candidate
        unique_email = f"test_slip_{int(time.time())}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": "TestPass123!",
            "first_name": "Slip",
            "last_name": "Test"
        })
        candidate_token = response.json()["access_token"]
        
        # Get exam types
        exam_types = requests.get(f"{BASE_URL}/api/exam-types", headers={
            "Authorization": f"Bearer {candidate_token}"
        }).json()["exam_types"]
        
        if not exam_types:
            pytest.skip("No exam types available")
        
        # Create application
        app_response = requests.post(f"{BASE_URL}/api/candidate/applications", 
            headers={"Authorization": f"Bearer {candidate_token}"},
            json={
                "exam_type_id": exam_types[0]["id"],
                "applicant_details": {
                    "full_name": "Slip Test",
                    "ic_passport": "901234-56-7890",
                    "email": unique_email
                },
                "employer_details": {"company_name": "Test Company"},
                "experience_details": [{"employer": "Test", "position": "Engineer"}]
            }
        )
        app_id = app_response.json()["id"]
        
        # Admin approves
        admin_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        admin_token = admin_response.json()["access_token"]
        
        requests.put(
            f"{BASE_URL}/api/staff/applications/{app_id}/review",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"status": "approved"}
        )
        
        # Process payment
        requests.post(
            f"{BASE_URL}/api/candidate/applications/{app_id}/pay",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        
        return {"candidate_token": candidate_token, "application_id": app_id}
    
    def test_download_payment_slip(self, paid_application):
        """Test downloading payment slip for paid application"""
        token = paid_application["candidate_token"]
        app_id = paid_application["application_id"]
        
        response = requests.get(
            f"{BASE_URL}/api/candidate/applications/{app_id}/payment-slip",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "payment_slip" in data
        
        slip = data["payment_slip"]
        assert "reference" in slip
        assert "application_number" in slip
        assert "candidate_name" in slip
        assert "exam_type" in slip
        assert "total_amount" in slip
        assert "payment_date" in slip
        assert slip["status"] == "PAID"
        print(f"✓ Payment slip downloaded: {slip['reference']}")
    
    def test_payment_slip_rejected_for_unpaid(self):
        """Test that payment slip is rejected for unpaid applications"""
        # Register candidate
        unique_email = f"test_slip_reject_{int(time.time())}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": "TestPass123!",
            "first_name": "Slip",
            "last_name": "Reject"
        })
        candidate_token = response.json()["access_token"]
        
        # Get exam types
        exam_types = requests.get(f"{BASE_URL}/api/exam-types", headers={
            "Authorization": f"Bearer {candidate_token}"
        }).json()["exam_types"]
        
        if not exam_types:
            pytest.skip("No exam types available")
        
        # Create application (not paid)
        app_response = requests.post(f"{BASE_URL}/api/candidate/applications", 
            headers={"Authorization": f"Bearer {candidate_token}"},
            json={
                "exam_type_id": exam_types[0]["id"],
                "applicant_details": {
                    "full_name": "Slip Reject Test",
                    "ic_passport": "901234-56-7890",
                    "email": unique_email
                },
                "employer_details": {"company_name": "Test Company"},
                "experience_details": [{"employer": "Test", "position": "Test"}]
            }
        )
        app_id = app_response.json()["id"]
        
        # Try to get payment slip (should fail)
        response = requests.get(
            f"{BASE_URL}/api/candidate/applications/{app_id}/payment-slip",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert response.status_code == 400
        assert "not completed" in response.json()["detail"].lower()
        print(f"✓ Payment slip rejected for unpaid application")


class TestApplicationSummaryDownload:
    """P0: Test application summary download"""
    
    @pytest.fixture
    def application_with_data(self):
        """Create an application with full data"""
        # Register candidate
        unique_email = f"test_summary_{int(time.time())}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": "TestPass123!",
            "first_name": "Summary",
            "last_name": "Test"
        })
        candidate_token = response.json()["access_token"]
        
        # Get exam types
        exam_types = requests.get(f"{BASE_URL}/api/exam-types", headers={
            "Authorization": f"Bearer {candidate_token}"
        }).json()["exam_types"]
        
        if not exam_types:
            pytest.skip("No exam types available")
        
        # Create application
        app_response = requests.post(f"{BASE_URL}/api/candidate/applications", 
            headers={"Authorization": f"Bearer {candidate_token}"},
            json={
                "exam_type_id": exam_types[0]["id"],
                "applicant_details": {
                    "full_name": "Summary Test User",
                    "ic_passport": "901234-56-7890",
                    "email": unique_email,
                    "phone": "+60123456789"
                },
                "employer_details": {
                    "company_name": "Test Company Sdn Bhd",
                    "company_address": "123 Test Street, KL"
                },
                "experience_details": [
                    {"employer": "Previous Company", "position": "Senior Engineer", "period_from": "2020-01", "period_to": "2024-01"}
                ]
            }
        )
        app_id = app_response.json()["id"]
        
        return {"candidate_token": candidate_token, "application_id": app_id}
    
    def test_download_application_summary(self, application_with_data):
        """Test downloading application summary"""
        token = application_with_data["candidate_token"]
        app_id = application_with_data["application_id"]
        
        response = requests.get(
            f"{BASE_URL}/api/candidate/applications/{app_id}/summary",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data
        
        summary = data["summary"]
        assert "application_number" in summary
        assert "status" in summary
        assert "candidate" in summary
        assert "exam" in summary
        assert "employer" in summary
        assert "experience" in summary
        assert "documents" in summary
        assert "payment" in summary
        assert "generated_at" in summary
        
        # Verify candidate info - name comes from user table (first_name + last_name)
        assert "Summary" in summary["candidate"]["name"]
        
        # Verify exam info
        assert "type" in summary["exam"]
        assert "competency_class" in summary["exam"]
        
        print(f"✓ Application summary downloaded: {summary['application_number']}")


class TestApplicationDetailPage:
    """P1: Test application detail page data"""
    
    @pytest.fixture
    def candidate_token(self):
        """Get a candidate token"""
        unique_email = f"test_detail_{int(time.time())}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": "TestPass123!",
            "first_name": "Detail",
            "last_name": "Test"
        })
        return response.json()["access_token"]
    
    def test_get_application_detail(self, candidate_token):
        """Test getting application detail"""
        # Get exam types
        exam_types = requests.get(f"{BASE_URL}/api/exam-types", headers={
            "Authorization": f"Bearer {candidate_token}"
        }).json()["exam_types"]
        
        if not exam_types:
            pytest.skip("No exam types available")
        
        # Create application
        app_response = requests.post(f"{BASE_URL}/api/candidate/applications", 
            headers={"Authorization": f"Bearer {candidate_token}"},
            json={
                "exam_type_id": exam_types[0]["id"],
                "applicant_details": {
                    "full_name": "Detail Test",
                    "ic_passport": "901234-56-7890",
                    "email": "detail@test.com"
                },
                "employer_details": {"company_name": "Test Company"},
                "experience_details": [{"employer": "Test", "position": "Engineer"}]
            }
        )
        app_id = app_response.json()["id"]
        
        # Get application detail
        response = requests.get(
            f"{BASE_URL}/api/candidate/applications/{app_id}",
            headers={"Authorization": f"Bearer {candidate_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "id" in data
        assert "application_number" in data
        assert "status" in data
        assert "exam_type" in data
        assert "applicant_details" in data
        assert "employer_details" in data
        assert "experience_details" in data
        assert "documents" in data
        assert "payment_status" in data
        
        print(f"✓ Application detail retrieved: {data['application_number']}")


class TestSessionPersistence:
    """P1: Test session persistence after page refresh"""
    
    def test_token_persists_across_requests(self):
        """Test that token works for multiple sequential requests"""
        # Login
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        token = response.json()["access_token"]
        
        # Make multiple requests with same token
        for i in range(3):
            response = requests.get(f"{BASE_URL}/api/auth/me", headers={
                "Authorization": f"Bearer {token}"
            })
            assert response.status_code == 200
            time.sleep(0.5)
        
        print(f"✓ Token persists across multiple requests")
    
    def test_auth_me_returns_full_user_data(self):
        """Test that /auth/me returns complete user data for session restoration"""
        # Login
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        token = response.json()["access_token"]
        
        # Get user data
        response = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {token}"
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify all required fields for session restoration
        assert "id" in data
        assert "email" in data
        assert "first_name" in data
        assert "last_name" in data
        assert "roles" in data
        assert len(data["roles"]) > 0
        assert "role_type" in data["roles"][0]
        
        print(f"✓ Auth/me returns complete user data for session restoration")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
