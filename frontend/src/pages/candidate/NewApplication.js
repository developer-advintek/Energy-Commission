import React, { useState, useEffect, useRef } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Textarea } from '../../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { Progress } from '../../components/ui/progress';
import PhotoCapture from '../../components/PhotoCapture';
import { 
  FileText, ArrowLeft, ArrowRight, CheckCircle, Upload, 
  User, Building2, Briefcase, AlertCircle, File, X, Loader2, Camera
} from 'lucide-react';
import { toast } from 'sonner';

const DOCUMENT_TYPES = [
  { value: 'degree', label: 'Degree / Diploma Certificate', required: true },
  { value: 'experience', label: 'Experience Letter', required: true },
  { value: 'certificate', label: 'Previous Competency Certificate', required: false },
  { value: 'ic', label: 'IC / Passport Copy', required: true },
  { value: 'other', label: 'Other Supporting Document', required: false },
];

const NewApplication = () => {
  const { api } = useAuth();
  const navigate = useNavigate();
  const fileInputRef = useRef(null);
  
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [examTypes, setExamTypes] = useState([]);
  const [error, setError] = useState('');
  const [applicationId, setApplicationId] = useState(null);
  
  // Document upload state
  const [documents, setDocuments] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [selectedDocType, setSelectedDocType] = useState('degree');
  
  // Photo state
  const [photoFile, setPhotoFile] = useState(null);
  const [photoPreview, setPhotoPreview] = useState(null);
  const [uploadingPhoto, setUploadingPhoto] = useState(false);
  
  const [formData, setFormData] = useState({
    exam_type_id: '',
    applicant_details: {
      full_name: '',
      ic_passport: '',
      date_of_birth: '',
      sex: '',
      nationality: 'Malaysian',
      address: '',
      phone: '',
      email: '',
    },
    employer_details: {
      company_name: '',
      company_address: '',
    },
    experience_details: [
      { employer: '', job_scope: '', position: '', period_from: '', period_to: '' }
    ],
  });

  useEffect(() => {
    const fetchExamTypes = async () => {
      try {
        const response = await api.get('/exam-types');
        setExamTypes(response.data.exam_types || []);
      } catch (error) {
        console.error('Failed to fetch exam types:', error);
        toast.error('Failed to load exam types');
      }
    };
    fetchExamTypes();
  }, [api]);

  const handleInputChange = (section, field, value) => {
    if (section) {
      setFormData(prev => ({
        ...prev,
        [section]: {
          ...prev[section],
          [field]: value
        }
      }));
    } else {
      setFormData(prev => ({ ...prev, [field]: value }));
    }
  };

  const handleExperienceChange = (index, field, value) => {
    const newExperience = [...formData.experience_details];
    newExperience[index] = { ...newExperience[index], [field]: value };
    setFormData(prev => ({ ...prev, experience_details: newExperience }));
  };

  const addExperience = () => {
    setFormData(prev => ({
      ...prev,
      experience_details: [
        ...prev.experience_details,
        { employer: '', job_scope: '', position: '', period_from: '', period_to: '' }
      ]
    }));
  };

  const removeExperience = (index) => {
    if (formData.experience_details.length > 1) {
      const newExperience = formData.experience_details.filter((_, i) => i !== index);
      setFormData(prev => ({ ...prev, experience_details: newExperience }));
    }
  };

  // Handle photo capture/upload
  const handlePhotoCapture = (file, previewUrl) => {
    setPhotoFile(file);
    setPhotoPreview(previewUrl);
  };

  // Upload photo to server (after application is created)
  const uploadPhoto = async (appId) => {
    if (!photoFile) return true; // No new photo to upload
    
    setUploadingPhoto(true);
    const formDataUpload = new FormData();
    formDataUpload.append('file', photoFile);
    
    try {
      await api.post(`/candidate/applications/${appId}/photo`, formDataUpload, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      return true;
    } catch (err) {
      toast.error('Failed to upload photo');
      return false;
    } finally {
      setUploadingPhoto(false);
    }
  };

  const validateStep = (stepNum) => {
    switch (stepNum) {
      case 1:
        return !!formData.exam_type_id;
      case 2:
        const { full_name, ic_passport, email } = formData.applicant_details;
        return full_name && ic_passport && email;
      case 3:
        // Photo is mandatory
        return !!photoFile || !!photoPreview;
      case 4:
        return formData.employer_details.company_name;
      case 5:
        return formData.experience_details[0].employer && formData.experience_details[0].position;
      case 6:
        // Check required documents
        const requiredDocs = DOCUMENT_TYPES.filter(d => d.required).map(d => d.value);
        const uploadedTypes = documents.map(d => d.document_type);
        return requiredDocs.every(type => uploadedTypes.includes(type));
      default:
        return true;
    }
  };

  // Handle file upload
  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    
    // Validate file type
    const allowedTypes = ['application/pdf', 'image/jpeg', 'image/jpg', 'image/png'];
    if (!allowedTypes.includes(file.type)) {
      toast.error('Invalid file type. Only PDF, JPG, and PNG are allowed.');
      return;
    }
    
    // Validate file size (5MB)
    if (file.size > 5 * 1024 * 1024) {
      toast.error('File size exceeds 5MB limit.');
      return;
    }
    
    // If no application ID yet, create the application first
    let appId = applicationId;
    if (!appId) {
      try {
        setLoading(true);
        const response = await api.post('/candidate/applications', {
          exam_type_id: formData.exam_type_id,
          applicant_details: formData.applicant_details,
          employer_details: formData.employer_details,
          experience_details: formData.experience_details,
        });
        appId = response.data.id;
        setApplicationId(appId);
        toast.success('Application saved as draft');
      } catch (err) {
        toast.error('Failed to save application. Please try again.');
        setLoading(false);
        return;
      } finally {
        setLoading(false);
      }
    }
    
    // Upload document
    setUploading(true);
    setUploadProgress(0);
    
    const formDataUpload = new FormData();
    formDataUpload.append('file', file);
    
    try {
      const response = await api.post(
        `/candidate/applications/${appId}/documents?document_type=${selectedDocType}`,
        formDataUpload,
        {
          headers: { 'Content-Type': 'multipart/form-data' },
          onUploadProgress: (progressEvent) => {
            const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
            setUploadProgress(progress);
          }
        }
      );
      
      setDocuments(prev => [...prev, {
        id: response.data.id,
        document_type: selectedDocType,
        filename: file.name,
        size: file.size
      }]);
      
      toast.success('Document uploaded successfully');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to upload document');
    } finally {
      setUploading(false);
      setUploadProgress(0);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const handleRemoveDocument = async (docId) => {
    if (!applicationId) return;
    
    try {
      await api.delete(`/candidate/applications/${applicationId}/documents/${docId}`);
      setDocuments(prev => prev.filter(d => d.id !== docId));
      toast.success('Document removed');
    } catch (err) {
      toast.error('Failed to remove document');
    }
  };

  const handleSubmit = async () => {
    // Validate photo exists
    if (!photoFile && !photoPreview) {
      setError('Candidate photo is required');
      toast.error('Please upload your photo before submitting');
      return;
    }
    
    setError('');
    setLoading(true);

    try {
      // If application already created (during document upload), upload photo and navigate
      if (applicationId) {
        const photoUploaded = await uploadPhoto(applicationId);
        if (!photoUploaded) {
          setLoading(false);
          return;
        }
        toast.success('Application submitted successfully!');
        navigate(`/candidate/applications`);
        return;
      }
      
      // Create new application
      const response = await api.post('/candidate/applications', {
        exam_type_id: formData.exam_type_id,
        applicant_details: formData.applicant_details,
        employer_details: formData.employer_details,
        experience_details: formData.experience_details,
      });
      
      const newAppId = response.data.id;
      
      // Upload photo
      const photoUploaded = await uploadPhoto(newAppId);
      if (!photoUploaded) {
        setLoading(false);
        return;
      }
      
      toast.success('Application submitted successfully!');
      navigate(`/candidate/applications`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to submit application');
      toast.error('Failed to submit application');
    } finally {
      setLoading(false);
    }
  };

  const selectedExamType = examTypes.find(e => e.id === formData.exam_type_id);

  const steps = [
    { num: 1, title: 'Exam Type', icon: FileText },
    { num: 2, title: 'Personal Details', icon: User },
    { num: 3, title: 'Photo', icon: Camera },
    { num: 4, title: 'Employer', icon: Building2 },
    { num: 5, title: 'Experience', icon: Briefcase },
    { num: 6, title: 'Documents', icon: Upload },
    { num: 7, title: 'Review', icon: CheckCircle },
  ];

  const getDocTypeLabel = (type) => DOCUMENT_TYPES.find(d => d.value === type)?.label || type;

  return (
    <DashboardLayout>
      <div className="max-w-4xl mx-auto" data-testid="new-application-page">
        <Link to="/candidate/applications" className="inline-flex items-center gap-2 text-neutral-600 hover:text-neutral-900 mb-6">
          <ArrowLeft size={16} />
          Back to Applications
        </Link>

        <div className="mb-8">
          <h1 className="heading-section">New Exam Application</h1>
          <p className="text-neutral-600 mt-1">Complete the form to apply for certification examination</p>
        </div>

        {/* Progress Steps */}
        <div className="flex items-center justify-between mb-8 overflow-x-auto pb-2">
          {steps.map((s, i) => (
            <React.Fragment key={s.num}>
              <div className="flex flex-col items-center min-w-fit">
                <div className={`
                  w-10 h-10 rounded-full flex items-center justify-center text-sm font-semibold
                  ${step >= s.num ? 'bg-primary-900 text-white' : 'bg-neutral-200 text-neutral-500'}
                `}>
                  {step > s.num ? <CheckCircle className="h-5 w-5" /> : s.num}
                </div>
                <span className={`text-xs mt-2 ${step >= s.num ? 'text-primary-900' : 'text-neutral-500'}`}>
                  {s.title}
                </span>
              </div>
              {i < steps.length - 1 && (
                <div className={`flex-1 h-1 mx-2 ${step > s.num ? 'bg-primary-900' : 'bg-neutral-200'}`} />
              )}
            </React.Fragment>
          ))}
        </div>

        {error && (
          <Alert variant="destructive" className="mb-6">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        )}

        <Card className="dashboard-card">
          <CardContent className="p-6">
            {/* Step 1: Exam Type Selection */}
            {step === 1 && (
              <div className="space-y-6">
                <div>
                  <Label className="text-base font-semibold">Select Examination Type</Label>
                  <p className="text-sm text-neutral-500 mb-4">Choose the competency class you wish to be certified for</p>
                </div>

                <div className="grid gap-4">
                  {examTypes.map((exam) => (
                    <div
                      key={exam.id}
                      onClick={() => handleInputChange(null, 'exam_type_id', exam.id)}
                      className={`
                        p-4 border rounded-lg cursor-pointer transition-all
                        ${formData.exam_type_id === exam.id 
                          ? 'border-primary-900 bg-primary-50' 
                          : 'border-neutral-200 hover:border-neutral-300'
                        }
                      `}
                      data-testid={`exam-type-${exam.id}`}
                    >
                      <div className="flex justify-between items-start">
                        <div>
                          <p className="font-semibold">{exam.name}</p>
                          <p className="text-sm text-neutral-600 mt-1">{exam.description}</p>
                          <p className="text-xs text-neutral-500 mt-2">
                            Duration: {exam.duration_minutes} minutes | Passing Score: {exam.passing_score}%
                          </p>
                        </div>
                        <div className="text-right">
                          <p className="font-mono font-semibold text-primary-900">
                            RM {(exam.exam_fee + exam.registration_fee).toFixed(2)}
                          </p>
                          <p className="text-xs text-neutral-500">Total Fee</p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Step 2: Personal Details */}
            {step === 2 && (
              <div className="space-y-6">
                <div>
                  <Label className="text-base font-semibold">Personal Details</Label>
                  <p className="text-sm text-neutral-500 mb-4">Enter your personal information</p>
                </div>

                <div className="grid md:grid-cols-2 gap-4">
                  <div className="md:col-span-2">
                    <Label htmlFor="full_name">Full Name (as per IC/Passport) *</Label>
                    <Input
                      id="full_name"
                      value={formData.applicant_details.full_name}
                      onChange={(e) => handleInputChange('applicant_details', 'full_name', e.target.value)}
                      placeholder="Enter your full name"
                      data-testid="input-full-name"
                    />
                  </div>
                  <div>
                    <Label htmlFor="ic_passport">IC / Passport Number *</Label>
                    <Input
                      id="ic_passport"
                      value={formData.applicant_details.ic_passport}
                      onChange={(e) => handleInputChange('applicant_details', 'ic_passport', e.target.value)}
                      placeholder="e.g., 901234-56-7890"
                      data-testid="input-ic"
                    />
                  </div>
                  <div>
                    <Label htmlFor="date_of_birth">Date of Birth</Label>
                    <Input
                      id="date_of_birth"
                      type="date"
                      value={formData.applicant_details.date_of_birth}
                      onChange={(e) => handleInputChange('applicant_details', 'date_of_birth', e.target.value)}
                      data-testid="input-dob"
                    />
                  </div>
                  <div>
                    <Label htmlFor="sex">Sex</Label>
                    <Select
                      value={formData.applicant_details.sex}
                      onValueChange={(value) => handleInputChange('applicant_details', 'sex', value)}
                    >
                      <SelectTrigger data-testid="select-sex">
                        <SelectValue placeholder="Select" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="male">Male</SelectItem>
                        <SelectItem value="female">Female</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div>
                    <Label htmlFor="nationality">Nationality</Label>
                    <Input
                      id="nationality"
                      value={formData.applicant_details.nationality}
                      onChange={(e) => handleInputChange('applicant_details', 'nationality', e.target.value)}
                      placeholder="e.g., Malaysian"
                      data-testid="input-nationality"
                    />
                  </div>
                  <div>
                    <Label htmlFor="phone">Phone Number</Label>
                    <Input
                      id="phone"
                      type="tel"
                      value={formData.applicant_details.phone}
                      onChange={(e) => handleInputChange('applicant_details', 'phone', e.target.value)}
                      placeholder="+60 12-345 6789"
                      data-testid="input-phone"
                    />
                  </div>
                  <div>
                    <Label htmlFor="email">Email Address *</Label>
                    <Input
                      id="email"
                      type="email"
                      value={formData.applicant_details.email}
                      onChange={(e) => handleInputChange('applicant_details', 'email', e.target.value)}
                      placeholder="your@email.com"
                      data-testid="input-email"
                    />
                  </div>
                  <div className="md:col-span-2">
                    <Label htmlFor="address">Residential Address</Label>
                    <Textarea
                      id="address"
                      value={formData.applicant_details.address}
                      onChange={(e) => handleInputChange('applicant_details', 'address', e.target.value)}
                      placeholder="Enter your full address"
                      rows={3}
                      data-testid="input-address"
                    />
                  </div>
                </div>
              </div>
            )}

            {/* Step 3: Photo */}
            {step === 3 && (
              <div className="space-y-6">
                <div>
                  <Label className="text-base font-semibold">Candidate Photo *</Label>
                  <p className="text-sm text-neutral-500 mb-4">
                    Upload or capture a recent passport-size photograph. This photo will appear on your Hall Ticket.
                  </p>
                </div>

                <PhotoCapture 
                  onPhotoCapture={handlePhotoCapture}
                  existingPhoto={photoPreview}
                  disabled={false}
                />

                {!photoFile && !photoPreview && (
                  <Alert variant="destructive">
                    <AlertCircle className="h-4 w-4" />
                    <AlertDescription>
                      Photo is mandatory. You cannot proceed without uploading a photo.
                    </AlertDescription>
                  </Alert>
                )}
              </div>
            )}

            {/* Step 4: Employer Details */}
            {step === 4 && (
              <div className="space-y-6">
                <div>
                  <Label className="text-base font-semibold">Employer Details</Label>
                  <p className="text-sm text-neutral-500 mb-4">Enter your current employer information</p>
                </div>

                <div className="space-y-4">
                  <div>
                    <Label htmlFor="company_name">Company Name *</Label>
                    <Input
                      id="company_name"
                      value={formData.employer_details.company_name}
                      onChange={(e) => handleInputChange('employer_details', 'company_name', e.target.value)}
                      placeholder="Enter company name"
                      data-testid="input-company-name"
                    />
                  </div>
                  <div>
                    <Label htmlFor="company_address">Company Address</Label>
                    <Textarea
                      id="company_address"
                      value={formData.employer_details.company_address}
                      onChange={(e) => handleInputChange('employer_details', 'company_address', e.target.value)}
                      placeholder="Enter company address"
                      rows={3}
                      data-testid="input-company-address"
                    />
                  </div>
                </div>
              </div>
            )}

            {/* Step 5: Experience */}
            {step === 5 && (
              <div className="space-y-6">
                <div>
                  <Label className="text-base font-semibold">Work Experience</Label>
                  <p className="text-sm text-neutral-500 mb-4">Add your relevant work experience</p>
                </div>

                {formData.experience_details.map((exp, index) => (
                  <div key={index} className="p-4 border rounded-lg space-y-4">
                    <div className="flex justify-between items-center">
                      <p className="font-semibold text-sm">Experience #{index + 1}</p>
                      {formData.experience_details.length > 1 && (
                        <Button 
                          variant="ghost" 
                          size="sm" 
                          onClick={() => removeExperience(index)}
                          className="text-red-600"
                        >
                          Remove
                        </Button>
                      )}
                    </div>
                    <div className="grid md:grid-cols-2 gap-4">
                      <div>
                        <Label>Employer *</Label>
                        <Input
                          value={exp.employer}
                          onChange={(e) => handleExperienceChange(index, 'employer', e.target.value)}
                          placeholder="Company name"
                          data-testid={`exp-employer-${index}`}
                        />
                      </div>
                      <div>
                        <Label>Position *</Label>
                        <Input
                          value={exp.position}
                          onChange={(e) => handleExperienceChange(index, 'position', e.target.value)}
                          placeholder="Your job title"
                          data-testid={`exp-position-${index}`}
                        />
                      </div>
                      <div className="md:col-span-2">
                        <Label>Job Scope</Label>
                        <Textarea
                          value={exp.job_scope}
                          onChange={(e) => handleExperienceChange(index, 'job_scope', e.target.value)}
                          placeholder="Describe your responsibilities"
                          rows={2}
                          data-testid={`exp-scope-${index}`}
                        />
                      </div>
                      <div>
                        <Label>Period From</Label>
                        <Input
                          type="date"
                          value={exp.period_from}
                          onChange={(e) => handleExperienceChange(index, 'period_from', e.target.value)}
                          data-testid={`exp-from-${index}`}
                        />
                      </div>
                      <div>
                        <Label>Period To</Label>
                        <Input
                          type="date"
                          value={exp.period_to}
                          onChange={(e) => handleExperienceChange(index, 'period_to', e.target.value)}
                          data-testid={`exp-to-${index}`}
                        />
                      </div>
                    </div>
                  </div>
                ))}

                <Button variant="outline" onClick={addExperience} className="w-full">
                  + Add Another Experience
                </Button>
              </div>
            )}

            {/* Step 6: Document Upload */}
            {step === 6 && (
              <div className="space-y-6">
                <div>
                  <Label className="text-base font-semibold">Upload Documents</Label>
                  <p className="text-sm text-neutral-500 mb-4">
                    Upload required documents (PDF, JPG, PNG - Max 5MB each)
                  </p>
                </div>

                {/* Required Documents List */}
                <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
                  <p className="text-sm font-semibold text-yellow-800 mb-2">Required Documents:</p>
                  <ul className="text-sm text-yellow-700 space-y-1">
                    {DOCUMENT_TYPES.filter(d => d.required).map(doc => {
                      const uploaded = documents.some(d => d.document_type === doc.value);
                      return (
                        <li key={doc.value} className="flex items-center gap-2">
                          {uploaded ? (
                            <CheckCircle className="h-4 w-4 text-green-600" />
                          ) : (
                            <AlertCircle className="h-4 w-4 text-yellow-600" />
                          )}
                          {doc.label}
                        </li>
                      );
                    })}
                  </ul>
                </div>

                {/* Upload Form */}
                <div className="border rounded-lg p-4 space-y-4">
                  <div className="grid md:grid-cols-2 gap-4">
                    <div>
                      <Label>Document Type</Label>
                      <Select value={selectedDocType} onValueChange={setSelectedDocType}>
                        <SelectTrigger>
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          {DOCUMENT_TYPES.map(doc => (
                            <SelectItem key={doc.value} value={doc.value}>
                              {doc.label} {doc.required && '*'}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <Label>Select File</Label>
                      <Input
                        ref={fileInputRef}
                        type="file"
                        accept=".pdf,.jpg,.jpeg,.png"
                        onChange={handleFileUpload}
                        disabled={uploading}
                        data-testid="file-input"
                      />
                    </div>
                  </div>
                  
                  {uploading && (
                    <div className="space-y-2">
                      <div className="flex items-center gap-2 text-sm text-neutral-600">
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Uploading... {uploadProgress}%
                      </div>
                      <Progress value={uploadProgress} className="h-2" />
                    </div>
                  )}
                </div>

                {/* Uploaded Documents */}
                {documents.length > 0 && (
                  <div className="space-y-2">
                    <Label>Uploaded Documents ({documents.length})</Label>
                    {documents.map((doc) => (
                      <div key={doc.id} className="flex items-center justify-between p-3 bg-neutral-50 rounded-lg">
                        <div className="flex items-center gap-3">
                          <File className="h-5 w-5 text-primary-900" />
                          <div>
                            <p className="text-sm font-medium">{doc.filename}</p>
                            <p className="text-xs text-neutral-500">{getDocTypeLabel(doc.document_type)}</p>
                          </div>
                        </div>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleRemoveDocument(doc.id)}
                          className="text-red-600 hover:text-red-700"
                        >
                          <X className="h-4 w-4" />
                        </Button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Step 7: Review */}
            {step === 7 && (
              <div className="space-y-6">
                <div>
                  <Label className="text-base font-semibold">Review Your Application</Label>
                  <p className="text-sm text-neutral-500 mb-4">Please review all information before submitting</p>
                </div>

                <div className="space-y-4">
                  {/* Exam Type */}
                  <div className="p-4 bg-primary-50 rounded-lg">
                    <p className="text-sm font-semibold text-primary-900 mb-2">Examination Type</p>
                    <p className="font-semibold">{selectedExamType?.name}</p>
                    <p className="text-sm text-neutral-600 mt-1">
                      Fee: RM {((selectedExamType?.exam_fee || 0) + (selectedExamType?.registration_fee || 0)).toFixed(2)}
                    </p>
                  </div>

                  {/* Photo Preview */}
                  {photoPreview && (
                    <div className="p-4 border rounded-lg">
                      <p className="text-sm font-semibold mb-2">Candidate Photo</p>
                      <div className="flex items-center gap-4">
                        <div className="w-20 h-24 rounded overflow-hidden border">
                          <img src={photoPreview} alt="Candidate" className="w-full h-full object-cover" />
                        </div>
                        <div className="flex items-center gap-2 text-green-600">
                          <CheckCircle className="h-4 w-4" />
                          <span className="text-sm">Photo uploaded</span>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Personal Details */}
                  <div className="p-4 border rounded-lg">
                    <p className="text-sm font-semibold mb-2">Personal Details</p>
                    <div className="grid grid-cols-2 gap-2 text-sm">
                      <p className="text-neutral-500">Name:</p>
                      <p>{formData.applicant_details.full_name}</p>
                      <p className="text-neutral-500">IC/Passport:</p>
                      <p>{formData.applicant_details.ic_passport}</p>
                      <p className="text-neutral-500">Email:</p>
                      <p>{formData.applicant_details.email}</p>
                      <p className="text-neutral-500">Phone:</p>
                      <p>{formData.applicant_details.phone}</p>
                    </div>
                  </div>

                  {/* Employer */}
                  <div className="p-4 border rounded-lg">
                    <p className="text-sm font-semibold mb-2">Employer Details</p>
                    <p className="text-sm">{formData.employer_details.company_name}</p>
                    <p className="text-sm text-neutral-500">{formData.employer_details.company_address}</p>
                  </div>

                  {/* Experience */}
                  <div className="p-4 border rounded-lg">
                    <p className="text-sm font-semibold mb-2">Experience ({formData.experience_details.length})</p>
                    {formData.experience_details.map((exp, i) => (
                      <div key={i} className="text-sm mb-2">
                        <p>{exp.position} at {exp.employer}</p>
                        <p className="text-neutral-500">{exp.period_from} - {exp.period_to}</p>
                      </div>
                    ))}
                  </div>

                  {/* Documents */}
                  <div className="p-4 border rounded-lg">
                    <p className="text-sm font-semibold mb-2">Documents ({documents.length})</p>
                    {documents.length === 0 ? (
                      <p className="text-sm text-neutral-500">No documents uploaded</p>
                    ) : (
                      documents.map((doc, i) => (
                        <div key={i} className="text-sm flex items-center gap-2 mb-1">
                          <CheckCircle className="h-4 w-4 text-green-600" />
                          <span>{getDocTypeLabel(doc.document_type)}</span>
                        </div>
                      ))
                    )}
                  </div>
                </div>

                <Alert>
                  <CheckCircle className="h-4 w-4" />
                  <AlertDescription>
                    By submitting this application, you confirm that all information provided is accurate and complete.
                  </AlertDescription>
                </Alert>
              </div>
            )}

            {/* Navigation Buttons */}
            <div className="flex justify-between mt-8 pt-6 border-t">
              <Button
                variant="outline"
                onClick={() => setStep(s => s - 1)}
                disabled={step === 1}
              >
                <ArrowLeft className="mr-2 h-4 w-4" />
                Previous
              </Button>

              {step < 7 ? (
                <Button
                  onClick={() => setStep(s => s + 1)}
                  disabled={!validateStep(step)}
                  className="bg-primary-900 hover:bg-primary-800"
                  data-testid="next-step-btn"
                >
                  Next
                  <ArrowRight className="ml-2 h-4 w-4" />
                </Button>
              ) : (
                <Button
                  onClick={handleSubmit}
                  disabled={loading || uploadingPhoto}
                  className="bg-secondary-700 hover:bg-secondary-800"
                  data-testid="submit-application-btn"
                >
                  {loading || uploadingPhoto ? 'Submitting...' : 'Submit Application'}
                  <CheckCircle className="ml-2 h-4 w-4" />
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </DashboardLayout>
  );
};

export default NewApplication;
