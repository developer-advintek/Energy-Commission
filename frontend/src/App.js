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

// Admin Pages
import AdminDashboard from "./pages/admin/Dashboard";

// Staff Pages
import StaffApplications from "./pages/staff/Applications";

// Placeholder pages for other roles
const StaffDashboard = () => (
  <div className="p-8">
    <h1 className="text-2xl font-bold">Staff Dashboard</h1>
    <p>Coming soon...</p>
  </div>
);

const InstitutionDashboard = () => (
  <div className="p-8">
    <h1 className="text-2xl font-bold">Institution Dashboard</h1>
    <p>Coming soon...</p>
  </div>
);

const InterviewerDashboard = () => (
  <div className="p-8">
    <h1 className="text-2xl font-bold">Interviewer Dashboard</h1>
    <p>Coming soon...</p>
  </div>
);

const AuditorDashboard = () => (
  <div className="p-8">
    <h1 className="text-2xl font-bold">Auditor Dashboard</h1>
    <p>Coming soon...</p>
  </div>
);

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
            <Route path="/admin/*" element={
              <ProtectedRoute allowedRoles={['super_admin']}>
                <AdminDashboard />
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
            <Route path="/staff/*" element={
              <ProtectedRoute allowedRoles={['st_staff', 'super_admin']}>
                <StaffDashboard />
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
            <Route path="/candidate/*" element={
              <ProtectedRoute allowedRoles={['candidate']}>
                <CandidateDashboard />
              </ProtectedRoute>
            } />

            {/* Institution Routes */}
            <Route path="/institution" element={
              <ProtectedRoute allowedRoles={['institution']}>
                <InstitutionDashboard />
              </ProtectedRoute>
            } />
            <Route path="/institution/*" element={
              <ProtectedRoute allowedRoles={['institution']}>
                <InstitutionDashboard />
              </ProtectedRoute>
            } />

            {/* Interviewer Routes */}
            <Route path="/interviewer" element={
              <ProtectedRoute allowedRoles={['interviewer']}>
                <InterviewerDashboard />
              </ProtectedRoute>
            } />
            <Route path="/interviewer/*" element={
              <ProtectedRoute allowedRoles={['interviewer']}>
                <InterviewerDashboard />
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
