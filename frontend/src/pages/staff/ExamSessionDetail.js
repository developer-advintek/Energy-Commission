import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter } from '../../components/ui/dialog';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  ChevronLeft, Calendar, MapPin, Users, Clock, FileText, 
  CheckCircle, XCircle, AlertTriangle, Loader2, Lock, 
  ClipboardCheck, Award, Send, Download, RefreshCw, Percent
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const ExamSessionDetail = () => {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const { api } = useAuth();
  
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);
  const [attendance, setAttendance] = useState([]);
  const [results, setResults] = useState([]);
  const [activeTab, setActiveTab] = useState('overview');
  
  // Paper generation
  const [paperDialogOpen, setPaperDialogOpen] = useState(false);
  const [generatingPaper, setGeneratingPaper] = useState(false);
  const [paperConfig, setPaperConfig] = useState({
    question_bank_id: '',
    total_questions: 50,
    easy_percentage: 20,
    medium_percentage: 60,
    hard_percentage: 20
  });
  
  // Grading
  const [gradingDialogOpen, setGradingDialogOpen] = useState(false);
  const [selectedBooking, setSelectedBooking] = useState(null);
  const [answers, setAnswers] = useState({});
  const [submittingGrade, setSubmittingGrade] = useState(false);
  const [paper, setPaper] = useState(null);
  
  // Actions
  const [lockingAttendance, setLockingAttendance] = useState(false);
  const [publishingResults, setPublishingResults] = useState(false);

  const fetchSession = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get(`/staff/exam-sessions/${sessionId}`);
      setSession(response.data);
      
      // Fetch paper if exists
      if (response.data.exam_paper_id) {
        const paperResp = await api.get(`/staff/exam-papers/${response.data.exam_paper_id}`);
        setPaper(paperResp.data);
      }
    } catch (error) {
      toast.error('Failed to load session details');
      navigate('/staff/exam-sessions');
    } finally {
      setLoading(false);
    }
  }, [api, sessionId, navigate]);

  const fetchAttendance = useCallback(async () => {
    try {
      const response = await api.get(`/staff/exam-sessions/${sessionId}/attendance`);
      setAttendance(response.data.attendance || []);
    } catch (error) {
      console.error('Failed to fetch attendance:', error);
    }
  }, [api, sessionId]);

  const fetchResults = useCallback(async () => {
    try {
      const response = await api.get(`/staff/results?session_id=${sessionId}`);
      setResults(response.data.results || []);
    } catch (error) {
      console.error('Failed to fetch results:', error);
    }
  }, [api, sessionId]);

  useEffect(() => {
    fetchSession();
    fetchAttendance();
    fetchResults();
  }, [fetchSession, fetchAttendance, fetchResults]);

  const handleMarkAttendance = async (bookingId, status) => {
    try {
      await api.put(`/staff/bookings/${bookingId}/attendance?status=${status}`);
      toast.success(`Attendance marked as ${status}`);
      fetchAttendance();
      fetchSession();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to mark attendance');
    }
  };

  const handleLockAttendance = async () => {
    if (!window.confirm('Lock attendance? Unmarked candidates will be marked as absent.')) return;
    
    setLockingAttendance(true);
    try {
      await api.put(`/staff/exam-sessions/${sessionId}/lock-attendance`);
      toast.success('Attendance locked');
      fetchSession();
      fetchAttendance();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to lock attendance');
    } finally {
      setLockingAttendance(false);
    }
  };

  const handleGeneratePaper = async () => {
    if (!paperConfig.question_bank_id) {
      toast.error('Please select a question bank');
      return;
    }
    
    // Validate percentages
    const total = paperConfig.easy_percentage + paperConfig.medium_percentage + paperConfig.hard_percentage;
    if (total !== 100) {
      toast.error('Difficulty percentages must sum to 100%');
      return;
    }
    
    setGeneratingPaper(true);
    try {
      const response = await api.post('/staff/exam-papers/generate', {
        session_id: sessionId,
        ...paperConfig
      });
      toast.success(`Exam paper generated: ${response.data.paper_code}`);
      setPaperDialogOpen(false);
      fetchSession();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to generate paper');
    } finally {
      setGeneratingPaper(false);
    }
  };

  const handleActivatePaper = async () => {
    if (!session?.exam_paper_id) return;
    
    try {
      await api.put(`/staff/exam-papers/${session.exam_paper_id}/activate`);
      toast.success('Exam paper activated');
      fetchSession();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to activate paper');
    }
  };

  const openGradingDialog = async (booking) => {
    if (!paper) {
      toast.error('No exam paper assigned to this session');
      return;
    }
    
    setSelectedBooking(booking);
    // Initialize answers
    const initialAnswers = {};
    paper.questions?.forEach(q => {
      initialAnswers[q.id] = '';
    });
    setAnswers(initialAnswers);
    setGradingDialogOpen(true);
  };

  const handleAutoGrade = async () => {
    if (!selectedBooking) return;
    
    // Check if all questions answered
    const unanswered = Object.values(answers).filter(a => !a).length;
    if (unanswered > 0) {
      if (!window.confirm(`${unanswered} questions unanswered. Proceed anyway?`)) return;
    }
    
    setSubmittingGrade(true);
    try {
      const response = await api.post('/staff/exam/auto-grade', {
        booking_id: selectedBooking.booking_id,
        answers
      });
      toast.success(`Graded: ${response.data.status.toUpperCase()} - ${response.data.percentage}%`);
      setGradingDialogOpen(false);
      setSelectedBooking(null);
      setAnswers({});
      fetchResults();
      fetchSession();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to grade exam');
    } finally {
      setSubmittingGrade(false);
    }
  };

  const handlePublishResult = async (resultId) => {
    try {
      await api.put(`/staff/results/${resultId}/publish`);
      toast.success('Result published');
      fetchResults();
      fetchSession();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to publish result');
    }
  };

  const handlePublishAllResults = async () => {
    if (!window.confirm('Publish all graded results for this session?')) return;
    
    setPublishingResults(true);
    try {
      const response = await api.put(`/staff/sessions/${sessionId}/publish-all-results`);
      toast.success(`Published ${response.data.published_count} results`);
      fetchResults();
      fetchSession();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to publish results');
    } finally {
      setPublishingResults(false);
    }
  };

  const getAttendanceBadge = (status) => {
    const config = {
      present: { class: 'bg-green-100 text-green-700', label: 'Present' },
      absent: { class: 'bg-red-100 text-red-700', label: 'Absent' },
      late: { class: 'bg-yellow-100 text-yellow-700', label: 'Late' },
      not_marked: { class: 'bg-neutral-100 text-neutral-600', label: 'Not Marked' }
    };
    const c = config[status] || config.not_marked;
    return <Badge className={c.class}>{c.label}</Badge>;
  };

  const getResultBadge = (status, isPublished) => {
    if (!isPublished) {
      return <Badge className="bg-neutral-100 text-neutral-600">Pending Publish</Badge>;
    }
    if (status === 'pass') {
      return <Badge className="bg-green-100 text-green-700">PASS</Badge>;
    }
    return <Badge className="bg-red-100 text-red-700">FAIL</Badge>;
  };

  const formatDate = (dateStr) => {
    try {
      return format(parseISO(dateStr), 'dd MMM yyyy');
    } catch {
      return dateStr;
    }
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

  if (!session) {
    return (
      <DashboardLayout>
        <div className="text-center py-12">
          <p className="text-neutral-600">Session not found</p>
          <Button onClick={() => navigate('/staff/exam-sessions')} className="mt-4">
            Back to Sessions
          </Button>
        </div>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout>
      <div className="space-y-6" data-testid="exam-session-detail">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="flex items-center gap-4">
            <Button variant="ghost" onClick={() => navigate('/staff/exam-sessions')}>
              <ChevronLeft className="h-4 w-4 mr-1" />
              Back
            </Button>
            <div>
              <h1 className="heading-section">{session.exam_type?.name}</h1>
              <div className="flex items-center gap-3 text-sm text-neutral-600 mt-1">
                <span className="flex items-center gap-1">
                  <Calendar className="h-4 w-4" />
                  {formatDate(session.session_date)}
                </span>
                <span className="flex items-center gap-1">
                  <Clock className="h-4 w-4" />
                  {session.start_time} - {session.end_time}
                </span>
                <span className="flex items-center gap-1">
                  <MapPin className="h-4 w-4" />
                  {session.venue}
                </span>
              </div>
            </div>
          </div>
          <Badge className={session.status === 'open' ? 'bg-green-100 text-green-700' : 
                           session.status === 'completed' ? 'bg-blue-100 text-blue-700' : 
                           'bg-neutral-100 text-neutral-600'}>
            {session.status?.toUpperCase()}
          </Badge>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <Users className="h-5 w-5 mx-auto text-primary-900 mb-1" />
              <p className="text-2xl font-bold">{session.attendance_stats?.total || 0}</p>
              <p className="text-xs text-neutral-500">Registered</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <CheckCircle className="h-5 w-5 mx-auto text-green-600 mb-1" />
              <p className="text-2xl font-bold text-green-600">{session.attendance_stats?.present || 0}</p>
              <p className="text-xs text-neutral-500">Present</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <XCircle className="h-5 w-5 mx-auto text-red-600 mb-1" />
              <p className="text-2xl font-bold text-red-600">{session.attendance_stats?.absent || 0}</p>
              <p className="text-xs text-neutral-500">Absent</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <Award className="h-5 w-5 mx-auto text-green-600 mb-1" />
              <p className="text-2xl font-bold">{session.results_stats?.pass || 0}</p>
              <p className="text-xs text-neutral-500">Passed</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <Send className="h-5 w-5 mx-auto text-blue-600 mb-1" />
              <p className="text-2xl font-bold">{session.results_stats?.published || 0}</p>
              <p className="text-xs text-neutral-500">Published</p>
            </CardContent>
          </Card>
        </div>

        {/* Exam Paper Section */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5" />
              Exam Paper
            </CardTitle>
          </CardHeader>
          <CardContent>
            {session.exam_paper ? (
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium">{session.exam_paper.paper_code}</p>
                  <p className="text-sm text-neutral-500">
                    {session.exam_paper.total_questions} questions • {session.exam_paper.total_marks} marks
                  </p>
                  <p className="text-xs text-neutral-400 mt-1">
                    Distribution: {session.exam_paper.difficulty_distribution?.easy || 0} Easy, {' '}
                    {session.exam_paper.difficulty_distribution?.medium || 0} Medium, {' '}
                    {session.exam_paper.difficulty_distribution?.hard || 0} Hard
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge className={session.exam_paper.status === 'active' ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'}>
                    {session.exam_paper.status?.toUpperCase()}
                  </Badge>
                  {session.exam_paper.status === 'draft' && (
                    <Button size="sm" onClick={handleActivatePaper}>
                      Activate Paper
                    </Button>
                  )}
                </div>
              </div>
            ) : (
              <div className="flex items-center justify-between">
                <p className="text-neutral-500">No exam paper generated</p>
                <Button onClick={() => setPaperDialogOpen(true)} data-testid="generate-paper-btn">
                  <FileText className="h-4 w-4 mr-2" />
                  Generate Paper
                </Button>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList>
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="attendance">
              Attendance ({attendance.length})
            </TabsTrigger>
            <TabsTrigger value="grading">Grading</TabsTrigger>
            <TabsTrigger value="results">
              Results ({results.length})
            </TabsTrigger>
          </TabsList>

          {/* Overview Tab */}
          <TabsContent value="overview" className="mt-4">
            <div className="grid lg:grid-cols-2 gap-4">
              <Card>
                <CardHeader>
                  <CardTitle>Session Details</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Exam Type</span>
                    <span className="font-medium">{session.exam_type?.name}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Competency Class</span>
                    <span className="font-medium">{session.exam_type?.competency_class?.replace('_', ' ')}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Date</span>
                    <span className="font-medium">{formatDate(session.session_date)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Time</span>
                    <span className="font-medium">{session.start_time} - {session.end_time}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Venue</span>
                    <span className="font-medium">{session.venue}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Capacity</span>
                    <span className="font-medium">{session.booked_count} / {session.capacity}</span>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Quick Actions</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2">
                  {!session.attendance_locked && session.attendance_stats?.total > 0 && (
                    <Button 
                      onClick={handleLockAttendance} 
                      disabled={lockingAttendance}
                      className="w-full justify-start"
                      variant="outline"
                    >
                      {lockingAttendance ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Lock className="h-4 w-4 mr-2" />}
                      Lock Attendance
                    </Button>
                  )}
                  {session.results_stats?.pending_publish > 0 && (
                    <Button 
                      onClick={handlePublishAllResults}
                      disabled={publishingResults}
                      className="w-full justify-start"
                    >
                      {publishingResults ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Send className="h-4 w-4 mr-2" />}
                      Publish All Results ({session.results_stats.pending_publish})
                    </Button>
                  )}
                  <Button onClick={fetchSession} variant="outline" className="w-full justify-start">
                    <RefreshCw className="h-4 w-4 mr-2" />
                    Refresh Data
                  </Button>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Attendance Tab */}
          <TabsContent value="attendance" className="mt-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Attendance List</CardTitle>
                {session.attendance_locked && (
                  <Badge className="bg-blue-100 text-blue-700">
                    <Lock className="h-3 w-3 mr-1" />
                    Locked
                  </Badge>
                )}
              </CardHeader>
              <CardContent>
                {attendance.length === 0 ? (
                  <p className="text-neutral-500 text-center py-8">No candidates registered</p>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Docket No.</TableHead>
                        <TableHead>Candidate</TableHead>
                        <TableHead>Application No.</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead>Check-in Time</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {attendance.map((item) => (
                        <TableRow key={item.booking_id}>
                          <TableCell className="font-mono">{item.docket_number}</TableCell>
                          <TableCell>
                            <div>
                              <p className="font-medium">{item.candidate_name}</p>
                              <p className="text-xs text-neutral-500">{item.candidate_email}</p>
                            </div>
                          </TableCell>
                          <TableCell>{item.application_number}</TableCell>
                          <TableCell>{getAttendanceBadge(item.attendance_status)}</TableCell>
                          <TableCell>
                            {item.check_in_time ? format(parseISO(item.check_in_time), 'HH:mm') : '-'}
                          </TableCell>
                          <TableCell className="text-right">
                            {!session.attendance_locked && (
                              <div className="flex justify-end gap-1">
                                <Button
                                  size="sm"
                                  variant={item.attendance_status === 'present' ? 'default' : 'outline'}
                                  onClick={() => handleMarkAttendance(item.booking_id, 'present')}
                                  className="h-8"
                                >
                                  <CheckCircle className="h-3 w-3" />
                                </Button>
                                <Button
                                  size="sm"
                                  variant={item.attendance_status === 'late' ? 'default' : 'outline'}
                                  onClick={() => handleMarkAttendance(item.booking_id, 'late')}
                                  className="h-8"
                                >
                                  <Clock className="h-3 w-3" />
                                </Button>
                                <Button
                                  size="sm"
                                  variant={item.attendance_status === 'absent' ? 'destructive' : 'outline'}
                                  onClick={() => handleMarkAttendance(item.booking_id, 'absent')}
                                  className="h-8"
                                >
                                  <XCircle className="h-3 w-3" />
                                </Button>
                              </div>
                            )}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Grading Tab */}
          <TabsContent value="grading" className="mt-4">
            <Card>
              <CardHeader>
                <CardTitle>Grade Exams</CardTitle>
                <CardDescription>
                  Select a present candidate to enter their answers and auto-grade
                </CardDescription>
              </CardHeader>
              <CardContent>
                {!paper ? (
                  <Alert>
                    <AlertTriangle className="h-4 w-4" />
                    <AlertDescription>
                      No exam paper assigned. Generate and activate a paper first.
                    </AlertDescription>
                  </Alert>
                ) : paper.status !== 'active' ? (
                  <Alert>
                    <AlertTriangle className="h-4 w-4" />
                    <AlertDescription>
                      Exam paper is not active. Activate the paper to start grading.
                    </AlertDescription>
                  </Alert>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Docket No.</TableHead>
                        <TableHead>Candidate</TableHead>
                        <TableHead>Attendance</TableHead>
                        <TableHead>Grading Status</TableHead>
                        <TableHead className="text-right">Action</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {attendance.filter(a => a.attendance_status === 'present' || a.attendance_status === 'late').map((item) => {
                        const hasResult = results.find(r => r.booking_id === item.booking_id);
                        return (
                          <TableRow key={item.booking_id}>
                            <TableCell className="font-mono">{item.docket_number}</TableCell>
                            <TableCell>{item.candidate_name}</TableCell>
                            <TableCell>{getAttendanceBadge(item.attendance_status)}</TableCell>
                            <TableCell>
                              {hasResult ? (
                                <Badge className="bg-green-100 text-green-700">
                                  Graded - {hasResult.percentage}%
                                </Badge>
                              ) : (
                                <Badge className="bg-yellow-100 text-yellow-700">Pending</Badge>
                              )}
                            </TableCell>
                            <TableCell className="text-right">
                              {!hasResult && (
                                <Button 
                                  size="sm" 
                                  onClick={() => openGradingDialog(item)}
                                  data-testid={`grade-btn-${item.booking_id}`}
                                >
                                  <ClipboardCheck className="h-4 w-4 mr-1" />
                                  Grade
                                </Button>
                              )}
                            </TableCell>
                          </TableRow>
                        );
                      })}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Results Tab */}
          <TabsContent value="results" className="mt-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Exam Results</CardTitle>
                {session.results_stats?.pending_publish > 0 && (
                  <Button onClick={handlePublishAllResults} disabled={publishingResults}>
                    {publishingResults ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Send className="h-4 w-4 mr-2" />}
                    Publish All ({session.results_stats.pending_publish})
                  </Button>
                )}
              </CardHeader>
              <CardContent>
                {results.length === 0 ? (
                  <p className="text-neutral-500 text-center py-8">No results yet. Grade candidates first.</p>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Candidate</TableHead>
                        <TableHead>Application No.</TableHead>
                        <TableHead>Score</TableHead>
                        <TableHead>Percentage</TableHead>
                        <TableHead>Result</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead className="text-right">Action</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {results.map((result) => (
                        <TableRow key={result.id}>
                          <TableCell className="font-medium">{result.candidate_name}</TableCell>
                          <TableCell>{result.application_number}</TableCell>
                          <TableCell>{result.score} / {result.total_marks}</TableCell>
                          <TableCell>
                            <span className={result.percentage >= (result.passing_score || 60) ? 'text-green-600' : 'text-red-600'}>
                              {result.percentage}%
                            </span>
                          </TableCell>
                          <TableCell>
                            <Badge className={result.status === 'pass' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}>
                              {result.status?.toUpperCase()}
                            </Badge>
                          </TableCell>
                          <TableCell>{getResultBadge(result.status, result.is_published)}</TableCell>
                          <TableCell className="text-right">
                            {!result.is_published && (
                              <Button size="sm" variant="outline" onClick={() => handlePublishResult(result.id)}>
                                <Send className="h-3 w-3 mr-1" />
                                Publish
                              </Button>
                            )}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>

      {/* Generate Paper Dialog */}
      <Dialog open={paperDialogOpen} onOpenChange={setPaperDialogOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>Generate Exam Paper</DialogTitle>
            <DialogDescription>
              Auto-generate an exam paper with configurable difficulty distribution
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Question Bank *</Label>
              <Select
                value={paperConfig.question_bank_id}
                onValueChange={(v) => setPaperConfig({ ...paperConfig, question_bank_id: v })}
              >
                <SelectTrigger data-testid="select-bank">
                  <SelectValue placeholder="Select question bank" />
                </SelectTrigger>
                <SelectContent>
                  {session.available_question_banks?.map((bank) => (
                    <SelectItem key={bank.id} value={bank.id}>
                      {bank.name} (v{bank.version}) - {bank.question_count || 0} questions
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Total Questions</Label>
              <Input
                type="number"
                value={paperConfig.total_questions}
                onChange={(e) => setPaperConfig({ ...paperConfig, total_questions: parseInt(e.target.value) || 50 })}
              />
            </div>
            <div className="grid grid-cols-3 gap-3">
              <div className="space-y-2">
                <Label className="text-green-600">Easy %</Label>
                <Input
                  type="number"
                  value={paperConfig.easy_percentage}
                  onChange={(e) => setPaperConfig({ ...paperConfig, easy_percentage: parseInt(e.target.value) || 0 })}
                />
              </div>
              <div className="space-y-2">
                <Label className="text-yellow-600">Medium %</Label>
                <Input
                  type="number"
                  value={paperConfig.medium_percentage}
                  onChange={(e) => setPaperConfig({ ...paperConfig, medium_percentage: parseInt(e.target.value) || 0 })}
                />
              </div>
              <div className="space-y-2">
                <Label className="text-red-600">Hard %</Label>
                <Input
                  type="number"
                  value={paperConfig.hard_percentage}
                  onChange={(e) => setPaperConfig({ ...paperConfig, hard_percentage: parseInt(e.target.value) || 0 })}
                />
              </div>
            </div>
            <p className="text-xs text-neutral-500">
              Total: {paperConfig.easy_percentage + paperConfig.medium_percentage + paperConfig.hard_percentage}% (must be 100%)
            </p>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setPaperDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleGeneratePaper} disabled={generatingPaper} data-testid="confirm-generate-paper">
              {generatingPaper ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
              Generate Paper
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Grading Dialog */}
      <Dialog open={gradingDialogOpen} onOpenChange={setGradingDialogOpen}>
        <DialogContent className="sm:max-w-3xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Grade Exam - {selectedBooking?.candidate_name}</DialogTitle>
            <DialogDescription>
              Enter candidate&apos;s answers. Docket: {selectedBooking?.docket_number}
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            {paper?.questions?.map((question, index) => (
              <Card key={question.id} className="p-4">
                <div className="flex items-start gap-3">
                  <span className="bg-primary-100 text-primary-900 text-sm font-medium px-2 py-1 rounded">
                    Q{index + 1}
                  </span>
                  <div className="flex-1">
                    <p className="font-medium mb-3">{question.question_text}</p>
                    <div className="grid grid-cols-2 gap-2">
                      {question.options?.map((opt) => (
                        <button
                          key={opt.id}
                          type="button"
                          onClick={() => setAnswers({ ...answers, [question.id]: opt.id })}
                          className={`p-2 rounded border text-left text-sm transition-colors ${
                            answers[question.id] === opt.id
                              ? 'border-primary-500 bg-primary-50'
                              : 'border-neutral-200 hover:border-neutral-300'
                          }`}
                        >
                          <span className="font-medium">{opt.id}.</span> {opt.text}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              </Card>
            ))}
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setGradingDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleAutoGrade} disabled={submittingGrade} data-testid="submit-grade-btn">
              {submittingGrade ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <ClipboardCheck className="h-4 w-4 mr-2" />}
              Auto-Grade & Submit
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default ExamSessionDetail;
