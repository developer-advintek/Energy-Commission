import React, { useState, useRef } from 'react';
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
  Phone, Building, Briefcase, GraduationCap, Calendar, Upload, FileText,
  XCircle, AlertTriangle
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

// Mandatory documents for FCC registration
const MANDATORY_DOCUMENTS = [
  { 
    key: 'foreign_certificate', 
    label: 'Foreign Competency Certificate', 
    description: 'Certified copy of your foreign gas competency certificate',
    accept: '.pdf,.jpg,.jpeg,.png'
  },
  { 
    key: 'identity_proof', 
    label: 'Proof of Identity', 
    description: 'Passport or IC copy',
    accept: '.pdf,.jpg,.jpeg,.png'
  },
  { 
    key: 'employment_verification', 
    label: 'Employment Verification Letter(s)', 
    description: 'Letters from employers verifying your gas-related work experience',
    accept: '.pdf,.jpg,.jpeg,.png'
  }
];

const MAX_FILE_SIZE = 5 * 1024 * 1024; // 5MB

const FCCRegister = () => {
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [applicationNumber, setApplicationNumber] = useState('');
  
  // File input refs
  const fileInputRefs = {
    foreign_certificate: useRef(null),
    identity_proof: useRef(null),
    employment_verification: useRef(null)
  };
  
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
  
  // Step 3: Mandatory Documents
  const [documents, setDocuments] = useState({
    foreign_certificate: null,
    identity_proof: null,
    employment_verification: null
  });

  const handleAccountChange = (field, value) => {
    setAccountForm(prev => ({ ...prev, [field]: value }));
    setError('');
  };

  const handleQualificationChange = (field, value) => {
    setQualificationForm(prev => ({ ...prev, [field]: value }));
    setError('');
  };

  const handleFileChange = (docKey, event) => {
    const file = event.target.files[0];
    if (!file) return;
    
    // Validate file type
    const validTypes = ['application/pdf', 'image/jpeg', 'image/jpg', 'image/png'];
    if (!validTypes.includes(file.type)) {
      toast.error('Invalid file type. Please upload PDF, JPG, or PNG files only.');
      return;
    }
    
    // Validate file size
    if (file.size > MAX_FILE_SIZE) {
      toast.error('File too large. Maximum size is 5MB.');
      return;
    }
    
    setDocuments(prev => ({ ...prev, [docKey]: file }));
    setError('');
  };

  const removeDocument = (docKey) => {
    setDocuments(prev => ({ ...prev, [docKey]: null }));
    if (fileInputRefs[docKey]?.current) {
      fileInputRefs[docKey].current.value = '';
    }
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
    if (!accountForm.ic_number) {
      setError('IC/Passport number is required for FCC applications');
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

  const validateStep3 = () => {
    const missingDocs = [];
    for (const doc of MANDATORY_DOCUMENTS) {
      if (!documents[doc.key]) {
        missingDocs.push(doc.label);
      }
    }
    if (missingDocs.length > 0) {
      setError(`Missing mandatory documents: ${missingDocs.join(', ')}`);
      return false;
    }
    return true;
  };

  const handleNext = () => {
    if (step === 1 && validateStep1()) {
      setStep(2);
    } else if (step === 2 && validateStep2()) {
      setStep(3);
    }
  };

  const handleSubmit = async () => {
    if (!validateStep3()) return;
    
    setLoading(true);
    setError('');
    
    try {
      // Step 1: Register with FCC endpoint (creates user, candidate, and FCC application)
      const registerResponse = await axios.post(`${BACKEND_URL}/api/fcc/register`, {
        email: accountForm.email,
        password: accountForm.password,
        first_name: accountForm.first_name,
        last_name: accountForm.last_name,
        phone: accountForm.phone || null,
        ic_number: accountForm.ic_number || null,
        foreign_country: qualificationForm.foreign_country,
        foreign_qualification: qualificationForm.foreign_qualification,
        foreign_institution: qualificationForm.foreign_institution,
        qualification_date: qualificationForm.qualification_date || null,
        years_of_experience: parseInt(qualificationForm.years_of_experience) || 0,
        target_competency_class: qualificationForm.target_competency_class
      });
      
      const { user_id, application_id, application_number } = registerResponse.data;
      setApplicationNumber(application_number);
      
      // Step 2: Login to get token
      const loginResponse = await axios.post(`${BACKEND_URL}/api/auth/login`, {
        email: accountForm.email,
        password: accountForm.password
      });
      
      const token = loginResponse.data.access_token;
      
      // Step 3: Upload mandatory documents
      for (const doc of MANDATORY_DOCUMENTS) {
        if (documents[doc.key]) {
          const formData = new FormData();
          formData.append('file', documents[doc.key]);
          formData.append('document_type', doc.key);
          
          await axios.post(
            `${BACKEND_URL}/api/candidate/fcc/applications/${application_id}/documents`,
            formData,
            { 
              headers: { 
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'multipart/form-data' 
              } 
            }
          );
        }
      }
      
      setSuccess(true);
      toast.success('Registration and FCC application submitted successfully!');
      
    } catch (err) {
      console.error('Registration error:', err);
      const errorMsg = err.response?.data?.detail || 'Registration failed. Please try again.';
      setError(typeof errorMsg === 'string' ? errorMsg : JSON.stringify(errorMsg));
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
            <p className="text-neutral-600 mb-2">
              Your Foreign Competency Conversion application has been submitted.
            </p>
            {applicationNumber && (
              <p className="text-lg font-mono font-semibold text-primary-700 mb-4">
                Application No: {applicationNumber}
              </p>
            )}
            <Alert className="text-left mb-4 border-blue-200 bg-blue-50">
              <Info className="h-4 w-4 text-blue-600" />
              <AlertDescription className="text-blue-700 text-sm">
                <strong>Next Steps:</strong>
                <ol className="list-decimal ml-4 mt-2">
                  <li>ST Staff will review your submitted documents</li>
                  <li>You will be notified once your documents are verified</li>
                  <li>After approval, you can apply for the written examination</li>
                </ol>
              </AlertDescription>
            </Alert>
            <Link to="/login">
              <Button className="w-full" data-testid="go-to-login-btn">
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
        <Link to="/" className="inline-flex items-center text-primary-700 hover:text-primary-800 mb-6">
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Home
        </Link>

        <Card>
          <CardHeader className="text-center">
            <div className="w-12 h-12 bg-primary-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <Globe className="h-6 w-6 text-primary-700" />
            </div>
            <CardTitle className="text-2xl">Foreign Competency Conversion</CardTitle>
            <CardDescription>
              Register and submit your FCC application with mandatory documents
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-6">
            {/* Progress Steps */}
            <div className="flex items-center justify-center gap-2 mb-6">
              {[1, 2, 3].map((s) => (
                <React.Fragment key={s}>
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center font-semibold ${
                    step >= s ? 'bg-primary-600 text-white' : 'bg-neutral-200 text-neutral-500'
                  }`}>
                    {step > s ? <CheckCircle className="h-5 w-5" /> : s}
                  </div>
                  {s < 3 && <div className={`w-16 h-1 ${step > s ? 'bg-primary-600' : 'bg-neutral-200'}`} />}
                </React.Fragment>
              ))}
            </div>
            <div className="flex justify-between text-sm text-neutral-600 px-2">
              <span className={step >= 1 ? 'text-primary-700 font-medium' : ''}>Account</span>
              <span className={step >= 2 ? 'text-primary-700 font-medium' : ''}>Qualification</span>
              <span className={step >= 3 ? 'text-primary-700 font-medium' : ''}>Documents</span>
            </div>

            {error && (
              <Alert className="border-red-200 bg-red-50">
                <XCircle className="h-4 w-4 text-red-600" />
                <AlertDescription className="text-red-700">{error}</AlertDescription>
              </Alert>
            )}

            {/* Step 1: Account Information */}
            {step === 1 && (
              <div className="space-y-4">
                <h3 className="font-semibold flex items-center gap-2">
                  <User className="h-5 w-5" />
                  Account Information
                </h3>
                
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>First Name *</Label>
                    <Input
                      placeholder="John"
                      value={accountForm.first_name}
                      onChange={(e) => handleAccountChange('first_name', e.target.value)}
                      data-testid="first-name-input"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>Last Name *</Label>
                    <Input
                      placeholder="Doe"
                      value={accountForm.last_name}
                      onChange={(e) => handleAccountChange('last_name', e.target.value)}
                      data-testid="last-name-input"
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <Label>IC/Passport Number *</Label>
                  <Input
                    placeholder="A12345678"
                    value={accountForm.ic_number}
                    onChange={(e) => handleAccountChange('ic_number', e.target.value)}
                    data-testid="ic-number-input"
                  />
                </div>

                <div className="space-y-2">
                  <Label className="flex items-center gap-2">
                    <Mail className="h-4 w-4" />
                    Email *
                  </Label>
                  <Input
                    type="email"
                    placeholder="john.doe@example.com"
                    value={accountForm.email}
                    onChange={(e) => handleAccountChange('email', e.target.value)}
                    data-testid="email-input"
                  />
                </div>

                <div className="space-y-2">
                  <Label className="flex items-center gap-2">
                    <Phone className="h-4 w-4" />
                    Phone
                  </Label>
                  <Input
                    placeholder="+60123456789"
                    value={accountForm.phone}
                    onChange={(e) => handleAccountChange('phone', e.target.value)}
                    data-testid="phone-input"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label className="flex items-center gap-2">
                      <Lock className="h-4 w-4" />
                      Password *
                    </Label>
                    <Input
                      type="password"
                      placeholder="Min 8 characters"
                      value={accountForm.password}
                      onChange={(e) => handleAccountChange('password', e.target.value)}
                      data-testid="password-input"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label className="flex items-center gap-2">
                      <Lock className="h-4 w-4" />
                      Confirm Password *
                    </Label>
                    <Input
                      type="password"
                      placeholder="Re-enter password"
                      value={accountForm.confirmPassword}
                      onChange={(e) => handleAccountChange('confirmPassword', e.target.value)}
                      data-testid="confirm-password-input"
                    />
                  </div>
                </div>
              </div>
            )}

            {/* Step 2: Foreign Qualification */}
            {step === 2 && (
              <div className="space-y-4">
                <h3 className="font-semibold flex items-center gap-2">
                  <GraduationCap className="h-5 w-5" />
                  Foreign Qualification Details
                </h3>

                <div className="space-y-2">
                  <Label className="flex items-center gap-2">
                    <Globe className="h-4 w-4" />
                    Country of Qualification *
                  </Label>
                  <Select 
                    value={qualificationForm.foreign_country} 
                    onValueChange={(v) => handleQualificationChange('foreign_country', v)}
                  >
                    <SelectTrigger data-testid="country-select">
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
                  <Label className="flex items-center gap-2">
                    <GraduationCap className="h-4 w-4" />
                    Foreign Qualification/Certificate Name *
                  </Label>
                  <Input
                    placeholder="e.g., Gas Safe Registered Engineer"
                    value={qualificationForm.foreign_qualification}
                    onChange={(e) => handleQualificationChange('foreign_qualification', e.target.value)}
                    data-testid="qualification-input"
                  />
                </div>

                <div className="space-y-2">
                  <Label className="flex items-center gap-2">
                    <Building className="h-4 w-4" />
                    Issuing Institution/Authority *
                  </Label>
                  <Input
                    placeholder="e.g., Gas Safe Register UK"
                    value={qualificationForm.foreign_institution}
                    onChange={(e) => handleQualificationChange('foreign_institution', e.target.value)}
                    data-testid="institution-input"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label className="flex items-center gap-2">
                      <Calendar className="h-4 w-4" />
                      Qualification Date
                    </Label>
                    <Input
                      type="date"
                      value={qualificationForm.qualification_date}
                      onChange={(e) => handleQualificationChange('qualification_date', e.target.value)}
                      data-testid="qualification-date-input"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label className="flex items-center gap-2">
                      <Briefcase className="h-4 w-4" />
                      Years of Experience *
                    </Label>
                    <Input
                      type="number"
                      min="0"
                      placeholder="5"
                      value={qualificationForm.years_of_experience}
                      onChange={(e) => handleQualificationChange('years_of_experience', e.target.value)}
                      data-testid="experience-input"
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <Label>Target Competency Class *</Label>
                  <Select 
                    value={qualificationForm.target_competency_class} 
                    onValueChange={(v) => handleQualificationChange('target_competency_class', v)}
                  >
                    <SelectTrigger data-testid="competency-select">
                      <SelectValue placeholder="Select target competency" />
                    </SelectTrigger>
                    <SelectContent>
                      {COMPETENCY_CLASSES.map((c) => (
                        <SelectItem key={c.value} value={c.value}>{c.label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>
            )}

            {/* Step 3: Mandatory Documents */}
            {step === 3 && (
              <div className="space-y-4">
                <h3 className="font-semibold flex items-center gap-2">
                  <FileText className="h-5 w-5" />
                  Mandatory Documents
                </h3>
                
                <Alert className="border-orange-200 bg-orange-50">
                  <AlertTriangle className="h-4 w-4 text-orange-600" />
                  <AlertDescription className="text-orange-700 text-sm">
                    <strong>All documents below are mandatory.</strong> Your application cannot be submitted without uploading all required documents.
                    Supported formats: PDF, JPG, PNG (max 5MB each).
                  </AlertDescription>
                </Alert>

                {MANDATORY_DOCUMENTS.map((doc) => (
                  <div key={doc.key} className="space-y-2 p-4 border rounded-lg">
                    <Label className="flex items-center justify-between">
                      <span className="flex items-center gap-2">
                        <FileText className="h-4 w-4" />
                        {doc.label} *
                      </span>
                      {documents[doc.key] && (
                        <CheckCircle className="h-5 w-5 text-green-600" />
                      )}
                    </Label>
                    <p className="text-xs text-neutral-500">{doc.description}</p>
                    
                    {documents[doc.key] ? (
                      <div className="flex items-center justify-between p-2 bg-green-50 rounded border border-green-200">
                        <span className="text-sm text-green-700 truncate max-w-[200px]">
                          {documents[doc.key].name}
                        </span>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => removeDocument(doc.key)}
                          className="text-red-600 hover:text-red-700"
                        >
                          <XCircle className="h-4 w-4" />
                        </Button>
                      </div>
                    ) : (
                      <div className="flex items-center gap-2">
                        <Input
                          type="file"
                          ref={fileInputRefs[doc.key]}
                          accept={doc.accept}
                          onChange={(e) => handleFileChange(doc.key, e)}
                          className="hidden"
                          id={`file-${doc.key}`}
                          data-testid={`upload-${doc.key}`}
                        />
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => fileInputRefs[doc.key].current?.click()}
                          className="w-full"
                        >
                          <Upload className="h-4 w-4 mr-2" />
                          Upload {doc.label}
                        </Button>
                      </div>
                    )}
                  </div>
                ))}

                {/* Summary before submission */}
                <Separator />
                <div className="bg-neutral-50 p-4 rounded-lg space-y-2">
                  <h4 className="font-medium">Application Summary</h4>
                  <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-sm">
                    <span className="text-neutral-500">Name:</span>
                    <span>{accountForm.first_name} {accountForm.last_name}</span>
                    <span className="text-neutral-500">Country:</span>
                    <span>{qualificationForm.foreign_country}</span>
                    <span className="text-neutral-500">Qualification:</span>
                    <span>{qualificationForm.foreign_qualification}</span>
                    <span className="text-neutral-500">Target Class:</span>
                    <span>{COMPETENCY_CLASSES.find(c => c.value === qualificationForm.target_competency_class)?.label}</span>
                    <span className="text-neutral-500">Documents:</span>
                    <span>{Object.values(documents).filter(Boolean).length} / {MANDATORY_DOCUMENTS.length} uploaded</span>
                  </div>
                </div>
              </div>
            )}

            <Separator />

            {/* Navigation Buttons */}
            <div className="flex justify-between">
              {step > 1 ? (
                <Button variant="outline" onClick={() => setStep(step - 1)}>
                  <ArrowLeft className="h-4 w-4 mr-2" />
                  Previous
                </Button>
              ) : (
                <div />
              )}
              
              {step < 3 ? (
                <Button onClick={handleNext} data-testid="next-step-btn">
                  Next Step
                </Button>
              ) : (
                <Button 
                  onClick={handleSubmit} 
                  disabled={loading}
                  className="bg-green-600 hover:bg-green-700"
                  data-testid="submit-fcc-btn"
                >
                  {loading ? (
                    <>
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                      Submitting...
                    </>
                  ) : (
                    <>
                      <CheckCircle className="h-4 w-4 mr-2" />
                      Submit FCC Application
                    </>
                  )}
                </Button>
              )}
            </div>

            {/* Info Box */}
            <Alert className="border-primary-200 bg-primary-50">
              <Info className="h-4 w-4 text-primary-600" />
              <AlertDescription className="text-primary-700 text-sm">
                After submission, ST Staff will review your documents. Once verified, you will be notified to proceed with the written examination application.
              </AlertDescription>
            </Alert>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default FCCRegister;
