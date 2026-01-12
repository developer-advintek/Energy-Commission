import React from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { ProtectedRoute, PublicRoute } from "./components/ProtectedRoute";
import { Toaster } from "./components/ui/sonner";

// Public Pages
import Home from "./pages/public/Home";
import VerifyCertificate from "./pages/public/VerifyCertificate";

// Auth Pages
import Login from "./pages/auth/Login";
import Register from "./pages/auth/Register";

// Candidate Pages
import CandidateDashboard from "./pages/candidate/Dashboard";
import ApplicationsList from "./pages/candidate/ApplicationsList";
import NewApplication from "./pages/candidate/NewApplication";
import ApplicationDetail from "./pages/candidate/ApplicationDetail";
import ExamBooking from "./pages/candidate/ExamBooking";

// Admin Pages
import AdminDashboard from "./pages/admin/Dashboard";
import UserManagement from "./pages/admin/UserManagement";
import RoleManagement from "./pages/admin/RoleManagement";
import ExamTypeManagement from "./pages/admin/ExamTypeManagement";
import ExamSessionManagement from "./pages/admin/ExamSessionManagement";
import ExamManagement from "./pages/admin/ExamManagement";
import AuditLogs from "./pages/admin/AuditLogs";

// Staff Pages
import StaffDashboard from "./pages/staff/Dashboard";
import StaffApplications from "./pages/staff/Applications";
import StaffApplicationDetail from "./pages/staff/ApplicationDetail";
import QuestionBank from "./pages/staff/QuestionBank";
import ExamSessionDetail from "./pages/staff/ExamSessionDetail";
import InterviewSessions from "./pages/staff/InterviewSessions";
import InterviewSessionDetail from "./pages/staff/InterviewSessionDetail";
import RescheduleManagement from "./pages/staff/RescheduleManagement";
import StaffResults from "./pages/staff/Results";
import InterviewResults from "./pages/staff/InterviewResults";
import InstitutionManagement from "./pages/staff/InstitutionManagement";
import EnforcementManagement from "./pages/staff/EnforcementManagement";
import AuditManagement from "./pages/staff/AuditManagement";
import StaffBatchManagement from "./pages/staff/BatchManagement";
import FCCManagement from "./pages/staff/FCCManagement";

// Admin Pages
import SystemOverview from "./pages/admin/SystemOverview";

// Candidate Additional Pages
import CertificatesPage from "./pages/candidate/Certificates";
import ResultsPage from "./pages/candidate/Results";
import FCCApplications from "./pages/candidate/FCCApplications";
import CandidateInterviews from "./pages/candidate/Interviews";
import BookingsPage from "./pages/candidate/Bookings";
import CandidateAppeals from "./pages/candidate/Appeals";

// Interviewer Pages
import InterviewerDashboardPage from "./pages/interviewer/Dashboard";

// Institution Pages
import InstitutionRegister from "./pages/institution/Register";
import InstitutionDashboard from "./pages/institution/Dashboard";
import StudentBatches from "./pages/institution/StudentBatches";
import InstitutionAccreditation from "./pages/institution/Accreditation";
import InstitutionAudits from "./pages/institution/Audits";
import InstitutionAppeals from "./pages/institution/Appeals";

// Public FCC Registration
import FCCRegister from "./pages/public/FCCRegister";

// Auditor Pages
import AuditorDashboard from "./pages/auditor/AuditorDashboard";

// Common Pages
import ProfilePage from "./pages/common/Profile";

const UnauthorizedPage = () => (
  <div className="min-h-screen flex items-center justify-center bg-neutral-50">
    <div className="text-center">
      <h1 className="text-4xl font-heading font-bold text-neutral-900 mb-4">403</h1>
      <p className="text-neutral-600 mb-6">You don't have permission to access this page.</p>
      <a href="/" className="text-primary-900 hover:underline">Go back home</a>
    </div>
  </div>
);

const NotFoundPage = () => (
  <div className="min-h-screen flex items-center justify-center bg-neutral-50">
    <div className="text-center">
      <h1 className="text-4xl font-heading font-bold text-neutral-900 mb-4">404</h1>
      <p className="text-neutral-600 mb-6">Page not found.</p>
      <a href="/" className="text-primary-900 hover:underline">Go back home</a>
    </div>
  </div>
);

function App() {
  return (
    <AuthProvider>
      <div className="App">
        <BrowserRouter>
          <Routes>
            {/* Public Routes */}
            <Route path="/" element={<Home />} />
            <Route path="/verify" element={<VerifyCertificate />} />
            <Route path="/verify/:certNumber" element={<VerifyCertificate />} />
            
            {/* Auth Routes */}
            <Route path="/login" element={
              <PublicRoute>
                <Login />
              </PublicRoute>
            } />
            <Route path="/register" element={
              <PublicRoute>
                <Register />
              </PublicRoute>
            } />

            {/* Admin Routes */}
            <Route path="/admin" element={
              <ProtectedRoute allowedRoles={['super_admin']}>
                <AdminDashboard />
              </ProtectedRoute>
            } />
            <Route path="/admin/system-overview" element={
              <ProtectedRoute allowedRoles={['super_admin']}>
                <SystemOverview />
              </ProtectedRoute>
            } />
            <Route path="/admin/users" element={
              <ProtectedRoute allowedRoles={['super_admin']}>
                <UserManagement />
              </ProtectedRoute>
            } />
            <Route path="/admin/roles" element={
              <ProtectedRoute allowedRoles={['super_admin']}>
                <RoleManagement />
              </ProtectedRoute>
            } />
            <Route path="/admin/exam-types" element={
              <ProtectedRoute allowedRoles={['super_admin']}>
                <ExamTypeManagement />
              </ProtectedRoute>
            } />
            <Route path="/admin/exams" element={
              <ProtectedRoute allowedRoles={['super_admin', 'st_staff']}>
                <ExamManagement />
              </ProtectedRoute>
            } />
            <Route path="/admin/exam-sessions" element={
              <ProtectedRoute allowedRoles={['super_admin']}>
                <ExamSessionManagement />
              </ProtectedRoute>
            } />
            <Route path="/admin/audit-logs" element={
              <ProtectedRoute allowedRoles={['super_admin']}>
                <AuditLogs />
              </ProtectedRoute>
            } />

            {/* Staff Routes */}
            <Route path="/staff" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <StaffDashboard />
              </ProtectedRoute>
            } />
            <Route path="/staff/applications" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <StaffApplications />
              </ProtectedRoute>
            } />
            <Route path="/staff/applications/:id" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <StaffApplicationDetail />
              </ProtectedRoute>
            } />
            <Route path="/staff/exam-sessions" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <ExamSessionManagement />
              </ProtectedRoute>
            } />
            <Route path="/staff/exam-sessions/:sessionId" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <ExamSessionDetail />
              </ProtectedRoute>
            } />
            <Route path="/staff/question-bank" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <QuestionBank />
              </ProtectedRoute>
            } />
            <Route path="/staff/interview-sessions" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <InterviewSessions />
              </ProtectedRoute>
            } />
            <Route path="/staff/interview-sessions/:sessionId" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <InterviewSessionDetail />
              </ProtectedRoute>
            } />
            <Route path="/staff/reschedule-requests" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <RescheduleManagement />
              </ProtectedRoute>
            } />
            <Route path="/staff/batches" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <StaffBatchManagement />
              </ProtectedRoute>
            } />
            <Route path="/staff/fcc" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <FCCManagement />
              </ProtectedRoute>
            } />
            <Route path="/staff/results" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <StaffResults />
              </ProtectedRoute>
            } />
            <Route path="/staff/interview-results" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <InterviewResults />
              </ProtectedRoute>
            } />
            <Route path="/staff/institutions" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <InstitutionManagement />
              </ProtectedRoute>
            } />
            <Route path="/staff/enforcement" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <EnforcementManagement />
              </ProtectedRoute>
            } />
            <Route path="/staff/audits" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <AuditManagement />
              </ProtectedRoute>
            } />

            {/* Candidate Routes */}
            <Route path="/candidate" element={
              <ProtectedRoute allowedRoles={['candidate']}>
                <CandidateDashboard />
              </ProtectedRoute>
            } />
            <Route path="/candidate/applications" element={
              <ProtectedRoute allowedRoles={['candidate']}>
                <ApplicationsList />
              </ProtectedRoute>
            } />
            <Route path="/candidate/applications/new" element={
              <ProtectedRoute allowedRoles={['candidate']}>
                <NewApplication />
              </ProtectedRoute>
            } />
            <Route path="/candidate/applications/:id" element={
              <ProtectedRoute allowedRoles={['candidate']}>
                <ApplicationDetail />
              </ProtectedRoute>
            } />
            <Route path="/candidate/applications/:id/book" element={
              <ProtectedRoute allowedRoles={['candidate']}>
                <ExamBooking />
              </ProtectedRoute>
            } />
            <Route path="/candidate/bookings" element={
              <ProtectedRoute allowedRoles={['candidate']}>
                <BookingsPage />
              </ProtectedRoute>
            } />
            <Route path="/candidate/results" element={
              <ProtectedRoute allowedRoles={['candidate']}>
                <ResultsPage />
              </ProtectedRoute>
            } />
            <Route path="/candidate/certificates" element={
              <ProtectedRoute allowedRoles={['candidate']}>
                <CertificatesPage />
              </ProtectedRoute>
            } />
            <Route path="/candidate/interviews" element={
              <ProtectedRoute allowedRoles={['candidate']}>
                <CandidateInterviews />
              </ProtectedRoute>
            } />
            <Route path="/candidate/appeals" element={
              <ProtectedRoute allowedRoles={['candidate']}>
                <CandidateAppeals />
              </ProtectedRoute>
            } />
            <Route path="/candidate/fcc" element={
              <ProtectedRoute allowedRoles={['candidate']}>
                <FCCApplications />
              </ProtectedRoute>
            } />

            {/* Institution Public Route */}
            <Route path="/institution/register" element={<InstitutionRegister />} />

            {/* FCC Public Registration Route */}
            <Route path="/fcc/register" element={<FCCRegister />} />

            {/* Institution Routes */}
            <Route path="/institution" element={
              <ProtectedRoute allowedRoles={['institution_admin']}>
                <InstitutionDashboard />
              </ProtectedRoute>
            } />
            <Route path="/institution/batches" element={
              <ProtectedRoute allowedRoles={['institution_admin']}>
                <StudentBatches />
              </ProtectedRoute>
            } />
            <Route path="/institution/accreditation" element={
              <ProtectedRoute allowedRoles={['institution_admin']}>
                <InstitutionAccreditation />
              </ProtectedRoute>
            } />
            <Route path="/institution/audits" element={
              <ProtectedRoute allowedRoles={['institution_admin']}>
                <InstitutionAudits />
              </ProtectedRoute>
            } />
            <Route path="/institution/appeals" element={
              <ProtectedRoute allowedRoles={['institution_admin']}>
                <InstitutionAppeals />
              </ProtectedRoute>
            } />

            {/* Interviewer Routes */}
            <Route path="/interviewer" element={
              <ProtectedRoute allowedRoles={['interviewer']}>
                <InterviewerDashboardPage />
              </ProtectedRoute>
            } />
            <Route path="/interviewer/*" element={
              <ProtectedRoute allowedRoles={['interviewer']}>
                <InterviewerDashboardPage />
              </ProtectedRoute>
            } />

            {/* Auditor Routes */}
            <Route path="/auditor" element={
              <ProtectedRoute allowedRoles={['auditor']}>
                <AuditorDashboard />
              </ProtectedRoute>
            } />
            <Route path="/auditor/*" element={
              <ProtectedRoute allowedRoles={['auditor']}>
                <AuditorDashboard />
              </ProtectedRoute>
            } />

            {/* Profile Route - Accessible by all authenticated users */}
            <Route path="/profile" element={
              <ProtectedRoute allowedRoles={['super_admin', 'st_staff', 'candidate', 'institution_admin', 'interviewer', 'auditor']}>
                <ProfilePage />
              </ProtectedRoute>
            } />

            {/* Error Pages */}
            <Route path="/unauthorized" element={<UnauthorizedPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </BrowserRouter>
        <Toaster position="top-right" />
      </div>
    </AuthProvider>
  );
}

export default App;
