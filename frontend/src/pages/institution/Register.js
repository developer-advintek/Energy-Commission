import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import axios from 'axios';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Textarea } from '../../components/ui/textarea';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  Building2, User, Mail, Phone, Globe, MapPin, FileText, 
  CheckCircle, Loader2, ArrowLeft, Shield
} from 'lucide-react';
import { toast } from 'sonner';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const InstitutionRegister = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [institutionId, setInstitutionId] = useState('');
  const [step, setStep] = useState(1);
  
  const [formData, setFormData] = useState({
    // Institution Details
    name: '',
    registration_number: '',
    address: '',
    phone: '',
    email: '',
    website: '',
    contact_person: '',
    // Admin Account
    admin_first_name: '',
    admin_last_name: '',
    admin_email: '',
    admin_password: '',
    confirm_password: ''
  });
  
  const [errors, setErrors] = useState({});

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
    // Clear error when user types
    if (errors[name]) {
      setErrors(prev => ({ ...prev, [name]: null }));
    }
  };

  const validateStep1 = () => {
    const newErrors = {};
    if (!formData.name.trim()) newErrors.name = 'Institution name is required';
    if (!formData.registration_number.trim()) newErrors.registration_number = 'Registration number is required';
    if (!formData.address.trim()) newErrors.address = 'Address is required';
    if (!formData.phone.trim()) newErrors.phone = 'Phone number is required';
    if (!formData.email.trim()) newErrors.email = 'Email is required';
    else if (!/\S+@\S+\.\S+/.test(formData.email)) newErrors.email = 'Invalid email format';
    if (!formData.contact_person.trim()) newErrors.contact_person = 'Contact person is required';
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const validateStep2 = () => {
    const newErrors = {};
    if (!formData.admin_first_name.trim()) newErrors.admin_first_name = 'First name is required';
    if (!formData.admin_last_name.trim()) newErrors.admin_last_name = 'Last name is required';
    if (!formData.admin_email.trim()) newErrors.admin_email = 'Admin email is required';
    else if (!/\S+@\S+\.\S+/.test(formData.admin_email)) newErrors.admin_email = 'Invalid email format';
    if (!formData.admin_password) newErrors.admin_password = 'Password is required';
    else if (formData.admin_password.length < 8) newErrors.admin_password = 'Password must be at least 8 characters';
    if (formData.admin_password !== formData.confirm_password) newErrors.confirm_password = 'Passwords do not match';
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleNextStep = () => {
    if (step === 1 && validateStep1()) {
      setStep(2);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!validateStep2()) return;
    
    setLoading(true);
    try {
      const payload = {
        name: formData.name,
        registration_number: formData.registration_number,
        address: formData.address,
        phone: formData.phone,
        email: formData.email,
        contact_person: formData.contact_person,
        admin_email: formData.admin_email,
        admin_password: formData.admin_password,
        admin_first_name: formData.admin_first_name,
        admin_last_name: formData.admin_last_name
      };
      
      if (formData.website) payload.website = formData.website;
      
      const response = await axios.post(`${API_URL}/api/institutions/register`, payload, {
        headers: { 'Content-Type': 'application/json' }
      });
      
      setInstitutionId(response.data.institution_id);
      setSuccess(true);
      toast.success('Institution registered successfully!');
    } catch (error) {
      // Handle Pydantic validation errors (array of error objects)
      let message = 'Registration failed. Please try again.';
      
      if (error.response?.data?.detail) {
        const detail = error.response.data.detail;
        
        // If detail is an array of validation errors
        if (Array.isArray(detail)) {
          const errorMessages = detail.map(err => {
            const field = err.loc ? err.loc[err.loc.length - 1] : 'Unknown field';
            return `${field}: ${err.msg}`;
          });
          message = errorMessages.join(', ');
        } 
        // If detail is a string
        else if (typeof detail === 'string') {
          message = detail;
        }
        // If detail is an object with a message property
        else if (detail.msg) {
          message = detail.msg;
        }
      }
      
      toast.error(message);
      setErrors({ submit: message });
    } finally {
      setLoading(false);
    }
  };

  if (success) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-primary-50 via-white to-accent-50 flex items-center justify-center p-4">
        <Card className="w-full max-w-lg">
          <CardContent className="p-8 text-center">
            <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
              <CheckCircle className="h-8 w-8 text-green-600" />
            </div>
            <h2 className="text-2xl font-heading font-bold text-primary-900 mb-2">
              Registration Submitted!
            </h2>
            <p className="text-neutral-600 mb-6">
              Your institution registration has been submitted successfully.
              ST Energy Commission staff will review your application.
            </p>
            
            <div className="bg-primary-50 rounded-lg p-4 mb-6">
              <p className="text-sm text-neutral-500 mb-1">Your Institution ID</p>
              <p className="font-mono text-lg font-bold text-primary-900">{institutionId}</p>
              <p className="text-xs text-neutral-500 mt-2">Keep this ID for your records</p>
            </div>
            
            <div className="space-y-3">
              <Alert className="bg-blue-50 border-blue-200">
                <Shield className="h-4 w-4 text-blue-600" />
                <AlertDescription className="text-blue-700">
                  Your admin account will be activated after approval.
                  You will receive an email notification once approved.
                </AlertDescription>
              </Alert>
            </div>
            
            <div className="mt-6 flex gap-3 justify-center">
              <Button variant="outline" onClick={() => navigate('/')}>
                <ArrowLeft className="h-4 w-4 mr-2" />
                Back to Home
              </Button>
              <Button onClick={() => navigate('/login')}>
                Go to Login
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary-50 via-white to-accent-50 py-8 px-4">
      <div className="max-w-2xl mx-auto">
        {/* Header */}
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-center text-primary-700 hover:text-primary-800 mb-4">
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back to Home
          </Link>
          <div className="flex items-center justify-center gap-3 mb-4">
            <div className="w-12 h-12 bg-primary-100 rounded-xl flex items-center justify-center">
              <Building2 className="h-6 w-6 text-primary-700" />
            </div>
            <h1 className="text-3xl font-heading font-bold text-primary-900">
              Institution Registration
            </h1>
          </div>
          <p className="text-neutral-600">
            Register your training institution with ST Energy Commission
          </p>
        </div>

        {/* Progress Steps */}
        <div className="flex items-center justify-center gap-4 mb-8">
          <div className={`flex items-center gap-2 ${step >= 1 ? 'text-primary-700' : 'text-neutral-400'}`}>
            <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold ${step >= 1 ? 'bg-primary-100 text-primary-700' : 'bg-neutral-100'}`}>
              1
            </div>
            <span className="font-medium">Institution Details</span>
          </div>
          <div className={`w-12 h-0.5 ${step >= 2 ? 'bg-primary-300' : 'bg-neutral-200'}`} />
          <div className={`flex items-center gap-2 ${step >= 2 ? 'text-primary-700' : 'text-neutral-400'}`}>
            <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold ${step >= 2 ? 'bg-primary-100 text-primary-700' : 'bg-neutral-100'}`}>
              2
            </div>
            <span className="font-medium">Admin Account</span>
          </div>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>
              {step === 1 ? 'Institution Details' : 'Admin Account Setup'}
            </CardTitle>
            <CardDescription>
              {step === 1 
                ? 'Provide your institution information for registration'
                : 'Set up the administrator account for your institution'
              }
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit}>
              {step === 1 && (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="md:col-span-2 space-y-2">
                      <Label htmlFor="name">Institution Name *</Label>
                      <div className="relative">
                        <Building2 className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                        <Input
                          id="name"
                          name="name"
                          placeholder="e.g., ABC Training Academy"
                          value={formData.name}
                          onChange={handleChange}
                          className={`pl-10 ${errors.name ? 'border-red-500' : ''}`}
                          data-testid="institution-name"
                        />
                      </div>
                      {errors.name && <p className="text-sm text-red-500">{errors.name}</p>}
                    </div>
                    
                    <div className="space-y-2">
                      <Label htmlFor="registration_number">Registration Number *</Label>
                      <div className="relative">
                        <FileText className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                        <Input
                          id="registration_number"
                          name="registration_number"
                          placeholder="e.g., SSM-12345678"
                          value={formData.registration_number}
                          onChange={handleChange}
                          className={`pl-10 ${errors.registration_number ? 'border-red-500' : ''}`}
                          data-testid="registration-number"
                        />
                      </div>
                      {errors.registration_number && <p className="text-sm text-red-500">{errors.registration_number}</p>}
                    </div>
                    
                    <div className="space-y-2">
                      <Label htmlFor="phone">Phone Number *</Label>
                      <div className="relative">
                        <Phone className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                        <Input
                          id="phone"
                          name="phone"
                          placeholder="e.g., +60-3-1234-5678"
                          value={formData.phone}
                          onChange={handleChange}
                          className={`pl-10 ${errors.phone ? 'border-red-500' : ''}`}
                          data-testid="phone"
                        />
                      </div>
                      {errors.phone && <p className="text-sm text-red-500">{errors.phone}</p>}
                    </div>
                    
                    <div className="space-y-2">
                      <Label htmlFor="email">Institution Email *</Label>
                      <div className="relative">
                        <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                        <Input
                          id="email"
                          name="email"
                          type="email"
                          placeholder="e.g., info@academy.com"
                          value={formData.email}
                          onChange={handleChange}
                          className={`pl-10 ${errors.email ? 'border-red-500' : ''}`}
                          data-testid="email"
                        />
                      </div>
                      {errors.email && <p className="text-sm text-red-500">{errors.email}</p>}
                    </div>
                    
                    <div className="space-y-2">
                      <Label htmlFor="website">Website (Optional)</Label>
                      <div className="relative">
                        <Globe className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                        <Input
                          id="website"
                          name="website"
                          placeholder="e.g., https://www.academy.com"
                          value={formData.website}
                          onChange={handleChange}
                          className="pl-10"
                          data-testid="website"
                        />
                      </div>
                    </div>
                    
                    <div className="space-y-2">
                      <Label htmlFor="contact_person">Contact Person *</Label>
                      <div className="relative">
                        <User className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                        <Input
                          id="contact_person"
                          name="contact_person"
                          placeholder="e.g., John Doe"
                          value={formData.contact_person}
                          onChange={handleChange}
                          className={`pl-10 ${errors.contact_person ? 'border-red-500' : ''}`}
                          data-testid="contact-person"
                        />
                      </div>
                      {errors.contact_person && <p className="text-sm text-red-500">{errors.contact_person}</p>}
                    </div>
                    
                    <div className="md:col-span-2 space-y-2">
                      <Label htmlFor="address">Address *</Label>
                      <div className="relative">
                        <MapPin className="absolute left-3 top-3 h-4 w-4 text-neutral-400" />
                        <Textarea
                          id="address"
                          name="address"
                          placeholder="Full address including city, state, and postcode"
                          value={formData.address}
                          onChange={handleChange}
                          className={`pl-10 min-h-[80px] ${errors.address ? 'border-red-500' : ''}`}
                          data-testid="address"
                        />
                      </div>
                      {errors.address && <p className="text-sm text-red-500">{errors.address}</p>}
                    </div>
                  </div>
                  
                  <div className="flex justify-end pt-4">
                    <Button type="button" onClick={handleNextStep} data-testid="next-step-btn">
                      Next: Admin Account
                    </Button>
                  </div>
                </div>
              )}

              {step === 2 && (
                <div className="space-y-4">
                  <Alert className="bg-blue-50 border-blue-200">
                    <User className="h-4 w-4 text-blue-600" />
                    <AlertDescription className="text-blue-700">
                      This account will be the primary administrator for your institution.
                      The account will be activated after ST Staff approval.
                    </AlertDescription>
                  </Alert>
                  
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="admin_first_name">First Name *</Label>
                      <Input
                        id="admin_first_name"
                        name="admin_first_name"
                        placeholder="First name"
                        value={formData.admin_first_name}
                        onChange={handleChange}
                        className={errors.admin_first_name ? 'border-red-500' : ''}
                        data-testid="admin-first-name"
                      />
                      {errors.admin_first_name && <p className="text-sm text-red-500">{errors.admin_first_name}</p>}
                    </div>
                    
                    <div className="space-y-2">
                      <Label htmlFor="admin_last_name">Last Name *</Label>
                      <Input
                        id="admin_last_name"
                        name="admin_last_name"
                        placeholder="Last name"
                        value={formData.admin_last_name}
                        onChange={handleChange}
                        className={errors.admin_last_name ? 'border-red-500' : ''}
                        data-testid="admin-last-name"
                      />
                      {errors.admin_last_name && <p className="text-sm text-red-500">{errors.admin_last_name}</p>}
                    </div>
                    
                    <div className="md:col-span-2 space-y-2">
                      <Label htmlFor="admin_email">Admin Email *</Label>
                      <div className="relative">
                        <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                        <Input
                          id="admin_email"
                          name="admin_email"
                          type="email"
                          placeholder="admin@academy.com"
                          value={formData.admin_email}
                          onChange={handleChange}
                          className={`pl-10 ${errors.admin_email ? 'border-red-500' : ''}`}
                          data-testid="admin-email"
                        />
                      </div>
                      {errors.admin_email && <p className="text-sm text-red-500">{errors.admin_email}</p>}
                    </div>
                    
                    <div className="space-y-2">
                      <Label htmlFor="admin_password">Password *</Label>
                      <Input
                        id="admin_password"
                        name="admin_password"
                        type="password"
                        placeholder="Min. 8 characters"
                        value={formData.admin_password}
                        onChange={handleChange}
                        className={errors.admin_password ? 'border-red-500' : ''}
                        data-testid="admin-password"
                      />
                      {errors.admin_password && <p className="text-sm text-red-500">{errors.admin_password}</p>}
                    </div>
                    
                    <div className="space-y-2">
                      <Label htmlFor="confirm_password">Confirm Password *</Label>
                      <Input
                        id="confirm_password"
                        name="confirm_password"
                        type="password"
                        placeholder="Re-enter password"
                        value={formData.confirm_password}
                        onChange={handleChange}
                        className={errors.confirm_password ? 'border-red-500' : ''}
                        data-testid="confirm-password"
                      />
                      {errors.confirm_password && <p className="text-sm text-red-500">{errors.confirm_password}</p>}
                    </div>
                  </div>
                  
                  {errors.submit && (
                    <Alert variant="destructive">
                      <AlertDescription>{String(errors.submit)}</AlertDescription>
                    </Alert>
                  )}
                  
                  <div className="flex justify-between pt-4">
                    <Button type="button" variant="outline" onClick={() => setStep(1)}>
                      <ArrowLeft className="h-4 w-4 mr-2" />
                      Back
                    </Button>
                    <Button type="submit" disabled={loading} data-testid="submit-btn">
                      {loading ? (
                        <>
                          <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                          Registering...
                        </>
                      ) : (
                        <>
                          <CheckCircle className="h-4 w-4 mr-2" />
                          Submit Registration
                        </>
                      )}
                    </Button>
                  </div>
                </div>
              )}
            </form>
          </CardContent>
        </Card>
        
        {/* Already registered? */}
        <div className="text-center mt-6">
          <p className="text-neutral-600">
            Already registered?{' '}
            <Link to="/login" className="text-primary-700 hover:text-primary-800 font-medium">
              Sign in here
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};

export default InstitutionRegister;
