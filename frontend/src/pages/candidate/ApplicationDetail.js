import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  FileText, ArrowLeft, Download, CreditCard, Calendar, Clock, 
  CheckCircle, AlertTriangle, User, Building2, Briefcase, File,
  MapPin, Loader2, Receipt, FileDown, Ticket
} from 'lucide-react';
import { toast } from 'sonner';

const ApplicationDetail = () => {
  const { id } = useParams();
  const { api } = useAuth();
  const navigate = useNavigate();
  
  const [application, setApplication] = useState(null);
  const [loading, setLoading] = useState(true);
  const [paymentLoading, setPaymentLoading] = useState(false);
  const [downloadingSlip, setDownloadingSlip] = useState(false);
  const [downloadingSummary, setDownloadingSummary] = useState(false);
  const [downloadingHallTicket, setDownloadingHallTicket] = useState(false);

  useEffect(() => {
    const fetchApplication = async () => {
      try {
        const response = await api.get(`/candidate/applications/${id}`);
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

  const handlePayment = async () => {
    setPaymentLoading(true);
    try {
      const response = await api.post(`/candidate/applications/${id}/pay`, {
        payment_method: 'online'
      });
      toast.success(`Payment successful! Reference: ${response.data.payment_reference}`);
      // Refresh application
      const updatedApp = await api.get(`/candidate/applications/${id}`);
      setApplication(updatedApp.data);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Payment failed');
    } finally {
      setPaymentLoading(false);
    }
  };

  const handleDownloadPaymentSlip = async () => {
    setDownloadingSlip(true);
    try {
      // Download PDF directly from backend
      const response = await api.get(`/candidate/applications/${id}/payment-slip/pdf`, {
        responseType: 'blob'
      });
      
      // Create download link
      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `payment_slip_${application.application_number}.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      
      toast.success('Payment slip downloaded successfully');
    } catch (error) {
      toast.error('Failed to download payment slip');
    } finally {
      setDownloadingSlip(false);
    }
  };

  const handleDownloadSummary = async () => {
    setDownloadingSummary(true);
    try {
      // Download PDF directly from backend
      const response = await api.get(`/candidate/applications/${id}/summary/pdf`, {
        responseType: 'blob'
      });
      
      // Create download link
      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `application_summary_${application.application_number}.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      
      toast.success('Application summary downloaded successfully');
    } catch (error) {
      toast.error('Failed to download application summary');
    } finally {
      setDownloadingSummary(false);
    }
  };

  const handleDownloadHallTicket = async () => {
    setDownloadingHallTicket(true);
    try {
      const response = await api.get(`/candidate/applications/${id}/hall-ticket/pdf`, {
        responseType: 'blob'
      });
      
      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `hall_ticket_${application.application_number}.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      
      toast.success('Hall ticket downloaded successfully');
    } catch (error) {
      const message = error.response?.data?.detail || 'Failed to download hall ticket';
      toast.error(message);
    } finally {
      setDownloadingHallTicket(false);
    }
  };

  // Check if hall ticket can be downloaded
  const canDownloadHallTicket = application?.payment_status === 'completed' && application?.booking;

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
          <Link to="/candidate/applications">
            <Button className="mt-4">Back to Applications</Button>
          </Link>
        </div>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout>
      <div className="max-w-4xl mx-auto space-y-6" data-testid="application-detail-page">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <Link to="/candidate/applications" className="inline-flex items-center gap-2 text-neutral-600 hover:text-neutral-900 mb-2">
              <ArrowLeft size={16} />
              Back to Applications
            </Link>
            <h1 className="heading-section">Application Details</h1>
          </div>
          <div className="flex gap-2">
            <Button 
              variant="outline" 
              onClick={handleDownloadSummary}
              disabled={downloadingSummary}
            >
              {downloadingSummary ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <FileDown className="h-4 w-4 mr-2" />}
              Download Summary
            </Button>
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
                
                {/* Payment Button */}
                {application.status === 'payment_pending' && (
                  <Button 
                    onClick={handlePayment} 
                    disabled={paymentLoading}
                    className="bg-secondary-700 hover:bg-secondary-800"
                  >
                    {paymentLoading ? (
                      <><Loader2 className="h-4 w-4 animate-spin mr-2" /> Processing...</>
                    ) : (
                      <><CreditCard className="h-4 w-4 mr-2" /> Pay Now (RM {application.payment_amount?.toFixed(2)})</>
                    )}
                  </Button>
                )}
                
                {/* Book Exam Button */}
                {application.status === 'payment_completed' && !application.booking && (
                  <Link to={`/candidate/applications/${id}/book`}>
                    <Button className="bg-primary-900 hover:bg-primary-800">
                      <Calendar className="h-4 w-4 mr-2" />
                      Book Exam Session
                    </Button>
                  </Link>
                )}
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Payment Info */}
        {application.payment_status === 'completed' && (
          <Card className="dashboard-card border-green-200 bg-green-50">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-4">
                  <div className="w-12 h-12 bg-green-100 rounded-full flex items-center justify-center">
                    <CheckCircle className="h-6 w-6 text-green-600" />
                  </div>
                  <div>
                    <p className="font-semibold text-green-800">Payment Completed</p>
                    <p className="text-sm text-green-700">Reference: {application.payment_reference}</p>
                    <p className="text-sm text-green-600">
                      Paid on {new Date(application.payment_date).toLocaleDateString()} • RM {application.payment_amount?.toFixed(2)}
                    </p>
                  </div>
                </div>
                <Button 
                  variant="outline" 
                  onClick={handleDownloadPaymentSlip}
                  disabled={downloadingSlip}
                  className="border-green-600 text-green-700 hover:bg-green-100"
                >
                  {downloadingSlip ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Receipt className="h-4 w-4 mr-2" />}
                  Download Slip
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Booking Info */}
        {application.booking && (
          <Card className="dashboard-card border-blue-200 bg-blue-50">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-4">
                  <div className="w-12 h-12 bg-blue-100 rounded-full flex items-center justify-center">
                    <Calendar className="h-6 w-6 text-blue-600" />
                  </div>
                  <div>
                    <p className="font-semibold text-blue-800">Exam Booked</p>
                    <p className="text-sm text-blue-700 font-mono">Docket: {application.booking.docket_number}</p>
                    {application.booking.session && (
                      <div className="flex items-center gap-4 text-sm text-blue-600 mt-1">
                        <span className="flex items-center gap-1">
                          <Calendar className="h-4 w-4" />
                          {application.booking.session.session_date}
                        </span>
                        <span className="flex items-center gap-1">
                          <Clock className="h-4 w-4" />
                          {application.booking.session.start_time} - {application.booking.session.end_time}
                        </span>
                        <span className="flex items-center gap-1">
                          <MapPin className="h-4 w-4" />
                          {application.booking.session.venue}
                        </span>
                      </div>
                    )}
                  </div>
                </div>
                
                {/* Hall Ticket Download */}
                {canDownloadHallTicket && (
                  <Button
                    onClick={handleDownloadHallTicket}
                    disabled={downloadingHallTicket}
                    className="bg-blue-700 hover:bg-blue-800"
                    data-testid="download-hall-ticket-btn"
                  >
                    {downloadingHallTicket ? (
                      <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                    ) : (
                      <Ticket className="h-4 w-4 mr-2" />
                    )}
                    Download Hall Ticket
                  </Button>
                )}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Amendment Required */}
        {application.status === 'amendment_required' && (
          <Alert variant="destructive">
            <AlertTriangle className="h-4 w-4" />
            <AlertDescription>
              <p className="font-semibold">Amendment Required</p>
              <p>{application.amendment_notes}</p>
            </AlertDescription>
          </Alert>
        )}

        {/* Personal Details */}
        <Card className="dashboard-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <User className="h-5 w-5" />
              Personal Details
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid md:grid-cols-2 gap-4 text-sm">
              <div>
                <p className="text-neutral-500">Full Name</p>
                <p className="font-medium">{application.applicant_details?.full_name}</p>
              </div>
              <div>
                <p className="text-neutral-500">IC/Passport</p>
                <p className="font-medium">{application.applicant_details?.ic_passport}</p>
              </div>
              <div>
                <p className="text-neutral-500">Email</p>
                <p className="font-medium">{application.applicant_details?.email}</p>
              </div>
              <div>
                <p className="text-neutral-500">Phone</p>
                <p className="font-medium">{application.applicant_details?.phone || '-'}</p>
              </div>
              <div className="md:col-span-2">
                <p className="text-neutral-500">Address</p>
                <p className="font-medium">{application.applicant_details?.address || '-'}</p>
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
            <div className="text-sm">
              <p className="text-neutral-500">Company Name</p>
              <p className="font-medium">{application.employer_details?.company_name}</p>
              <p className="text-neutral-500 mt-4">Company Address</p>
              <p className="font-medium">{application.employer_details?.company_address || '-'}</p>
            </div>
          </CardContent>
        </Card>

        {/* Experience */}
        <Card className="dashboard-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Briefcase className="h-5 w-5" />
              Work Experience
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {application.experience_details?.map((exp, index) => (
                <div key={index} className="p-4 bg-neutral-50 rounded-lg">
                  <p className="font-semibold">{exp.position} at {exp.employer}</p>
                  <p className="text-sm text-neutral-600">{exp.job_scope}</p>
                  <p className="text-sm text-neutral-500 mt-1">
                    {exp.period_from} - {exp.period_to || 'Present'}
                  </p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Documents */}
        <Card className="dashboard-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <File className="h-5 w-5" />
              Documents ({application.documents?.length || 0})
            </CardTitle>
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
                      variant="ghost"
                      size="sm"
                      onClick={() => window.open(`${api.defaults.baseURL}/documents/${doc.id}/download`, '_blank')}
                    >
                      <Download className="h-4 w-4" />
                    </Button>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-neutral-500 text-center py-4">No documents uploaded</p>
            )}
          </CardContent>
        </Card>

        {/* Timeline */}
        <Card className="dashboard-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Clock className="h-5 w-5" />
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
              {application.booking && (
                <div className="flex items-center gap-4">
                  <div className="w-3 h-3 bg-secondary-600 rounded-full"></div>
                  <div>
                    <p className="text-sm font-medium">Exam Session Booked</p>
                    <p className="text-xs text-neutral-500">{new Date(application.booking.booking_date).toLocaleString()}</p>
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

export default ApplicationDetail;
