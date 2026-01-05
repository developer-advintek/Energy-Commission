import React, { createContext, useContext, useState, useEffect, useRef } from 'react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const AuthContext = createContext(null);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(() => localStorage.getItem('token'));
  const [activeRole, setActiveRoleState] = useState(() => localStorage.getItem('active_role'));
  const [loading, setLoading] = useState(true);
  const [requiresMfa, setRequiresMfa] = useState(false);
  const [pendingMfaUserId, setPendingMfaUserId] = useState(null);
  
  // Track if initial auth check is done
  const initialAuthCheck = useRef(false);

  const api = axios.create({
    baseURL: API,
    headers: {
      'Content-Type': 'application/json',
    },
  });

  // Add token to requests
  api.interceptors.request.use((config) => {
    const storedToken = localStorage.getItem('token');
    if (storedToken) {
      config.headers.Authorization = `Bearer ${storedToken}`;
    }
    return config;
  });

  // Handle 401 errors - but don't logout on initial load failure
  api.interceptors.response.use(
    (response) => response,
    (error) => {
      if (error.response?.status === 401 && initialAuthCheck.current) {
        // Only logout if this is not the initial auth check
        logout();
      }
      return Promise.reject(error);
    }
  );

  // Fetch user profile on mount if token exists
  useEffect(() => {
    const initializeAuth = async () => {
      const storedToken = localStorage.getItem('token');
      const storedActiveRole = localStorage.getItem('active_role');
      
      if (!storedToken) {
        setLoading(false);
        initialAuthCheck.current = true;
        return;
      }

      try {
        const response = await api.get('/auth/me');
        setUser(response.data);
        setToken(storedToken);
        
        // Restore active role from storage or use first role
        if (storedActiveRole) {
          setActiveRoleState(storedActiveRole);
        } else if (response.data.active_role) {
          setActiveRoleState(response.data.active_role);
          localStorage.setItem('active_role', response.data.active_role);
        } else if (response.data.roles && response.data.roles.length > 0) {
          const defaultRole = response.data.roles[0].role_type;
          setActiveRoleState(defaultRole);
          localStorage.setItem('active_role', defaultRole);
        }
      } catch (error) {
        console.error('Failed to fetch user on init:', error);
        // Clear invalid token
        localStorage.removeItem('token');
        localStorage.removeItem('mfa_token');
        localStorage.removeItem('active_role');
        setToken(null);
        setUser(null);
        setActiveRoleState(null);
      } finally {
        setLoading(false);
        initialAuthCheck.current = true;
      }
    };

    initializeAuth();
  }, []); // Only run once on mount

  const login = async (email, password) => {
    const response = await api.post('/auth/login', { email, password });
    const { access_token, user: userData, requires_mfa } = response.data;

    if (requires_mfa) {
      setRequiresMfa(true);
      setPendingMfaUserId(userData.id);
      localStorage.setItem('mfa_token', access_token);
      return { requiresMfa: true, user: userData, access_token };
    }

    // Don't set token yet - wait for role selection
    // This ensures the user must select a role before accessing any dashboard
    return { requiresMfa: false, user: userData, access_token };
  };

  // Set active role after authentication
  const setActiveRole = async (roleType, authToken = token) => {
    // Call backend to set active role and get new token with active_role embedded
    const response = await api.post('/auth/set-active-role', 
      { role_type: roleType },
      { headers: { Authorization: `Bearer ${authToken}` } }
    );
    
    const { access_token: newToken, user: userData } = response.data;
    
    // Now store the token and role
    localStorage.setItem('token', newToken);
    localStorage.setItem('active_role', roleType);
    setToken(newToken);
    setUser(userData);
    setActiveRoleState(roleType);
    
    return { user: userData, active_role: roleType };
  };

  const verifyMfa = async (otpCode) => {
    const mfaToken = localStorage.getItem('mfa_token');
    const response = await api.post('/auth/verify-mfa', {
      user_id: pendingMfaUserId,
      otp_code: otpCode,
    }, {
      headers: { Authorization: `Bearer ${mfaToken}` }
    });

    const { access_token, user: userData } = response.data;
    localStorage.removeItem('mfa_token');
    
    // Don't set token yet - wait for role selection
    setRequiresMfa(false);
    setPendingMfaUserId(null);
    
    return { user: userData, access_token };
  };

  const register = async (userData) => {
    const response = await api.post('/auth/register', userData);
    const { access_token, user: newUser } = response.data;
    
    // For registration, auto-set role to candidate
    localStorage.setItem('token', access_token);
    localStorage.setItem('active_role', 'candidate');
    setToken(access_token);
    setUser(newUser);
    setActiveRoleState('candidate');
    
    return newUser;
  };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('mfa_token');
    localStorage.removeItem('active_role');
    setToken(null);
    setUser(null);
    setActiveRoleState(null);
    setRequiresMfa(false);
    setPendingMfaUserId(null);
  };

  const setupMfa = async () => {
    const response = await api.post('/auth/setup-mfa');
    return response.data;
  };

  const enableMfa = async (otpCode) => {
    const response = await api.post(`/auth/enable-mfa?otp_code=${otpCode}`);
    return response.data;
  };

  // Get the user's currently active role (selected at login)
  const getUserRole = () => {
    // Return the active role that was selected at login
    if (activeRole) return activeRole;
    // Fallback: if no active role, use first assigned role
    if (!user || !user.roles || user.roles.length === 0) return null;
    return user.roles[0].role_type;
  };

  const hasRole = (roleType) => {
    if (!user || !user.roles) return false;
    return user.roles.some(role => role.role_type === roleType);
  };

  // Check if current active role matches
  const isActiveRole = (roleType) => {
    return activeRole === roleType;
  };

  const value = {
    user,
    token,
    activeRole,
    loading,
    requiresMfa,
    login,
    setActiveRole,
    verifyMfa,
    register,
    logout,
    setupMfa,
    enableMfa,
    getUserRole,
    hasRole,
    isActiveRole,
    api,
    isAuthenticated: !!token && !!user && !!activeRole,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export default AuthContext;
