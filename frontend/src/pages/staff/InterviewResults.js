import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Input } from '../../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../../components/ui/dialog';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { 
  Users, CheckCircle, XCircle, Clock, Search, Loader2, 
  User, Calendar, Award, Send, Filter, Eye, FileText
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const InterviewResults = () => {
  const { api } = useAuth();
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [publishingId, setPublishingId] = useState(null);
  const [finalizingId, setFinalizingId] = useState(null);
  const [issuingCertId, setIssuingCertId] = useState(null);
  
  // Detail modal
  const [detailModal, setDetailModal] = useState(false);
  const [selectedResult, setSelectedResult] = useState(null);
  const [evaluations, setEvaluations] = useState([]);
  const [loadingEvaluations, setLoadingEvaluations] = useState(false);

  // Final result modal
  const [finalizeModal, setFinalizeModal] = useState(false);
  const [selectedBooking, setSelectedBooking] = useState(null);
  const [finalResult, setFinalResult] = useState('pass');

  const fetchResults = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get('/staff/interview-results');
      let resultsList = response.data.results || [];
      
      // Apply filters
      if (statusFilter !== 'all') {
        if (statusFilter === 'pending') {
          resultsList = resultsList.filter(r => !r.final_outcome);
        } else {
          resultsList = resultsList.filter(r => r.final_outcome === statusFilter);
        }
      }
      
      if (searchTerm) {
        const term = searchTerm.toLowerCase();
        resultsList = resultsList.filter(r => 
          r.candidate_name?.toLowerCase().includes(term) ||
          r.application_number?.toLowerCase().includes(term) ||
          r.exam_type_name?.toLowerCase().includes(term)
        );
      }
      
      setResults(resultsList);
    } catch (error) {
      console.error('Failed to fetch results:', error);
      toast.error('Failed to load interview results');
    } finally {
      setLoading(false);
    }
  }, [api, statusFilter, searchTerm]);

  useEffect(() => {
    fetchResults();
  }, [fetchResults]);

  const formatDate = (dateStr) => {
    if (!dateStr) return 'N/A';
    try {
      return format(parseISO(dateStr), 'dd MMM yyyy');
    } catch {
      return dateStr;
    }
  };

  const getStatusBadge = (result) => {
    if (!result.final_outcome) {
      return <Badge className="bg-yellow-100 text-yellow-700"><Clock className="h-3 w-3 mr-1" />Pending</Badge>;
    }
    if (result.final_outcome === 'pass') {
      return <Badge className="bg-green-100 text-green-700"><CheckCircle className="h-3 w-3 mr-1" />PASS</Badge>;
    }
    return <Badge className="bg-red-100 text-red-700"><XCircle className="h-3 w-3 mr-1" />FAIL</Badge>;
  };

  const openDetailModal = async (result) => {
    setSelectedResult(result);
    setDetailModal(true);
    setLoadingEvaluations(true);
    
    try {
      const response = await api.get(`/interviewer/bookings/${result.booking_id}/evaluations`);
      setEvaluations(response.data.evaluations || []);
    } catch (error) {
      console.error('Failed to load evaluations:', error);
    } finally {
      setLoadingEvaluations(false);
    }
  };

  const openFinalizeModal = (booking) => {
    setSelectedBooking(booking);
    setFinalResult('pass');
    setFinalizeModal(true);
  };

  const handleSetFinalResult = async () => {
    if (!selectedBooking) return;
    
    setFinalizingId(selectedBooking.booking_id);
    try {
      await api.post(`/staff/interview-bookings/${selectedBooking.booking_id}/set-final-result`, {
        final_result: finalResult
      });
      toast.success(`Interview result set to ${finalResult.toUpperCase()}`);
      setFinalizeModal(false);
      fetchResults();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to set result');
    } finally {
      setFinalizingId(null);
    }
  };

  const handlePublish = async (resultId) => {
    setPublishingId(resultId);
    try {
      await api.put(`/staff/interview-results/${resultId}/publish`);
      toast.success('Result published to candidate');
      fetchResults();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to publish');
    } finally {
      setPublishingId(null);
    }
  };

  // Issue Certificate handler - STAFF ONLY
  const handleIssueCertificate = async (result) => {
    setIssuingCertId(result.booking_id);
    try {
      await api.post(`/staff/interview-results/${result.id}/issue-certificate`);
      toast.success('Certificate issued successfully');
      fetchResults();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to issue certificate');
    } finally {
      setIssuingCertId(null);
    }
  };

  // Stats
  const passedResults = results.filter(r => r.final_outcome === 'pass');
  const failedResults = results.filter(r => r.final_outcome === 'fail');
  const pendingResults = results.filter(r => !r.final_outcome);
  const publishedResults = results.filter(r => r.is_published);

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
      <div className="space-y-6" data-testid="interview-results-page">
        {/* Header */}
        <div>
          <h1 className="heading-section">Interview Results</h1>
          <p className="text-neutral-600 mt-1">Review panel scores and set final interview results</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <Users className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{results.length}</p>
                  <p className="text-sm text-neutral-500">Total</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card border-yellow-200">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                  <Clock className="h-5 w-5 text-yellow-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-yellow-700">{pendingResults.length}</p>
                  <p className="text-sm text-neutral-500">Pending</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                  <CheckCircle className="h-5 w-5 text-green-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-green-700">{passedResults.length}</p>
                  <p className="text-sm text-neutral-500">Passed</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-red-100 rounded-lg flex items-center justify-center">
                  <XCircle className="h-5 w-5 text-red-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-red-700">{failedResults.length}</p>
                  <p className="text-sm text-neutral-500">Failed</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <Send className="h-5 w-5 text-blue-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-blue-700">{publishedResults.length}</p>
                  <p className="text-sm text-neutral-500">Published</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Filters */}
        <Card>
          <CardContent className="p-4">
            <div className="flex flex-col md:flex-row gap-4">
              <div className="flex-1">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-neutral-400" />
                  <Input
                    placeholder="Search by candidate, application ID, or exam type..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="pl-10"
                    data-testid="search-input"
                  />
                </div>
              </div>
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-40" data-testid="status-filter">
                  <Filter className="h-4 w-4 mr-2" />
                  <SelectValue placeholder="Status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Status</SelectItem>
                  <SelectItem value="pending">Pending</SelectItem>
                  <SelectItem value="pass">Passed</SelectItem>
                  <SelectItem value="fail">Failed</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        {/* Results Table */}
        <Card>
          <CardHeader>
            <CardTitle>Interview Results</CardTitle>
            <CardDescription>View all panel scores and set final PASS/FAIL result</CardDescription>
          </CardHeader>
          <CardContent>
            {results.length === 0 ? (
              <div className="text-center py-12">
                <Users className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                <h3 className="font-heading font-semibold text-lg mb-2">No Interview Results</h3>
                <p className="text-neutral-500">
                  Interview results will appear here after candidates complete their interviews.
                </p>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Candidate</TableHead>
                    <TableHead>Application ID</TableHead>
                    <TableHead>Exam Type</TableHead>
                    <TableHead>Interview Date</TableHead>
                    <TableHead>Panel Scores</TableHead>
                    <TableHead>Avg Score</TableHead>
                    <TableHead>Final Result</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {results.map((result) => (
                    <TableRow key={result.id || result.booking_id} data-testid={`result-row-${result.id || result.booking_id}`}>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center">
                            <User className="h-4 w-4 text-primary-700" />
                          </div>
                          <span className="font-medium">{result.candidate_name || 'N/A'}</span>
                        </div>
                      </TableCell>
                      <TableCell>
                        <span className="font-mono text-sm">{result.application_number || 'N/A'}</span>
                      </TableCell>
                      <TableCell>{result.exam_type_name || 'N/A'}</TableCell>
                      <TableCell>
                        <div className="flex items-center gap-1 text-sm text-neutral-500">
                          <Calendar className="h-4 w-4" />
                          {formatDate(result.interview_date || result.finalized_at)}
                        </div>
                      </TableCell>
                      <TableCell>
                        <Badge variant="outline">
                          {result.evaluations_count || 0} evaluations
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <span className={`font-bold ${result.average_score >= 60 ? 'text-green-600' : 'text-red-600'}`}>
                          {result.average_score?.toFixed(1) || '-'}%
                        </span>
                      </TableCell>
                      <TableCell>{getStatusBadge(result)}</TableCell>
                      <TableCell>
                        {result.is_published ? (
                          <Badge className="bg-blue-100 text-blue-700">
                            <Send className="h-3 w-3 mr-1" />Published
                          </Badge>
                        ) : (
                          <Badge className="bg-neutral-100 text-neutral-600">Draft</Badge>
                        )}
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-1">
                          <Button size="sm" variant="ghost" onClick={() => openDetailModal(result)} title="View Details">
                            <Eye className="h-4 w-4" />
                          </Button>
                          {!result.final_outcome && result.evaluations_count > 0 && (
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => openFinalizeModal(result)}
                              data-testid={`set-result-btn-${result.booking_id}`}
                            >
                              <Award className="h-4 w-4 mr-1" />
                              Set Result
                            </Button>
                          )}
                          {result.final_outcome && !result.is_published && (
                            <Button
                              size="sm"
                              onClick={() => handlePublish(result.id)}
                              disabled={publishingId === result.id}
                              data-testid={`publish-btn-${result.id}`}
                            >
                              {publishingId === result.id ? (
                                <Loader2 className="h-4 w-4 animate-spin mr-1" />
                              ) : (
                                <Send className="h-4 w-4 mr-1" />
                              )}
                              Publish
                            </Button>
                          )}
                          {result.final_outcome === 'pass' && result.is_published && !result.certificate_issued && (
                            <Button
                              size="sm"
                              className="bg-green-600 hover:bg-green-700"
                              onClick={() => handleIssueCertificate(result)}
                              disabled={issuingCertId === result.booking_id}
                              data-testid={`issue-cert-btn-${result.booking_id}`}
                            >
                              {issuingCertId === result.booking_id ? (
                                <Loader2 className="h-4 w-4 animate-spin mr-1" />
                              ) : (
                                <FileText className="h-4 w-4 mr-1" />
                              )}
                              Issue Certificate
                            </Button>
                          )}
                          {result.certificate_issued && (
                            <Badge className="bg-green-100 text-green-700">
                              <CheckCircle className="h-3 w-3 mr-1" />
                              Certified
                            </Badge>
                          )}
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Panel Scores Detail Modal */}
      <Dialog open={detailModal} onOpenChange={setDetailModal}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Interview Evaluation Details</DialogTitle>
            <DialogDescription>View all panel member scores for this candidate</DialogDescription>
          </DialogHeader>
          
          {selectedResult && (
            <div className="space-y-4 py-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Candidate</p>
                  <p className="font-medium">{selectedResult.candidate_name}</p>
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Application ID</p>
                  <p className="font-mono text-sm">{selectedResult.application_number || 'N/A'}</p>
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Exam Type</p>
                  <p className="font-medium">{selectedResult.exam_type_name}</p>
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Average Score</p>
                  <p className={`font-bold text-lg ${selectedResult.average_score >= 60 ? 'text-green-600' : 'text-red-600'}`}>
                    {selectedResult.average_score?.toFixed(1)}%
                  </p>
                </div>
              </div>

              <div>
                <h4 className="font-medium mb-3">Panel Evaluations</h4>
                {loadingEvaluations ? (
                  <div className="flex justify-center py-4">
                    <Loader2 className="h-6 w-6 animate-spin" />
                  </div>
                ) : evaluations.length === 0 ? (
                  <p className="text-neutral-500 text-center py-4">No evaluations submitted yet</p>
                ) : (
                  <div className="space-y-3">
                    {evaluations.map((eval_, idx) => (
                      <Card key={eval_.id || idx} className="p-4">
                        <div className="flex items-start justify-between mb-2">
                          <div>
                            <p className="font-medium">Panel Member {idx + 1}</p>
                            <p className="text-xs text-neutral-500">
                              {formatDate(eval_.evaluation_date)}
                            </p>
                          </div>
                          <Badge className={eval_.total_score >= 60 ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}>
                            {eval_.total_score?.toFixed(1)}%
                          </Badge>
                        </div>
                        {eval_.criteria_scores && (
                          <div className="grid grid-cols-2 gap-2 mt-2">
                            {eval_.criteria_scores.map((cs, i) => (
                              <div key={i} className="text-sm">
                                <span className="text-neutral-500">{cs.criteria_name}:</span>
                                <span className="ml-1 font-medium">{cs.score}/{cs.max_score}</span>
                              </div>
                            ))}
                          </div>
                        )}
                        {eval_.overall_comment && (
                          <p className="text-sm text-neutral-600 mt-2 italic">"{eval_.overall_comment}"</p>
                        )}
                      </Card>
                    ))}
                  </div>
                )}
              </div>

              <div className="p-4 bg-neutral-50 rounded-lg">
                <div className="flex items-center justify-between">
                  <span className="font-medium">Final Result</span>
                  {getStatusBadge(selectedResult)}
                </div>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Set Final Result Modal */}
      <Dialog open={finalizeModal} onOpenChange={setFinalizeModal}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Set Final Interview Result</DialogTitle>
            <DialogDescription>
              Staff confirms the final PASS or FAIL result based on panel evaluations.
            </DialogDescription>
          </DialogHeader>
          
          {selectedBooking && (
            <div className="space-y-4 py-4">
              <div className="p-3 bg-neutral-50 rounded-lg">
                <p className="font-medium">{selectedBooking.candidate_name}</p>
                <p className="text-sm text-neutral-500">{selectedBooking.exam_type_name}</p>
                <p className="text-sm mt-1">
                  Average Panel Score: <span className="font-bold">{selectedBooking.average_score?.toFixed(1)}%</span>
                </p>
              </div>

              <div className="space-y-2">
                <label className="font-medium">Final Result (Staff Decision)</label>
                <div className="flex gap-4">
                  <Button
                    variant={finalResult === 'pass' ? 'default' : 'outline'}
                    className={finalResult === 'pass' ? 'bg-green-600 hover:bg-green-700' : ''}
                    onClick={() => setFinalResult('pass')}
                  >
                    <CheckCircle className="h-4 w-4 mr-2" />
                    PASS
                  </Button>
                  <Button
                    variant={finalResult === 'fail' ? 'default' : 'outline'}
                    className={finalResult === 'fail' ? 'bg-red-600 hover:bg-red-700' : ''}
                    onClick={() => setFinalResult('fail')}
                  >
                    <XCircle className="h-4 w-4 mr-2" />
                    FAIL
                  </Button>
                </div>
              </div>

              <div className={`p-3 rounded-lg border ${finalResult === 'pass' ? 'bg-green-50 border-green-200' : 'bg-red-50 border-red-200'}`}>
                <p className={`text-sm ${finalResult === 'pass' ? 'text-green-700' : 'text-red-700'}`}>
                  {finalResult === 'pass' 
                    ? 'Candidate will be marked as COMPETENT and eligible for certification.'
                    : 'Candidate will NOT receive certification for this exam type.'}
                </p>
              </div>
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setFinalizeModal(false)}>Cancel</Button>
            <Button
              onClick={handleSetFinalResult}
              disabled={finalizingId === selectedBooking?.booking_id}
              className={finalResult === 'pass' ? 'bg-green-600 hover:bg-green-700' : 'bg-red-600 hover:bg-red-700'}
            >
              {finalizingId === selectedBooking?.booking_id ? (
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
              ) : (
                <Award className="h-4 w-4 mr-2" />
              )}
              Confirm {finalResult.toUpperCase()}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default InterviewResults;
