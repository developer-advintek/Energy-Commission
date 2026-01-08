import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../../components/ui/dialog';
import { Textarea } from '../../components/ui/textarea';
import { Label } from '../../components/ui/label';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  FileSpreadsheet, CheckCircle, XCircle, Clock, Loader2, 
  Eye, Users, Building2, AlertTriangle
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const StaffBatchManagement = () => {
  const { api } = useAuth();
  const [loading, setLoading] = useState(true);
  const [batches, setBatches] = useState([]);
  const [statusFilter, setStatusFilter] = useState('all');
  
  // Detail modal
  const [detailModal, setDetailModal] = useState(false);
  const [selectedBatch, setSelectedBatch] = useState(null);
  const [batchStudents, setBatchStudents] = useState([]);
  const [loadingStudents, setLoadingStudents] = useState(false);
  
  // Review modal
  const [reviewModal, setReviewModal] = useState(false);
  const [reviewAction, setReviewAction] = useState('approved');
  const [reviewNotes, setReviewNotes] = useState('');
  const [processing, setProcessing] = useState(false);

  const fetchBatches = useCallback(async () => {
    setLoading(true);
    try {
      const params = statusFilter !== 'all' ? `?status=${statusFilter}` : '';
      const response = await api.get(`/staff/batches${params}`);
      setBatches(response.data.batches || []);
    } catch (error) {
      console.error('Failed to fetch batches:', error);
      toast.error('Failed to load batches');
    } finally {
      setLoading(false);
    }
  }, [api, statusFilter]);

  useEffect(() => {
    fetchBatches();
  }, [fetchBatches]);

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
      submitted: { class: 'bg-yellow-100 text-yellow-700', label: 'Pending Review', icon: Clock },
      under_review: { class: 'bg-blue-100 text-blue-700', label: 'Under Review', icon: Clock },
      approved: { class: 'bg-green-100 text-green-700', label: 'Approved', icon: CheckCircle },
      rejected: { class: 'bg-red-100 text-red-700', label: 'Rejected', icon: XCircle },
      payment_pending: { class: 'bg-orange-100 text-orange-700', label: 'Payment Pending', icon: AlertTriangle }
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

  const openDetailModal = async (batch) => {
    setSelectedBatch(batch);
    setDetailModal(true);
    setLoadingStudents(true);
    
    try {
      const response = await api.get(`/staff/batches/${batch.id}`);
      setSelectedBatch(response.data);
      setBatchStudents(response.data.students || []);
    } catch (error) {
      toast.error('Failed to load batch details');
    } finally {
      setLoadingStudents(false);
    }
  };

  const openReviewModal = (batch) => {
    setSelectedBatch(batch);
    setReviewAction('approved');
    setReviewNotes('');
    setReviewModal(true);
  };

  const handleReview = async () => {
    if (!selectedBatch) return;
    
    setProcessing(true);
    try {
      await api.put(`/staff/batches/${selectedBatch.id}/review`, {
        status: reviewAction,
        notes: reviewNotes
      });
      
      toast.success(`Batch ${reviewAction}`);
      setReviewModal(false);
      setDetailModal(false);
      fetchBatches();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to review batch');
    } finally {
      setProcessing(false);
    }
  };

  // Stats
  const pendingCount = batches.filter(b => b.status === 'submitted').length;
  const approvedCount = batches.filter(b => b.status === 'approved').length;
  const totalStudents = batches.reduce((sum, b) => sum + (b.student_count || 0), 0);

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
      <div className="space-y-6" data-testid="staff-batch-management">
        {/* Header */}
        <div>
          <h1 className="heading-section">Student Batch Review</h1>
          <p className="text-neutral-600 mt-1">Review and approve student batches from institutions</p>
        </div>

        {/* Pending Alert */}
        {pendingCount > 0 && (
          <Alert className="border-yellow-200 bg-yellow-50">
            <Clock className="h-4 w-4 text-yellow-600" />
            <AlertDescription className="text-yellow-700">
              <strong>{pendingCount}</strong> batch(es) pending review
            </AlertDescription>
          </Alert>
        )}

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <FileSpreadsheet className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{batches.length}</p>
                  <p className="text-sm text-neutral-500">Total Batches</p>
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
                  <p className="text-2xl font-heading font-bold text-yellow-700">{pendingCount}</p>
                  <p className="text-sm text-neutral-500">Pending Review</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card border-green-200">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                  <CheckCircle className="h-5 w-5 text-green-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-green-700">{approvedCount}</p>
                  <p className="text-sm text-neutral-500">Approved</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card border-blue-200">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <Users className="h-5 w-5 text-blue-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-blue-700">{totalStudents}</p>
                  <p className="text-sm text-neutral-500">Total Students</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Batches Table */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>All Batches</CardTitle>
                <CardDescription>Student batches uploaded by institutions</CardDescription>
              </div>
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-40">
                  <SelectValue placeholder="Filter" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Status</SelectItem>
                  <SelectItem value="submitted">Pending Review</SelectItem>
                  <SelectItem value="approved">Approved</SelectItem>
                  <SelectItem value="rejected">Rejected</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardHeader>
          <CardContent>
            {batches.length === 0 ? (
              <div className="text-center py-12">
                <FileSpreadsheet className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                <h3 className="font-heading font-semibold text-lg mb-2">No Batches</h3>
                <p className="text-neutral-500">No student batches have been submitted yet.</p>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Batch</TableHead>
                    <TableHead>Institution</TableHead>
                    <TableHead>Exam Type</TableHead>
                    <TableHead>Students</TableHead>
                    <TableHead>Submitted</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {batches.map((batch) => (
                    <TableRow key={batch.id} data-testid={`batch-row-${batch.id}`}>
                      <TableCell>
                        <div>
                          <p className="font-medium">{batch.batch_name}</p>
                          <p className="text-xs text-neutral-500">{batch.batch_number}</p>
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <Building2 className="h-4 w-4 text-neutral-400" />
                          {batch.institution_name || 'N/A'}
                        </div>
                      </TableCell>
                      <TableCell>{batch.exam_type_name || 'N/A'}</TableCell>
                      <TableCell>{batch.student_count || 0}</TableCell>
                      <TableCell>{formatDate(batch.submitted_at || batch.created_at)}</TableCell>
                      <TableCell>{getStatusBadge(batch.status)}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-1">
                          <Button size="sm" variant="ghost" onClick={() => openDetailModal(batch)}>
                            <Eye className="h-4 w-4 mr-1" />
                            View
                          </Button>
                          {batch.status === 'submitted' && (
                            <Button size="sm" onClick={() => openReviewModal(batch)}>
                              Review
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

      {/* Detail Modal */}
      <Dialog open={detailModal} onOpenChange={setDetailModal}>
        <DialogContent className="max-w-3xl">
          <DialogHeader>
            <DialogTitle>Batch Details: {selectedBatch?.batch_name}</DialogTitle>
            <DialogDescription>
              {selectedBatch?.institution_name} • {selectedBatch?.batch_number}
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="flex items-center justify-between p-3 bg-neutral-50 rounded-lg">
              <div>
                <p className="text-sm text-neutral-500">Status</p>
                {selectedBatch && getStatusBadge(selectedBatch.status)}
              </div>
              <div>
                <p className="text-sm text-neutral-500">Exam Type</p>
                <p className="font-medium">{selectedBatch?.exam_type_name || 'N/A'}</p>
              </div>
              <div>
                <p className="text-sm text-neutral-500">Students</p>
                <p className="font-medium">{selectedBatch?.student_count || 0}</p>
              </div>
            </div>

            {loadingStudents ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-8 w-8 animate-spin text-primary-900" />
              </div>
            ) : batchStudents.length > 0 ? (
              <div className="max-h-64 overflow-y-auto">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Candidate ID</TableHead>
                      <TableHead>Name</TableHead>
                      <TableHead>IC/Passport</TableHead>
                      <TableHead>Email</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {batchStudents.map((student) => (
                      <TableRow key={student.id}>
                        <TableCell className="font-mono text-sm">{student.candidate_id || 'Pending'}</TableCell>
                        <TableCell className="font-medium">{student.name}</TableCell>
                        <TableCell>{student.ic_number}</TableCell>
                        <TableCell>{student.email}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            ) : (
              <div className="text-center py-8">
                <Users className="h-12 w-12 text-neutral-300 mx-auto mb-2" />
                <p className="text-neutral-500">No students in this batch</p>
              </div>
            )}
          </div>

          <DialogFooter>
            {selectedBatch?.status === 'submitted' && (
              <Button onClick={() => { setDetailModal(false); openReviewModal(selectedBatch); }}>
                Review Batch
              </Button>
            )}
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Review Modal */}
      <Dialog open={reviewModal} onOpenChange={setReviewModal}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Review Batch</DialogTitle>
            <DialogDescription>
              {selectedBatch?.batch_name} • {selectedBatch?.student_count} students
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Decision</Label>
              <Select value={reviewAction} onValueChange={setReviewAction}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="approved">Approve</SelectItem>
                  <SelectItem value="rejected">Reject</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div className="space-y-2">
              <Label>Notes (optional)</Label>
              <Textarea
                placeholder="Add review notes..."
                value={reviewNotes}
                onChange={(e) => setReviewNotes(e.target.value)}
                rows={3}
              />
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setReviewModal(false)}>Cancel</Button>
            <Button 
              onClick={handleReview} 
              disabled={processing}
              className={reviewAction === 'approved' ? 'bg-green-600 hover:bg-green-700' : 'bg-red-600 hover:bg-red-700'}
            >
              {processing ? (
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
              ) : reviewAction === 'approved' ? (
                <CheckCircle className="h-4 w-4 mr-2" />
              ) : (
                <XCircle className="h-4 w-4 mr-2" />
              )}
              {reviewAction === 'approved' ? 'Approve Batch' : 'Reject Batch'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default StaffBatchManagement;
