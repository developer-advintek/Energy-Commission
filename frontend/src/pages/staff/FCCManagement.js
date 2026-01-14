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
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { 
  Globe, FileText, Clock, CheckCircle, XCircle, AlertTriangle,
  Loader2, Eye, Calendar, Award, Lock, Search, Download, RefreshCw,
  User, BarChart3, Filter, Play, FileWarning, Info
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const FAILURE_STAGES = [
  { value: 'written_exam', label: 'Written Examination' },
  { value: 'interview', label: 'Interview' },
  { value: 'final_evaluation', label: 'Final Evaluation' },
  { value: 'document_verification', label: 'Document Verification' }
];

const FAILURE_REASONS = {
  written_exam: [
    { value: 'below_passing', label: 'Score below passing threshold' },
    { value: 'incomplete', label: 'Examination not completed' },
    { value: 'misconduct', label: 'Examination misconduct detected' }
  ],
  interview: [
    { value: 'below_passing', label: 'Interview score below passing threshold' },
    { value: 'no_show', label: 'Candidate did not attend the interview' },
    { value: 'insufficient_experience', label: 'Demonstrated insufficient practical experience' },
    { value: 'communication_issues', label: 'Unable to demonstrate competency in technical communication' }
  ],
  final_evaluation: [
    { value: 'below_threshold', label: 'Overall score below threshold for competency conversion' },
    { value: 'document_issues', label: 'Foreign qualification documents could not be verified' },
    { value: 'experience_gap', label: 'Experience does not meet minimum requirements' },
    { value: 'regulatory_concerns', label: 'Does not meet regulatory requirements for competency class' }
  ],
  document_verification: [
    { value: 'invalid_documents', label: 'Submitted documents are invalid or falsified' },
    { value: 'unverifiable', label: 'Documents could not be verified with issuing authority' },
    { value: 'expired', label: 'Foreign qualification has expired' }
  ]
};

const FCCManagement = () => {
  const { api } = useAuth();
  const [loading, setLoading] = useState(true);
  const [applications, setApplications] = useState([]);
  const [stats, setStats] = useState({});
  const [failureLogs, setFailureLogs] = useState([]);
  const [selectedApp, setSelectedApp] = useState(null);
  const [detailModalOpen, setDetailModalOpen] = useState(false);
  const [failureModalOpen, setFailureModalOpen] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [activeTab, setActiveTab] = useState('applications');

  const [failureForm, setFailureForm] = useState({
    failure_stage: '',
    failure_reason: '',
    failure_details: ''
  });

  // Document Review state
  const [reviewModalOpen, setReviewModalOpen] = useState(false);
  const [reviewForm, setReviewForm] = useState({
    decision: '',
    review_notes: '',
    missing_documents: []
  });
  const [reviewing, setReviewing] = useState(false);
  const [candidateDocuments, setCandidateDocuments] = useState([]);
  const [loadingDocuments, setLoadingDocuments] = useState(false);

  // Interview Assignment state
  const [eligibleCandidates, setEligibleCandidates] = useState([]);
  const [interviewSessions, setInterviewSessions] = useState([]);
  const [assignModalOpen, setAssignModalOpen] = useState(false);
  const [selectedCandidate, setSelectedCandidate] = useState(null);
  const [selectedSessionId, setSelectedSessionId] = useState('');
  const [assigning, setAssigning] = useState(false);
  const [interviewResultModalOpen, setInterviewResultModalOpen] = useState(false);
  const [interviewResultForm, setInterviewResultForm] = useState({
    passed: '',
    score: '',
    notes: ''
  });
  const [savingResult, setSavingResult] = useState(false);

  // Final Evaluation state
  const [finalEvalModalOpen, setFinalEvalModalOpen] = useState(false);
  const [finalEvalForm, setFinalEvalForm] = useState({
    outcome: '',
    document_verification_score: 80,
    qualification_equivalency_score: 80,
    experience_assessment_score: 80,
    exam_performance_score: 0,
    interview_performance_score: 0,
    decision_reason: '',
    recommendations: ''
  });
  const [submittingEval, setSubmittingEval] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [appsRes, statsRes, logsRes] = await Promise.all([
        api.get('/staff/fcc/applications'),
        api.get('/staff/fcc/dashboard-stats'),
        api.get('/staff/fcc/failure-logs')
      ]);
      setApplications(appsRes.data.applications || []);
      setStats(statsRes.data.stats || {});
      setFailureLogs(logsRes.data.logs || []);
    } catch (error) {
      console.error('Failed to fetch FCC data:', error);
      toast.error('Failed to load FCC data');
    } finally {
      setLoading(false);
    }
  }, [api]);

  // Fetch interview-related data when the Interview Assignment tab is active
  const fetchInterviewData = useCallback(async () => {
    try {
      const [eligibleRes, sessionsRes] = await Promise.all([
        api.get('/staff/fcc/interview-eligible'),
        api.get('/staff/interview-sessions')
      ]);
      setEligibleCandidates(eligibleRes.data.eligible_candidates || []);
      setInterviewSessions(sessionsRes.data.sessions || sessionsRes.data || []);
    } catch (error) {
      console.error('Failed to fetch interview data:', error);
    }
  }, [api]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  useEffect(() => {
    if (activeTab === 'interview-assign') {
      fetchInterviewData();
    }
  }, [activeTab, fetchInterviewData]);

  const formatDate = (dateStr) => {
    if (!dateStr) return 'N/A';
    try {
      return format(parseISO(dateStr), 'dd MMM yyyy HH:mm');
    } catch {
      return dateStr;
    }
  };

  const getStatusBadge = (status) => {
    const config = {
      draft: { class: 'bg-neutral-100 text-neutral-700', label: 'Draft' },
      submitted: { class: 'bg-blue-100 text-blue-700', label: 'Submitted' },
      document_review: { class: 'bg-yellow-100 text-yellow-700', label: 'Document Review' },
      eligibility_approved: { class: 'bg-blue-100 text-blue-700', label: 'Eligibility Approved' },
      payment_pending: { class: 'bg-orange-100 text-orange-700', label: 'Payment Pending' },
      exam_scheduled: { class: 'bg-purple-100 text-purple-700', label: 'Exam Scheduled' },
      exam_completed: { class: 'bg-purple-100 text-purple-700', label: 'Exam Completed' },
      interview_scheduled: { class: 'bg-indigo-100 text-indigo-700', label: 'Interview Scheduled' },
      interview_completed: { class: 'bg-indigo-100 text-indigo-700', label: 'Interview Completed' },
      final_review: { class: 'bg-orange-100 text-orange-700', label: 'Final Review' },
      approved: { class: 'bg-green-100 text-green-700', label: 'Approved' },
      failed: { class: 'bg-red-100 text-red-700', label: 'Failed' },
      archived: { class: 'bg-neutral-100 text-neutral-600', label: 'Archived' }
    };
    const c = config[status] || { class: 'bg-neutral-100', label: status };
    return <Badge className={c.class}>{c.label}</Badge>;
  };

  const openFailureModal = (app) => {
    setSelectedApp(app);
    setFailureForm({ failure_stage: '', failure_reason: '', failure_details: '' });
    setFailureModalOpen(true);
  };

  const openReviewModal = async (app) => {
    setSelectedApp(app);
    setReviewForm({ decision: '', review_notes: '', missing_documents: [] });
    setCandidateDocuments([]);
    setReviewModalOpen(true);
    
    // Fetch candidate documents
    setLoadingDocuments(true);
    try {
      const response = await api.get(`/staff/fcc/applications/${app.id}/documents`);
      setCandidateDocuments(response.data.documents || []);
    } catch (error) {
      console.error('Failed to fetch documents:', error);
      toast.error('Failed to load candidate documents');
    } finally {
      setLoadingDocuments(false);
    }
  };

  const getDocumentTypeLabel = (type) => {
    const labels = {
      'foreign_certificate': 'Foreign Qualification Certificate',
      'identity_proof': 'Identity Proof (Passport/IC)',
      'employment_verification': 'Employment Verification',
      'other': 'Other Supporting Document'
    };
    return labels[type] || type;
  };

  const handleDocumentReview = async () => {
    if (!reviewForm.decision) {
      toast.error('Please select a review decision');
      return;
    }
    
    if (reviewForm.decision === 'needs_revision' && !reviewForm.review_notes) {
      toast.error('Please provide revision notes');
      return;
    }

    setReviewing(true);
    try {
      await api.put(`/staff/fcc/applications/${selectedApp.id}/document-review`, {
        decision: reviewForm.decision,
        review_notes: reviewForm.review_notes,
        missing_documents: reviewForm.missing_documents.filter(d => d.trim())
      });
      
      const successMessages = {
        approved: 'Documents approved. Candidate can now apply for examination.',
        rejected: 'Application rejected due to document verification failure.',
        needs_revision: 'Document revision requested. Candidate notified.'
      };
      
      toast.success(successMessages[reviewForm.decision] || 'Review submitted');
      setReviewModalOpen(false);
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit review');
    } finally {
      setReviewing(false);
    }
  };

  const handleProcessFailure = async () => {
    if (!failureForm.failure_stage || !failureForm.failure_reason) {
      toast.error('Please select failure stage and reason');
      return;
    }

    setProcessing(true);
    try {
      const reasonLabel = FAILURE_REASONS[failureForm.failure_stage]?.find(
        r => r.value === failureForm.failure_reason
      )?.label || failureForm.failure_reason;

      await api.post(`/staff/fcc/applications/${selectedApp.id}/process-failure`, {
        failure_stage: failureForm.failure_stage,
        failure_reason: reasonLabel,
        failure_details: failureForm.failure_details
      });
      
      toast.success('Application marked as failed and notifications sent');
      setFailureModalOpen(false);
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to process failure');
    } finally {
      setProcessing(false);
    }
  };

  const handleAutoDetect = async () => {
    setProcessing(true);
    try {
      const response = await api.post('/staff/fcc/auto-detect-failures');
      if (response.data.processed_count > 0) {
        toast.success(`Auto-detected and processed ${response.data.processed_count} failures`);
        fetchData();
      } else {
        toast.info('No new failures detected');
      }
    } catch (error) {
      toast.error('Failed to run auto-detection');
    } finally {
      setProcessing(false);
    }
  };

  const handleExportLogs = async () => {
    try {
      const response = await api.get('/staff/fcc/failure-logs?export=true');
      const blob = new Blob([JSON.stringify(response.data, null, 2)], { type: 'application/json' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `fcc_failure_logs_${new Date().toISOString().split('T')[0]}.json`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      toast.success('Failure logs exported');
    } catch (error) {
      toast.error('Failed to export logs');
    }
  };

  // Interview Assignment handlers
  const openAssignModal = (candidate) => {
    setSelectedCandidate(candidate);
    setSelectedSessionId('');
    setAssignModalOpen(true);
  };

  const handleAssignInterview = async () => {
    if (!selectedSessionId) {
      toast.error('Please select an interview session');
      return;
    }

    setAssigning(true);
    try {
      const formData = new FormData();
      formData.append('fcc_application_id', selectedCandidate.fcc_application_id);
      formData.append('interview_session_id', selectedSessionId);

      await api.post('/staff/fcc/assign-interview', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      toast.success('Candidate assigned to interview session successfully');
      setAssignModalOpen(false);
      fetchInterviewData();
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to assign interview');
    } finally {
      setAssigning(false);
    }
  };

  const openInterviewResultModal = (app) => {
    setSelectedApp(app);
    setInterviewResultForm({ passed: '', score: '', notes: '' });
    setInterviewResultModalOpen(true);
  };

  const handleSaveInterviewResult = async () => {
    if (interviewResultForm.passed === '') {
      toast.error('Please select pass or fail');
      return;
    }

    setSavingResult(true);
    try {
      const formData = new FormData();
      formData.append('passed', interviewResultForm.passed === 'true');
      if (interviewResultForm.score) {
        formData.append('interview_score', interviewResultForm.score);
      }
      if (interviewResultForm.notes) {
        formData.append('interview_notes', interviewResultForm.notes);
      }

      await api.post(`/staff/fcc/applications/${selectedApp.id}/complete-interview`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      toast.success('Interview result saved successfully');
      setInterviewResultModalOpen(false);
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save interview result');
    } finally {
      setSavingResult(false);
    }
  };

  // Final Evaluation handlers
  const openFinalEvalModal = async (app) => {
    setSelectedApp(app);
    
    // Pre-populate scores if available
    const examScore = app.exam_score || 0;
    const interviewScore = app.interview_score || 0;
    
    setFinalEvalForm({
      outcome: '',
      document_verification_score: 80,
      qualification_equivalency_score: 80,
      experience_assessment_score: 80,
      exam_performance_score: examScore,
      interview_performance_score: interviewScore,
      decision_reason: '',
      recommendations: ''
    });
    setFinalEvalModalOpen(true);
  };

  const handleSubmitFinalEval = async () => {
    if (!finalEvalForm.outcome) {
      toast.error('Please select an outcome (Approve or Reject)');
      return;
    }
    
    if (!finalEvalForm.decision_reason) {
      toast.error('Please provide a decision reason');
      return;
    }

    setSubmittingEval(true);
    try {
      await api.post(`/staff/fcc/applications/${selectedApp.id}/final-evaluation`, {
        outcome: finalEvalForm.outcome,
        document_verification_score: finalEvalForm.document_verification_score,
        qualification_equivalency_score: finalEvalForm.qualification_equivalency_score,
        experience_assessment_score: finalEvalForm.experience_assessment_score,
        exam_performance_score: finalEvalForm.exam_performance_score,
        interview_performance_score: finalEvalForm.interview_performance_score,
        decision_reason: finalEvalForm.decision_reason,
        recommendations: finalEvalForm.recommendations,
        approved_competency_class: selectedApp?.target_competency_class
      });
      
      const successMessage = finalEvalForm.outcome === 'approved' 
        ? 'Application approved! Certificate will be issued.'
        : 'Application has been rejected.';
      toast.success(successMessage);
      setFinalEvalModalOpen(false);
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit final evaluation');
    } finally {
      setSubmittingEval(false);
    }
  };

  const calculateTotalScore = () => {
    const scores = [
      finalEvalForm.document_verification_score,
      finalEvalForm.qualification_equivalency_score,
      finalEvalForm.experience_assessment_score,
      finalEvalForm.exam_performance_score,
      finalEvalForm.interview_performance_score
    ];
    return Math.round(scores.reduce((a, b) => a + b, 0) / 5);
  };

  const openDetailModal = async (app) => {
    try {
      const response = await api.get(`/staff/fcc/applications/${app.id}`);
      setSelectedApp(response.data);
      setDetailModalOpen(true);
    } catch (error) {
      toast.error('Failed to load application details');
    }
  };

  const filteredApplications = applications.filter(app => {
    const matchesSearch = 
      app.application_number?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      app.candidate_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      app.candidate_email?.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === 'all' || app.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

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
      <div className="space-y-6" data-testid="fcc-management-page">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="heading-section flex items-center gap-2">
              <Globe className="h-6 w-6" />
              FCC Management
            </h1>
            <p className="text-neutral-600 mt-1">Manage Foreign Competency Conversion applications</p>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" onClick={handleAutoDetect} disabled={processing}>
              <Play className="h-4 w-4 mr-2" />
              Auto-Detect Failures
            </Button>
            <Button variant="outline" onClick={handleExportLogs}>
              <Download className="h-4 w-4 mr-2" />
              Export Logs
            </Button>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-neutral-500">Total</p>
                  <p className="text-2xl font-bold">{stats.total_applications || 0}</p>
                </div>
                <FileText className="h-8 w-8 text-neutral-300" />
              </div>
            </CardContent>
          </Card>
          
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-neutral-500">In Progress</p>
                  <p className="text-2xl font-bold text-blue-600">{stats.in_progress || 0}</p>
                </div>
                <Clock className="h-8 w-8 text-blue-200" />
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-neutral-500">Approved</p>
                  <p className="text-2xl font-bold text-green-600">{stats.approved || 0}</p>
                </div>
                <CheckCircle className="h-8 w-8 text-green-200" />
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-neutral-500">Failed</p>
                  <p className="text-2xl font-bold text-red-600">{stats.failed || 0}</p>
                </div>
                <XCircle className="h-8 w-8 text-red-200" />
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-neutral-500">Failed @ Exam</p>
                  <p className="text-2xl font-bold text-orange-600">{stats.failed_at_exam || 0}</p>
                </div>
                <FileWarning className="h-8 w-8 text-orange-200" />
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-neutral-500">Failed @ Interview</p>
                  <p className="text-2xl font-bold text-purple-600">{stats.failed_at_interview || 0}</p>
                </div>
                <User className="h-8 w-8 text-purple-200" />
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList>
            <TabsTrigger value="applications">Applications</TabsTrigger>
            <TabsTrigger value="interview-assign">Interview Assignment</TabsTrigger>
            <TabsTrigger value="final-evaluation">Final Evaluation</TabsTrigger>
            <TabsTrigger value="failure-logs">Failure Logs (Audit)</TabsTrigger>
          </TabsList>

          <TabsContent value="applications" className="mt-4">
            {/* Filters */}
            <div className="flex flex-col md:flex-row gap-4 mb-4">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                <Input
                  placeholder="Search by application number, name, or email..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-48">
                  <Filter className="h-4 w-4 mr-2" />
                  <SelectValue placeholder="Filter by status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Status</SelectItem>
                  <SelectItem value="submitted">Submitted</SelectItem>
                  <SelectItem value="document_review">Document Review</SelectItem>
                  <SelectItem value="exam_completed">Exam Completed</SelectItem>
                  <SelectItem value="interview_scheduled">Interview Scheduled</SelectItem>
                  <SelectItem value="interview_completed">Interview Completed</SelectItem>
                  <SelectItem value="final_review">Final Review</SelectItem>
                  <SelectItem value="approved">Approved</SelectItem>
                  <SelectItem value="failed">Failed</SelectItem>
                </SelectContent>
              </Select>
            </div>

            {/* Applications Table */}
            <Card>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Application #</TableHead>
                    <TableHead>Candidate</TableHead>
                    <TableHead>Country</TableHead>
                    <TableHead>Target Class</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Stage</TableHead>
                    <TableHead>Submitted</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filteredApplications.map((app) => (
                    <TableRow key={app.id} className={app.is_locked ? 'bg-neutral-50' : ''}>
                      <TableCell className="font-mono text-sm">{app.application_number}</TableCell>
                      <TableCell>
                        <div>
                          <p className="font-medium">{app.candidate_name}</p>
                          <p className="text-xs text-neutral-500">{app.candidate_email}</p>
                        </div>
                      </TableCell>
                      <TableCell>{app.foreign_country}</TableCell>
                      <TableCell className="capitalize">{app.target_competency_class?.replace(/_/g, ' ')}</TableCell>
                      <TableCell>{getStatusBadge(app.status)}</TableCell>
                      <TableCell className="capitalize">{app.current_stage?.replace(/_/g, ' ')}</TableCell>
                      <TableCell>{formatDate(app.submitted_at)}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-1">
                          <Button variant="ghost" size="sm" onClick={() => openDetailModal(app)}>
                            <Eye className="h-4 w-4" />
                          </Button>
                          {/* Document Review Button - shown for document_review stage */}
                          {app.current_stage === 'document_review' && app.status === 'submitted' && (
                            <Button 
                              variant="ghost" 
                              size="sm" 
                              className="text-blue-600 hover:text-blue-700"
                              onClick={() => openReviewModal(app)}
                              data-testid={`review-docs-${app.id}`}
                            >
                              <FileText className="h-4 w-4" />
                            </Button>
                          )}
                          {!app.is_locked && app.status !== 'failed' && app.status !== 'approved' && (
                            <Button 
                              variant="ghost" 
                              size="sm" 
                              className="text-red-600 hover:text-red-700"
                              onClick={() => openFailureModal(app)}
                            >
                              <XCircle className="h-4 w-4" />
                            </Button>
                          )}
                          {app.is_locked && (
                            <Lock className="h-4 w-4 text-neutral-400" />
                          )}
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              {filteredApplications.length === 0 && (
                <div className="text-center py-8 text-neutral-500">
                  No applications found
                </div>
              )}
            </Card>
          </TabsContent>

          {/* Interview Assignment Tab */}
          <TabsContent value="interview-assign" className="mt-4">
            <Alert className="mb-4 border-indigo-200 bg-indigo-50">
              <Calendar className="h-4 w-4 text-indigo-600" />
              <AlertDescription className="text-indigo-700">
                <strong>FCC Interview Assignment:</strong> Candidates who have passed the written examination 
                are eligible for interview assignment. Select a candidate and assign them to an available interview session.
              </AlertDescription>
            </Alert>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Eligible Candidates */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-base flex items-center gap-2">
                    <User className="h-4 w-4" />
                    Eligible for Interview ({eligibleCandidates.length})
                  </CardTitle>
                  <CardDescription>
                    FCC candidates who passed the written exam and await interview assignment
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  {eligibleCandidates.length === 0 ? (
                    <div className="text-center py-8 text-neutral-500">
                      <CheckCircle className="h-8 w-8 mx-auto mb-2 text-green-300" />
                      <p>All eligible candidates have been assigned</p>
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {eligibleCandidates.map((candidate) => (
                        <div 
                          key={candidate.fcc_application_id} 
                          className="p-3 border rounded-lg hover:border-indigo-300 transition-colors"
                        >
                          <div className="flex items-center justify-between">
                            <div>
                              <p className="font-medium">{candidate.candidate_name}</p>
                              <p className="text-xs text-neutral-500">{candidate.application_number}</p>
                              <div className="flex gap-2 mt-1">
                                <Badge variant="outline" className="text-xs">
                                  {candidate.foreign_country}
                                </Badge>
                                <Badge variant="outline" className="text-xs capitalize">
                                  {candidate.target_competency_class?.replace(/_/g, ' ')}
                                </Badge>
                                {candidate.exam_score && (
                                  <Badge className="bg-green-100 text-green-700 text-xs">
                                    Score: {candidate.exam_score}%
                                  </Badge>
                                )}
                              </div>
                            </div>
                            <Button 
                              size="sm" 
                              onClick={() => openAssignModal(candidate)}
                              data-testid={`assign-interview-${candidate.fcc_application_id}`}
                            >
                              <Calendar className="h-3 w-3 mr-1" />
                              Assign
                            </Button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* Scheduled Interviews */}
              <Card>
                <CardHeader>
                  <CardTitle className="text-base flex items-center gap-2">
                    <Calendar className="h-4 w-4" />
                    Scheduled FCC Interviews
                  </CardTitle>
                  <CardDescription>
                    FCC candidates with scheduled interviews awaiting evaluation
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  {applications.filter(a => a.status === 'interview_scheduled').length === 0 ? (
                    <div className="text-center py-8 text-neutral-500">
                      <Clock className="h-8 w-8 mx-auto mb-2 text-neutral-300" />
                      <p>No scheduled interviews</p>
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {applications.filter(a => a.status === 'interview_scheduled').map((app) => (
                        <div 
                          key={app.id} 
                          className="p-3 border rounded-lg hover:border-violet-300 transition-colors"
                        >
                          <div className="flex items-center justify-between">
                            <div>
                              <p className="font-medium">{app.candidate_name}</p>
                              <p className="text-xs text-neutral-500">{app.application_number}</p>
                              <Badge className="bg-violet-100 text-violet-700 text-xs mt-1">
                                Interview Scheduled
                              </Badge>
                            </div>
                            <Button 
                              size="sm" 
                              variant="outline"
                              onClick={() => openInterviewResultModal(app)}
                              data-testid={`record-result-${app.id}`}
                            >
                              <CheckCircle className="h-3 w-3 mr-1" />
                              Record Result
                            </Button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Final Evaluation Tab */}
          <TabsContent value="final-evaluation" className="mt-4">
            <Alert className="mb-4 border-amber-200 bg-amber-50">
              <Award className="h-4 w-4 text-amber-600" />
              <AlertDescription className="text-amber-700">
                <strong>Final Evaluation:</strong> Review and approve or reject FCC applications that have completed 
                both written examination and interview. Approved candidates will receive their competency certificate.
              </AlertDescription>
            </Alert>

            <Card>
              <CardHeader>
                <CardTitle className="text-base flex items-center gap-2">
                  <Award className="h-4 w-4" />
                  Applications Pending Final Evaluation ({applications.filter(a => a.status === 'interview_completed' || a.status === 'final_review').length})
                </CardTitle>
                <CardDescription>
                  FCC candidates who have completed both written exam and interview
                </CardDescription>
              </CardHeader>
              <CardContent>
                {applications.filter(a => a.status === 'interview_completed' || a.status === 'final_review').length === 0 ? (
                  <div className="text-center py-8 text-neutral-500">
                    <CheckCircle className="h-8 w-8 mx-auto mb-2 text-neutral-300" />
                    <p>No applications pending final evaluation</p>
                  </div>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Application #</TableHead>
                        <TableHead>Candidate</TableHead>
                        <TableHead>Country</TableHead>
                        <TableHead>Target Class</TableHead>
                        <TableHead>Exam Score</TableHead>
                        <TableHead>Interview</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead className="text-right">Action</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {applications.filter(a => a.status === 'interview_completed' || a.status === 'final_review').map((app) => (
                        <TableRow key={app.id}>
                          <TableCell className="font-mono text-sm">{app.application_number}</TableCell>
                          <TableCell>
                            <div>
                              <p className="font-medium">{app.candidate_name}</p>
                              <p className="text-xs text-neutral-500">{app.candidate_email}</p>
                            </div>
                          </TableCell>
                          <TableCell>{app.foreign_country}</TableCell>
                          <TableCell>
                            <Badge variant="outline" className="capitalize">
                              {app.target_competency_class?.replace(/_/g, ' ')}
                            </Badge>
                          </TableCell>
                          <TableCell>
                            {app.exam_score ? (
                              <Badge className="bg-green-100 text-green-700">
                                {app.exam_score}%
                              </Badge>
                            ) : (
                              <span className="text-neutral-400">N/A</span>
                            )}
                          </TableCell>
                          <TableCell>
                            {app.interview_result === 'pass' ? (
                              <Badge className="bg-green-100 text-green-700">
                                <CheckCircle className="h-3 w-3 mr-1" />
                                Passed {app.interview_score ? `(${app.interview_score}%)` : ''}
                              </Badge>
                            ) : (
                              <Badge className="bg-indigo-100 text-indigo-700">
                                Completed
                              </Badge>
                            )}
                          </TableCell>
                          <TableCell>{getStatusBadge(app.status)}</TableCell>
                          <TableCell className="text-right">
                            <Button 
                              size="sm" 
                              onClick={() => openFinalEvalModal(app)}
                              className="bg-amber-600 hover:bg-amber-700"
                              data-testid={`final-eval-${app.id}`}
                            >
                              <Award className="h-3 w-3 mr-1" />
                              Evaluate
                            </Button>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="failure-logs" className="mt-4">
            <Alert className="mb-4 border-amber-200 bg-amber-50">
              <AlertTriangle className="h-4 w-4 text-amber-600" />
              <AlertDescription className="text-amber-700">
                <strong>Compliance Notice:</strong> These logs are immutable and contain audit trail for all FCC 
                failure decisions. Each record includes decision timestamp, authority, and notification delivery status.
              </AlertDescription>
            </Alert>

            <Card>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Application #</TableHead>
                    <TableHead>Failure Stage</TableHead>
                    <TableHead>Reason</TableHead>
                    <TableHead>Decision Authority</TableHead>
                    <TableHead>Decision Time</TableHead>
                    <TableHead>Notifications</TableHead>
                    <TableHead>Reapply Date</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {failureLogs.map((log) => (
                    <TableRow key={log.id}>
                      <TableCell className="font-mono text-sm">{log.application_number}</TableCell>
                      <TableCell className="capitalize">{log.failure_stage?.replace(/_/g, ' ')}</TableCell>
                      <TableCell className="max-w-xs truncate" title={log.failure_reason}>
                        {log.failure_reason}
                      </TableCell>
                      <TableCell>{log.decision_authority}</TableCell>
                      <TableCell>{formatDate(log.decision_timestamp)}</TableCell>
                      <TableCell>
                        <div className="flex gap-1">
                          {log.portal_notification_sent && <Badge variant="outline" className="text-xs">Portal</Badge>}
                          {log.email_notification_sent && <Badge variant="outline" className="text-xs">Email</Badge>}
                          {log.sms_notification_sent && <Badge variant="outline" className="text-xs">SMS</Badge>}
                        </div>
                      </TableCell>
                      <TableCell>{formatDate(log.reapplication_eligible_date)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              {failureLogs.length === 0 && (
                <div className="text-center py-8 text-neutral-500">
                  No failure logs found
                </div>
              )}
            </Card>
          </TabsContent>
        </Tabs>
      </div>

      {/* Process Failure Modal */}
      <Dialog open={failureModalOpen} onOpenChange={setFailureModalOpen}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-red-700">
              <XCircle className="h-5 w-5" />
              Process Application Failure
            </DialogTitle>
            <DialogDescription>
              Mark this FCC application as failed. This action will lock the application and notify the candidate.
            </DialogDescription>
          </DialogHeader>

          {selectedApp && (
            <div className="space-y-4 py-4">
              <div className="p-3 bg-neutral-50 rounded-lg">
                <p className="font-medium">{selectedApp.application_number}</p>
                <p className="text-sm text-neutral-500">{selectedApp.candidate_name}</p>
              </div>

              <Alert className="border-red-200 bg-red-50">
                <AlertTriangle className="h-4 w-4 text-red-600" />
                <AlertDescription className="text-red-700 text-sm">
                  <strong>Warning:</strong> This is a terminal action. The application will be permanently 
                  locked and no further actions can be taken except appeal handling.
                </AlertDescription>
              </Alert>

              <div className="space-y-2">
                <Label>Failure Stage *</Label>
                <Select 
                  value={failureForm.failure_stage}
                  onValueChange={(v) => setFailureForm({...failureForm, failure_stage: v, failure_reason: ''})}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select stage where failure occurred" />
                  </SelectTrigger>
                  <SelectContent>
                    {FAILURE_STAGES.map((s) => (
                      <SelectItem key={s.value} value={s.value}>{s.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {failureForm.failure_stage && (
                <div className="space-y-2">
                  <Label>Failure Reason *</Label>
                  <Select 
                    value={failureForm.failure_reason}
                    onValueChange={(v) => setFailureForm({...failureForm, failure_reason: v})}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Select reason" />
                    </SelectTrigger>
                    <SelectContent>
                      {FAILURE_REASONS[failureForm.failure_stage]?.map((r) => (
                        <SelectItem key={r.value} value={r.value}>{r.label}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              )}

              <div className="space-y-2">
                <Label>Additional Details (Optional)</Label>
                <Textarea
                  value={failureForm.failure_details}
                  onChange={(e) => setFailureForm({...failureForm, failure_details: e.target.value})}
                  placeholder="Enter any additional details for internal records..."
                  rows={3}
                />
              </div>

              <div className="p-3 bg-blue-50 rounded-lg text-sm">
                <p className="font-medium text-blue-800">What happens next:</p>
                <ul className="text-blue-700 mt-1 list-disc list-inside space-y-1">
                  <li>Application status will change to &quot;Failed&quot;</li>
                  <li>Application will be locked (read-only)</li>
                  <li>Candidate will receive portal and email notification</li>
                  <li>90-day cooling-off period will apply for reapplication</li>
                  <li>Immutable failure log will be created for audit</li>
                </ul>
              </div>
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setFailureModalOpen(false)}>Cancel</Button>
            <Button 
              variant="destructive" 
              onClick={handleProcessFailure} 
              disabled={processing || !failureForm.failure_stage || !failureForm.failure_reason}
            >
              {processing ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <XCircle className="h-4 w-4 mr-2" />}
              Confirm Failure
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
            <div className="space-y-4 py-4">
              {/* Status */}
              <div className="flex items-center gap-3">
                {getStatusBadge(selectedApp.application?.status)}
                {selectedApp.application?.is_locked && (
                  <Badge className="bg-neutral-200">
                    <Lock className="h-3 w-3 mr-1" />
                    Locked
                  </Badge>
                )}
              </div>

              {/* Candidate Info */}
              {selectedApp.user && (
                <Card>
                  <CardHeader className="py-3">
                    <CardTitle className="text-base">Candidate Information</CardTitle>
                  </CardHeader>
                  <CardContent className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <p className="text-neutral-500">Name</p>
                      <p className="font-medium">{selectedApp.user.first_name} {selectedApp.user.last_name}</p>
                    </div>
                    <div>
                      <p className="text-neutral-500">Email</p>
                      <p className="font-medium">{selectedApp.user.email}</p>
                    </div>
                  </CardContent>
                </Card>
              )}

              {/* Application Details */}
              <Card>
                <CardHeader className="py-3">
                  <CardTitle className="text-base">Application Details</CardTitle>
                </CardHeader>
                <CardContent className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-neutral-500">Foreign Country</p>
                    <p className="font-medium">{selectedApp.application?.foreign_country}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">Target Competency</p>
                    <p className="font-medium capitalize">{selectedApp.application?.target_competency_class?.replace(/_/g, ' ')}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">Foreign Qualification</p>
                    <p className="font-medium">{selectedApp.application?.foreign_qualification}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">Institution</p>
                    <p className="font-medium">{selectedApp.application?.foreign_institution}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">Years of Experience</p>
                    <p className="font-medium">{selectedApp.application?.years_of_experience} years</p>
                  </div>
                  <div>
                    <p className="text-neutral-500">Current Stage</p>
                    <p className="font-medium capitalize">{selectedApp.application?.current_stage?.replace(/_/g, ' ')}</p>
                  </div>
                </CardContent>
              </Card>

              {/* Failure Info */}
              {selectedApp.failure_log && (
                <Card className="border-red-200">
                  <CardHeader className="py-3">
                    <CardTitle className="text-base text-red-700">Failure Record</CardTitle>
                  </CardHeader>
                  <CardContent className="text-sm space-y-3">
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-neutral-500">Failure Stage</p>
                        <p className="font-medium capitalize">{selectedApp.failure_log.failure_stage?.replace(/_/g, ' ')}</p>
                      </div>
                      <div>
                        <p className="text-neutral-500">Decision Authority</p>
                        <p className="font-medium">{selectedApp.failure_log.decision_authority}</p>
                      </div>
                    </div>
                    <div>
                      <p className="text-neutral-500">Failure Reason</p>
                      <p className="font-medium">{selectedApp.failure_log.failure_reason}</p>
                    </div>
                    <div>
                      <p className="text-neutral-500">Reapplication Eligible</p>
                      <p className="font-medium">{formatDate(selectedApp.failure_log.reapplication_eligible_date)}</p>
                    </div>
                    <div>
                      <p className="text-neutral-500">Record Hash (Immutable)</p>
                      <p className="font-mono text-xs break-all">{selectedApp.failure_log.record_hash}</p>
                    </div>
                  </CardContent>
                </Card>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Document Review Modal */}
      <Dialog open={reviewModalOpen} onOpenChange={setReviewModalOpen}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-blue-700">
              <FileText className="h-5 w-5" />
              Document Review & Eligibility
            </DialogTitle>
            <DialogDescription>
              Review foreign qualification documents and determine eligibility for FCC examination
            </DialogDescription>
          </DialogHeader>

          {selectedApp && (
            <div className="space-y-4 py-4">
              <div className="p-3 bg-neutral-50 rounded-lg">
                <p className="font-medium">{selectedApp.application_number}</p>
                <p className="text-sm text-neutral-500">{selectedApp.candidate_name}</p>
                <div className="mt-2 text-sm">
                  <p><strong>Country:</strong> {selectedApp.foreign_country}</p>
                  <p><strong>Qualification:</strong> {selectedApp.foreign_qualification}</p>
                  <p><strong>Institution:</strong> {selectedApp.foreign_institution}</p>
                  <p><strong>Experience:</strong> {selectedApp.years_of_experience} years</p>
                </div>
              </div>

              {/* Uploaded Documents Section */}
              <div className="space-y-2">
                <Label className="text-sm font-semibold flex items-center gap-2">
                  <FileText className="h-4 w-4" />
                  Uploaded Documents ({candidateDocuments.length})
                </Label>
                
                {loadingDocuments ? (
                  <div className="flex items-center justify-center py-4">
                    <Loader2 className="h-5 w-5 animate-spin text-blue-600" />
                    <span className="ml-2 text-sm text-neutral-500">Loading documents...</span>
                  </div>
                ) : candidateDocuments.length === 0 ? (
                  <Alert className="border-yellow-200 bg-yellow-50">
                    <AlertTriangle className="h-4 w-4 text-yellow-600" />
                    <AlertDescription className="text-yellow-700 text-sm">
                      No documents uploaded by candidate yet. You may request document submission.
                    </AlertDescription>
                  </Alert>
                ) : (
                  <div className="border rounded-lg divide-y">
                    {candidateDocuments.map((doc) => (
                      <div key={doc.id} className="p-3 flex items-center justify-between hover:bg-neutral-50">
                        <div className="flex items-center gap-3">
                          <div className="p-2 bg-blue-100 rounded">
                            <FileText className="h-4 w-4 text-blue-600" />
                          </div>
                          <div>
                            <p className="text-sm font-medium">{getDocumentTypeLabel(doc.document_type)}</p>
                            <p className="text-xs text-neutral-500">{doc.original_filename}</p>
                            <p className="text-xs text-neutral-400">
                              Uploaded: {doc.uploaded_at ? new Date(doc.uploaded_at).toLocaleDateString() : 'N/A'}
                            </p>
                          </div>
                        </div>
                        <a 
                          href={`${process.env.REACT_APP_BACKEND_URL}${doc.download_url}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-blue-600 hover:text-blue-700"
                        >
                          <Button variant="outline" size="sm">
                            <Eye className="h-3 w-3 mr-1" />
                            View
                          </Button>
                        </a>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <Separator />

              <div className="space-y-2">
                <Label>Review Decision *</Label>
                <Select 
                  value={reviewForm.decision}
                  onValueChange={(v) => setReviewForm({...reviewForm, decision: v})}
                >
                  <SelectTrigger data-testid="review-decision-select">
                    <SelectValue placeholder="Select decision" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="approved">
                      <span className="flex items-center gap-2">
                        <CheckCircle className="h-4 w-4 text-green-600" />
                        Approve - Documents Verified
                      </span>
                    </SelectItem>
                    <SelectItem value="needs_revision">
                      <span className="flex items-center gap-2">
                        <AlertTriangle className="h-4 w-4 text-yellow-600" />
                        Request Revision - Missing/Invalid Documents
                      </span>
                    </SelectItem>
                    <SelectItem value="rejected">
                      <span className="flex items-center gap-2">
                        <XCircle className="h-4 w-4 text-red-600" />
                        Reject - Cannot Verify Documents
                      </span>
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {reviewForm.decision === 'approved' && (
                <Alert className="border-green-200 bg-green-50">
                  <CheckCircle className="h-4 w-4 text-green-600" />
                  <AlertDescription className="text-green-700 text-sm">
                    Approving will allow the candidate to apply for the FCC written examination. 
                    They will receive a notification to proceed with exam booking and payment.
                  </AlertDescription>
                </Alert>
              )}

              {reviewForm.decision === 'needs_revision' && (
                <>
                  <div className="space-y-2">
                    <Label>Missing/Required Documents</Label>
                    <div className="space-y-2">
                      {['Foreign Qualification Certificate', 'Passport Copy', 'Experience Letter', 'Competency Proof', 'Other'].map((doc) => (
                        <label key={doc} className="flex items-center gap-2 text-sm">
                          <input
                            type="checkbox"
                            checked={reviewForm.missing_documents.includes(doc)}
                            onChange={(e) => {
                              if (e.target.checked) {
                                setReviewForm({...reviewForm, missing_documents: [...reviewForm.missing_documents, doc]});
                              } else {
                                setReviewForm({...reviewForm, missing_documents: reviewForm.missing_documents.filter(d => d !== doc)});
                              }
                            }}
                            className="rounded border-neutral-300"
                          />
                          {doc}
                        </label>
                      ))}
                    </div>
                  </div>
                </>
              )}

              {reviewForm.decision === 'rejected' && (
                <Alert className="border-red-200 bg-red-50">
                  <XCircle className="h-4 w-4 text-red-600" />
                  <AlertDescription className="text-red-700 text-sm">
                    <strong>Warning:</strong> Rejecting will permanently fail this FCC application. 
                    The candidate will need to wait 90 days before reapplying.
                  </AlertDescription>
                </Alert>
              )}

              <div className="space-y-2">
                <Label>Review Notes {reviewForm.decision === 'needs_revision' || reviewForm.decision === 'rejected' ? '*' : '(Optional)'}</Label>
                <Textarea
                  value={reviewForm.review_notes}
                  onChange={(e) => setReviewForm({...reviewForm, review_notes: e.target.value})}
                  placeholder={reviewForm.decision === 'rejected' 
                    ? "Explain why documents cannot be verified..." 
                    : reviewForm.decision === 'needs_revision'
                    ? "Explain what documents are needed and why..."
                    : "Any additional notes for the candidate..."}
                  rows={3}
                  data-testid="review-notes-input"
                />
              </div>
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setReviewModalOpen(false)}>Cancel</Button>
            <Button 
              onClick={handleDocumentReview} 
              disabled={reviewing || !reviewForm.decision || ((reviewForm.decision === 'needs_revision' || reviewForm.decision === 'rejected') && !reviewForm.review_notes)}
              className={reviewForm.decision === 'approved' ? 'bg-green-600 hover:bg-green-700' : reviewForm.decision === 'rejected' ? 'bg-red-600 hover:bg-red-700' : ''}
              data-testid="submit-review-btn"
            >
              {reviewing ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
              {reviewForm.decision === 'approved' ? 'Approve & Allow Exam Application' : reviewForm.decision === 'rejected' ? 'Reject Application' : 'Submit Review'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Interview Assignment Modal */}
      <Dialog open={assignModalOpen} onOpenChange={setAssignModalOpen}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-indigo-700">
              <Calendar className="h-5 w-5" />
              Assign Interview Session
            </DialogTitle>
            <DialogDescription>
              Assign this FCC candidate to an available interview session
            </DialogDescription>
          </DialogHeader>

          {selectedCandidate && (
            <div className="space-y-4 py-4">
              <div className="p-3 bg-neutral-50 rounded-lg">
                <p className="font-medium">{selectedCandidate.candidate_name}</p>
                <p className="text-sm text-neutral-500">{selectedCandidate.application_number}</p>
                <div className="flex gap-2 mt-2">
                  <Badge variant="outline" className="text-xs">
                    {selectedCandidate.foreign_country}
                  </Badge>
                  <Badge variant="outline" className="text-xs capitalize">
                    {selectedCandidate.target_competency_class?.replace(/_/g, ' ')}
                  </Badge>
                  {selectedCandidate.exam_score && (
                    <Badge className="bg-green-100 text-green-700 text-xs">
                      Exam Score: {selectedCandidate.exam_score}%
                    </Badge>
                  )}
                </div>
              </div>

              <div className="space-y-2">
                <Label>Select Interview Session *</Label>
                <Select 
                  value={selectedSessionId}
                  onValueChange={setSelectedSessionId}
                >
                  <SelectTrigger data-testid="interview-session-select">
                    <SelectValue placeholder="Select an interview session" />
                  </SelectTrigger>
                  <SelectContent>
                    {interviewSessions.filter(s => s.status === 'scheduled' || s.status === 'open').map((session) => (
                      <SelectItem key={session.id} value={session.id}>
                        <div className="flex items-center gap-2">
                          <span>{session.session_date} at {session.session_time}</span>
                          <span className="text-xs text-neutral-500">
                            ({session.capacity - (session.booked_count || 0)} seats left)
                          </span>
                        </div>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {interviewSessions.filter(s => s.status === 'scheduled' || s.status === 'open').length === 0 && (
                <Alert className="border-yellow-200 bg-yellow-50">
                  <AlertTriangle className="h-4 w-4 text-yellow-600" />
                  <AlertDescription className="text-yellow-700">
                    No interview sessions available. Please create an interview session first.
                  </AlertDescription>
                </Alert>
              )}

              <Alert className="border-blue-200 bg-blue-50">
                <Info className="h-4 w-4 text-blue-600" />
                <AlertDescription className="text-blue-700 text-sm">
                  The candidate will be notified of their interview assignment via portal notification and email.
                </AlertDescription>
              </Alert>
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setAssignModalOpen(false)}>Cancel</Button>
            <Button 
              onClick={handleAssignInterview} 
              disabled={assigning || !selectedSessionId}
              className="bg-indigo-600 hover:bg-indigo-700"
              data-testid="confirm-assign-btn"
            >
              {assigning ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <CheckCircle className="h-4 w-4 mr-2" />}
              Assign to Session
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Interview Result Modal */}
      <Dialog open={interviewResultModalOpen} onOpenChange={setInterviewResultModalOpen}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-violet-700">
              <Award className="h-5 w-5" />
              Record Interview Result
            </DialogTitle>
            <DialogDescription>
              Record the interview evaluation result for this FCC candidate
            </DialogDescription>
          </DialogHeader>

          {selectedApp && (
            <div className="space-y-4 py-4">
              <div className="p-3 bg-neutral-50 rounded-lg">
                <p className="font-medium">{selectedApp.candidate_name}</p>
                <p className="text-sm text-neutral-500">{selectedApp.application_number}</p>
              </div>

              <div className="space-y-2">
                <Label>Interview Result *</Label>
                <Select 
                  value={interviewResultForm.passed}
                  onValueChange={(v) => setInterviewResultForm({...interviewResultForm, passed: v})}
                >
                  <SelectTrigger data-testid="interview-result-select">
                    <SelectValue placeholder="Select result" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="true">
                      <span className="flex items-center gap-2">
                        <CheckCircle className="h-4 w-4 text-green-600" />
                        Pass - Candidate meets requirements
                      </span>
                    </SelectItem>
                    <SelectItem value="false">
                      <span className="flex items-center gap-2">
                        <XCircle className="h-4 w-4 text-red-600" />
                        Fail - Candidate does not meet requirements
                      </span>
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label>Interview Score (Optional)</Label>
                <Input
                  type="number"
                  min="0"
                  max="100"
                  placeholder="e.g., 75"
                  value={interviewResultForm.score}
                  onChange={(e) => setInterviewResultForm({...interviewResultForm, score: e.target.value})}
                  data-testid="interview-score-input"
                />
              </div>

              <div className="space-y-2">
                <Label>Notes / Comments (Optional)</Label>
                <Textarea
                  value={interviewResultForm.notes}
                  onChange={(e) => setInterviewResultForm({...interviewResultForm, notes: e.target.value})}
                  placeholder="Enter any notes about the interview..."
                  rows={3}
                  data-testid="interview-notes-input"
                />
              </div>

              {interviewResultForm.passed === 'true' && (
                <Alert className="border-green-200 bg-green-50">
                  <CheckCircle className="h-4 w-4 text-green-600" />
                  <AlertDescription className="text-green-700 text-sm">
                    Passing the interview will move the application to <strong>Final Review</strong> status.
                    The candidate will be notified of their success.
                  </AlertDescription>
                </Alert>
              )}

              {interviewResultForm.passed === 'false' && (
                <Alert className="border-red-200 bg-red-50">
                  <XCircle className="h-4 w-4 text-red-600" />
                  <AlertDescription className="text-red-700 text-sm">
                    <strong>Warning:</strong> Failing the interview will mark the application as <strong>Failed</strong>.
                    The candidate will need to wait 90 days before reapplying.
                  </AlertDescription>
                </Alert>
              )}
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setInterviewResultModalOpen(false)}>Cancel</Button>
            <Button 
              onClick={handleSaveInterviewResult} 
              disabled={savingResult || interviewResultForm.passed === ''}
              className={interviewResultForm.passed === 'true' ? 'bg-green-600 hover:bg-green-700' : interviewResultForm.passed === 'false' ? 'bg-red-600 hover:bg-red-700' : ''}
              data-testid="save-result-btn"
            >
              {savingResult ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
              {interviewResultForm.passed === 'true' ? 'Confirm Pass' : interviewResultForm.passed === 'false' ? 'Confirm Fail' : 'Save Result'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Final Evaluation Modal */}
      <Dialog open={finalEvalModalOpen} onOpenChange={setFinalEvalModalOpen}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-amber-700">
              <Award className="h-5 w-5" />
              Final Evaluation - FCC Application
            </DialogTitle>
            <DialogDescription>
              Complete the final evaluation to approve or reject this FCC application
            </DialogDescription>
          </DialogHeader>

          {selectedApp && (
            <div className="space-y-4 py-4">
              {/* Candidate Info */}
              <div className="p-4 bg-neutral-50 rounded-lg">
                <div className="flex justify-between items-start">
                  <div>
                    <p className="font-semibold text-lg">{selectedApp.candidate_name}</p>
                    <p className="text-sm text-neutral-500">{selectedApp.application_number}</p>
                    <div className="flex gap-2 mt-2">
                      <Badge variant="outline">{selectedApp.foreign_country}</Badge>
                      <Badge variant="outline" className="capitalize">
                        {selectedApp.target_competency_class?.replace(/_/g, ' ')}
                      </Badge>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-neutral-500">Total Score</p>
                    <p className={`text-3xl font-bold ${calculateTotalScore() >= 70 ? 'text-green-600' : 'text-red-600'}`}>
                      {calculateTotalScore()}%
                    </p>
                  </div>
                </div>
              </div>

              {/* Evaluation Scores */}
              <div className="space-y-3">
                <Label className="text-sm font-semibold">Evaluation Scores</Label>
                
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label className="text-xs text-neutral-500">Document Verification</Label>
                    <Input
                      type="number"
                      min="0"
                      max="100"
                      value={finalEvalForm.document_verification_score}
                      onChange={(e) => setFinalEvalForm({...finalEvalForm, document_verification_score: parseInt(e.target.value) || 0})}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label className="text-xs text-neutral-500">Qualification Equivalency</Label>
                    <Input
                      type="number"
                      min="0"
                      max="100"
                      value={finalEvalForm.qualification_equivalency_score}
                      onChange={(e) => setFinalEvalForm({...finalEvalForm, qualification_equivalency_score: parseInt(e.target.value) || 0})}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label className="text-xs text-neutral-500">Experience Assessment</Label>
                    <Input
                      type="number"
                      min="0"
                      max="100"
                      value={finalEvalForm.experience_assessment_score}
                      onChange={(e) => setFinalEvalForm({...finalEvalForm, experience_assessment_score: parseInt(e.target.value) || 0})}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label className="text-xs text-neutral-500">Exam Performance</Label>
                    <Input
                      type="number"
                      min="0"
                      max="100"
                      value={finalEvalForm.exam_performance_score}
                      onChange={(e) => setFinalEvalForm({...finalEvalForm, exam_performance_score: parseInt(e.target.value) || 0})}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label className="text-xs text-neutral-500">Interview Performance</Label>
                    <Input
                      type="number"
                      min="0"
                      max="100"
                      value={finalEvalForm.interview_performance_score}
                      onChange={(e) => setFinalEvalForm({...finalEvalForm, interview_performance_score: parseInt(e.target.value) || 0})}
                    />
                  </div>
                </div>
              </div>

              {/* Decision */}
              <div className="space-y-2">
                <Label className="text-sm font-semibold">Final Decision *</Label>
                <Select 
                  value={finalEvalForm.outcome}
                  onValueChange={(v) => setFinalEvalForm({...finalEvalForm, outcome: v})}
                >
                  <SelectTrigger data-testid="final-decision-select">
                    <SelectValue placeholder="Select decision" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="approved">
                      <span className="flex items-center gap-2">
                        <CheckCircle className="h-4 w-4 text-green-600" />
                        Approve - Issue Certificate
                      </span>
                    </SelectItem>
                    <SelectItem value="failed">
                      <span className="flex items-center gap-2">
                        <XCircle className="h-4 w-4 text-red-600" />
                        Reject - Deny Certification
                      </span>
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {/* Decision Reason */}
              <div className="space-y-2">
                <Label className="text-sm font-semibold">Decision Reason *</Label>
                <Textarea
                  value={finalEvalForm.decision_reason}
                  onChange={(e) => setFinalEvalForm({...finalEvalForm, decision_reason: e.target.value})}
                  placeholder="Provide detailed justification for your decision..."
                  rows={3}
                  data-testid="decision-reason-input"
                />
              </div>

              {/* Recommendations */}
              <div className="space-y-2">
                <Label className="text-sm font-semibold">Recommendations (Optional)</Label>
                <Textarea
                  value={finalEvalForm.recommendations}
                  onChange={(e) => setFinalEvalForm({...finalEvalForm, recommendations: e.target.value})}
                  placeholder="Any recommendations or conditions for the candidate..."
                  rows={2}
                />
              </div>

              {/* Info alerts */}
              {finalEvalForm.outcome === 'approved' && (
                <Alert className="border-green-200 bg-green-50">
                  <CheckCircle className="h-4 w-4 text-green-600" />
                  <AlertDescription className="text-green-700 text-sm">
                    <strong>Approval:</strong> The candidate will receive a notification and their competency 
                    certificate will be issued for <strong className="capitalize">{selectedApp.target_competency_class?.replace(/_/g, ' ')}</strong>.
                  </AlertDescription>
                </Alert>
              )}

              {finalEvalForm.outcome === 'failed' && (
                <Alert className="border-red-200 bg-red-50">
                  <XCircle className="h-4 w-4 text-red-600" />
                  <AlertDescription className="text-red-700 text-sm">
                    <strong>Warning:</strong> Rejecting this application will mark it as <strong>Failed</strong>. 
                    The candidate will be notified and may reapply after the required waiting period.
                  </AlertDescription>
                </Alert>
              )}

              {calculateTotalScore() < 70 && finalEvalForm.outcome === 'approved' && (
                <Alert className="border-yellow-200 bg-yellow-50">
                  <AlertTriangle className="h-4 w-4 text-yellow-600" />
                  <AlertDescription className="text-yellow-700 text-sm">
                    <strong>Note:</strong> Total score is below 70%. Please ensure you have proper justification for approval.
                  </AlertDescription>
                </Alert>
              )}
            </div>
          )}

          <DialogFooter className="flex gap-2">
            <Button variant="outline" onClick={() => setFinalEvalModalOpen(false)}>Cancel</Button>
            <Button 
              onClick={handleSubmitFinalEval} 
              disabled={submittingEval || !finalEvalForm.outcome || !finalEvalForm.decision_reason}
              className={finalEvalForm.outcome === 'approved' ? 'bg-green-600 hover:bg-green-700' : finalEvalForm.outcome === 'failed' ? 'bg-red-600 hover:bg-red-700' : ''}
              data-testid="submit-final-eval-btn"
            >
              {submittingEval ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Award className="h-4 w-4 mr-2" />}
              {finalEvalForm.outcome === 'approved' ? 'Approve & Issue Certificate' : finalEvalForm.outcome === 'failed' ? 'Reject Application' : 'Submit Evaluation'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default FCCManagement;
