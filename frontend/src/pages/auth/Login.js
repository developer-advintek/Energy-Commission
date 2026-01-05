import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { InputOTP, InputOTPGroup, InputOTPSlot } from '../../components/ui/input-otp';
import { Eye, EyeOff, AlertCircle, ArrowLeft, Shield, Users, Building2, ClipboardCheck, GraduationCap, Briefcase } from 'lucide-react';

const roleInfo = {
  super_admin: { 
    label: 'Super Admin', 
    icon: Shield, 
    color: 'bg-red-100 text-red-700 border-red-200',
    desc: 'Full system access'
  },
  st_staff: { 
    label: 'ST Staff', 
    icon: Briefcase, 
    color: 'bg-blue-100 text-blue-700 border-blue-200',
    desc: 'Application review & management'
  },
  candidate: { 
    label: 'Candidate', 
    icon: GraduationCap, 
    color: 'bg-green-100 text-green-700 border-green-200',
    desc: 'Exam applications & certificates'
  },
  institution: { 
    label: 'Institution Admin', 
    icon: Building2, 
    color: 'bg-purple-100 text-purple-700 border-purple-200',
    desc: 'Accreditation & student batches'
  },
  interviewer: { 
    label: 'Interviewer', 
    icon: Users, 
    color: 'bg-yellow-100 text-yellow-700 border-yellow-200',
    desc: 'Interview sessions & evaluations'
  },
  auditor: { 
    label: 'Auditor', 
    icon: ClipboardCheck, 
    color: 'bg-orange-100 text-orange-700 border-orange-200',
    desc: 'Audit scheduling & reports'
  },
};

const Login = () => {
  const { login, verifyMfa, requiresMfa, setActiveRole } = useAuth();
  const navigate = useNavigate();
  
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [otpCode, setOtpCode] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  
  // Role selection after login
  const [showRoleSelection, setShowRoleSelection] = useState(false);
  const [userRoles, setUserRoles] = useState([]);
  const [userData, setUserData] = useState(null);
  const [accessToken, setAccessToken] = useState(null);

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const result = await login(email, password);
      
      if (result.requiresMfa) {
        // MFA flow handled in parent
        return;
      }
      
      const roles = result.user.roles || [];
      
      if (roles.length > 1) {
        // Multiple roles - show selection AFTER authentication
        setUserRoles(roles);
        setUserData(result.user);
        setAccessToken(result.access_token);
        setShowRoleSelection(true);
      } else if (roles.length === 1) {
        // Single role - auto-select and set active role
        await handleRoleSelect(roles[0].role_type, result.access_token);
      } else {
        // No roles assigned - this should not happen, show error
        setError('No roles assigned to your account. Please contact administrator.');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed. Please check your credentials.');
    } finally {
      setLoading(false);
    }
  };

  const handleRoleSelect = async (roleType, token = accessToken) => {
    try {
      setLoading(true);
      // Set the active role in backend and get new token with active_role
      await setActiveRole(roleType, token);
      
      // Navigate to appropriate dashboard
      const routes = {
        super_admin: '/admin',
        st_staff: '/staff',
        candidate: '/candidate',
        institution: '/institution',
        interviewer: '/interviewer',
        auditor: '/auditor',
      };
      navigate(routes[roleType] || '/candidate');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to set role. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleMfaVerify = async () => {
    if (otpCode.length !== 6) {
      setError('Please enter a 6-digit code');
      return;
    }

    setError('');
    setLoading(true);

    try {
      const result = await verifyMfa(otpCode);
      const roles = result.user?.roles || [];
      
      if (roles.length > 1) {
        setUserRoles(roles);
        setUserData(result.user);
        setAccessToken(result.access_token);
        setShowRoleSelection(true);
      } else if (roles.length === 1) {
        await handleRoleSelect(roles[0].role_type, result.access_token);
      } else {
        setError('No roles assigned to your account. Please contact administrator.');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid verification code');
      setOtpCode('');
    } finally {
      setLoading(false);
    }
  };

  // Role Selection Screen (AFTER successful authentication)
  if (showRoleSelection) {
    return (
      <div className="min-h-screen bg-neutral-50 flex items-center justify-center p-4">
        <Card className="w-full max-w-lg">
          <CardHeader className="text-center">
            <div className="mx-auto w-12 h-12 bg-primary-100 rounded-full flex items-center justify-center mb-4">
              <Users className="w-6 h-6 text-primary-900" />
            </div>
            <CardTitle className="font-heading">Select Your Role</CardTitle>
            <CardDescription>
              Welcome, {userData?.first_name}! You have access to multiple roles. Please select which dashboard you'd like to access.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {error && (
              <Alert variant="destructive" className="mb-4">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}
            <div className="space-y-3">
              {userRoles.map((role) => {
                const info = roleInfo[role.role_type] || { label: role.role_name, icon: Users, color: 'bg-gray-100 text-gray-700', desc: '' };
                const Icon = info.icon;
                
                return (
                  <button
                    key={role.id}
                    onClick={() => handleRoleSelect(role.role_type)}
                    disabled={loading}
                    className={`w-full p-4 border rounded-lg hover:shadow-md transition-all text-left flex items-center gap-4 ${info.color} disabled:opacity-50`}
                    data-testid={`role-select-${role.role_type}`}
                  >
                    <div className="w-12 h-12 rounded-lg bg-white/50 flex items-center justify-center">
                      <Icon className="w-6 h-6" />
                    </div>
                    <div>
                      <p className="font-semibold">{info.label}</p>
                      <p className="text-sm opacity-80">{info.desc}</p>
                    </div>
                  </button>
                );
              })}
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  // MFA Verification Screen
  if (requiresMfa) {
    return (
      <div className="min-h-screen bg-neutral-50 flex items-center justify-center p-4">
        <Card className="w-full max-w-md">
          <CardHeader className="text-center">
            <div className="mx-auto w-12 h-12 bg-primary-100 rounded-full flex items-center justify-center mb-4">
              <Shield className="w-6 h-6 text-primary-900" />
            </div>
            <CardTitle className="font-heading">Two-Factor Authentication</CardTitle>
            <CardDescription>
              Enter the 6-digit code from your authenticator app
            </CardDescription>
          </CardHeader>
          <CardContent>
            {error && (
              <Alert variant="destructive" className="mb-4">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}
            
            <div className="flex justify-center mb-6">
              <InputOTP 
                maxLength={6} 
                value={otpCode} 
                onChange={setOtpCode}
                data-testid="mfa-otp-input"
              >
                <InputOTPGroup>
                  <InputOTPSlot index={0} />
                  <InputOTPSlot index={1} />
                  <InputOTPSlot index={2} />
                  <InputOTPSlot index={3} />
                  <InputOTPSlot index={4} />
                  <InputOTPSlot index={5} />
                </InputOTPGroup>
              </InputOTP>
            </div>

            <Button 
              onClick={handleMfaVerify} 
              className="w-full bg-primary-900 hover:bg-primary-800"
              disabled={loading || otpCode.length !== 6}
              data-testid="mfa-verify-btn"
            >
              {loading ? 'Verifying...' : 'Verify'}
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  // Login Form - CLEAN, NO PUBLIC CREDENTIALS OR ROLE LIST
  return (
    <div className="min-h-screen bg-neutral-50 flex">
      {/* Left Panel - Form */}
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="w-full max-w-md">
          <Link to="/" className="inline-flex items-center gap-2 text-neutral-600 hover:text-neutral-900 mb-8">
            <ArrowLeft size={16} />
            Back to Home
          </Link>

          <Card>
            <CardHeader>
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 bg-primary-900 rounded-lg flex items-center justify-center">
                  <span className="text-white font-heading font-bold text-lg">ST</span>
                </div>
                <div>
                  <p className="font-heading font-bold text-primary-900 text-sm">Suruhanjaya Tenaga</p>
                  <p className="text-xs text-neutral-500">Energy Commission</p>
                </div>
              </div>
              <CardTitle className="font-heading text-2xl">Welcome Back</CardTitle>
              <CardDescription>Sign in to access your dashboard</CardDescription>
            </CardHeader>
            <CardContent>
              {error && (
                <Alert variant="destructive" className="mb-4">
                  <AlertCircle className="h-4 w-4" />
                  <AlertDescription>{error}</AlertDescription>
                </Alert>
              )}

              <form onSubmit={handleLogin} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="email">Email Address</Label>
                  <Input
                    id="email"
                    type="email"
                    placeholder="your@email.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                    data-testid="login-email-input"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="password">Password</Label>
                  <div className="relative">
                    <Input
                      id="password"
                      type={showPassword ? 'text' : 'password'}
                      placeholder="Enter your password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      required
                      data-testid="login-password-input"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-neutral-400 hover:text-neutral-600"
                    >
                      {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                    </button>
                  </div>
                </div>

                <div className="flex items-center justify-between text-sm">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input type="checkbox" className="rounded border-neutral-300" />
                    <span className="text-neutral-600">Remember me</span>
                  </label>
                  <Link to="/forgot-password" className="text-primary-900 hover:underline">
                    Forgot password?
                  </Link>
                </div>

                <Button 
                  type="submit" 
                  className="w-full bg-primary-900 hover:bg-primary-800"
                  disabled={loading}
                  data-testid="login-submit-btn"
                >
                  {loading ? 'Signing in...' : 'Sign In'}
                </Button>
              </form>

              <div className="mt-6 text-center text-sm text-neutral-600">
                Don't have an account?{' '}
                <Link to="/register" className="text-primary-900 font-semibold hover:underline">
                  Register here
                </Link>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Right Panel - Image */}
      <div className="hidden lg:block lg:w-1/2 relative">
        <div 
          className="absolute inset-0 bg-cover bg-center"
          style={{ backgroundImage: 'url(https://images.unsplash.com/photo-1596395491836-52690fcac41b?crop=entropy&cs=srgb&fm=jpg&q=85)' }}
        >
          <div className="absolute inset-0 bg-primary-900/80" />
        </div>
        <div className="relative h-full flex items-center justify-center p-12">
          <div className="text-center text-white max-w-md">
            <h2 className="heading-hero text-white mb-4">Gas Competency Certification</h2>
            <p className="text-lg text-white/80 mb-8">
              Ensuring safety and excellence in Malaysia's gas industry through rigorous examination and certification standards.
            </p>
            
            {/* Secure System Badge - NO ROLE LISTING */}
            <div className="mt-8 p-6 bg-white/10 rounded-lg backdrop-blur">
              <Shield className="h-10 w-10 text-primary-300 mx-auto mb-4" />
              <p className="font-semibold mb-2">Secure Access Portal</p>
              <p className="text-sm text-white/80">
                This is a secure government system. Unauthorized access is prohibited and may result in legal action.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Login;
