import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../../components/ui/dialog';
import { Textarea } from '../../components/ui/textarea';
import { Label } from '../../components/ui/label';
import { 
  RefreshCw, CheckCircle, XCircle, Clock, FileText, 
  Loader2, User, Calendar, AlertTriangle, Eye
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const RescheduleManagement = () => {
  const { api } = useAuth();
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('pending');
  
  // Review modal state
  const [reviewModal, setReviewModal] = useState(false);
  const [selectedRequest, setSelectedRequest] = useState(null);
  const [reviewNotes, setReviewNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [reviewAction, setReviewAction] = useState(null);

  const fetchRequests = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get('/staff/reschedule-requests');
      setRequests(response.data.requests || []);
    } catch (error) {
      console.error('Failed to fetch requests:', error);
      toast.error('Failed to load reschedule requests');
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    fetchRequests();
  }, [fetchRequests]);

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
      pending: { class: 'bg-yellow-100 text-yellow-700', label: 'Pending', icon: Clock },
      approved: { class: 'bg-green-100 text-green-700', label: 'Approved', icon: CheckCircle },
      rejected: { class: 'bg-red-100 text-red-700', label: 'Rejected', icon: XCircle }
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

  const openReviewModal = (request, action) => {
    setSelectedRequest(request);
    setReviewAction(action);
    setReviewNotes('');
    setReviewModal(true);
  };

  const handleReviewSubmit = async () => {
    if (!selectedRequest || !reviewAction) return;

    setSubmitting(true);
    try {
      await api.put(`/staff/reschedule-requests/${selectedRequest.id}`, {
        status: reviewAction,
        reviewer_notes: reviewNotes
      });

      toast.success(`Reschedule request ${reviewAction === 'approved' ? 'approved' : 'rejected'}`);
      setReviewModal(false);
      fetchRequests();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to process request');
    } finally {
      setSubmitting(false);
    }
  };

  // Filter requests by status
  const pendingRequests = requests.filter(r => r.status === 'pending');
  const approvedRequests = requests.filter(r => r.status === 'approved');
  const rejectedRequests = requests.filter(r => r.status === 'rejected');

  const getFilteredRequests = () => {
    switch (activeTab) {
      case 'pending': return pendingRequests;
      case 'approved': return approvedRequests;
      case 'rejected': return rejectedRequests;
      default: return requests;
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

  return (
    <DashboardLayout>
      <div className="space-y-6" data-testid="reschedule-management">
        {/* Header */}
        <div>
          <h1 className="heading-section">Reschedule Requests</h1>
          <p className="text-neutral-600 mt-1">Review and manage candidate reschedule requests</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <RefreshCw className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{requests.length}</p>
                  <p className="text-sm text-neutral-500">Total Requests</p>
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
                  <p className="text-2xl font-heading font-bold text-yellow-700">{pendingRequests.length}</p>
                  <p className="text-sm text-neutral-500">Pending Review</p>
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
                  <p className="text-2xl font-heading font-bold text-green-700">{approvedRequests.length}</p>
                  <p className="text-sm text-neutral-500">Approved</p>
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
                  <p className="text-2xl font-heading font-bold text-red-700">{rejectedRequests.length}</p>
                  <p className="text-sm text-neutral-500">Rejected</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Pending Alert */}
        {pendingRequests.length > 0 && (
          <Card className="border-yellow-200 bg-yellow-50">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <AlertTriangle className="h-5 w-5 text-yellow-600" />
                <p className="text-yellow-700">
                  You have <strong>{pendingRequests.length}</strong> reschedule request(s) awaiting review.
                </p>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList>
            <TabsTrigger value="pending">
              Pending
              {pendingRequests.length > 0 && (
                <Badge className="ml-2 bg-yellow-100 text-yellow-700">{pendingRequests.length}</Badge>
              )}
            </TabsTrigger>
            <TabsTrigger value="approved">Approved ({approvedRequests.length})</TabsTrigger>
            <TabsTrigger value="rejected">Rejected ({rejectedRequests.length})</TabsTrigger>
            <TabsTrigger value="all">All ({requests.length})</TabsTrigger>
          </TabsList>

          <TabsContent value={activeTab} className="mt-4">
            <Card>
              <CardHeader>
                <CardTitle className="capitalize">{activeTab} Requests</CardTitle>
                <CardDescription>
                  {activeTab === 'pending' && 'Review and process candidate reschedule requests'}
                  {activeTab === 'approved' && 'Previously approved reschedule requests'}
                  {activeTab === 'rejected' && 'Previously rejected reschedule requests'}
                  {activeTab === 'all' && 'All reschedule requests'}
                </CardDescription>
              </CardHeader>
              <CardContent>
                {getFilteredRequests().length === 0 ? (
                  <div className="text-center py-12">
                    <RefreshCw className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                    <h3 className="font-heading font-semibold text-lg mb-2">No Requests</h3>
                    <p className="text-neutral-500">
                      {activeTab === 'pending' && 'No pending reschedule requests at this time.'}
                      {activeTab === 'approved' && 'No approved requests yet.'}
                      {activeTab === 'rejected' && 'No rejected requests yet.'}
                      {activeTab === 'all' && 'No reschedule requests have been submitted.'}
                    </p>
                  </div>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Candidate</TableHead>
                        <TableHead>Type</TableHead>
                        <TableHead>Reason</TableHead>
                        <TableHead>Submitted</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {getFilteredRequests().map((request) => (
                        <TableRow key={request.id} data-testid={`request-row-${request.id}`}>
                          <TableCell>
                            <div className="flex items-center gap-2">
                              <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center">
                                <User className="h-4 w-4 text-primary-700" />
                              </div>
                              <div>
                                <p className="font-medium">{request.candidate_name || 'Unknown'}</p>
                                <p className="text-xs text-neutral-500">{request.candidate_email}</p>
                              </div>
                            </div>
                          </TableCell>
                          <TableCell>
                            <Badge variant="outline" className="capitalize">
                              <Calendar className="h-3 w-3 mr-1" />
                              {request.booking_type}
                            </Badge>
                          </TableCell>
                          <TableCell className="max-w-xs">
                            <p className="truncate text-sm" title={request.reason}>
                              {request.reason}
                            </p>
                          </TableCell>
                          <TableCell className="text-sm text-neutral-500">
                            {formatDate(request.created_at)}
                          </TableCell>
                          <TableCell>
                            {getStatusBadge(request.status)}
                          </TableCell>
                          <TableCell className="text-right">
                            <div className="flex justify-end gap-1">
                              {request.document_url && (
                                <Button
                                  size="sm"
                                  variant="ghost"
                                  onClick={() => window.open(request.document_url, '_blank')}
                                  title="View Document"
                                >
                                  <Eye className="h-4 w-4" />
                                </Button>
                              )}
                              {request.status === 'pending' && (
                                <>
                                  <Button
                                    size="sm"
                                    variant="outline"
                                    className="text-green-600 hover:text-green-700 hover:bg-green-50"
                                    onClick={() => openReviewModal(request, 'approved')}
                                    data-testid={`approve-btn-${request.id}`}
                                  >
                                    <CheckCircle className="h-4 w-4 mr-1" />
                                    Approve
                                  </Button>
                                  <Button
                                    size="sm"
                                    variant="outline"
                                    className="text-red-600 hover:text-red-700 hover:bg-red-50"
                                    onClick={() => openReviewModal(request, 'rejected')}
                                    data-testid={`reject-btn-${request.id}`}
                                  >
                                    <XCircle className="h-4 w-4 mr-1" />
                                    Reject
                                  </Button>
                                </>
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
          </TabsContent>
        </Tabs>
      </div>

      {/* Review Modal */}
      <Dialog open={reviewModal} onOpenChange={setReviewModal}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>
              {reviewAction === 'approved' ? 'Approve' : 'Reject'} Reschedule Request
            </DialogTitle>
            <DialogDescription>
              {reviewAction === 'approved' 
                ? 'The candidate will be notified to select a new exam session.'
                : 'The candidate will be informed their request was not approved.'}
            </DialogDescription>
          </DialogHeader>
          
          {selectedRequest && (
            <div className="space-y-4 py-4">
              <div className="p-3 bg-neutral-50 rounded-lg space-y-2">
                <div className="flex items-center gap-2">
                  <User className="h-4 w-4 text-neutral-500" />
                  <span className="font-medium">{selectedRequest.candidate_name}</span>
                </div>
                <div className="text-sm text-neutral-600">
                  <strong>Type:</strong> {selectedRequest.booking_type} exam
                </div>
                <div className="text-sm text-neutral-600">
                  <strong>Reason:</strong> {selectedRequest.reason}
                </div>
                {selectedRequest.document_url && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => window.open(selectedRequest.document_url, '_blank')}
                  >
                    <FileText className="h-4 w-4 mr-1" />
                    View Supporting Document
                  </Button>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="notes">Review Notes (Optional)</Label>
                <Textarea
                  id="notes"
                  placeholder="Add any notes for the candidate..."
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  rows={3}
                  data-testid="review-notes-input"
                />
              </div>

              {reviewAction === 'approved' && (
                <div className="p-3 bg-green-50 rounded-lg border border-green-200">
                  <p className="text-sm text-green-700">
                    <CheckCircle className="h-4 w-4 inline mr-1" />
                    Approving will mark the original booking as rescheduled and notify the candidate to book a new session.
                  </p>
                </div>
              )}

              {reviewAction === 'rejected' && (
                <div className="p-3 bg-red-50 rounded-lg border border-red-200">
                  <p className="text-sm text-red-700">
                    <XCircle className="h-4 w-4 inline mr-1" />
                    Rejecting will notify the candidate that they must attend their original exam session.
                  </p>
                </div>
              )}
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setReviewModal(false)} disabled={submitting}>
              Cancel
            </Button>
            <Button 
              onClick={handleReviewSubmit}
              disabled={submitting}
              className={reviewAction === 'approved' ? 'bg-green-600 hover:bg-green-700' : 'bg-red-600 hover:bg-red-700'}
              data-testid="confirm-review-btn"
            >
              {submitting ? (
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
              ) : reviewAction === 'approved' ? (
                <CheckCircle className="h-4 w-4 mr-2" />
              ) : (
                <XCircle className="h-4 w-4 mr-2" />
              )}
              {reviewAction === 'approved' ? 'Approve Request' : 'Reject Request'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default RescheduleManagement;
