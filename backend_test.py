#!/usr/bin/env python3
"""
ST Energy Commission Backend API Test Suite
Tests all critical endpoints for the exam and certification system
"""

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any, Optional

class STEnergyAPITester:
    def __init__(self, base_url="https://energycert-portal.preview.emergentagent.com"):
        self.base_url = base_url
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name: str, success: bool, details: str = "", response_data: Any = None):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
        
        result = {
            "test_name": name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat(),
            "response_data": response_data
        }
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {name}")
        if details:
            print(f"    {details}")

    def run_test(self, name: str, method: str, endpoint: str, expected_status: int, 
                 data: Optional[Dict] = None, headers: Optional[Dict] = None) -> tuple[bool, Dict]:
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        
        if headers:
            test_headers.update(headers)

        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, timeout=10)
            else:
                raise ValueError(f"Unsupported method: {method}")

            success = response.status_code == expected_status
            response_data = {}
            
            try:
                response_data = response.json()
            except:
                response_data = {"raw_response": response.text}

            details = f"Status: {response.status_code} (expected {expected_status})"
            if not success:
                details += f" | Response: {response.text[:200]}"

            self.log_test(name, success, details, response_data)
            return success, response_data

        except Exception as e:
            self.log_test(name, False, f"Error: {str(e)}")
            return False, {}

    def test_health_endpoints(self):
        """Test basic health and connectivity"""
        print("\n🔍 Testing Health Endpoints...")
        
        # Test root endpoint
        self.run_test("API Root", "GET", "", 200)
        
        # Test health check
        self.run_test("Health Check", "GET", "health", 200)

    def test_seed_data(self):
        """Test seeding initial data"""
        print("\n🌱 Testing Seed Data...")
        
        success, response = self.run_test("Seed Initial Data", "POST", "seed", 200)
        return success

    def test_exam_types(self):
        """Test exam types endpoint"""
        print("\n📚 Testing Exam Types...")
        
        success, response = self.run_test("List Exam Types", "GET", "exam-types", 200)
        
        if success and 'exam_types' in response:
            exam_types = response['exam_types']
            if len(exam_types) >= 5:
                self.log_test("Exam Types Count", True, f"Found {len(exam_types)} exam types")
                
                # Check for gas competency types
                gas_types = [et for et in exam_types if 'gas' in et.get('name', '').lower()]
                if len(gas_types) >= 5:
                    self.log_test("Gas Competency Types", True, f"Found {len(gas_types)} gas competency types")
                else:
                    self.log_test("Gas Competency Types", False, f"Expected 5+ gas types, found {len(gas_types)}")
            else:
                self.log_test("Exam Types Count", False, f"Expected 5+ exam types, found {len(exam_types)}")
        
        return success

    def test_certificate_verification(self):
        """Test certificate verification endpoint"""
        print("\n🔍 Testing Certificate Verification...")
        
        # Test with invalid certificate number
        success, response = self.run_test(
            "Verify Invalid Certificate", 
            "GET", 
            "verify/INVALID-CERT-123", 
            200
        )
        
        if success and 'valid' in response:
            if response['valid'] == False:
                self.log_test("Invalid Certificate Response", True, "Correctly returned invalid status")
            else:
                self.log_test("Invalid Certificate Response", False, "Should return invalid for non-existent certificate")

    def test_user_registration(self):
        """Test user registration"""
        print("\n👤 Testing User Registration...")
        
        # Generate unique email for testing
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        test_email = f"test.candidate.{timestamp}@example.com"
        
        registration_data = {
            "email": test_email,
            "password": "TestPassword123!",
            "first_name": "Test",
            "last_name": "Candidate",
            "phone": "+60123456789"
        }
        
        success, response = self.run_test(
            "User Registration", 
            "POST", 
            "auth/register", 
            200, 
            registration_data
        )
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            if 'user' in response:
                self.user_id = response['user']['id']
                self.log_test("Registration Token", True, "Received access token")
            else:
                self.log_test("Registration Token", False, "No user data in response")
        
        return success

    def test_admin_login(self):
        """Test admin login with provided credentials"""
        print("\n🔐 Testing Admin Login...")
        
        login_data = {
            "email": "admin@st-energy.gov.my",
            "password": "Admin@123"
        }
        
        success, response = self.run_test(
            "Admin Login", 
            "POST", 
            "auth/login", 
            200, 
            login_data
        )
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            if 'user' in response:
                self.user_id = response['user']['id']
                user_roles = response['user'].get('roles', [])
                admin_role = any(role.get('role_type') in ['super_admin', 'st_staff'] for role in user_roles)
                if admin_role:
                    self.log_test("Admin Role Check", True, "User has admin privileges")
                else:
                    self.log_test("Admin Role Check", False, f"User roles: {user_roles}")
            else:
                self.log_test("Admin Login Response", False, "No user data in response")
        
        return success

    def test_authenticated_endpoints(self):
        """Test endpoints that require authentication"""
        print("\n🔒 Testing Authenticated Endpoints...")
        
        if not self.token:
            self.log_test("Authentication Required", False, "No token available for authenticated tests")
            return False
        
        # Test user profile
        self.run_test("Get User Profile", "GET", "auth/me", 200)
        
        # Test dashboard stats
        self.run_test("Dashboard Stats", "GET", "dashboard/stats", 200)
        
        # Test notifications
        self.run_test("List Notifications", "GET", "notifications", 200)
        
        return True

    def test_candidate_workflows(self):
        """Test candidate-specific workflows"""
        print("\n🎓 Testing Candidate Workflows...")
        
        if not self.token:
            self.log_test("Candidate Tests", False, "No authentication token")
            return False
        
        # Test candidate applications
        self.run_test("List Candidate Applications", "GET", "candidate/applications", 200)
        
        # Test candidate bookings
        self.run_test("List Candidate Bookings", "GET", "candidate/bookings", 200)
        
        # Test candidate certificates
        self.run_test("List Candidate Certificates", "GET", "candidate/certificates", 200)
        
        # Test candidate results
        self.run_test("List Candidate Results", "GET", "candidate/results", 200)

    def test_exam_sessions(self):
        """Test exam session endpoints"""
        print("\n📅 Testing Exam Sessions...")
        
        # Test listing exam sessions
        self.run_test("List Exam Sessions", "GET", "exam-sessions", 200)

    def test_p1_profile_features(self):
        """Test P1 Profile & Settings features"""
        print("\n👤 Testing P1 Profile & Settings Features...")
        
        if not self.token:
            self.log_test("P1 Profile Tests", False, "No authentication token")
            return False
        
        # Test GET /api/auth/me returns system_ids
        success, response = self.run_test("Get Profile with System IDs", "GET", "auth/me", 200)
        
        if success and 'system_ids' in response:
            system_ids = response['system_ids']
            if 'user_id' in system_ids:
                self.log_test("System IDs Present", True, f"Found system_ids: {list(system_ids.keys())}")
            else:
                self.log_test("System IDs Present", False, "system_ids missing user_id")
        else:
            self.log_test("System IDs Present", False, "system_ids not found in response")
        
        # Test PUT /api/auth/profile with profile update
        profile_update = {
            "first_name": "Updated",
            "last_name": "Profile",
            "phone": "+60123456789",
            "address": "123 Test Street, Kuala Lumpur"
        }
        
        success, response = self.run_test(
            "Update Profile", 
            "PUT", 
            "auth/profile", 
            200, 
            profile_update
        )
        
        if success and 'message' in response:
            self.log_test("Profile Update Success", True, response.get('message', ''))
        else:
            self.log_test("Profile Update Success", False, "Profile update failed")
        
        return True

    def test_p1_digital_accreditation(self):
        """Test P1 Digital Accreditation Certificate features"""
        print("\n🏆 Testing P1 Digital Accreditation Certificate...")
        
        if not self.token:
            self.log_test("P1 Accreditation Tests", False, "No authentication token")
            return False
        
        # First, try to get institutions to test with
        success, response = self.run_test("List Institutions", "GET", "staff/institutions", 200)
        
        institution_id = None
        if success and 'institutions' in response:
            institutions = response['institutions']
            # Look for an approved institution
            approved_institutions = [inst for inst in institutions if inst.get('status') == 'approved']
            if approved_institutions:
                institution_id = approved_institutions[0]['id']
                self.log_test("Found Approved Institution", True, f"Institution ID: {institution_id}")
            else:
                self.log_test("Found Approved Institution", False, "No approved institutions found")
        
        if institution_id:
            # Test POST /api/staff/institutions/{institution_id}/issue-accreditation-certificate
            success, response = self.run_test(
                "Issue Accreditation Certificate", 
                "POST", 
                f"staff/institutions/{institution_id}/issue-accreditation-certificate", 
                200
            )
            
            if success:
                self.log_test("Certificate Issue Success", True, "Certificate issued successfully")
            else:
                self.log_test("Certificate Issue Success", False, "Failed to issue certificate")
        else:
            self.log_test("Certificate Issue Test", False, "No approved institution available for testing")
        
        # Test institution accreditation certificate endpoints (requires institution admin login)
        # For now, we'll test the endpoint structure
        self.run_test("Get Institution Certificate", "GET", "institution/accreditation-certificate", 401)  # Expected 401 without institution admin token
        self.run_test("Download Institution Certificate PDF", "GET", "institution/accreditation-certificate/pdf", 401)  # Expected 401 without institution admin token
        
        return True

    def test_p2_bulk_question_import(self):
        """Test P2 Bulk Question Import features"""
        print("\n📝 Testing P2 Bulk Question Import...")
        
        if not self.token:
            self.log_test("P2 Bulk Import Tests", False, "No authentication token")
            return False
        
        # First, get question banks
        success, response = self.run_test("List Question Banks", "GET", "staff/question-banks", 200)
        
        bank_id = None
        if success and 'question_banks' in response:
            banks = response['question_banks']
            if banks:
                bank_id = banks[0]['id']
                self.log_test("Found Question Bank", True, f"Bank ID: {bank_id}")
            else:
                self.log_test("Found Question Bank", False, "No question banks found")
        
        if bank_id:
            # Test bulk import endpoint (without actual file for now)
            # This will test the endpoint exists and handles missing file appropriately
            success, response = self.run_test(
                "Bulk Import Endpoint Check", 
                "POST", 
                f"staff/question-banks/{bank_id}/bulk-import", 
                422  # Expected 422 for missing file
            )
            
            if success or response.get('detail'):  # 422 is expected for missing file
                self.log_test("Bulk Import Endpoint Available", True, "Endpoint responds to requests")
            else:
                self.log_test("Bulk Import Endpoint Available", False, "Endpoint not responding correctly")
        else:
            self.log_test("Bulk Import Test", False, "No question bank available for testing")
        
        return True

    def test_p2_question_versioning(self):
        """Test P2 Question Versioning features"""
        print("\n🔄 Testing P2 Question Versioning...")
        
        if not self.token:
            self.log_test("P2 Versioning Tests", False, "No authentication token")
            return False
        
        # First, get question banks and questions
        success, response = self.run_test("List Question Banks", "GET", "staff/question-banks", 200)
        
        question_id = None
        if success and 'question_banks' in response:
            banks = response['question_banks']
            for bank in banks:
                bank_id = bank['id']
                # Get questions in this bank
                bank_success, bank_response = self.run_test(
                    f"Get Bank {bank_id} Details", 
                    "GET", 
                    f"staff/question-banks/{bank_id}", 
                    200
                )
                
                if bank_success and 'questions' in bank_response:
                    questions = bank_response['questions']
                    if questions:
                        question_id = questions[0]['id']
                        self.log_test("Found Question for Testing", True, f"Question ID: {question_id}")
                        break
        
        if question_id:
            # Test question update (versioning)
            question_update = {
                "question_text": "Updated question text for versioning test",
                "question_type": "mcq",
                "options": [
                    {"id": "A", "text": "Option A", "is_correct": True},
                    {"id": "B", "text": "Option B", "is_correct": False}
                ],
                "correct_answer": "A",
                "difficulty": "medium",
                "marks": 1
            }
            
            success, response = self.run_test(
                "Update Question (Versioning)", 
                "PUT", 
                f"staff/questions/{question_id}", 
                200, 
                question_update
            )
            
            if success and 'version' in response:
                version = response.get('version', 1)
                self.log_test("Question Version Increment", True, f"New version: {version}")
            else:
                self.log_test("Question Version Increment", False, "Version not incremented")
            
            # Test question history endpoint
            success, response = self.run_test(
                "Get Question History", 
                "GET", 
                f"staff/questions/{question_id}/history", 
                200
            )
            
            if success and 'history' in response:
                history = response['history']
                self.log_test("Question History Available", True, f"History entries: {len(history)}")
            else:
                self.log_test("Question History Available", False, "History not available")
        else:
            self.log_test("Question Versioning Test", False, "No questions available for testing")
        
        return True

    def test_p1_p2_features(self):
        """Test all P1 and P2 features"""
        print("\n🎯 Testing P1 & P2 Features...")
        
        # Test P1 features
        self.test_p1_profile_features()
        self.test_p1_digital_accreditation()
        
        # Test P2 features  
        self.test_p2_bulk_question_import()
        self.test_p2_question_versioning()
        
        return True

    def run_all_tests(self):
        """Run all test suites"""
        print("🚀 Starting ST Energy Commission API Tests")
        print(f"Testing against: {self.base_url}")
        print("=" * 60)
        
        # Basic connectivity tests
        self.test_health_endpoints()
        
        # Test seeding (may fail if already seeded)
        self.test_seed_data()
        
        # Test public endpoints
        self.test_exam_types()
        self.test_certificate_verification()
        self.test_exam_sessions()
        
        # Test authentication
        registration_success = self.test_user_registration()
        admin_login_success = self.test_admin_login()
        
        # Test authenticated endpoints
        if admin_login_success or registration_success:
            self.test_authenticated_endpoints()
            self.test_candidate_workflows()
            
            # Test P1 & P2 features (requires admin token)
            if admin_login_success:
                self.test_p1_p2_features()
        
        # Print summary
        self.print_summary()
        
        return self.tests_passed == self.tests_run

    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        print(f"Total Tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {self.tests_run - self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%" if self.tests_run > 0 else "0%")
        
        # Show failed tests
        failed_tests = [t for t in self.test_results if not t['success']]
        if failed_tests:
            print(f"\n❌ FAILED TESTS ({len(failed_tests)}):")
            for test in failed_tests:
                print(f"  - {test['test_name']}: {test['details']}")
        
        print("\n" + "=" * 60)

    def save_results(self, filename: str):
        """Save test results to JSON file"""
        results = {
            "test_run": {
                "timestamp": datetime.now().isoformat(),
                "base_url": self.base_url,
                "total_tests": self.tests_run,
                "passed_tests": self.tests_passed,
                "failed_tests": self.tests_run - self.tests_passed,
                "success_rate": (self.tests_passed/self.tests_run*100) if self.tests_run > 0 else 0
            },
            "test_results": self.test_results
        }
        
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"📄 Test results saved to: {filename}")

def main():
    """Main test execution"""
    tester = STEnergyAPITester()
    
    try:
        success = tester.run_all_tests()
        
        # Save results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = f"/app/test_reports/backend_test_{timestamp}.json"
        tester.save_results(results_file)
        
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n⚠️  Test execution interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Test execution failed: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())