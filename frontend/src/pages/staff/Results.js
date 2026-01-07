import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Input } from '../../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '../../components/ui/dialog';
import { 
  Award, CheckCircle, XCircle, Clock, Search, Loader2, 
  User, Calendar, FileText, Send, Filter, Eye, Download
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const StaffResults = () => {
  const { api } = useAuth();
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(true);
  const [total, setTotal] = useState(0);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [publishedFilter, setPublishedFilter] = useState('all');
  const [publishingId, setPublishingId] = useState(null);
  
  // Detail modal
  const [detailModal, setDetailModal] = useState(false);
  const [selectedResult, setSelectedResult] = useState(null);

  const fetchResults = useCallback(async () => {
    setLoading(true);
    try {
      let url = '/staff/results?limit=200';
      if (statusFilter !== 'all') {
        url += `&status=${statusFilter}`;
      }
      const response = await api.get(url);
      let resultsList = response.data.results || [];
      
      // Apply published filter client-side
      if (publishedFilter === 'published') {
        resultsList = resultsList.filter(r => r.is_published);
      } else if (publishedFilter === 'unpublished') {
        resultsList = resultsList.filter(r => !r.is_published);
      }
      
      // Apply search filter
      if (searchTerm) {
        const term = searchTerm.toLowerCase();
        resultsList = resultsList.filter(r => 
          r.candidate_name?.toLowerCase().includes(term) ||
          r.application_number?.toLowerCase().includes(term) ||
          r.exam_type_name?.toLowerCase().includes(term)
        );
      }
      
      setResults(resultsList);
      setTotal(response.data.total || resultsList.length);
    } catch (error) {
      console.error('Failed to fetch results:', error);
      toast.error('Failed to load results');
    } finally {
      setLoading(false);
    }
  }, [api, statusFilter, publishedFilter, searchTerm]);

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

  const formatDateTime = (dateStr) => {
    if (!dateStr) return 'N/A';
    try {
      return format(parseISO(dateStr), 'dd MMM yyyy HH:mm');
    } catch {
      return dateStr;
    }
  };

  const getStatusBadge = (status) => {
    const config = {
      pass: { class: 'bg-green-100 text-green-700', label: 'PASS', icon: CheckCircle },
      fail: { class: 'bg-red-100 text-red-700', label: 'FAIL', icon: XCircle },
      pending: { class: 'bg-yellow-100 text-yellow-700', label: 'Pending', icon: Clock }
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

  const getGradeBadge = (percentage) => {
    if (percentage >= 80) return <Badge className="bg-green-100 text-green-700">A</Badge>;
    if (percentage >= 70) return <Badge className="bg-blue-100 text-blue-700">B</Badge>;
    if (percentage >= 60) return <Badge className="bg-yellow-100 text-yellow-700">C</Badge>;
    if (percentage >= 50) return <Badge className="bg-orange-100 text-orange-700">D</Badge>;
    return <Badge className="bg-red-100 text-red-700">F</Badge>;
  };

  const handlePublish = async (resultId) => {
    setPublishingId(resultId);
    try {
      await api.put(`/staff/results/${resultId}/publish`);
      toast.success('Result published to candidate');
      fetchResults();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to publish result');
    } finally {
      setPublishingId(null);
    }
  };

  const openDetailModal = (result) => {
    setSelectedResult(result);
    setDetailModal(true);
  };

  // Stats
  const passedResults = results.filter(r => r.status === 'pass');
  const failedResults = results.filter(r => r.status === 'fail');
  const publishedResults = results.filter(r => r.is_published);
  const unpublishedResults = results.filter(r => !r.is_published && (r.status === 'pass' || r.status === 'fail'));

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
      <div className="space-y-6" data-testid="staff-results-page">
        {/* Header */}
        <div>
          <h1 className="heading-section">Exam Results</h1>
          <p className="text-neutral-600 mt-1">View and publish examination results for all candidates</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <Award className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{total}</p>
                  <p className="text-sm text-neutral-500">Total Results</p>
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
          <Card className="stat-card border-yellow-200">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                  <Clock className="h-5 w-5 text-yellow-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-yellow-700">{unpublishedResults.length}</p>
                  <p className="text-sm text-neutral-500">Pending Publish</p>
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
                    placeholder="Search by candidate name, application number, or exam type..."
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
                  <SelectItem value="pass">Pass</SelectItem>
                  <SelectItem value="fail">Fail</SelectItem>
                </SelectContent>
              </Select>
              <Select value={publishedFilter} onValueChange={setPublishedFilter}>
                <SelectTrigger className="w-40" data-testid="published-filter">
                  <Send className="h-4 w-4 mr-2" />
                  <SelectValue placeholder="Published" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All</SelectItem>
                  <SelectItem value="published">Published</SelectItem>
                  <SelectItem value="unpublished">Unpublished</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        {/* Results Table */}
        <Card>
          <CardHeader>
            <CardTitle>Examination Results</CardTitle>
            <CardDescription>
              Showing {results.length} of {total} results
            </CardDescription>
          </CardHeader>
          <CardContent>
            {results.length === 0 ? (
              <div className="text-center py-12">
                <Award className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                <h3 className="font-heading font-semibold text-lg mb-2">No Results Found</h3>
                <p className="text-neutral-500">
                  {searchTerm || statusFilter !== 'all' || publishedFilter !== 'all'
                    ? 'Try adjusting your filters'
                    : 'No examination results have been recorded yet.'}
                </p>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Candidate</TableHead>
                    <TableHead>Application ID</TableHead>
                    <TableHead>Exam Type</TableHead>
                    <TableHead>Exam Date</TableHead>
                    <TableHead>Score</TableHead>
                    <TableHead>Grade</TableHead>
                    <TableHead>Result</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {results.map((result) => (
                    <TableRow key={result.id} data-testid={`result-row-${result.id}`}>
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
                      <TableCell>{result.exam_type_name}</TableCell>
                      <TableCell>
                        <div className="flex items-center gap-1 text-sm text-neutral-500">
                          <Calendar className="h-4 w-4" />
                          {formatDate(result.graded_at)}
                        </div>
                      </TableCell>
                      <TableCell>
                        <span className={`font-bold ${result.status === 'pass' ? 'text-green-600' : 'text-red-600'}`}>
                          {result.percentage?.toFixed(1)}%
                        </span>
                        <span className="text-xs text-neutral-500 ml-1">
                          ({result.score}/{result.total_questions})
                        </span>
                      </TableCell>
                      <TableCell>{getGradeBadge(result.percentage)}</TableCell>
                      <TableCell>{getStatusBadge(result.status)}</TableCell>
                      <TableCell>
                        {result.is_published ? (
                          <Badge className="bg-blue-100 text-blue-700">
                            <Send className="h-3 w-3 mr-1" />
                            Published
                          </Badge>
                        ) : (
                          <Badge className="bg-neutral-100 text-neutral-600">
                            <Clock className="h-3 w-3 mr-1" />
                            Draft
                          </Badge>
                        )}
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-1">
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => openDetailModal(result)}
                            title="View Details"
                          >
                            <Eye className="h-4 w-4" />
                          </Button>
                          {!result.is_published && result.status && (
                            <Button
                              size="sm"
                              variant="outline"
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

      {/* Result Detail Modal */}
      <Dialog open={detailModal} onOpenChange={setDetailModal}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Result Details</DialogTitle>
            <DialogDescription>
              Detailed examination result information
            </DialogDescription>
          </DialogHeader>
          
          {selectedResult && (
            <div className="space-y-4 py-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Candidate</p>
                  <p className="font-medium">{selectedResult.candidate_name || 'N/A'}</p>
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
                  <p className="text-xs text-neutral-500">Exam Date</p>
                  <p className="font-medium">{formatDateTime(selectedResult.graded_at)}</p>
                </div>
              </div>

              <div className="p-4 bg-neutral-50 rounded-lg">
                <div className="flex items-center justify-between mb-4">
                  <span className="text-neutral-600">Final Score</span>
                  <span className={`text-2xl font-bold ${selectedResult.status === 'pass' ? 'text-green-600' : 'text-red-600'}`}>
                    {selectedResult.percentage?.toFixed(1)}%
                  </span>
                </div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm text-neutral-500">Correct Answers</span>
                  <span className="font-medium">{selectedResult.score} / {selectedResult.total_questions}</span>
                </div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm text-neutral-500">Pass Mark</span>
                  <span className="font-medium">60%</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm text-neutral-500">Result</span>
                  {getStatusBadge(selectedResult.status)}
                </div>
              </div>

              <div className="flex items-center justify-between p-3 border rounded-lg">
                <span className="text-neutral-600">Publication Status</span>
                {selectedResult.is_published ? (
                  <Badge className="bg-blue-100 text-blue-700">
                    <Send className="h-3 w-3 mr-1" />
                    Published to Candidate
                  </Badge>
                ) : (
                  <Badge className="bg-yellow-100 text-yellow-700">
                    <Clock className="h-3 w-3 mr-1" />
                    Not Yet Published
                  </Badge>
                )}
              </div>

              {selectedResult.published_at && (
                <p className="text-xs text-neutral-500 text-center">
                  Published on {formatDateTime(selectedResult.published_at)}
                </p>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default StaffResults;
