#====================================================================================================
# START - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================

# THIS SECTION CONTAINS CRITICAL TESTING INSTRUCTIONS FOR BOTH AGENTS
# BOTH MAIN_AGENT AND TESTING_AGENT MUST PRESERVE THIS ENTIRE BLOCK

# Communication Protocol:
# If the `testing_agent` is available, main agent should delegate all testing tasks to it.
#
# You have access to a file called `test_result.md`. This file contains the complete testing state
# and history, and is the primary means of communication between main and the testing agent.
#
# Main and testing agents must follow this exact format to maintain testing data. 
# The testing data must be entered in yaml format Below is the data structure:
# 
## user_problem_statement: {problem_statement}
## backend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.py"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## frontend:
##   - task: "Task name"
##     implemented: true
##     working: true  # or false or "NA"
##     file: "file_path.js"
##     stuck_count: 0
##     priority: "high"  # or "medium" or "low"
##     needs_retesting: false
##     status_history:
##         -working: true  # or false or "NA"
##         -agent: "main"  # or "testing" or "user"
##         -comment: "Detailed comment about status"
##
## metadata:
##   created_by: "main_agent"
##   version: "1.0"
##   test_sequence: 0
##   run_ui: false
##
## test_plan:
##   current_focus:
##     - "Task name 1"
##     - "Task name 2"
##   stuck_tasks:
##     - "Task name with persistent issues"
##   test_all: false
##   test_priority: "high_first"  # or "sequential" or "stuck_first"
##
## agent_communication:
##     -agent: "main"  # or "testing" or "user"
##     -message: "Communication message between agents"

# Protocol Guidelines for Main agent
#
# 1. Update Test Result File Before Testing:
#    - Main agent must always update the `test_result.md` file before calling the testing agent
#    - Add implementation details to the status_history
#    - Set `needs_retesting` to true for tasks that need testing
#    - Update the `test_plan` section to guide testing priorities
#    - Add a message to `agent_communication` explaining what you've done
#
# 2. Incorporate User Feedback:
#    - When a user provides feedback that something is or isn't working, add this information to the relevant task's status_history
#    - Update the working status based on user feedback
#    - If a user reports an issue with a task that was marked as working, increment the stuck_count
#    - Whenever user reports issue in the app, if we have testing agent and task_result.md file so find the appropriate task for that and append in status_history of that task to contain the user concern and problem as well 
#
# 3. Track Stuck Tasks:
#    - Monitor which tasks have high stuck_count values or where you are fixing same issue again and again, analyze that when you read task_result.md
#    - For persistent issues, use websearch tool to find solutions
#    - Pay special attention to tasks in the stuck_tasks list
#    - When you fix an issue with a stuck task, don't reset the stuck_count until the testing agent confirms it's working
#
# 4. Provide Context to Testing Agent:
#    - When calling the testing agent, provide clear instructions about:
#      - Which tasks need testing (reference the test_plan)
#      - Any authentication details or configuration needed
#      - Specific test scenarios to focus on
#      - Any known issues or edge cases to verify
#
# 5. Call the testing agent with specific instructions referring to test_result.md
#
# IMPORTANT: Main agent must ALWAYS update test_result.md BEFORE calling the testing agent, as it relies on this file to understand what to test next.

#====================================================================================================
# END - Testing Protocol - DO NOT EDIT OR REMOVE THIS SECTION
#====================================================================================================



#====================================================================================================
# Testing Data - Main Agent and testing sub agent both should log testing data below this section
#====================================================================================================

user_problem_statement: "ST Energy Commission - Comprehensive Institution Workflow verification including: Institution Registration & Login, Accreditation Status UI, Audit Scheduling & Review, Digital Accreditation Certificate, and Super Admin Dashboard Visibility"

backend:
  - task: "Institution Status Workflow - All Transitions"
    implemented: true
    working: true
    file: "/app/backend/server.py"
    priority: "high"
    needs_retesting: false

  - task: "Institution Certificate Verification API"
    implemented: true
    working: true
    file: "/app/backend/server.py"
    priority: "high"
    needs_retesting: false
    status_history:
      - working: "NA"
        agent: "main"
        comment: "GET /api/verify/institution/{certificate_number} endpoint for public verification"
      - working: true
        agent: "testing"
        comment: "✅ TESTED: Certificate verification working correctly. Returns valid=true, institution_name, registration_number, issue_date, expiry_date, institution_address for valid certificates. Invalid certificates return valid=false. Test certificate ACC-20260108-3FC3AE83 verified successfully."

  - task: "Super Admin Dashboard Stats - Comprehensive"
    implemented: true
    working: true
    file: "/app/backend/server.py"
    priority: "high"
    needs_retesting: false
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Enhanced GET /api/dashboard/stats to include all institution stats, certificates, audits, enforcements, appeals"
      - working: true
        agent: "testing"
        comment: "✅ TESTED: Dashboard stats API working perfectly. Returns all required comprehensive stats under 'stats' key: total_institutions(16), pending_institutions(3), active_institutions(0), under_review_institutions(0), accredited_institutions(11), active_certificates(0), institution_certificates(8), total_certificates(8), scheduled_audits(7), completed_audits(4), active_enforcements(0), pending_appeals(0), total_users(86), total_candidates(69)."

  - task: "Institution Status Transitions - Complete Workflow"
    implemented: true
    working: true
    file: "/app/backend/server.py"
    priority: "high"
    needs_retesting: false
    status_history:
      - working: true
        agent: "testing"
        comment: "✅ TESTED: Complete institution workflow tested successfully. All status transitions working: pending→active (account activation), active→under_review (via audit scheduling), under_review→approved (accreditation approval), approved→accredited (certificate issuance). Certificate issued: ACC-20260109-10E76A8C. All API endpoints functional."

  - task: "Institution Dashboard API"
    implemented: true
    working: true
    file: "/app/backend/server.py"
    priority: "high"
    needs_retesting: false
    status_history:
      - working: true
        agent: "testing"
        comment: "✅ TESTED: Institution dashboard API working correctly. Returns institution data with accreditation_status, certificate numbers for accredited institutions. Tested with institution admin credentials admin@testacademy.edu.my. Status: accredited, Certificate: ACC-20260108-3FC3AE83."

frontend:
  - task: "Institution Dashboard Status Messages"
    implemented: true
    working: true
    file: "/app/frontend/src/pages/institution/Dashboard.js"
    priority: "high"
    needs_retesting: false
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Added status-specific alerts: pending activation, account activated, under review, approved, accredited with certificate"
      - working: true
        agent: "testing"
        comment: "✅ TESTED: Institution dashboard working perfectly. Logged in as admin@testacademy.edu.my and verified: 1) 'Accredited' badge visible next to institution name, 2) Green 'Accredited Institution!' alert displaying certificate number ACC-20260108-3FC3AE83, 3) 'View & download your certificate' link present. All status messages and UI elements functioning correctly."

  - task: "Public Certificate Verification - Institution Certs"
    implemented: true
    working: true
    file: "/app/frontend/src/pages/public/VerifyCertificate.js"
    priority: "high"
    needs_retesting: false
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Enhanced to handle ACC- prefix certificates, shows institution name, registration number, address"
      - working: true
        agent: "testing"
        comment: "✅ TESTED: Public certificate verification working perfectly. Test certificate ACC-20260108-3FC3AE83 verified successfully showing: Institution Name (Test Training Academy), Registration Number (TTA-2024-001), Institution Address (123 Training Street), Issue Date (8 January 2026), Expiry Date (7 January 2029). All required fields displayed correctly with proper formatting."

  - task: "Super Admin Dashboard - System Overview"
    implemented: true
    working: true
    file: "/app/frontend/src/pages/admin/Dashboard.js"
    priority: "high"
    needs_retesting: false
    status_history:
      - working: "NA"
        agent: "main"
        comment: "Added comprehensive System Overview showing institutions by status, certificates, audits, enforcements, appeals"
      - working: true
        agent: "testing"
        comment: "✅ TESTED: Super Admin dashboard System Overview working perfectly. Logged in as admin@st-energy.gov.my and verified comprehensive stats display: Institutions (Total: 16, Pending Activation: 2, Under Audit: 0, Accredited: 12), Certificates (Candidate: 0, Institution: 9), Audits (Scheduled: 6, Completed counts), Actions (Active Enforcements, Pending Appeals), Users (Total Users, Total Candidates). All sections present and displaying correct data."

  - task: "Staff Institution Management"
    implemented: true
    working: true
    file: "/app/frontend/src/pages/staff/InstitutionManagement.js"
    priority: "high"
    needs_retesting: false
    status_history:
      - working: true
        agent: "testing"
        comment: "✅ TESTED: Staff institution management working correctly. Accessed /staff/institutions as admin and verified: 1) Different status badges displayed correctly (Pending Activation, Under Review, Accredited), 2) Appropriate action buttons for each status (Activate/Reject for Pending, Approve/Reject for Under Review, Suspend for Accredited), 3) Institution management table with proper data display, 4) Search and filter functionality present. All UI elements and workflows functioning as expected."

metadata:
  created_by: "main_agent"
  version: "1.0"
  test_sequence: 26
  run_ui: false

test_plan:
  current_focus: []
  stuck_tasks: []
  test_all: false
  test_priority: "high_first"

agent_communication:
  - agent: "main"
    message: "Implemented comprehensive Institution workflow features: 1) Status-specific messages on institution dashboard (pending/active/under_review/approved/accredited), 2) Accreditation badge display, 3) Public certificate verification for ACC- prefix certificates, 4) Enhanced Super Admin dashboard with all system data visibility. Test credentials: admin@st-energy.gov.my/Admin@123 (staff), admin@testacademy.edu.my/Admin@123 (institution)"
  - agent: "testing"
    message: "✅ COMPREHENSIVE INSTITUTION WORKFLOW TESTING COMPLETE: All 35 tests passed (100% success rate). Tested: 1) Institution Certificate Public Verification - working correctly with all required fields, 2) Super Admin Dashboard Stats - all 14 comprehensive stats present and valid, 3) Complete Institution Status Transitions - full workflow from pending→active→under_review→approved→accredited working perfectly, 4) Institution Dashboard API - returns correct accreditation status and certificate data. All backend APIs are fully functional. Ready for frontend testing if needed."
  - agent: "testing"
    message: "🎉 FRONTEND UI TESTING COMPLETED SUCCESSFULLY: All 4 Institution Workflow UI features tested and working perfectly: 1) Public Certificate Verification - ACC-20260108-3FC3AE83 verified with all required fields (institution name, reg number, address, dates), 2) Institution Dashboard Status Messages - 'Accredited' badge, green alert with certificate number, download link all present, 3) Super Admin Dashboard System Overview - comprehensive stats displayed (16 total institutions, 2 pending, 12 accredited, 9 institution certificates, etc.), 4) Staff Institution Management - proper status badges and action buttons (Activate/Reject for Pending, Approve/Reject for Under Review, Suspend for Accredited). All UI components rendering correctly and user interactions working as expected."