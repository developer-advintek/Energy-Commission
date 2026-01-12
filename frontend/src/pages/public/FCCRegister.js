import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { Separator } from '../../components/ui/separator';
import { 
  Globe, ArrowLeft, Loader2, CheckCircle, Info, User, Mail, Lock,
  Phone, Building, Briefcase, GraduationCap, Calendar
} from 'lucide-react';
import { toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const COMPETENCY_CLASSES = [
  { value: 'gas_engineer', label: 'Gas Engineer' },
  { value: 'gas_engineer_supervisor', label: 'Gas Engineer Supervisor' },
  { value: 'gas_fitter_i', label: 'Gas Fitter Class I' },
  { value: 'gas_fitter_ii', label: 'Gas Fitter Class II' },
  { value: 'gas_fitter_iii', label: 'Gas Fitter Class III' }
];

const COUNTRIES = [
  'United Kingdom', 'Australia', 'New Zealand', 'Singapore', 'Japan', 
  'Germany', 'Netherlands', 'United States', 'Canada', 'South Korea',
  'France', 'Italy', 'Spain', 'India', 'China', 'Other'
];

const FCCRegister = () => {
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  
  // Step 1: Account Information
  const [accountForm, setAccountForm] = useState({
    email: '',
    password: '',
    confirmPassword: '',
    first_name: '',
    last_name: '',
    phone: '',
    ic_number: ''
  });
  
  // Step 2: Foreign Qualification
  const [qualificationForm, setQualificationForm] = useState({
    foreign_country: '',
    foreign_qualification: '',
    foreign_institution: '',
    qualification_date: '',
    years_of_experience: '',
    target_competency_class: ''
  });

  const handleAccountChange = (field, value) => {
    setAccountForm(prev => ({ ...prev, [field]: value }));
    setError('');
  };

  const handleQualificationChange = (field, value) => {
    setQualificationForm(prev => ({ ...prev, [field]: value }));
    setError('');
  };

  const validateStep1 = () => {
    if (!accountForm.email || !accountForm.password || !accountForm.first_name || !accountForm.last_name) {
      setError('Please fill in all required fields');
      return false;
    }
    if (accountForm.password !== accountForm.confirmPassword) {
      setError('Passwords do not match');
      return false;
    }
    if (accountForm.password.length < 8) {
      setError('Password must be at least 8 characters');
      return false;
    }
    return true;
  };

  const validateStep2 = () => {
    if (!qualificationForm.foreign_country || !qualificationForm.foreign_qualification || 
        !qualificationForm.foreign_institution || !qualificationForm.target_competency_class ||
        !qualificationForm.years_of_experience) {
      setError('Please fill in all required fields');
      return false;
    }
    if (parseInt(qualificationForm.years_of_experience) < 0) {
      setError('Years of experience cannot be negative');
      return false;
    }
    return true;
  };

  const handleSubmit = async () => {
    if (!validateStep2()) return;
    
    setLoading(true);
    setError('');
    
    try {
      // Use the atomic FCC registration endpoint
      const response = await axios.post(`${BACKEND_URL}/api/fcc/register`, {
        // Account info
        email: accountForm.email,
        password: accountForm.password,
        first_name: accountForm.first_name,
        last_name: accountForm.last_name,
        phone: accountForm.phone || null,
        ic_number: accountForm.ic_number || null,
        // Qualification info
        foreign_country: qualificationForm.foreign_country,
        foreign_qualification: qualificationForm.foreign_qualification,
        foreign_institution: qualificationForm.foreign_institution,
        qualification_date: qualificationForm.qualification_date || null,
        years_of_experience: parseInt(qualificationForm.years_of_experience) || 0,
        target_competency_class: qualificationForm.target_competency_class
      });
      
      setSuccess(true);
      toast.success('Registration and FCC application submitted successfully!');
      
      // Redirect to login after 3 seconds
      setTimeout(() => {
        navigate('/login');
      }, 3000);
      
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  if (success) {
    return (
      <div className="min-h-screen bg-gradient-to-b from-primary-50 to-white flex items-center justify-center p-4">
        <Card className="max-w-md w-full">
          <CardContent className="pt-8 pb-8 text-center">
            <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <CheckCircle className="h-8 w-8 text-green-600" />
            </div>
            <h2 className="text-2xl font-heading font-bold text-green-800 mb-2">Registration Successful!</h2>
            <p className="text-neutral-600 mb-4">
              Your account and Foreign Competency Conversion application have been created successfully.
            </p>
            <p className="text-sm text-neutral-500 mb-4">
              You will receive an email confirmation shortly. Please log in to track your application status.
            </p>
            <Link to="/login">
              <Button className="w-full">
                Go to Login
              </Button>
            </Link>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-primary-50 to-white py-8 px-4">
      <div className="max-w-2xl mx-auto">
        {/* Back Link */}
        <Link to="/" className="inline-flex items-center text-primary-700 hover:text-primary-900 mb-6">
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Home
        </Link>

        {/* Header */}
        <div className="text-center mb-8">
          <div className="w-16 h-16 bg-secondary-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <Globe className="h-8 w-8 text-secondary-700" />
          </div>
          <h1 className="text-3xl font-heading font-bold text-primary-900 mb-2">
            Foreign Competency Conversion
          </h1>
          <p className="text-neutral-600">
            Convert your foreign gas competency qualification to Malaysian certification
          </p>
        </div>

        {/* Info Banner */}
        <Alert className="mb-6 border-blue-200 bg-blue-50">
          <Info className="h-4 w-4 text-blue-600" />
          <AlertDescription className="text-blue-700">
            <strong>FCC Process:</strong> This application is for professionals with recognized foreign 
            gas competency certifications. The process includes document verification, written examination, 
            and interview assessment. A 90-day cooling-off period applies if unsuccessful.
          </AlertDescription>
        </Alert>

        {/* Progress Steps */}
        <div className="flex items-center justify-center gap-4 mb-8">
          <div className={`flex items-center gap-2 ${step >= 1 ? 'text-primary-700' : 'text-neutral-400'}`}>
            <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium ${
              step >= 1 ? 'bg-primary-700 text-white' : 'bg-neutral-200'
            }`}>1</div>
            <span className="hidden sm:inline">Account Details</span>
          </div>
          <div className="w-12 h-0.5 bg-neutral-200" />
          <div className={`flex items-center gap-2 ${step >= 2 ? 'text-primary-700' : 'text-neutral-400'}`}>
            <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium ${
              step >= 2 ? 'bg-primary-700 text-white' : 'bg-neutral-200'
            }`}>2</div>
            <span className="hidden sm:inline">Foreign Qualification</span>
          </div>
        </div>

        {/* Form Card */}
        <Card>
          <CardHeader>
            <CardTitle>
              {step === 1 ? 'Create Your Account' : 'Foreign Qualification Details'}
            </CardTitle>
            <CardDescription>
              {step === 1 
                ? 'Enter your personal information to create an account'
                : 'Provide details about your foreign gas competency qualification'
              }
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {error && (
              <Alert className="border-red-200 bg-red-50">
                <AlertDescription className="text-red-700">{error}</AlertDescription>
              </Alert>
            )}

            {step === 1 && (
              <>
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="first_name">First Name *</Label>
                    <div className="relative">
                      <User className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                      <Input
                        id="first_name"
                        value={accountForm.first_name}
                        onChange={(e) => handleAccountChange('first_name', e.target.value)}
                        className="pl-10"
                        placeholder="Enter first name"
                      />
                    </div>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="last_name">Last Name *</Label>
                    <div className="relative">
                      <User className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                      <Input
                        id="last_name"
                        value={accountForm.last_name}
                        onChange={(e) => handleAccountChange('last_name', e.target.value)}
                        className="pl-10"
                        placeholder="Enter last name"
                      />
                    </div>
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="email">Email Address *</Label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                    <Input
                      id="email"
                      type="email"
                      value={accountForm.email}
                      onChange={(e) => handleAccountChange('email', e.target.value)}
                      className="pl-10"
                      placeholder="Enter email address"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="phone">Phone Number</Label>
                    <div className="relative">
                      <Phone className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                      <Input
                        id="phone"
                        value={accountForm.phone}
                        onChange={(e) => handleAccountChange('phone', e.target.value)}
                        className="pl-10"
                        placeholder="+60-12-345-6789"
                      />
                    </div>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="ic_number">IC/Passport Number</Label>
                    <Input
                      id="ic_number"
                      value={accountForm.ic_number}
                      onChange={(e) => handleAccountChange('ic_number', e.target.value)}
                      placeholder="Enter IC or passport number"
                    />
                  </div>
                </div>

                <Separator />

                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="password">Password *</Label>
                    <div className="relative">
                      <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                      <Input
                        id="password"
                        type="password"
                        value={accountForm.password}
                        onChange={(e) => handleAccountChange('password', e.target.value)}
                        className="pl-10"
                        placeholder="Min 8 characters"
                      />
                    </div>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="confirmPassword">Confirm Password *</Label>
                    <div className="relative">
                      <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                      <Input
                        id="confirmPassword"
                        type="password"
                        value={accountForm.confirmPassword}
                        onChange={(e) => handleAccountChange('confirmPassword', e.target.value)}
                        className="pl-10"
                        placeholder="Confirm password"
                      />
                    </div>
                  </div>
                </div>
              </>
            )}

            {step === 2 && (
              <>
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>Country of Qualification *</Label>
                    <Select 
                      value={qualificationForm.foreign_country}
                      onValueChange={(v) => handleQualificationChange('foreign_country', v)}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Select country" />
                      </SelectTrigger>
                      <SelectContent>
                        {COUNTRIES.map((c) => (
                          <SelectItem key={c} value={c}>{c}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-2">
                    <Label>Target Competency Class *</Label>
                    <Select 
                      value={qualificationForm.target_competency_class}
                      onValueChange={(v) => handleQualificationChange('target_competency_class', v)}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Select class" />
                      </SelectTrigger>
                      <SelectContent>
                        {COMPETENCY_CLASSES.map((c) => (
                          <SelectItem key={c.value} value={c.value}>{c.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="foreign_qualification">Qualification Title *</Label>
                  <div className="relative">
                    <GraduationCap className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                    <Input
                      id="foreign_qualification"
                      value={qualificationForm.foreign_qualification}
                      onChange={(e) => handleQualificationChange('foreign_qualification', e.target.value)}
                      className="pl-10"
                      placeholder="e.g., Gas Safe Registered Engineer"
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="foreign_institution">Issuing Institution/Body *</Label>
                  <div className="relative">
                    <Building className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                    <Input
                      id="foreign_institution"
                      value={qualificationForm.foreign_institution}
                      onChange={(e) => handleQualificationChange('foreign_institution', e.target.value)}
                      className="pl-10"
                      placeholder="e.g., Gas Safe Register UK"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="qualification_date">Qualification Date *</Label>
                    <div className="relative">
                      <Calendar className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                      <Input
                        id="qualification_date"
                        type="date"
                        value={qualificationForm.qualification_date}
                        onChange={(e) => handleQualificationChange('qualification_date', e.target.value)}
                        className="pl-10"
                      />
                    </div>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="years_of_experience">Years of Experience *</Label>
                    <div className="relative">
                      <Briefcase className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                      <Input
                        id="years_of_experience"
                        type="number"
                        min="0"
                        value={qualificationForm.years_of_experience}
                        onChange={(e) => handleQualificationChange('years_of_experience', e.target.value)}
                        className="pl-10"
                        placeholder="Enter years"
                      />
                    </div>
                  </div>
                </div>

                <Alert className="border-amber-200 bg-amber-50">
                  <Info className="h-4 w-4 text-amber-600" />
                  <AlertDescription className="text-amber-700 text-sm">
                    After submission, you will need to upload supporting documents including:
                    <ul className="list-disc list-inside mt-1">
                      <li>Foreign competency certificate (certified copy)</li>
                      <li>Proof of identity (passport/IC)</li>
                      <li>Employment verification letters</li>
                      <li>Training records and logbooks</li>
                    </ul>
                  </AlertDescription>
                </Alert>
              </>
            )}

            {/* Navigation Buttons */}
            <div className="flex justify-between pt-4">
              {step === 2 && (
                <Button variant="outline" onClick={() => setStep(1)}>
                  <ArrowLeft className="h-4 w-4 mr-2" />
                  Back
                </Button>
              )}
              {step === 1 && (
                <Button 
                  className="ml-auto" 
                  onClick={() => {
                    if (validateStep1()) setStep(2);
                  }}
                >
                  Continue
                  <ArrowLeft className="h-4 w-4 ml-2 rotate-180" />
                </Button>
              )}
              {step === 2 && (
                <Button onClick={handleSubmit} disabled={loading}>
                  {loading ? (
                    <Loader2 className="h-4 w-4 animate-spin mr-2" />
                  ) : (
                    <CheckCircle className="h-4 w-4 mr-2" />
                  )}
                  Submit Application
                </Button>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Login Link */}
        <p className="text-center mt-6 text-neutral-600">
          Already have an account?{' '}
          <Link to="/login" className="text-primary-700 hover:underline font-medium">
            Log in here
          </Link>
        </p>
      </div>
    </div>
  );
};

export default FCCRegister;
