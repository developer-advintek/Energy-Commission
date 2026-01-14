import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../../components/ui/dialog';
import { 
  ChevronLeft, Calendar, MapPin, Users, Clock, UserCheck, UserPlus,
  CheckCircle, XCircle, Loader2, Send, Award, ClipboardCheck, Globe
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const InterviewSessionDetail = () => {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const { api } = useAuth();
  
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');
  const [finalizingBooking, setFinalizingBooking] = useState(null);
  const [publishingResult, setPublishingResult] = useState(null);
  
  // Candidate assignment
  const [assignDialog, setAssignDialog] = useState(false);
  const [eligibleCandidates, setEligibleCandidates] = useState([]);
  const [loadingCandidates, setLoadingCandidates] = useState(false);
  const [assigningCandidate, setAssigningCandidate] = useState(null);

  const fetchSession = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get(`/staff/interview-sessions/${sessionId}`);
      setSession(response.data);
    } catch (error) {
      toast.error('Failed to load session details');
      navigate('/staff/interview-sessions');
    } finally {
      setLoading(false);
    }
  }, [api, sessionId, navigate]);

  useEffect(() => {
    fetchSession();
  }, [fetchSession]);

  const handleFinalizeResult = async (bookingId) => {
    setFinalizingBooking(bookingId);
    try {
      const response = await api.post(`/staff/interview-bookings/${bookingId}/finalize`);
      toast.success(`Result finalized: ${response.data.final_outcome.toUpperCase()} (${response.data.average_score}%)`);
      fetchSession();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to finalize result');
    } finally {
      setFinalizingBooking(null);
    }
  };

  const handlePublishResult = async (resultId) => {
    setPublishingResult(resultId);
    try {
      await api.put(`/staff/interview-results/${resultId}/publish`);
      toast.success('Result published to candidate');
      fetchSession();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to publish result');
    } finally {
      setPublishingResult(null);
    }
  };

  // P0 FIX: Staff-only candidate assignment
  const openAssignDialog = async () => {
    setAssignDialog(true);
    setLoadingCandidates(true);
    try {
      const response = await api.get(`/staff/interview-sessions/${sessionId}/eligible-candidates`);
      setEligibleCandidates(response.data.eligible_candidates || []);
    } catch (error) {
      toast.error('Failed to load eligible candidates');
    } finally {
      setLoadingCandidates(false);
    }
  };

  const handleAssignCandidate = async (candidate) => {
    setAssigningCandidate(candidate.candidate_id);
    try {
      // FIX #1: Use result_id from Results section (not interview_app_id)
      await api.post(`/staff/interview-sessions/${sessionId}/assign-candidate`, {
        candidate_id: candidate.candidate_id,
        result_id: candidate.result_id
      });
      toast.success(`${candidate.name} assigned to interview successfully`);
      fetchSession();
      // Refresh eligible candidates
      const response = await api.get(`/staff/interview-sessions/${sessionId}/eligible-candidates`);
      setEligibleCandidates(response.data.eligible_candidates || []);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to assign candidate');
    } finally {
      setAssigningCandidate(null);
    }
  };

  const getStatusBadge = (status) => {
    const config = {
      open: { class: 'bg-green-100 text-green-700', label: 'Open' },
      full: { class: 'bg-yellow-100 text-yellow-700', label: 'Full' },
      scheduled: { class: 'bg-blue-100 text-blue-700', label: 'Scheduled' },
      in_progress: { class: 'bg-blue-100 text-blue-700', label: 'In Progress' },
      completed: { class: 'bg-neutral-100 text-neutral-600', label: 'Completed' },
      confirmed: { class: 'bg-green-100 text-green-700', label: 'Confirmed' },
      evaluated: { class: 'bg-blue-100 text-blue-700', label: 'Evaluated' },
      cancelled: { class: 'bg-red-100 text-red-700', label: 'Cancelled' }
    };
    const c = config[status] || { class: 'bg-neutral-100 text-neutral-600', label: status };
    return <Badge className={c.class}>{c.label}</Badge>;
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
          <Button onClick={() => navigate('/staff/interview-sessions')} className="mt-4">
            Back to Sessions
          </Button>
        </div>
      </DashboardLayout>
    );
  }

  const bookings = session.bookings || [];
  const evaluatedCount = bookings.filter(b => b.evaluation_count > 0).length;
  const panelSize = session.panel_details?.length || 0;
  const availableSlots = session.capacity - session.booked_count;

  return (
    <DashboardLayout>
      <div className="space-y-6" data-testid="interview-session-detail">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="flex items-center gap-4">
            <Button variant="ghost" onClick={() => navigate('/staff/interview-sessions')}>
              <ChevronLeft className="h-4 w-4 mr-1" />
              Back
            </Button>
            <div>
              <h1 className="heading-section">{session.exam_type?.name} - Interview</h1>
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
          <div className="flex items-center gap-2">
            {getStatusBadge(session.status)}
            {availableSlots > 0 && (
              <Button onClick={openAssignDialog} data-testid="assign-candidate-btn">
                <UserPlus className="h-4 w-4 mr-2" />
                Assign Candidate
              </Button>
            )}
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <Users className="h-5 w-5 mx-auto text-primary-900 mb-1" />
              <p className="text-2xl font-bold">{bookings.length}</p>
              <p className="text-xs text-neutral-500">Assigned</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <Calendar className="h-5 w-5 mx-auto text-green-600 mb-1" />
              <p className="text-2xl font-bold">{availableSlots}</p>
              <p className="text-xs text-neutral-500">Slots Left</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <UserCheck className="h-5 w-5 mx-auto text-blue-600 mb-1" />
              <p className="text-2xl font-bold">{panelSize}</p>
              <p className="text-xs text-neutral-500">Panel Members</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <ClipboardCheck className="h-5 w-5 mx-auto text-yellow-600 mb-1" />
              <p className="text-2xl font-bold">{evaluatedCount}</p>
              <p className="text-xs text-neutral-500">Evaluated</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <CheckCircle className="h-5 w-5 mx-auto text-green-600 mb-1" />
              <p className="text-2xl font-bold">
                {bookings.filter(b => b.result?.final_outcome === 'pass').length}
              </p>
              <p className="text-xs text-neutral-500">Passed</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <Send className="h-5 w-5 mx-auto text-purple-600 mb-1" />
              <p className="text-2xl font-bold">
                {bookings.filter(b => b.result?.is_published).length}
              </p>
              <p className="text-xs text-neutral-500">Published</p>
            </CardContent>
          </Card>
        </div>

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList>
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="candidates">Candidates ({bookings.length})</TabsTrigger>
            <TabsTrigger value="panel">Panel ({panelSize})</TabsTrigger>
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
                    <span className="font-medium">{bookings.length} / {session.capacity}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Available Slots</span>
                    <span className={`font-medium ${availableSlots > 0 ? 'text-green-600' : 'text-red-600'}`}>
                      {availableSlots}
                    </span>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Evaluation Progress</CardTitle>
                </CardHeader>
                <CardContent>
                  {bookings.length === 0 ? (
                    <div className="text-center py-4">
                      <p className="text-neutral-500">No candidates assigned yet</p>
                      <Button variant="outline" className="mt-2" onClick={openAssignDialog}>
                        <UserPlus className="h-4 w-4 mr-2" />
                        Assign Candidates
                      </Button>
                    </div>
                  ) : (
                    <div className="space-y-3">
                      <div className="flex justify-between text-sm">
                        <span>Evaluated</span>
                        <span className="font-medium">{evaluatedCount} / {bookings.length}</span>
                      </div>
                      <div className="w-full bg-neutral-200 rounded-full h-2">
                        <div 
                          className="bg-primary-600 h-2 rounded-full transition-all" 
                          style={{ width: `${(evaluatedCount / bookings.length) * 100}%` }}
                        />
                      </div>
                      <div className="grid grid-cols-2 gap-4 mt-4">
                        <div className="text-center p-3 bg-green-50 rounded-lg">
                          <p className="text-2xl font-bold text-green-600">
                            {bookings.filter(b => b.result?.final_outcome === 'pass').length}
                          </p>
                          <p className="text-xs text-green-700">Passed</p>
                        </div>
                        <div className="text-center p-3 bg-red-50 rounded-lg">
                          <p className="text-2xl font-bold text-red-600">
                            {bookings.filter(b => b.result?.final_outcome === 'fail').length}
                          </p>
                          <p className="text-xs text-red-700">Failed</p>
                        </div>
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Candidates Tab */}
          <TabsContent value="candidates" className="mt-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle>Assigned Candidates</CardTitle>
                  <CardDescription>
                    Manage candidate evaluations and results
                  </CardDescription>
                </div>
                {availableSlots > 0 && (
                  <Button onClick={openAssignDialog} size="sm">
                    <UserPlus className="h-4 w-4 mr-2" />
                    Assign More
                  </Button>
                )}
              </CardHeader>
              <CardContent>
                {bookings.length === 0 ? (
                  <div className="text-center py-8">
                    <Users className="h-12 w-12 text-neutral-300 mx-auto mb-4" />
                    <p className="text-neutral-500">No candidates assigned to this session</p>
                    <Button variant="outline" className="mt-4" onClick={openAssignDialog}>
                      <UserPlus className="h-4 w-4 mr-2" />
                      Assign Candidates
                    </Button>
                  </div>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Candidate</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead>Evaluations</TableHead>
                        <TableHead>Score</TableHead>
                        <TableHead>Result</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {bookings.map((booking) => {
                        const evalCount = booking.evaluation_count || 0;
                        const result = booking.result;
                        
                        return (
                          <TableRow key={booking.id} data-testid={`candidate-row-${booking.id}`}>
                            <TableCell className="font-medium">{booking.candidate_name}</TableCell>
                            <TableCell>{getStatusBadge(booking.status)}</TableCell>
                            <TableCell>
                              <Badge variant="outline">
                                {evalCount} / {panelSize} evaluations
                              </Badge>
                            </TableCell>
                            <TableCell>
                              {result ? (
                                <span className={result.final_outcome === 'pass' ? 'text-green-600' : 'text-red-600'}>
                                  {result.average_score}%
                                </span>
                              ) : '-'}
                            </TableCell>
                            <TableCell>
                              {result ? (
                                <Badge className={result.final_outcome === 'pass' ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}>
                                  {result.final_outcome.toUpperCase()}
                                  {result.is_published && ' (Published)'}
                                </Badge>
                              ) : (
                                <Badge className="bg-neutral-100 text-neutral-600">Pending</Badge>
                              )}
                            </TableCell>
                            <TableCell className="text-right">
                              <div className="flex justify-end gap-1">
                                {evalCount > 0 && !result && (
                                  <Button
                                    size="sm"
                                    onClick={() => handleFinalizeResult(booking.id)}
                                    disabled={finalizingBooking === booking.id}
                                    data-testid={`finalize-btn-${booking.id}`}
                                  >
                                    {finalizingBooking === booking.id ? (
                                      <Loader2 className="h-3 w-3 animate-spin mr-1" />
                                    ) : (
                                      <Award className="h-3 w-3 mr-1" />
                                    )}
                                    Finalize
                                  </Button>
                                )}
                                {result && !result.is_published && (
                                  <Button
                                    size="sm"
                                    variant="outline"
                                    onClick={() => handlePublishResult(result.id)}
                                    disabled={publishingResult === result.id}
                                    data-testid={`publish-btn-${result.id}`}
                                  >
                                    {publishingResult === result.id ? (
                                      <Loader2 className="h-3 w-3 animate-spin mr-1" />
                                    ) : (
                                      <Send className="h-3 w-3 mr-1" />
                                    )}
                                    Publish
                                  </Button>
                                )}
                              </div>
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

          {/* Panel Tab */}
          <TabsContent value="panel" className="mt-4">
            <Card>
              <CardHeader>
                <CardTitle>Interview Panel</CardTitle>
                <CardDescription>
                  Assigned interviewers for this session
                </CardDescription>
              </CardHeader>
              <CardContent>
                {session.panel_details?.length === 0 ? (
                  <div className="text-center py-8">
                    <UserCheck className="h-12 w-12 text-neutral-300 mx-auto mb-4" />
                    <p className="text-neutral-500">No panel members assigned</p>
                    <Button 
                      variant="outline" 
                      className="mt-4"
                      onClick={() => navigate('/staff/interview-sessions')}
                    >
                      Assign Panel Members
                    </Button>
                  </div>
                ) : (
                  <div className="grid gap-4 md:grid-cols-2">
                    {session.panel_details.map((member) => (
                      <Card key={member.id} className="p-4">
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 bg-primary-100 rounded-full flex items-center justify-center">
                            <UserCheck className="h-5 w-5 text-primary-700" />
                          </div>
                          <div className="flex-1">
                            <p className="font-medium">{member.name}</p>
                            <p className="text-sm text-neutral-500">{member.email}</p>
                            {member.specialization && (
                              <Badge variant="outline" className="mt-1 text-xs">
                                {member.specialization}
                              </Badge>
                            )}
                          </div>
                        </div>
                      </Card>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>

      {/* Assign Candidate Dialog (P0 FIX) */}
      <Dialog open={assignDialog} onOpenChange={setAssignDialog}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Assign Candidate to Interview</DialogTitle>
            <DialogDescription>
              Select a candidate from the eligible list to assign them to this interview session.
              {availableSlots > 0 && (
                <span className="text-green-600 ml-1">({availableSlots} slots available)</span>
              )}
            </DialogDescription>
          </DialogHeader>
          
          <div className="py-4 max-h-96 overflow-y-auto">
            {loadingCandidates ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-6 w-6 animate-spin text-primary-900" />
              </div>
            ) : eligibleCandidates.length === 0 ? (
              <div className="text-center py-8">
                <Users className="h-12 w-12 text-neutral-300 mx-auto mb-4" />
                <p className="text-neutral-500">No eligible candidates available</p>
                <p className="text-sm text-neutral-400 mt-2">
                  Candidates are fetched from the <strong>Results</strong> section. 
                  Only candidates who have PASSED their written exam and are NOT yet assigned to an interview will appear here.
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                <p className="text-xs text-neutral-500 mb-2">
                  Source: Results Section (Candidates with PASS status, not yet assigned) - Includes FCC candidates
                </p>
                {eligibleCandidates.map((candidate) => (
                  <div
                    key={candidate.candidate_id}
                    className={`p-4 border rounded-lg hover:border-primary-300 transition-colors ${
                      candidate.is_fcc ? 'border-purple-200 bg-purple-50/30' : ''
                    }`}
                    data-testid={`eligible-candidate-${candidate.candidate_id}`}
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <div className="flex items-center gap-2">
                          <p className="font-medium">{candidate.name}</p>
                          {candidate.is_fcc && (
                            <Badge className="bg-purple-100 text-purple-700 text-xs">
                              <Globe className="h-3 w-3 mr-1" />
                              FCC
                            </Badge>
                          )}
                        </div>
                        <p className="text-sm text-neutral-500">{candidate.email}</p>
                        <div className="flex items-center gap-2 mt-1 flex-wrap">
                          <Badge variant="outline" className="text-xs">
                            App: {candidate.application_number || 'N/A'}
                          </Badge>
                          <Badge variant="outline" className="text-xs text-green-600">
                            Score: {candidate.written_score?.toFixed(1) || 'N/A'}%
                          </Badge>
                          {candidate.foreign_country && (
                            <Badge variant="outline" className="text-xs text-purple-600">
                              {candidate.foreign_country}
                            </Badge>
                          )}
                        </div>
                      </div>
                      <Button
                        size="sm"
                        onClick={() => handleAssignCandidate(candidate)}
                        disabled={assigningCandidate === candidate.candidate_id}
                        data-testid={`assign-btn-${candidate.candidate_id}`}
                      >
                        {assigningCandidate === candidate.candidate_id ? (
                          <Loader2 className="h-4 w-4 animate-spin mr-1" />
                        ) : (
                          <UserPlus className="h-4 w-4 mr-1" />
                        )}
                        Assign
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setAssignDialog(false)}>Close</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default InterviewSessionDetail;
