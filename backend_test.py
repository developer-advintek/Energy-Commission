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