import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { InputOTP, InputOTPGroup, InputOTPSlot } from '../../components/ui/input-otp';
import { Eye, EyeOff, AlertCircle, ArrowLeft, Shield } from 'lucide-react';

const Login = () => {
  const { login, verifyMfa, requiresMfa } = useAuth();
  const navigate = useNavigate();
  
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [otpCode, setOtpCode] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const result = await login(email, password);
      if (!result.requiresMfa) {
        const role = result.user.roles[0]?.role_type;
        const routes = {
          super_admin: '/admin',
          st_staff: '/staff',
          candidate: '/candidate',
          institution: '/institution',
          interviewer: '/interviewer',
          auditor: '/auditor',
        };
        navigate(routes[role] || '/candidate');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed. Please check your credentials.');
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
      const user = await verifyMfa(otpCode);
      const role = user.roles[0]?.role_type;
      const routes = {
        super_admin: '/admin',
        st_staff: '/staff',
        candidate: '/candidate',
        institution: '/institution',
        interviewer: '/interviewer',
        auditor: '/auditor',
      };
      navigate(routes[role] || '/candidate');
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid verification code');
      setOtpCode('');
    } finally {
      setLoading(false);
    }
  };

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
              <CardDescription>Sign in to access your account</CardDescription>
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

              {/* Demo credentials */}
              <div className="mt-6 p-4 bg-neutral-100 rounded-lg">
                <p className="text-xs font-semibold text-neutral-600 mb-2">Demo Credentials:</p>
                <p className="text-xs text-neutral-500">Admin: admin@st-energy.gov.my / Admin@123</p>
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
            <p className="text-lg text-white/80">
              Ensuring safety and excellence in Malaysia's gas industry through rigorous examination and certification standards.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Login;
