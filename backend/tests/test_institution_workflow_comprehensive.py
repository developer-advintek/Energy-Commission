#!/usr/bin/env python3
"""
ST Energy Commission - Comprehensive Institution Workflow Tests
Tests all Institution Workflow features including:
1. Institution Certificate Public Verification
2. Super Admin Dashboard Stats
3. Institution Status Transitions
4. Institution Dashboard API
"""

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any, Optional

class InstitutionWorkflowTester:
    def __init__(self, base_url="https://energycert-portal.preview.emergentagent.com"):
        self.base_url = base_url
        self.admin_token = None
        self.institution_token = None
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
                 data: Optional[Dict] = None, headers: Optional[Dict] = None, token: Optional[str] = None) -> tuple[bool, Dict]:
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        # Use specific token if provided, otherwise use admin token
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

    def login_admin(self):
        """Login as admin user"""
        print("\n🔐 Logging in as Admin...")
        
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
            self.log_test("Admin Token Retrieved", True, "Admin authentication successful")
            return True
        else:
            self.log_test("Admin Token Retrieved", False, "Failed to get admin token")
            return False

    def login_institution_admin(self):
        """Login as institution admin"""
        print("\n🏢 Logging in as Institution Admin...")
        
        login_data = {
            "email": "admin@testacademy.edu.my",
            "password": "Admin@123"
        }
        
        success, response = self.run_test(
            "Institution Admin Login", 
            "POST", 
            "auth/login", 
            200, 
            login_data
        )
        
        if success and 'access_token' in response:
            self.institution_token = response['access_token']
            self.log_test("Institution Token Retrieved", True, "Institution admin authentication successful")
            return True
        else:
            self.log_test("Institution Token Retrieved", False, "Failed to get institution admin token")
            return False

    def test_institution_certificate_verification(self):
        """Test Institution Certificate Public Verification"""
        print("\n🔍 Testing Institution Certificate Public Verification...")
        
        # Test with the specific certificate number from the request
        cert_number = "ACC-20260108-3FC3AE83"
        
        success, response = self.run_test(
            "Verify Institution Certificate", 
            "GET", 
            f"verify/institution/{cert_number}", 
            200
        )
        
        if success:
            # Check required fields in response (note: address is returned as institution_address)
            required_fields = ['valid', 'institution_name', 'registration_number', 'issue_date', 'expiry_date']
            address_field = 'institution_address'  # API returns address as institution_address
            missing_fields = []
            
            for field in required_fields:
                if field not in response:
                    missing_fields.append(field)
            
            # Check for address field (returned as institution_address)
            if address_field not in response:
                missing_fields.append('address (institution_address)')
            
            if not missing_fields:
                if response.get('valid') == True:
                    self.log_test("Certificate Verification Fields", True, f"All required fields present: {required_fields}")
                    self.log_test("Certificate Valid Status", True, f"Certificate is valid: {response.get('institution_name')}")
                else:
                    self.log_test("Certificate Valid Status", False, f"Certificate marked as invalid: {response}")
            else:
                self.log_test("Certificate Verification Fields", False, f"Missing fields: {missing_fields}")
        
        # Test with invalid certificate number
        success, response = self.run_test(
            "Verify Invalid Institution Certificate", 
            "GET", 
            "verify/institution/INVALID-CERT-123", 
            200
        )
        
        if success and response.get('valid') == False:
            self.log_test("Invalid Certificate Handling", True, "Invalid certificate correctly returned valid=false")
        else:
            self.log_test("Invalid Certificate Handling", False, "Invalid certificate not handled correctly")

    def test_super_admin_dashboard_stats(self):
        """Test Super Admin Dashboard Stats"""
        print("\n📊 Testing Super Admin Dashboard Stats...")
        
        if not self.admin_token:
            self.log_test("Dashboard Stats Test", False, "No admin token available")
            return False
        
        success, response = self.run_test(
            "Get Dashboard Stats", 
            "GET", 
            "dashboard/stats", 
            200,
            token=self.admin_token
        )
        
        if success:
            # Check for comprehensive stats as specified in the request
            # Stats are returned under 'stats' key
            if 'stats' in response:
                stats_data = response['stats']
                required_stats = [
                    'total_institutions', 'pending_institutions', 'active_institutions', 
                    'under_review_institutions', 'accredited_institutions',
                    'active_certificates', 'institution_certificates', 'total_certificates',
                    'scheduled_audits', 'completed_audits',
                    'active_enforcements', 'pending_appeals',
                    'total_users', 'total_candidates'
                ]
                
                missing_stats = []
                for stat in required_stats:
                    if stat not in stats_data:
                        missing_stats.append(stat)
                
                if not missing_stats:
                    self.log_test("Dashboard Stats Complete", True, f"All required stats present: {len(required_stats)} fields")
                    
                    # Validate some key stats are numbers
                    numeric_stats = ['total_institutions', 'total_users', 'total_certificates']
                    for stat in numeric_stats:
                        if isinstance(stats_data.get(stat), (int, float)):
                            self.log_test(f"Stat {stat} Valid", True, f"{stat}: {stats_data.get(stat)}")
                        else:
                            self.log_test(f"Stat {stat} Valid", False, f"{stat} is not numeric: {stats_data.get(stat)}")
                else:
                    self.log_test("Dashboard Stats Complete", False, f"Missing stats: {missing_stats}")
            else:
                self.log_test("Dashboard Stats Complete", False, "Stats data not found under 'stats' key")
        
        return success

    def test_institution_status_transitions(self):
        """Test Institution Status Transitions"""
        print("\n🔄 Testing Institution Status Transitions...")
        
        if not self.admin_token:
            self.log_test("Status Transitions Test", False, "No admin token available")
            return False
        
        # First, get list of institutions to work with
        success, response = self.run_test(
            "Get Institutions List", 
            "GET", 
            "staff/institutions", 
            200,
            token=self.admin_token
        )
        
        if not success or 'institutions' not in response:
            self.log_test("Institution Status Transitions", False, "Could not get institutions list")
            return False
        
        institutions = response['institutions']
        if not institutions:
            self.log_test("Institution Status Transitions", False, "No institutions available for testing")
            return False
        
        # Find an institution to test with (prefer pending status)
        test_institution = None
        for inst in institutions:
            if inst.get('accreditation_status') == 'pending':
                test_institution = inst
                break
        
        if not test_institution:
            # Use first available institution
            test_institution = institutions[0]
        
        institution_id = test_institution['id']
        original_status = test_institution.get('accreditation_status', 'unknown')
        
        print(f"  Testing with institution: {institution_id} (current status: {original_status})")
        
        # Test 1: pending -> active (account activation)
        success, response = self.run_test(
            "Transition pending → active", 
            "PUT", 
            f"staff/institutions/{institution_id}/accreditation", 
            200,
            {"status": "active"},
            token=self.admin_token
        )
        
        if success:
            self.log_test("Status Transition Success", True, "pending → active transition successful")
            
            # Verify status change by getting institutions list and finding our institution
            success, inst_list_response = self.run_test(
                "Verify Status Change", 
                "GET", 
                "staff/institutions", 
                200,
                token=self.admin_token
            )
            
            if success and 'institutions' in inst_list_response:
                institutions = inst_list_response['institutions']
                test_inst = next((inst for inst in institutions if inst['id'] == institution_id), None)
                if test_inst and test_inst.get('accreditation_status') == 'active':
                    self.log_test("Status Verification", True, "Status correctly updated to active")
                else:
                    current_status = test_inst.get('accreditation_status') if test_inst else 'institution not found'
                    self.log_test("Status Verification", False, f"Status not updated correctly: {current_status}")
            else:
                self.log_test("Status Verification", False, "Could not retrieve institutions list")
        
        # Test 2: active -> under_review (via audit scheduling)
        # First check if we can schedule an audit
        success, auditor_response = self.run_test(
            "Get Available Auditors", 
            "GET", 
            "staff/auditors", 
            200,
            token=self.admin_token
        )
        
        if success and 'auditors' in auditor_response and auditor_response['auditors']:
            auditor_id = auditor_response['auditors'][0]['id']
            
            audit_data = {
                "institution_id": institution_id,
                "auditor_id": auditor_id,
                "audit_type": "initial",
                "scheduled_date": "2025-02-15T10:00:00Z",
                "notes": "Test audit for status transition"
            }
            
            success, response = self.run_test(
                "Schedule Audit (Status Change)", 
                "POST", 
                "staff/audits", 
                200,
                audit_data,
                token=self.admin_token
            )
            
            if success:
                self.log_test("Audit Scheduling Success", True, "Audit scheduled successfully")
                
                # Check if status automatically changed to under_review by getting institutions list
                success, inst_list_response = self.run_test(
                    "Check Auto Status Update", 
                    "GET", 
                    "staff/institutions", 
                    200,
                    token=self.admin_token
                )
                
                if success and 'institutions' in inst_list_response:
                    institutions = inst_list_response['institutions']
                    test_inst = next((inst for inst in institutions if inst['id'] == institution_id), None)
                    if test_inst and test_inst.get('accreditation_status') == 'under_review':
                        self.log_test("Auto Status Update", True, "Status automatically updated to under_review")
                    else:
                        current_status = test_inst.get('accreditation_status') if test_inst else 'institution not found'
                        self.log_test("Auto Status Update", False, f"Status not auto-updated: {current_status}")
                else:
                    self.log_test("Auto Status Update", False, "Could not retrieve institutions list")
        else:
            self.log_test("Audit Scheduling Test", False, "No auditors available for testing")
        
        # Test 3: under_review -> approved (accreditation approval)
        success, response = self.run_test(
            "Transition under_review → approved", 
            "PUT", 
            f"staff/institutions/{institution_id}/accreditation", 
            200,
            {"status": "approved"},
            token=self.admin_token
        )
        
        if success:
            self.log_test("Approval Transition", True, "under_review → approved transition successful")
        
        # Test 4: approved -> accredited (certificate issuance)
        success, response = self.run_test(
            "Issue Accreditation Certificate", 
            "POST", 
            f"staff/institutions/{institution_id}/issue-accreditation-certificate", 
            200,
            token=self.admin_token
        )
        
        if success and 'certificate_number' in response:
            cert_number = response.get('certificate_number')
            self.log_test("Certificate Issuance", True, f"Certificate issued: {cert_number}")
            
            # Check if status changed to accredited by getting institutions list
            success, inst_list_response = self.run_test(
                "Check Final Status", 
                "GET", 
                "staff/institutions", 
                200,
                token=self.admin_token
            )
            
            if success and 'institutions' in inst_list_response:
                institutions = inst_list_response['institutions']
                test_inst = next((inst for inst in institutions if inst['id'] == institution_id), None)
                if test_inst and test_inst.get('accreditation_status') == 'accredited':
                    self.log_test("Final Status Update", True, "Status updated to accredited")
                else:
                    current_status = test_inst.get('accreditation_status') if test_inst else 'institution not found'
                    self.log_test("Final Status Update", False, f"Status not updated to accredited: {current_status}")
            else:
                self.log_test("Final Status Update", False, "Could not retrieve institutions list")
        else:
            self.log_test("Certificate Issuance", False, "Failed to issue certificate")
        
        return True

    def test_institution_dashboard_api(self):
        """Test Institution Dashboard API"""
        print("\n🏢 Testing Institution Dashboard API...")
        
        if not self.institution_token:
            self.log_test("Institution Dashboard Test", False, "No institution admin token available")
            return False
        
        success, response = self.run_test(
            "Get Institution Dashboard", 
            "GET", 
            "institution/dashboard", 
            200,
            token=self.institution_token
        )
        
        if success:
            # Check for required fields - institution data is nested under 'institution' key
            if 'institution' in response:
                institution_data = response['institution']
                required_fields = ['accreditation_status']
                optional_fields = ['accreditation_certificate_number']
                
                missing_required = []
                for field in required_fields:
                    if field not in institution_data:
                        missing_required.append(field)
                
                if not missing_required:
                    self.log_test("Dashboard Required Fields", True, f"Required fields present: {required_fields}")
                    
                    # Check accreditation status value
                    status = institution_data.get('accreditation_status')
                    valid_statuses = ['pending', 'active', 'under_review', 'approved', 'accredited', 'suspended']
                    if status in valid_statuses:
                        self.log_test("Accreditation Status Valid", True, f"Status: {status}")
                    else:
                        self.log_test("Accreditation Status Valid", False, f"Invalid status: {status}")
                    
                    # Check certificate number if accredited
                    if status == 'accredited':
                        cert_number = institution_data.get('accreditation_certificate_number')
                        if cert_number:
                            self.log_test("Certificate Number Present", True, f"Certificate: {cert_number}")
                        else:
                            self.log_test("Certificate Number Present", False, "Missing certificate number for accredited institution")
                    
                    # Check for other dashboard data
                    dashboard_fields = ['name', 'registration_number', 'contact_email']
                    present_fields = [field for field in dashboard_fields if field in institution_data]
                    self.log_test("Dashboard Data Fields", True, f"Present fields: {present_fields}")
                    
                else:
                    self.log_test("Dashboard Required Fields", False, f"Missing required fields: {missing_required}")
            else:
                self.log_test("Dashboard Required Fields", False, "Institution data not found in response")
        
        return success

    def run_comprehensive_tests(self):
        """Run all comprehensive institution workflow tests"""
        print("🚀 Starting Comprehensive Institution Workflow Tests")
        print(f"Testing against: {self.base_url}")
        print("=" * 70)
        
        # Login as admin and institution admin
        admin_login_success = self.login_admin()
        institution_login_success = self.login_institution_admin()
        
        # Test 1: Institution Certificate Public Verification
        self.test_institution_certificate_verification()
        
        # Test 2: Super Admin Dashboard Stats (requires admin token)
        if admin_login_success:
            self.test_super_admin_dashboard_stats()
        else:
            self.log_test("Super Admin Dashboard Stats", False, "Admin login failed")
        
        # Test 3: Institution Status Transitions (requires admin token)
        if admin_login_success:
            self.test_institution_status_transitions()
        else:
            self.log_test("Institution Status Transitions", False, "Admin login failed")
        
        # Test 4: Institution Dashboard API (requires institution admin token)
        if institution_login_success:
            self.test_institution_dashboard_api()
        else:
            self.log_test("Institution Dashboard API", False, "Institution admin login failed")
        
        # Print summary
        self.print_summary()
        
        return self.tests_passed == self.tests_run

    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 70)
        print("📊 COMPREHENSIVE INSTITUTION WORKFLOW TEST SUMMARY")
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
        
        # Show successful tests summary
        successful_tests = [t for t in self.test_results if t['success']]
        if successful_tests:
            print(f"\n✅ SUCCESSFUL TESTS ({len(successful_tests)}):")
            for test in successful_tests:
                print(f"  - {test['test_name']}")
        
        print("\n" + "=" * 70)

def main():
    """Main test execution"""
    tester = InstitutionWorkflowTester()
    
    try:
        success = tester.run_comprehensive_tests()
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n⚠️  Test execution interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Test execution failed: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())