import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { Textarea } from '../../components/ui/textarea';
import { 
  FileText, ArrowLeft, Download, CheckCircle, XCircle, Clock,
  User, Building2, Briefcase, File, Calendar, AlertTriangle,
  MapPin, Phone, Mail, Loader2
} from 'lucide-react';
import { toast } from 'sonner';

const StaffApplicationDetail = () => {
  const { id } = useParams();
  const { api } = useAuth();
  const navigate = useNavigate();
  
  const [application, setApplication] = useState(null);
  const [loading, setLoading] = useState(true);
  const [reviewLoading, setReviewLoading] = useState(false);
  const [reviewNotes, setReviewNotes] = useState('');
  const [amendmentNotes, setAmendmentNotes] = useState('');

  useEffect(() => {
    const fetchApplication = async () => {
      try {
        const response = await api.get(`/staff/applications/${id}`);
        setApplication(response.data);
      } catch (error) {
        console.error('Failed to fetch application:', error);
        toast.error('Failed to load application details');
      } finally {
        setLoading(false);
      }
    };
    fetchApplication();
  }, [api, id]);

  const getStatusBadge = (status) => {
    const statusConfig = {
      draft: { class: 'bg-neutral-100 text-neutral-700', label: 'Draft' },
      submitted: { class: 'bg-blue-100 text-blue-700', label: 'Submitted' },
      under_review: { class: 'bg-yellow-100 text-yellow-700', label: 'Under Review' },
      amendment_required: { class: 'bg-red-100 text-red-700', label: 'Amendment Required' },
      approved: { class: 'bg-green-100 text-green-700', label: 'Approved' },
      rejected: { class: 'bg-red-100 text-red-700', label: 'Rejected' },
      payment_pending: { class: 'bg-orange-100 text-orange-700', label: 'Payment Pending' },
      payment_completed: { class: 'bg-green-100 text-green-700', label: 'Payment Completed' },
    };
    const config = statusConfig[status] || { class: 'bg-neutral-100 text-neutral-700', label: status };
    return <Badge className={config.class}>{config.label}</Badge>;
  };

  const handleReview = async (decision) => {
    if (!application) return;
    
    setReviewLoading(true);
    try {
      await api.put(`/staff/applications/${application.id}/review`, {
        status: decision,
        review_notes: reviewNotes,
        amendment_notes: decision === 'amendment_required' ? amendmentNotes : null
      });
      
      const actionText = decision === 'approved' 
        ? 'approved - payment unlocked for candidate' 
        : decision === 'rejected' 
          ? 'rejected' 
          : 'sent for amendment';
      
      toast.success(`Application ${actionText}`);
      navigate('/staff/applications');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update application');
    } finally {
      setReviewLoading(false);
    }
  };

  if (loading) {
    return (
      <DashboardLayout>
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-900"></div>
        </div>
      </DashboardLayout>
    );
  }

  if (!application) {
    return (
      <DashboardLayout>
        <div className="text-center py-12">
          <h2 className="text-xl font-semibold text-neutral-700">Application not found</h2>
          <Link to="/staff/applications">
            <Button className="mt-4">Back to Applications</Button>
          </Link>
        </div>
      </DashboardLayout>
    );
  }

  const canReview = application.status === 'submitted' || application.status === 'under_review';

  return (
    <DashboardLayout>
      <div className="max-w-5xl mx-auto space-y-6" data-testid="staff-application-detail">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <Link to="/staff/applications" className="inline-flex items-center gap-2 text-neutral-600 hover:text-neutral-900 mb-2">
              <ArrowLeft size={16} />
              Back to Applications
            </Link>
            <h1 className="heading-section">Application Review</h1>
          </div>
        </div>

        {/* Status Card */}
        <Card className="dashboard-card">
          <CardContent className="p-6">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <p className="text-sm text-neutral-500 font-mono mb-1">{application.application_number}</p>
                <h2 className="text-xl font-semibold">{application.exam_type?.name}</h2>
                <p className="text-neutral-600">{application.exam_type?.competency_class?.replace('_', ' ')}</p>
              </div>
              <div className="flex items-center gap-4">
                {getStatusBadge(application.status)}
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Review Actions - Only show if can review */}
        {canReview && (
          <Card className="dashboard-card border-primary-200 bg-primary-50">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-primary-900">
                <FileText className="h-5 w-5" />
                Review Actions
              </CardTitle>
              <CardDescription>Review the application and take action</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="text-sm font-medium">Review Notes</label>
                <Textarea
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  placeholder="Add any notes about this application..."
                  rows={2}
                  className="mt-1"
                />
              </div>

              <div>
                <label className="text-sm font-medium">Amendment Notes (if requesting amendment)</label>
                <Textarea
                  value={amendmentNotes}
                  onChange={(e) => setAmendmentNotes(e.target.value)}
                  placeholder="Specify what needs to be amended..."
                  rows={2}
                  className="mt-1"
                />
              </div>

              <div className="flex flex-wrap gap-3 pt-2">
                <Button
                  onClick={() => handleReview('approved')}
                  disabled={reviewLoading}
                  className="bg-green-600 hover:bg-green-700"
                  data-testid="approve-btn"
                >
                  {reviewLoading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <CheckCircle className="mr-2 h-4 w-4" />}
                  Approve (Unlock Payment)
                </Button>
                <Button
                  variant="outline"
                  onClick={() => handleReview('amendment_required')}
                  disabled={reviewLoading || !amendmentNotes}
                  className="text-yellow-600 border-yellow-600 hover:bg-yellow-50"
                  data-testid="amend-btn"
                >
                  <Clock className="mr-2 h-4 w-4" />
                  Request Amendment
                </Button>
                <Button
                  variant="outline"
                  onClick={() => handleReview('rejected')}
                  disabled={reviewLoading}
                  className="text-red-600 border-red-600 hover:bg-red-50"
                  data-testid="reject-btn"
                >
                  <XCircle className="mr-2 h-4 w-4" />
                  Reject
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Amendment Notes (if any) */}
        {application.amendment_notes && (
          <Alert variant="destructive">
            <AlertTriangle className="h-4 w-4" />
            <AlertDescription>
              <p className="font-semibold">Amendment Required</p>
              <p>{application.amendment_notes}</p>
            </AlertDescription>
          </Alert>
        )}

        <div className="grid lg:grid-cols-2 gap-6">
          {/* Personal Details */}
          <Card className="dashboard-card">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <User className="h-5 w-5" />
                Personal Details
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4 text-sm">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <p className="text-neutral-500">Full Name</p>
                    <p className="font-medium">{application.applicant_details?.full_name}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">IC/Passport</p>
                    <p className="font-medium">{application.applicant_details?.ic_passport}</p>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <p className="text-neutral-500">Date of Birth</p>
                    <p className="font-medium">{application.applicant_details?.date_of_birth || '-'}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">Nationality</p>
                    <p className="font-medium">{application.applicant_details?.nationality || 'Malaysian'}</p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Mail className="h-4 w-4 text-neutral-400" />
                  <span>{application.applicant_details?.email}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Phone className="h-4 w-4 text-neutral-400" />
                  <span>{application.applicant_details?.phone || '-'}</span>
                </div>
                <div className="flex items-start gap-2">
                  <MapPin className="h-4 w-4 text-neutral-400 mt-0.5" />
                  <span>{application.applicant_details?.address || '-'}</span>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Employer Details */}
          <Card className="dashboard-card">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Building2 className="h-5 w-5" />
                Employer Details
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4 text-sm">
                <div>
                  <p className="text-neutral-500">Company Name</p>
                  <p className="font-medium">{application.employer_details?.company_name}</p>
                </div>
                <div>
                  <p className="text-neutral-500">Company Address</p>
                  <p className="font-medium">{application.employer_details?.company_address || '-'}</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Work Experience */}
        <Card className="dashboard-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Briefcase className="h-5 w-5" />
              Work Experience ({application.experience_details?.length || 0})
            </CardTitle>
          </CardHeader>
          <CardContent>
            {application.experience_details?.length > 0 ? (
              <div className="space-y-4">
                {application.experience_details.map((exp, index) => (
                  <div key={index} className="p-4 bg-neutral-50 rounded-lg">
                    <p className="font-semibold">{exp.position} at {exp.employer}</p>
                    <p className="text-sm text-neutral-600">{exp.job_scope}</p>
                    <p className="text-sm text-neutral-500 mt-1">
                      {exp.period_from} - {exp.period_to || 'Present'}
                    </p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-neutral-500 text-center py-4">No experience listed</p>
            )}
          </CardContent>
        </Card>

        {/* Documents */}
        <Card className="dashboard-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <File className="h-5 w-5" />
              Uploaded Documents ({application.documents?.length || 0})
            </CardTitle>
            <CardDescription>Review submitted documents for verification</CardDescription>
          </CardHeader>
          <CardContent>
            {application.documents?.length > 0 ? (
              <div className="space-y-2">
                {application.documents.map((doc) => (
                  <div key={doc.id} className="flex items-center justify-between p-3 bg-neutral-50 rounded-lg">
                    <div className="flex items-center gap-3">
                      <File className="h-5 w-5 text-primary-900" />
                      <div>
                        <p className="text-sm font-medium">{doc.original_filename}</p>
                        <p className="text-xs text-neutral-500 capitalize">{doc.document_type?.replace('_', ' ')}</p>
                      </div>
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => window.open(`${api.defaults.baseURL}/documents/${doc.id}/download`, '_blank')}
                    >
                      <Download className="h-4 w-4 mr-1" />
                      Download
                    </Button>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-center py-8">
                <AlertTriangle className="h-12 w-12 text-yellow-300 mx-auto mb-3" />
                <p className="text-neutral-500">No documents uploaded</p>
                <p className="text-sm text-yellow-600 mt-2">Consider requesting amendment for missing documents</p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Exam Details */}
        <Card className="dashboard-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5" />
              Examination Details
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid md:grid-cols-2 gap-4 text-sm">
              <div>
                <p className="text-neutral-500">Exam Type</p>
                <p className="font-medium">{application.exam_type?.name}</p>
              </div>
              <div>
                <p className="text-neutral-500">Competency Class</p>
                <p className="font-medium">{application.exam_type?.competency_class?.replace('_', ' ')}</p>
              </div>
              <div>
                <p className="text-neutral-500">Duration</p>
                <p className="font-medium">{application.exam_type?.duration_minutes} minutes</p>
              </div>
              <div>
                <p className="text-neutral-500">Passing Score</p>
                <p className="font-medium">{application.exam_type?.passing_score}%</p>
              </div>
              <div>
                <p className="text-neutral-500">Exam Fee</p>
                <p className="font-medium">RM {application.exam_type?.exam_fee?.toFixed(2)}</p>
              </div>
              <div>
                <p className="text-neutral-500">Registration Fee</p>
                <p className="font-medium">RM {application.exam_type?.registration_fee?.toFixed(2)}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Timeline */}
        <Card className="dashboard-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Calendar className="h-5 w-5" />
              Timeline
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-center gap-4">
                <div className="w-3 h-3 bg-primary-900 rounded-full"></div>
                <div>
                  <p className="text-sm font-medium">Application Submitted</p>
                  <p className="text-xs text-neutral-500">{new Date(application.created_at).toLocaleString()}</p>
                </div>
              </div>
              {application.review_date && (
                <div className="flex items-center gap-4">
                  <div className="w-3 h-3 bg-blue-600 rounded-full"></div>
                  <div>
                    <p className="text-sm font-medium">Application Reviewed</p>
                    <p className="text-xs text-neutral-500">{new Date(application.review_date).toLocaleString()}</p>
                    {application.review_notes && (
                      <p className="text-xs text-neutral-600 mt-1">Notes: {application.review_notes}</p>
                    )}
                  </div>
                </div>
              )}
              {application.payment_date && (
                <div className="flex items-center gap-4">
                  <div className="w-3 h-3 bg-green-600 rounded-full"></div>
                  <div>
                    <p className="text-sm font-medium">Payment Completed</p>
                    <p className="text-xs text-neutral-500">{new Date(application.payment_date).toLocaleString()}</p>
                  </div>
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </DashboardLayout>
  );
};

export default StaffApplicationDetail;
