import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export const ProtectedRoute = ({ children, allowedRoles = [] }) => {
  const { isAuthenticated, loading, activeRole, getUserRole } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-neutral-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-900 mx-auto"></div>
          <p className="mt-4 text-neutral-600">Loading...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  // RBAC Enforcement: Check if user's ACTIVE role is allowed
  if (allowedRoles.length > 0) {
    // Use activeRole (the role user selected at login) for authorization
    const currentRole = activeRole || getUserRole();
    if (!currentRole || !allowedRoles.includes(currentRole)) {
      // User's active role is not authorized for this route
      return <Navigate to="/unauthorized" replace />;
    }
  }

  return children;
};

export const PublicRoute = ({ children }) => {
  const { isAuthenticated, loading, activeRole, getUserRole } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-neutral-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-900 mx-auto"></div>
          <p className="mt-4 text-neutral-600">Loading...</p>
        </div>
      </div>
    );
  }

  if (isAuthenticated) {
    // Use active role (selected at login) for redirection
    const role = activeRole || getUserRole();
    const dashboardRoutes = {
      super_admin: '/admin',
      st_staff: '/staff',
      candidate: '/candidate',
      institution_admin: '/institution',
      interviewer: '/interviewer',
      auditor: '/auditor',
    };
    return <Navigate to={dashboardRoutes[role] || '/candidate'} replace />;
  }

  return children;
};
