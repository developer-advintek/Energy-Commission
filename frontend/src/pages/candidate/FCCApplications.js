import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Badge } from '../../components/ui/badge';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { Separator } from '../../components/ui/separator';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../../components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Textarea } from '../../components/ui/textarea';
import { 
  Globe, FileText, Clock, CheckCircle, XCircle, AlertTriangle,
  Loader2, Plus, Eye, Calendar, Award, Lock, Info, RefreshCw,
  Building, Briefcase, GraduationCap
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const COMPETENCY_CLASSES = [
  { value: 'gas_engineer', label: 'Gas Engineer' },
  { value: 'gas_engineer_supervisor', label: 'Gas Engineer Supervisor' },
  { value: 'gas_fitter_i', label: 'Gas Fitter Class I' },
  { value: 'gas_fitter_ii', label: 'Gas Fitter Class II' },
  { value: 'gas_fitter_iii', label: 'Gas Fitter Class III' }
];

const COUNTRIES = [
  'United Kingdom', 'Australia', 'New Zealand', 'Singapore', 'Japan', 
  'Germany', 'Netherlands', 'United States', 'Canada', 'Other'
];

const FCCApplications = () => {
  const { api } = useAuth();
  const [loading, setLoading] = useState(true);
  const [applications, setApplications] = useState([]);
  const [selectedApp, setSelectedApp] = useState(null);
  const [detailModalOpen, setDetailModalOpen] = useState(false);
  const [newAppModalOpen, setNewAppModalOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  
  const [newAppForm, setNewAppForm] = useState({
    foreign_country: '',
    foreign_qualification: '',
    foreign_institution: '',
    qualification_date: '',
    years_of_experience: '',
    target_competency_class: ''
  });

  const fetchApplications = useCallback(async () => {
    setLoading(true);
    try {
      // Use the enhanced dashboard endpoint
      const response = await api.get('/candidate/fcc/dashboard');
      if (response.data.has_applications) {
        setApplications(response.data.applications || []);
      } else {
        setApplications([]);
      }
    } catch (error) {
      console.error('Failed to fetch FCC applications:', error);
      // Fall back to regular endpoint
      try {
        const fallbackResponse = await api.get('/candidate/fcc/applications');
        setApplications(fallbackResponse.data.applications || []);
      } catch (fallbackError) {
        if (fallbackError.response?.status === 403) {
          toast.error('FCC Applications are only available for Foreign Competency Conversion candidates');
        } else {
          toast.error('Failed to load applications');
        }
      }
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    fetchApplications();
  }, [fetchApplications]);

  const formatDate = (dateStr) => {
    if (!dateStr) return 'N/A';
    try {
      return format(parseISO(dateStr), 'dd MMM yyyy');
    } catch {
      return dateStr;
    }
  };

  const getStatusBadge = (status) => {
    const config = {
      draft: { class: 'bg-neutral-100 text-neutral-700', label: 'Draft', icon: FileText },
      submitted: { class: 'bg-blue-100 text-blue-700', label: 'Submitted', icon: Clock },
      document_review: { class: 'bg-yellow-100 text-yellow-700', label: 'Document Review', icon: FileText },
      eligibility_approved: { class: 'bg-blue-100 text-blue-700', label: 'Eligibility Approved', icon: CheckCircle },
      payment_pending: { class: 'bg-orange-100 text-orange-700', label: 'Payment Pending', icon: Clock },
      exam_scheduled: { class: 'bg-purple-100 text-purple-700', label: 'Exam Scheduled', icon: Calendar },
      exam_completed: { class: 'bg-purple-100 text-purple-700', label: 'Exam Completed', icon: CheckCircle },
      interview_scheduled: { class: 'bg-indigo-100 text-indigo-700', label: 'Interview Scheduled', icon: Calendar },
      interview_completed: { class: 'bg-indigo-100 text-indigo-700', label: 'Interview Completed', icon: CheckCircle },
      final_review: { class: 'bg-orange-100 text-orange-700', label: 'Final Review', icon: Clock },
      approved: { class: 'bg-green-100 text-green-700', label: 'Approved', icon: CheckCircle },
      failed: { class: 'bg-red-100 text-red-700', label: 'Failed', icon: XCircle },
      archived: { class: 'bg-neutral-100 text-neutral-600', label: 'Archived', icon: Lock }
    };
    const c = config[status] || { class: 'bg-neutral-100 text-neutral-600', label: status, icon: Clock };
    const Icon = c.icon;
    return (
      <Badge className={c.class}>
        <Icon className="h-3 w-3 mr-1" />
        {c.label}
      </Badge>
    );
  };

  // Exam booking state
  const [examModalOpen, setExamModalOpen] = useState(false);
  const [availableSessions, setAvailableSessions] = useState([]);
  const [selectedSession, setSelectedSession] = useState(null);
  const [examFee, setExamFee] = useState(0);
  const [loadingSessions, setLoadingSessions] = useState(false);
  const [bookingExam, setBookingExam] = useState(false);
  const [payingForExam, setPayingForExam] = useState(false);
  const [examAppId, setExamAppId] = useState(null);

  const openExamModal = async (app) => {
    setExamAppId(app.id);
    setSelectedSession(null);
    setExamModalOpen(true);
    setLoadingSessions(true);
    
    try {
      const response = await api.get(`/candidate/fcc/applications/${app.id}/available-sessions`);
      setAvailableSessions(response.data.sessions || []);
      setExamFee(response.data.exam_fee || 300);
    } catch (error) {
      toast.error('Failed to load available sessions');
    } finally {
      setLoadingSessions(false);
    }
  };

  const handleApplyForExam = async () => {
    if (!selectedSession) {
      toast.error('Please select an exam session');
      return;
    }
    
    setBookingExam(true);
    try {
      await api.post(`/candidate/fcc/applications/${examAppId}/apply-exam`, {
        session_id: selectedSession
      });
      toast.success('Exam session selected. Please proceed to payment.');
      fetchApplications();
      setExamModalOpen(false);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to apply for exam');
    } finally {
      setBookingExam(false);
    }
  };

  const handlePayForExam = async (appId) => {
    setPayingForExam(true);
    try {
      const response = await api.post(`/candidate/fcc/applications/${appId}/pay`);
      toast.success(`Payment successful! Docket: ${response.data.docket_number}`);
      fetchApplications();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to process payment');
    } finally {
      setPayingForExam(false);
    }
  };

  const handleCreateApplication = async () => {
    if (!newAppForm.foreign_country || !newAppForm.target_competency_class) {
      toast.error('Please fill in all required fields');
      return;
    }
    
    setSubmitting(true);
    try {
      const response = await api.post('/candidate/fcc/applications', {
        ...newAppForm,
        years_of_experience: parseInt(newAppForm.years_of_experience) || 0
      });
      toast.success(`Application ${response.data.application_number} created`);
      setNewAppModalOpen(false);
      setNewAppForm({
        foreign_country: '',
        foreign_qualification: '',
        foreign_institution: '',
        qualification_date: '',
        years_of_experience: '',
        target_competency_class: ''
      });
      fetchApplications();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create application');
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitApplication = async (appId) => {
    try {
      await api.put(`/candidate/fcc/applications/${appId}/submit`);
      toast.success('Application submitted successfully');
      fetchApplications();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit application');
    }
  };

  const openDetailModal = async (app) => {
    try {
      const response = await api.get(`/candidate/fcc/applications/${app.id}`);
      setSelectedApp(response.data);
      setDetailModalOpen(true);
    } catch (error) {
      toast.error('Failed to load application details');
    }
  };

  const canCreateNewApplication = () => {
    const activeApp = applications.find(app => 
      !['failed', 'archived', 'approved'].includes(app.status)
    );
    return !activeApp;
  };

  if (loading) {
    return (
      <DashboardLayout>
        <div className="flex items-center justify-center h-64">
          <Loader2 className="h-8 w-8 animate-spin text-primary-900" />
        </div>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout>
      <div className="space-y-6" data-testid="fcc-applications-page">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="heading-section flex items-center gap-2">
              <Globe className="h-6 w-6" />
              Foreign Competency Conversion
            </h1>
            <p className="text-neutral-600 mt-1">Apply to convert your foreign gas competency qualification</p>
          </div>
          {canCreateNewApplication() && (
            <Button onClick={() => setNewAppModalOpen(true)} data-testid="new-fcc-btn">
              <Plus className="h-4 w-4 mr-2" />
              New Application
            </Button>
          )}
        </div>

        {/* Info Banner */}
        <Alert className="border-blue-200 bg-blue-50">
          <Info className="h-4 w-4 text-blue-600" />
          <AlertDescription className="text-blue-700">
            The Foreign Competency Conversion (FCC) allows qualified professionals with recognized 
            foreign gas competency certifications to obtain Malaysian certification. The process 
            includes document verification, written examination, and interview assessment.
          </AlertDescription>
        </Alert>

        {/* Applications List */}
        {applications.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center">
              <Globe className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
              <h3 className="font-heading font-semibold text-lg mb-2">No Applications</h3>
              <p className="text-neutral-500 mb-4">You haven&apos;t submitted any FCC applications yet.</p>
              <Button onClick={() => setNewAppModalOpen(true)}>
                <Plus className="h-4 w-4 mr-2" />
                Start New Application
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {applications.map((app) => (
              <Card 
                key={app.id} 
                className={`${app.is_locked ? 'border-neutral-300 bg-neutral-50' : ''}`}
                data-testid={`fcc-app-${app.id}`}
              >
                <CardContent className="p-5">
                  <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <span className="font-mono font-semibold">{app.application_number}</span>
                        {getStatusBadge(app.status)}
                        {app.is_locked && (
                          <Badge className="bg-neutral-200 text-neutral-700">
                            <Lock className="h-3 w-3 mr-1" />
                            Locked
                          </Badge>
                        )}
                      </div>
                      
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                        <div>
                          <p className="text-neutral-500">Country</p>
                          <p className="font-medium">{app.foreign_country}</p>
                        </div>
                        <div>
                          <p className="text-neutral-500">Target Class</p>
                          <p className="font-medium capitalize">{app.target_competency_class?.replace(/_/g, ' ')}</p>
                        </div>
                        <div>
                          <p className="text-neutral-500">Submitted</p>
                          <p className="font-medium">{formatDate(app.submitted_at)}</p>
                        </div>
                        <div>
                          <p className="text-neutral-500">Stage</p>
                          <p className="font-medium capitalize">{app.current_stage?.replace(/_/g, ' ')}</p>
                        </div>
                      </div>

                      {/* Failed Status Alert */}
                      {app.status === 'failed' && (
                        <Alert className="mt-4 border-red-200 bg-red-50">
                          <XCircle className="h-4 w-4 text-red-600" />
                          <AlertDescription className="text-red-700">
                            <strong>Failed – Foreign Competency Conversion</strong>
                            <br />
                            <span className="text-sm">
                              Stage: {app.failure_stage?.replace(/_/g, ' ')} | 
                              Date: {formatDate(app.failure_date)}
                            </span>
                            <br />
                            <span className="text-sm">
                              No digital certificate issued due to unsuccessful outcome.
                            </span>
                            {app.reapplication_eligible_date && (
                              <span className="block text-sm mt-1">
                                Reapplication eligible from: <strong>{formatDate(app.reapplication_eligible_date)}</strong>
                              </span>
                            )}
                          </AlertDescription>
                        </Alert>
                      )}

                      {/* Approved Status */}
                      {app.status === 'approved' && (
                        <Alert className="mt-4 border-green-200 bg-green-50">
                          <Award className="h-4 w-4 text-green-600" />
                          <AlertDescription className="text-green-700">
                            <strong>Approved!</strong> Your competency certificate will be issued shortly.
                          </AlertDescription>
                        </Alert>
                      )}

                      {/* Eligibility Approved - Can Apply for Exam */}
                      {app.status === 'eligibility_approved' && (
                        <Alert className="mt-4 border-teal-200 bg-teal-50">
                          <CheckCircle className="h-4 w-4 text-teal-600" />
                          <AlertDescription className="text-teal-700">
                            <strong>Documents Verified!</strong> You can now apply for the written examination. 
                            Click &quot;Apply for Exam&quot; to select an exam session and make payment.
                          </AlertDescription>
                        </Alert>
                      )}

                      {/* Payment Pending */}
                      {app.status === 'payment_pending' && (
                        <Alert className="mt-4 border-orange-200 bg-orange-50">
                          <Clock className="h-4 w-4 text-orange-600" />
                          <AlertDescription className="text-orange-700">
                            <strong>Payment Required!</strong> Please complete payment to confirm your exam booking.
                            Amount: <strong>RM {app.exam_fee || 300}</strong>
                          </AlertDescription>
                        </Alert>
                      )}

                      {/* Exam Scheduled */}
                      {app.status === 'exam_scheduled' && (
                        <Alert className="mt-4 border-purple-200 bg-purple-50">
                          <Calendar className="h-4 w-4 text-purple-600" />
                          <AlertDescription className="text-purple-700">
                            <strong>Exam Booked!</strong> Your docket number is <strong>{app.docket_number}</strong>.
                            Check your notifications for exam date and venue details.
                          </AlertDescription>
                        </Alert>
                      )}

                      {/* Exam Completed - Awaiting Interview Assignment */}
                      {app.status === 'exam_completed' && (
                        <Alert className="mt-4 border-indigo-200 bg-indigo-50">
                          <CheckCircle className="h-4 w-4 text-indigo-600" />
                          <AlertDescription className="text-indigo-700">
                            <strong>Written Exam Passed!</strong> {app.exam_score && <>Score: <strong>{app.exam_score}%</strong>.</>} 
                            Please wait for ST Staff to assign you to an interview session.
                          </AlertDescription>
                        </Alert>
                      )}

                      {/* Interview Scheduled */}
                      {app.status === 'interview_scheduled' && (
                        <Alert className="mt-4 border-violet-200 bg-violet-50">
                          <Calendar className="h-4 w-4 text-violet-600" />
                          <AlertDescription className="text-violet-700">
                            <strong>Interview Scheduled!</strong> You have been assigned to an interview session. 
                            Check your notifications for date, time, and venue details. Please arrive 30 minutes early.
                          </AlertDescription>
                        </Alert>
                      )}

                      {/* Interview Completed - Final Review */}
                      {app.status === 'interview_completed' && (
                        <Alert className="mt-4 border-amber-200 bg-amber-50">
                          <CheckCircle className="h-4 w-4 text-amber-600" />
                          <AlertDescription className="text-amber-700">
                            <strong>Interview Completed!</strong> Your application is now under final review. 
                            You will be notified once the final decision is made.
                          </AlertDescription>
                        </Alert>
                      )}

                      {/* Final Review */}
                      {app.status === 'final_review' && (
                        <Alert className="mt-4 border-amber-200 bg-amber-50">
                          <Clock className="h-4 w-4 text-amber-600" />
                          <AlertDescription className="text-amber-700">
                            <strong>Final Review in Progress.</strong> ST Staff are reviewing your application. 
                            You will be notified once the final decision is made.
                          </AlertDescription>
                        </Alert>
                      )}

                      {/* Approved */}
                      {app.status === 'approved' && (
                        <Alert className="mt-4 border-green-200 bg-green-50">
                          <CheckCircle className="h-4 w-4 text-green-600" />
                          <AlertDescription className="text-green-700">
                            <strong>Congratulations!</strong> Your FCC application has been approved. 
                            Your competency certificate will be issued shortly. Check your notifications for details.
                          </AlertDescription>
                        </Alert>
                      )}

                      {/* Failed */}
                      {app.status === 'failed' && (
                        <Alert className="mt-4 border-red-200 bg-red-50">
                          <XCircle className="h-4 w-4 text-red-600" />
                          <AlertDescription className="text-red-700">
                            <strong>Application Not Approved.</strong> Unfortunately, your FCC application was not successful. 
                            {app.reapplication_eligible_date && (
                              <> You may reapply after {new Date(app.reapplication_eligible_date).toLocaleDateString()}.</>
                            )}
                          </AlertDescription>
                        </Alert>
                      )}
                    </div>

                    <div className="flex gap-2">
                      <Button variant="outline" size="sm" onClick={() => openDetailModal(app)}>
                        <Eye className="h-4 w-4 mr-2" />
                        View Details
                      </Button>
                      {app.status === 'draft' && !app.is_locked && (
                        <Button size="sm" onClick={() => handleSubmitApplication(app.id)}>
                          Submit
                        </Button>
                      )}
                      {/* Apply for Exam button */}
                      {app.status === 'eligibility_approved' && (
                        <Button 
                          size="sm" 
                          onClick={() => openExamModal(app)}
                          className="bg-teal-600 hover:bg-teal-700"
                          data-testid={`apply-exam-${app.id}`}
                        >
                          <Calendar className="h-4 w-4 mr-2" />
                          Apply for Exam
                        </Button>
                      )}
                      {/* Pay for Exam button */}
                      {app.status === 'payment_pending' && (
                        <Button 
                          size="sm" 
                          onClick={() => handlePayForExam(app.id)}
                          disabled={payingForExam}
                          className="bg-orange-600 hover:bg-orange-700"
                          data-testid={`pay-exam-${app.id}`}
                        >
                          {payingForExam ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <CheckCircle className="h-4 w-4 mr-2" />}
                          Pay RM {app.exam_fee || 300}
                        </Button>
                      )}
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* New Application Modal */}
      <Dialog open={newAppModalOpen} onOpenChange={setNewAppModalOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Globe className="h-5 w-5" />
              New Foreign Competency Conversion Application
            </DialogTitle>
            <DialogDescription>
              Provide details about your foreign gas competency qualification.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 py-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Country of Qualification *</Label>
                <Select 
                  value={newAppForm.foreign_country}
                  onValueChange={(v) => setNewAppForm({...newAppForm, foreign_country: v})}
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
                  value={newAppForm.target_competency_class}
                  onValueChange={(v) => setNewAppForm({...newAppForm, target_competency_class: v})}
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
              <Label>Foreign Qualification Title *</Label>
              <Input
                value={newAppForm.foreign_qualification}
                onChange={(e) => setNewAppForm({...newAppForm, foreign_qualification: e.target.value})}
                placeholder="e.g., Gas Safe Registered Engineer"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Institution/Issuing Body *</Label>
                <Input
                  value={newAppForm.foreign_institution}
                  onChange={(e) => setNewAppForm({...newAppForm, foreign_institution: e.target.value})}
                  placeholder="e.g., Gas Safe Register UK"
                />
              </div>

              <div className="space-y-2">
                <Label>Qualification Date *</Label>
                <Input
                  type="date"
                  value={newAppForm.qualification_date}
                  onChange={(e) => setNewAppForm({...newAppForm, qualification_date: e.target.value})}
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label>Years of Experience *</Label>
              <Input
                type="number"
                min="0"
                value={newAppForm.years_of_experience}
                onChange={(e) => setNewAppForm({...newAppForm, years_of_experience: e.target.value})}
                placeholder="Enter years of experience"
              />
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setNewAppModalOpen(false)}>Cancel</Button>
            <Button onClick={handleCreateApplication} disabled={submitting}>
              {submitting ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Plus className="h-4 w-4 mr-2" />}
              Create Application
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Detail Modal */}
      <Dialog open={detailModalOpen} onOpenChange={setDetailModalOpen}>
        <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>
              Application Details: {selectedApp?.application?.application_number}
            </DialogTitle>
          </DialogHeader>

          {selectedApp && (
            <div className="space-y-6 py-4">
              {/* Status Banner */}
              {selectedApp.application.status === 'failed' && (
                <Alert className="border-red-300 bg-red-50">
                  <XCircle className="h-5 w-5 text-red-600" />
                  <AlertDescription className="text-red-800">
                    <p className="font-semibold text-lg">Failed – Foreign Competency Conversion</p>
                    <Separator className="my-2 bg-red-200" />
                    <div className="grid grid-cols-2 gap-4 mt-2 text-sm">
                      <div>
                        <p className="text-red-600">Stage of Failure</p>
                        <p className="font-medium capitalize">{selectedApp.application.failure_stage?.replace(/_/g, ' ')}</p>
                      </div>
                      <div>
                        <p className="text-red-600">Result Declaration Date</p>
                        <p className="font-medium">{formatDate(selectedApp.application.failure_date)}</p>
                      </div>
                    </div>
                    {selectedApp.application.failure_reason && (
                      <div className="mt-3">
                        <p className="text-red-600 text-sm">Reason</p>
                        <p className="font-medium">{selectedApp.application.failure_reason}</p>
                      </div>
                    )}
                    <Separator className="my-3 bg-red-200" />
                    <div className="bg-red-100 p-3 rounded">
                      <p className="font-semibold flex items-center gap-2">
                        <Award className="h-4 w-4" />
                        Certificate Status
                      </p>
                      <p className="text-sm mt-1">No digital certificate issued due to unsuccessful outcome.</p>
                    </div>
                    {selectedApp.application.reapplication_eligible_date && (
                      <div className="mt-3 p-3 bg-white rounded border border-red-200">
                        <p className="flex items-center gap-2 text-sm">
                          <RefreshCw className="h-4 w-4" />
                          <strong>Reapplication:</strong> You may submit a new application after{' '}
                          <strong>{formatDate(selectedApp.application.reapplication_eligible_date)}</strong>
                        </p>
                      </div>
                    )}
                  </AlertDescription>
                </Alert>
              )}

              {/* Application Info */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">Application Information</CardTitle>
                </CardHeader>
                <CardContent className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-neutral-500">Application Number</p>
                    <p className="font-mono font-medium">{selectedApp.application.application_number}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">Status</p>
                    {getStatusBadge(selectedApp.application.status)}
                  </div>
                  <div>
                    <p className="text-neutral-500">Current Stage</p>
                    <p className="font-medium capitalize">{selectedApp.application.current_stage?.replace(/_/g, ' ')}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">Submitted Date</p>
                    <p className="font-medium">{formatDate(selectedApp.application.submitted_at)}</p>
                  </div>
                </CardContent>
              </Card>

              {/* Foreign Qualification */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-base flex items-center gap-2">
                    <GraduationCap className="h-4 w-4" />
                    Foreign Qualification
                  </CardTitle>
                </CardHeader>
                <CardContent className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-neutral-500">Country</p>
                    <p className="font-medium">{selectedApp.application.foreign_country}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">Qualification</p>
                    <p className="font-medium">{selectedApp.application.foreign_qualification}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">Institution</p>
                    <p className="font-medium">{selectedApp.application.foreign_institution}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">Qualification Date</p>
                    <p className="font-medium">{selectedApp.application.qualification_date}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">Years of Experience</p>
                    <p className="font-medium">{selectedApp.application.years_of_experience} years</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">Target Competency Class</p>
                    <p className="font-medium capitalize">{selectedApp.application.target_competency_class?.replace(/_/g, ' ')}</p>
                  </div>
                </CardContent>
              </Card>

              {/* Exam Result */}
              {selectedApp.exam_result && (
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">Written Examination Result</CardTitle>
                  </CardHeader>
                  <CardContent className="grid grid-cols-3 gap-4 text-sm">
                    <div>
                      <p className="text-neutral-500">Score</p>
                      <p className="font-medium text-lg">{selectedApp.exam_result.score}%</p>
                    </div>
                    <div>
                      <p className="text-neutral-500">Result</p>
                      <Badge className={selectedApp.exam_result.passed ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}>
                        {selectedApp.exam_result.passed ? 'Passed' : 'Failed'}
                      </Badge>
                    </div>
                    <div>
                      <p className="text-neutral-500">Date</p>
                      <p className="font-medium">{formatDate(selectedApp.exam_result.result_date)}</p>
                    </div>
                  </CardContent>
                </Card>
              )}

              {/* Interview Result */}
              {selectedApp.interview_evaluation && (
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">Interview Evaluation</CardTitle>
                  </CardHeader>
                  <CardContent className="grid grid-cols-3 gap-4 text-sm">
                    <div>
                      <p className="text-neutral-500">Score</p>
                      <p className="font-medium text-lg">{selectedApp.interview_evaluation.total_score}%</p>
                    </div>
                    <div>
                      <p className="text-neutral-500">Outcome</p>
                      <Badge className={selectedApp.interview_evaluation.outcome === 'pass' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}>
                        {selectedApp.interview_evaluation.outcome}
                      </Badge>
                    </div>
                    <div>
                      <p className="text-neutral-500">Date</p>
                      <p className="font-medium">{formatDate(selectedApp.interview_evaluation.evaluation_date)}</p>
                    </div>
                  </CardContent>
                </Card>
              )}

              {/* Failure Log (if available) */}
              {selectedApp.failure_log && (
                <Card className="border-red-200">
                  <CardHeader>
                    <CardTitle className="text-base text-red-700">Failure Record</CardTitle>
                  </CardHeader>
                  <CardContent className="text-sm space-y-3">
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-neutral-500">Decision Authority</p>
                        <p className="font-medium">{selectedApp.failure_log.decision_authority}</p>
                      </div>
                      <div>
                        <p className="text-neutral-500">Decision Timestamp</p>
                        <p className="font-medium">{formatDate(selectedApp.failure_log.decision_timestamp)}</p>
                      </div>
                    </div>
                    <div>
                      <p className="text-neutral-500">Notifications</p>
                      <div className="flex gap-2 mt-1">
                        {selectedApp.failure_log.portal_notification_sent && (
                          <Badge variant="outline" className="text-xs">Portal ✓</Badge>
                        )}
                        {selectedApp.failure_log.email_notification_sent && (
                          <Badge variant="outline" className="text-xs">Email ✓</Badge>
                        )}
                        {selectedApp.failure_log.sms_notification_sent && (
                          <Badge variant="outline" className="text-xs">SMS ✓</Badge>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Exam Session Selection Modal */}
      <Dialog open={examModalOpen} onOpenChange={setExamModalOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Calendar className="h-5 w-5" />
              Select Exam Session
            </DialogTitle>
            <DialogDescription>
              Choose an available exam session for your FCC written examination
            </DialogDescription>
          </DialogHeader>

          <div className="py-4">
            {loadingSessions ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-8 w-8 animate-spin text-primary-900" />
              </div>
            ) : availableSessions.length === 0 ? (
              <Alert className="border-yellow-200 bg-yellow-50">
                <AlertTriangle className="h-4 w-4 text-yellow-600" />
                <AlertDescription className="text-yellow-700">
                  No exam sessions are currently available. Please check back later or contact ST staff.
                </AlertDescription>
              </Alert>
            ) : (
              <div className="space-y-4">
                <Alert className="border-blue-200 bg-blue-50">
                  <Info className="h-4 w-4 text-blue-600" />
                  <AlertDescription className="text-blue-700">
                    Examination Fee: <strong>RM {examFee.toFixed(2)}</strong>. 
                    Select a session and proceed to payment.
                  </AlertDescription>
                </Alert>
                
                <div className="space-y-2">
                  {availableSessions.map((session) => (
                    <div 
                      key={session.id}
                      onClick={() => setSelectedSession(session.id)}
                      className={`p-4 border rounded-lg cursor-pointer transition-colors ${
                        selectedSession === session.id 
                          ? 'border-primary-600 bg-primary-50' 
                          : 'border-neutral-200 hover:border-neutral-300'
                      }`}
                      data-testid={`session-${session.id}`}
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-medium">{session.exam_type_name}</p>
                          <p className="text-sm text-neutral-600">
                            <Calendar className="h-3 w-3 inline mr-1" />
                            {session.session_date} at {session.session_time}
                          </p>
                          <p className="text-sm text-neutral-500">{session.venue}</p>
                        </div>
                        <div className="text-right">
                          <Badge variant="outline" className="bg-green-50 text-green-700">
                            {session.available_seats} seats left
                          </Badge>
                          {selectedSession === session.id && (
                            <CheckCircle className="h-5 w-5 text-primary-600 mt-2" />
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setExamModalOpen(false)}>Cancel</Button>
            <Button 
              onClick={handleApplyForExam} 
              disabled={bookingExam || !selectedSession}
              data-testid="confirm-exam-session-btn"
            >
              {bookingExam ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <CheckCircle className="h-4 w-4 mr-2" />}
              Confirm & Proceed to Payment
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default FCCApplications;
