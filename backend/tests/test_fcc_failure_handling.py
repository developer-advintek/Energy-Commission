#!/usr/bin/env python3
"""
Foreign Competency Conversion (FCC) Failure Handling Test Suite
Comprehensive testing for FCC workflow including failure processing, audit compliance, and reapplication control
"""

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any, Optional

class FCCFailureHandlingTester:
    def __init__(self, base_url="https://energycert-portal.preview.emergentagent.com"):
        self.base_url = base_url
        self.admin_token = None
        self.candidate_token = None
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
                 data: Optional[Dict] = None, headers: Optional[Dict] = None, token: str = None) -> tuple[bool, Dict]:
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        # Use provided token or default admin token
        auth_token = token or self.admin_token
        if auth_token:
            test_headers['Authorization'] = f'Bearer {auth_token}'
        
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

    def setup_admin_auth(self):
        """Setup admin authentication"""
        print("🔐 Setting up admin authentication...")
        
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
            self.admin_token = response['access_token']
            return True
        return False

    def create_test_candidate(self):
        """Create a test candidate for FCC testing"""
        print("\n👤 Creating test candidate...")
        
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        candidate_email = f"fcc.test.{timestamp}@example.com"
        
        registration_data = {
            "email": candidate_email,
            "password": "FCCTest123!",
            "first_name": "FCC",
            "last_name": "TestCandidate",
            "phone": "+60123456789"
        }
        
        # Register candidate (no token needed)
        success, response = self.run_test(
            "Create Test Candidate", 
            "POST", 
            "auth/register", 
            200, 
            registration_data,
            token=""
        )
        
        if not success or 'access_token' not in response:
            return False, None
        
        candidate_token = response['access_token']
        candidate_id = response['user']['id']
        
        # Set active role to candidate
        role_data = {"role_type": "candidate"}
        success, role_response = self.run_test(
            "Set Candidate Active Role", 
            "POST", 
            "auth/set-active-role", 
            200, 
            role_data,
            token=candidate_token
        )
        
        if success and 'access_token' in role_response:
            self.candidate_token = role_response['access_token']
            return True, candidate_id
        
        return False, None

    def test_fcc_application_creation(self):
        """Test FCC application creation and submission"""
        print("\n📝 Testing FCC Application Creation & Submission...")
        
        # Create FCC application
        fcc_data = {
            "foreign_country": "United Kingdom",
            "foreign_qualification": "Chartered Engineer (CEng)",
            "foreign_institution": "Institution of Mechanical Engineers",
            "qualification_date": "2020-06-15",
            "years_of_experience": 8,
            "target_competency_class": "A1"
        }
        
        success, response = self.run_test(
            "Create FCC Application", 
            "POST", 
            "candidate/fcc/applications", 
            200, 
            fcc_data,
            token=self.candidate_token
        )
        
        if not success or 'id' not in response:
            return None
        
        app_id = response['id']
        app_number = response.get('application_number', 'N/A')
        
        # Submit FCC application
        success, response = self.run_test(
            "Submit FCC Application", 
            "PUT", 
            f"candidate/fcc/applications/{app_id}/submit", 
            200,
            token=self.candidate_token
        )
        
        return app_id if success else None

    def test_fcc_endpoints(self, app_id: str):
        """Test FCC management endpoints"""
        print("\n🔍 Testing FCC Management Endpoints...")
        
        # Test candidate endpoints
        success, response = self.run_test(
            "Get Candidate FCC Applications", 
            "GET", 
            "candidate/fcc/applications", 
            200,
            token=self.candidate_token
        )
        
        success, response = self.run_test(
            "Get FCC Application Details (Candidate)", 
            "GET", 
            f"candidate/fcc/applications/{app_id}", 
            200,
            token=self.candidate_token
        )
        
        # Test staff endpoints
        success, response = self.run_test(
            "List All FCC Applications (Staff)", 
            "GET", 
            "staff/fcc/applications", 
            200
        )
        
        success, response = self.run_test(
            "Get FCC Application Details (Staff)", 
            "GET", 
            f"staff/fcc/applications/{app_id}", 
            200
        )
        
        # Test dashboard stats
        success, response = self.run_test(
            "FCC Dashboard Statistics", 
            "GET", 
            "staff/fcc/dashboard-stats", 
            200
        )
        
        if success and 'stats' in response:
            stats = response['stats']
            print(f"    📊 Dashboard Stats: Total: {stats.get('total_applications', 0)}, Failed: {stats.get('failed', 0)}")

    def test_fcc_failure_processing(self, app_id: str):
        """Test FCC failure processing (Critical functionality)"""
        print("\n⚠️  Testing FCC Failure Processing (CRITICAL)...")
        
        # Test written exam failure
        failure_data = {
            "failure_stage": "written_exam",
            "failure_reason": "Score below passing threshold (45/100)",
            "failure_details": "Candidate scored 45% in the written examination. Minimum passing score is 60%."
        }
        
        success, response = self.run_test(
            "Process FCC Failure - Written Exam", 
            "POST", 
            f"staff/fcc/applications/{app_id}/process-failure", 
            200,
            failure_data
        )
        
        if success:
            # Verify application is locked
            success, app_response = self.run_test(
                "Verify Application Locked", 
                "GET", 
                f"staff/fcc/applications/{app_id}", 
                200
            )
            
            if success and 'application' in app_response:
                app_data = app_response['application']
                is_locked = app_data.get('is_locked', False)
                reapp_date = app_data.get('reapplication_eligible_date')
                
                if is_locked:
                    print(f"    🔒 Application properly locked")
                    if reapp_date:
                        print(f"    📅 Reapplication eligible: {reapp_date}")
                else:
                    print(f"    ❌ Application not locked properly")

    def test_failure_logs_audit_compliance(self):
        """Test failure logs for audit compliance"""
        print("\n📋 Testing Failure Logs (Audit Compliance)...")
        
        # Get failure logs
        success, response = self.run_test(
            "Get FCC Failure Logs", 
            "GET", 
            "staff/fcc/failure-logs", 
            200
        )
        
        if success and 'logs' in response:
            logs = response['logs']
            print(f"    📝 Found {len(logs)} failure log entries")
            
            # Check log structure for compliance
            if logs:
                log = logs[0]
                required_fields = [
                    'fcc_application_id', 'failure_stage', 'failure_reason', 
                    'decided_by', 'decision_authority', 'decision_timestamp',
                    'email_notification_sent', 'portal_notification_sent'
                ]
                
                missing_fields = [field for field in required_fields if field not in log]
                if not missing_fields:
                    print(f"    ✅ Audit compliance: All required fields present")
                else:
                    print(f"    ❌ Missing audit fields: {missing_fields}")
        
        # Test export functionality
        success, response = self.run_test(
            "Export FCC Failure Logs", 
            "GET", 
            "staff/fcc/failure-logs?export=true", 
            200
        )

    def test_reapplication_control(self):
        """Test reapplication control and cooling-off period"""
        print("\n🚫 Testing Reapplication Control...")
        
        # Try to create new application (should fail due to cooling-off)
        fcc_data = {
            "foreign_country": "Australia",
            "foreign_qualification": "Professional Engineer",
            "foreign_institution": "Engineers Australia",
            "qualification_date": "2021-03-20",
            "years_of_experience": 6,
            "target_competency_class": "A2"
        }
        
        success, response = self.run_test(
            "Test Cooling-off Period Enforcement", 
            "POST", 
            "candidate/fcc/applications", 
            400,  # Should fail
            fcc_data,
            token=self.candidate_token
        )
        
        if success:  # 400 is expected
            print(f"    ✅ Cooling-off period properly enforced")
        else:
            print(f"    ❌ Cooling-off period not enforced")

    def test_auto_detect_failures(self):
        """Test auto-detect failures functionality"""
        print("\n🤖 Testing Auto-Detect Failures...")
        
        success, response = self.run_test(
            "Auto-Detect FCC Failures", 
            "POST", 
            "staff/fcc/auto-detect-failures", 
            200
        )
        
        if success and 'processed' in response:
            processed = response.get('processed', 0)
            print(f"    🔄 Processed {processed} applications")

    def run_comprehensive_fcc_tests(self):
        """Run comprehensive FCC failure handling tests"""
        print("🌍 Starting FCC Failure Handling Comprehensive Tests")
        print(f"Testing against: {self.base_url}")
        print("=" * 70)
        
        # Setup authentication
        if not self.setup_admin_auth():
            print("❌ Failed to setup admin authentication")
            return False
        
        # Create test candidate
        candidate_created, candidate_id = self.create_test_candidate()
        if not candidate_created:
            print("❌ Failed to create test candidate")
            return False
        
        # Test FCC application creation
        app_id = self.test_fcc_application_creation()
        if not app_id:
            print("❌ Failed to create FCC application")
            return False
        
        # Test FCC endpoints
        self.test_fcc_endpoints(app_id)
        
        # Test failure processing (Critical)
        self.test_fcc_failure_processing(app_id)
        
        # Test failure logs for audit compliance
        self.test_failure_logs_audit_compliance()
        
        # Test reapplication control
        self.test_reapplication_control()
        
        # Test auto-detect failures
        self.test_auto_detect_failures()
        
        # Print summary
        self.print_summary()
        
        return self.tests_passed == self.tests_run

    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 70)
        print("📊 FCC FAILURE HANDLING TEST SUMMARY")
        print("=" * 70)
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
        else:
            print(f"\n🎉 ALL FCC TESTS PASSED!")
        
        print("\n" + "=" * 70)

def main():
    """Main test execution"""
    tester = FCCFailureHandlingTester()
    
    try:
        success = tester.run_comprehensive_fcc_tests()
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n⚠️  Test execution interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Test execution failed: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())