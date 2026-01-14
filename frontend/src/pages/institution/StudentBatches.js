import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../../components/ui/dialog';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { 
  Upload, FileSpreadsheet, Users, CheckCircle, Clock, XCircle,
  Loader2, Download, Eye, AlertTriangle, Plus, Trash2, Calendar, FileText, Ticket
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const StudentBatches = () => {
  const { api } = useAuth();
  const [loading, setLoading] = useState(true);
  const [batches, setBatches] = useState([]);
  const [examTypes, setExamTypes] = useState([]);
  const [stats, setStats] = useState({});
  
  // Upload modal
  const [uploadModal, setUploadModal] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [selectedExamType, setSelectedExamType] = useState('');
  const [batchName, setBatchName] = useState('');
  const [csvFile, setCsvFile] = useState(null);
  const [manualStudents, setManualStudents] = useState([
    { name: '', ic: '', email: '' }
  ]);
  const [uploadMode, setUploadMode] = useState('csv');
  
  // View batch modal
  const [viewModal, setViewModal] = useState(false);
  const [selectedBatch, setSelectedBatch] = useState(null);
  const [batchStudents, setBatchStudents] = useState([]);
  const [loadingStudents, setLoadingStudents] = useState(false);

  // Session booking modal
  const [bookSessionModal, setBookSessionModal] = useState(false);
  const [availableSessions, setAvailableSessions] = useState([]);
  const [selectedSessionId, setSelectedSessionId] = useState('');
  const [loadingSessions, setLoadingSessions] = useState(false);
  const [bookingSession, setBookingSession] = useState(false);

  // Session summary modal
  const [summaryModal, setSummaryModal] = useState(false);
  const [sessionSummary, setSessionSummary] = useState(null);
  const [loadingSummary, setLoadingSummary] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [batchesRes, typesRes, statsRes] = await Promise.all([
        api.get('/institution/batches'),
        api.get('/exam-types'),
        api.get('/institution/dashboard')
      ]);
      setBatches(batchesRes.data.batches || []);
      setExamTypes(typesRes.data.exam_types || []);
      setStats(statsRes.data.stats || {});
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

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
      draft: { class: 'bg-neutral-100 text-neutral-600', label: 'Draft', icon: Clock },
      submitted: { class: 'bg-yellow-100 text-yellow-700', label: 'Pending Review', icon: Clock },
      under_review: { class: 'bg-blue-100 text-blue-700', label: 'Under Review', icon: Clock },
      approved: { class: 'bg-green-100 text-green-700', label: 'Approved', icon: CheckCircle },
      rejected: { class: 'bg-red-100 text-red-700', label: 'Rejected', icon: XCircle },
      payment_pending: { class: 'bg-orange-100 text-orange-700', label: 'Payment Pending', icon: AlertTriangle },
      session_booked: { class: 'bg-purple-100 text-purple-700', label: 'Session Booked', icon: Calendar },
      hall_tickets_ready: { class: 'bg-indigo-100 text-indigo-700', label: 'Hall Tickets Ready', icon: Ticket }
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

  const getPaymentStatusBadge = (batch) => {
    if (batch.payment_status === 'completed') {
      return <Badge className="bg-green-100 text-green-700"><CheckCircle className="h-3 w-3 mr-1" />Payment Completed</Badge>;
    }
    if (batch.status === 'approved') {
      return <Badge className="bg-orange-100 text-orange-700"><Clock className="h-3 w-3 mr-1" />Payment Pending</Badge>;
    }
    return null;
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      if (!file.name.endsWith('.csv') && !file.name.endsWith('.xlsx') && !file.name.endsWith('.xls')) {
        toast.error('Please upload a CSV or Excel file');
        return;
      }
      setCsvFile(file);
    }
  };

  const addManualStudent = () => {
    setManualStudents([...manualStudents, { name: '', ic: '', email: '' }]);
  };

  const removeManualStudent = (index) => {
    if (manualStudents.length > 1) {
      setManualStudents(manualStudents.filter((_, i) => i !== index));
    }
  };

  const updateManualStudent = (index, field, value) => {
    const updated = [...manualStudents];
    updated[index][field] = value;
    setManualStudents(updated);
  };

  const handleUpload = async () => {
    if (!selectedExamType) {
      toast.error('Please select an exam type');
      return;
    }
    if (!batchName.trim()) {
      toast.error('Please enter a batch name');
      return;
    }
    
    setUploading(true);
    try {
      if (uploadMode === 'csv') {
        if (!csvFile) {
          toast.error('Please select a file to upload');
          setUploading(false);
          return;
        }
        
        const formData = new FormData();
        formData.append('file', csvFile);
        formData.append('exam_type_id', selectedExamType);
        formData.append('batch_name', batchName);
        
        const response = await api.post('/institution/batches/upload', formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });
        
        // Show success with details
        const { inserted, errors } = response.data;
        if (errors && errors.length > 0) {
          toast.warning(`Batch created with ${inserted} students. ${errors.length} students had errors.`);
        } else {
          toast.success(`Batch uploaded successfully with ${inserted} students`);
        }
      } else {
        // Manual entry
        const validStudents = manualStudents.filter(s => s.name && s.ic && s.email);
        if (validStudents.length === 0) {
          toast.error('Please add at least one student');
          setUploading(false);
          return;
        }
        
        await api.post('/institution/batches/with-students', {
          exam_type_id: selectedExamType,
          batch_name: batchName,
          students: validStudents
        });
        
        toast.success('Batch created successfully');
      }
      
      setUploadModal(false);
      resetUploadForm();
      fetchData();
    } catch (error) {
      // Properly handle error response
      let errorMessage = 'Failed to upload batch';
      
      if (error.response?.data) {
        const errorData = error.response.data;
        
        // Handle FastAPI validation errors (array of objects)
        if (Array.isArray(errorData.detail)) {
          errorMessage = errorData.detail.map(e => {
            if (typeof e === 'object' && e.msg) {
              return e.msg;
            }
            return String(e);
          }).join(', ');
        } else if (typeof errorData.detail === 'string') {
          errorMessage = errorData.detail;
        } else if (typeof errorData.detail === 'object' && errorData.detail.msg) {
          errorMessage = errorData.detail.msg;
        } else if (typeof errorData === 'string') {
          errorMessage = errorData;
        } else if (errorData.message) {
          errorMessage = errorData.message;
        }
      } else if (error.message) {
        errorMessage = error.message;
      }
      
      toast.error(errorMessage);
      console.error('Upload error:', error);
    } finally {
      setUploading(false);
    }
  };

  const resetUploadForm = () => {
    setSelectedExamType('');
    setBatchName('');
    setCsvFile(null);
    setManualStudents([{ name: '', ic: '', email: '' }]);
    setUploadMode('csv');
  };

  // Payment state
  const [payingBatchId, setPayingBatchId] = useState(null);
  const [submitModalOpen, setSubmitModalOpen] = useState(false);
  const [submittingBatch, setSubmittingBatch] = useState(false);

  const viewBatchDetails = async (batch) => {
    setSelectedBatch(batch);
    setViewModal(true);
    setLoadingStudents(true);
    
    try {
      const response = await api.get(`/institution/batches/${batch.id}/students`);
      setBatchStudents(response.data.students || []);
    } catch (error) {
      toast.error('Failed to load students');
    } finally {
      setLoadingStudents(false);
    }
  };

  const submitBatchForReview = async (batchId) => {
    setSubmittingBatch(true);
    try {
      await api.post(`/institution/batches/${batchId}/submit`);
      toast.success('Batch submitted for review');
      fetchData();
      setViewModal(false);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit batch');
    } finally {
      setSubmittingBatch(false);
    }
  };

  const payForBatch = async (batch) => {
    setPayingBatchId(batch.id);
    try {
      await api.post(`/institution/batches/${batch.id}/pay`);
      toast.success('Payment processed successfully');
      fetchData();
      setViewModal(false);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to process payment');
    } finally {
      setPayingBatchId(null);
    }
  };

  // Session Booking Functions
  const openBookSessionModal = async (batch) => {
    setSelectedBatch(batch);
    setSelectedSessionId('');
    setBookSessionModal(true);
    setLoadingSessions(true);
    
    try {
      const response = await api.get(`/institution/batches/${batch.id}/available-sessions`);
      setAvailableSessions(response.data.available_sessions || []);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to load available sessions');
      setAvailableSessions([]);
    } finally {
      setLoadingSessions(false);
    }
  };

  const bookExamSession = async () => {
    if (!selectedSessionId) {
      toast.error('Please select an exam session');
      return;
    }

    setBookingSession(true);
    try {
      const formData = new FormData();
      formData.append('session_id', selectedSessionId);

      const response = await api.post(`/institution/batches/${selectedBatch.id}/book-session`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      toast.success(`Exam session booked for ${response.data.students_booked?.length || 0} students`);
      setBookSessionModal(false);
      fetchData();
      
      // Open summary modal
      viewSessionSummary(selectedBatch);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to book exam session');
    } finally {
      setBookingSession(false);
    }
  };

  const viewSessionSummary = async (batch) => {
    setSelectedBatch(batch);
    setSummaryModal(true);
    setLoadingSummary(true);
    
    try {
      const response = await api.get(`/institution/batches/${batch.id}/session-summary`);
      setSessionSummary(response.data);
    } catch (error) {
      toast.error('Failed to load session summary');
    } finally {
      setLoadingSummary(false);
    }
  };

  const downloadBulkHallTickets = async (batch) => {
    try {
      toast.info('Generating hall tickets...');
      const response = await api.get(`/institution/batches/${batch.id}/hall-tickets/bulk`, {
        responseType: 'blob'
      });
      
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `hall_tickets_${batch.batch_number || batch.id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      toast.success('Hall tickets downloaded successfully');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to download hall tickets');
    }
  };

  const downloadIndividualHallTicket = async (batchId, studentId, studentName) => {
    try {
      const response = await api.get(`/institution/batches/${batchId}/students/${studentId}/hall-ticket`, {
        responseType: 'blob'
      });
      
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `hall_ticket_${studentName?.replace(/\s+/g, '_') || studentId}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      toast.success('Hall ticket downloaded');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to download hall ticket');
    }
  };

  const calculateBatchFees = (batch) => {
    const examType = examTypes.find(t => t.id === batch.exam_type_id);
    if (!examType) return { perStudent: 0, total: 0 };
    const perStudent = (examType.exam_fee || 0) + (examType.registration_fee || 0);
    const total = perStudent * (batch.student_count || 0);
    return { perStudent, total, examFee: examType.exam_fee, regFee: examType.registration_fee };
  };

  const downloadTemplate = () => {
    const csvContent = 'name,ic,email\nJohn Doe,A12345678,john@email.com\nJane Smith,B87654321,jane@email.com';
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'student_batch_template.csv';
    a.click();
    window.URL.revokeObjectURL(url);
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
      <div className="space-y-6" data-testid="student-batches">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="heading-section">Student Batches</h1>
            <p className="text-neutral-600 mt-1">Upload and manage student batches for certification</p>
          </div>
          <Button onClick={() => setUploadModal(true)} data-testid="upload-batch-btn">
            <Upload className="h-4 w-4 mr-2" />
            Upload New Batch
          </Button>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <FileSpreadsheet className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.student_batches || batches.length}</p>
                  <p className="text-sm text-neutral-500">Total Batches</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <Users className="h-5 w-5 text-blue-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.total_students || 0}</p>
                  <p className="text-sm text-neutral-500">Total Students</p>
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
                  <p className="text-2xl font-heading font-bold text-yellow-700">{stats.pending_batches || 0}</p>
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
                  <p className="text-2xl font-heading font-bold text-green-700">{stats.approved_batches || 0}</p>
                  <p className="text-sm text-neutral-500">Approved</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Batches Table */}
        <Card>
          <CardHeader>
            <CardTitle>All Batches</CardTitle>
            <CardDescription>Student batches uploaded by your institution</CardDescription>
          </CardHeader>
          <CardContent>
            {batches.length === 0 ? (
              <div className="text-center py-12">
                <FileSpreadsheet className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                <h3 className="font-heading font-semibold text-lg mb-2">No Batches Yet</h3>
                <p className="text-neutral-500 mb-4">Upload your first student batch to get started</p>
                <Button onClick={() => setUploadModal(true)}>
                  <Upload className="h-4 w-4 mr-2" />
                  Upload Batch
                </Button>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Batch Name</TableHead>
                    <TableHead>Exam Type</TableHead>
                    <TableHead>Students</TableHead>
                    <TableHead>Uploaded</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {batches.map((batch) => (
                    <TableRow key={batch.id} data-testid={`batch-row-${batch.id}`}>
                      <TableCell className="font-medium">{batch.batch_name}</TableCell>
                      <TableCell>{batch.exam_type_name || 'N/A'}</TableCell>
                      <TableCell>{batch.student_count || 0}</TableCell>
                      <TableCell>{formatDate(batch.created_at)}</TableCell>
                      <TableCell>
                        <div className="flex flex-col gap-1">
                          {getStatusBadge(batch.status)}
                          {getPaymentStatusBadge(batch)}
                        </div>
                      </TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-1">
                          <Button 
                            size="sm" 
                            variant="ghost" 
                            onClick={() => viewBatchDetails(batch)}
                            data-testid={`view-batch-${batch.id}`}
                          >
                            <Eye className="h-4 w-4 mr-1" />
                            View
                          </Button>
                          
                          {/* Book Session - shown after payment completed */}
                          {batch.payment_status === 'completed' && !batch.session_booked && (
                            <Button 
                              size="sm" 
                              variant="outline"
                              className="text-purple-600 border-purple-300 hover:bg-purple-50"
                              onClick={() => openBookSessionModal(batch)}
                              data-testid={`book-session-${batch.id}`}
                            >
                              <Calendar className="h-4 w-4 mr-1" />
                              Book Session
                            </Button>
                          )}
                          
                          {/* View Summary & Download Hall Tickets - shown after session booked */}
                          {batch.session_booked && (
                            <>
                              <Button 
                                size="sm" 
                                variant="outline"
                                className="text-indigo-600 border-indigo-300 hover:bg-indigo-50"
                                onClick={() => viewSessionSummary(batch)}
                                data-testid={`view-summary-${batch.id}`}
                              >
                                <FileText className="h-4 w-4 mr-1" />
                                Summary
                              </Button>
                              <Button 
                                size="sm"
                                className="bg-green-600 hover:bg-green-700"
                                onClick={() => downloadBulkHallTickets(batch)}
                                data-testid={`download-tickets-${batch.id}`}
                              >
                                <Download className="h-4 w-4 mr-1" />
                                Hall Tickets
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
      </div>

      {/* Book Session Modal */}
      <Dialog open={bookSessionModal} onOpenChange={setBookSessionModal}>
        <DialogContent className="max-w-xl">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-purple-700">
              <Calendar className="h-5 w-5" />
              Book Exam Session
            </DialogTitle>
            <DialogDescription>
              Select an exam session for all students in this batch
            </DialogDescription>
          </DialogHeader>

          {selectedBatch && (
            <div className="space-y-4 py-4">
              <div className="p-3 bg-neutral-50 rounded-lg">
                <p className="font-medium">{selectedBatch.batch_name}</p>
                <p className="text-sm text-neutral-500">{selectedBatch.student_count} students</p>
              </div>

              {loadingSessions ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="h-6 w-6 animate-spin text-purple-600" />
                  <span className="ml-2">Loading available sessions...</span>
                </div>
              ) : availableSessions.length === 0 ? (
                <Alert className="border-yellow-200 bg-yellow-50">
                  <AlertTriangle className="h-4 w-4 text-yellow-600" />
                  <AlertDescription className="text-yellow-700">
                    No available exam sessions found for this exam type. Please contact ST Energy Commission.
                  </AlertDescription>
                </Alert>
              ) : (
                <div className="space-y-2">
                  <Label>Select Exam Session *</Label>
                  <Select value={selectedSessionId} onValueChange={setSelectedSessionId}>
                    <SelectTrigger data-testid="session-select">
                      <SelectValue placeholder="Select an exam session" />
                    </SelectTrigger>
                    <SelectContent>
                      {availableSessions.map((session) => (
                        <SelectItem key={session.id} value={session.id}>
                          <div className="flex justify-between items-center w-full">
                            <span>{session.session_date} - {session.session_time}</span>
                            <Badge variant="outline" className="ml-2 text-xs">
                              {session.available_slots} slots
                            </Badge>
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              )}

              {selectedSessionId && (
                <Alert className="border-green-200 bg-green-50">
                  <CheckCircle className="h-4 w-4 text-green-600" />
                  <AlertDescription className="text-green-700 text-sm">
                    Booking this session will automatically:
                    <ul className="list-disc list-inside mt-1">
                      <li>Assign unique Student IDs to all students</li>
                      <li>Generate Hall Tickets with QR codes</li>
                      <li>Allocate exam centre and time slots</li>
                    </ul>
                  </AlertDescription>
                </Alert>
              )}
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setBookSessionModal(false)}>Cancel</Button>
            <Button 
              onClick={bookExamSession} 
              disabled={bookingSession || !selectedSessionId}
              className="bg-purple-600 hover:bg-purple-700"
              data-testid="confirm-book-session"
            >
              {bookingSession ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Calendar className="h-4 w-4 mr-2" />}
              Book Session for All Students
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Session Summary Modal */}
      <Dialog open={summaryModal} onOpenChange={setSummaryModal}>
        <DialogContent className="max-w-4xl max-h-[80vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-indigo-700">
              <FileText className="h-5 w-5" />
              Exam Session Summary
            </DialogTitle>
            <DialogDescription>
              Student exam assignments and hall ticket details
            </DialogDescription>
          </DialogHeader>

          {loadingSummary ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin" />
              <span className="ml-2">Loading summary...</span>
            </div>
          ) : sessionSummary ? (
            <div className="space-y-4 py-4">
              {/* Summary Header */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="p-3 bg-neutral-50 rounded-lg text-center">
                  <p className="text-xs text-neutral-500">Batch</p>
                  <p className="font-semibold">{sessionSummary.batch_name}</p>
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg text-center">
                  <p className="text-xs text-neutral-500">Total Students</p>
                  <p className="font-semibold text-lg">{sessionSummary.total_students}</p>
                </div>
                <div className="p-3 bg-green-50 rounded-lg text-center">
                  <p className="text-xs text-green-600">Exam Date</p>
                  <p className="font-semibold text-green-700">{sessionSummary.exam_date || 'Pending'}</p>
                </div>
                <div className="p-3 bg-purple-50 rounded-lg text-center">
                  <p className="text-xs text-purple-600">Exam Centre</p>
                  <p className="font-semibold text-purple-700 text-sm">{sessionSummary.exam_centre || 'Pending'}</p>
                </div>
              </div>

              {/* Students Table */}
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Student ID</TableHead>
                    <TableHead>Student Name</TableHead>
                    <TableHead>Exam Centre</TableHead>
                    <TableHead>Exam Date</TableHead>
                    <TableHead>Exam Time</TableHead>
                    <TableHead>Hall Ticket</TableHead>
                    <TableHead className="text-right">Action</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {sessionSummary.students?.map((student, idx) => (
                    <TableRow key={idx}>
                      <TableCell className="font-mono text-sm">{student.student_id || 'Pending'}</TableCell>
                      <TableCell>{student.student_name}</TableCell>
                      <TableCell className="text-sm">{student.exam_centre || 'Pending'}</TableCell>
                      <TableCell>{student.exam_date || 'Pending'}</TableCell>
                      <TableCell>{student.exam_time || 'Pending'}</TableCell>
                      <TableCell>
                        {student.hall_ticket_number ? (
                          <Badge className="bg-green-100 text-green-700 text-xs">
                            {student.hall_ticket_number}
                          </Badge>
                        ) : (
                          <Badge variant="outline" className="text-neutral-500 text-xs">Pending</Badge>
                        )}
                      </TableCell>
                      <TableCell className="text-right">
                        {student.hall_ticket_number && selectedBatch && (
                          <Button 
                            size="sm" 
                            variant="ghost"
                            onClick={() => downloadIndividualHallTicket(selectedBatch.id, student.student_id, student.student_name)}
                          >
                            <Download className="h-3 w-3" />
                          </Button>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          ) : null}

          <DialogFooter>
            {sessionSummary?.session_booked && selectedBatch && (
              <Button 
                onClick={() => downloadBulkHallTickets(selectedBatch)}
                className="bg-green-600 hover:bg-green-700"
              >
                <Download className="h-4 w-4 mr-2" />
                Download All Hall Tickets (PDF)
              </Button>
            )}
            <Button variant="outline" onClick={() => setSummaryModal(false)}>Close</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Upload Modal */}
      <Dialog open={uploadModal} onOpenChange={setUploadModal}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Upload Student Batch</DialogTitle>
            <DialogDescription>
              Add students for certification examination
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Batch Name *</Label>
                <Input
                  placeholder="e.g., Batch 2025-01"
                  value={batchName}
                  onChange={(e) => setBatchName(e.target.value)}
                  data-testid="batch-name-input"
                />
              </div>
              <div className="space-y-2">
                <Label>Exam Type *</Label>
                <Select value={selectedExamType} onValueChange={setSelectedExamType}>
                  <SelectTrigger data-testid="exam-type-select">
                    <SelectValue placeholder="Select exam type" />
                  </SelectTrigger>
                  <SelectContent>
                    {examTypes.map((type) => (
                      <SelectItem key={type.id} value={type.id}>
                        {type.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            <Tabs value={uploadMode} onValueChange={setUploadMode}>
              <TabsList className="grid w-full grid-cols-2">
                <TabsTrigger value="csv">Upload CSV/Excel</TabsTrigger>
                <TabsTrigger value="manual">Manual Entry</TabsTrigger>
              </TabsList>
              
              <TabsContent value="csv" className="space-y-4 mt-4">
                <Alert className="bg-blue-50 border-blue-200">
                  <FileSpreadsheet className="h-4 w-4 text-blue-600" />
                  <AlertDescription className="text-blue-700">
                    Required columns: <strong>name</strong>, <strong>ic</strong> (IC/Passport), <strong>email</strong>
                  </AlertDescription>
                </Alert>
                
                <div className="flex items-center gap-4">
                  <Button variant="outline" size="sm" onClick={downloadTemplate}>
                    <Download className="h-4 w-4 mr-2" />
                    Download Template
                  </Button>
                </div>
                
                <div className="border-2 border-dashed border-neutral-200 rounded-lg p-6 text-center">
                  <input
                    type="file"
                    accept=".csv,.xlsx,.xls"
                    onChange={handleFileChange}
                    className="hidden"
                    id="csv-upload"
                  />
                  <label htmlFor="csv-upload" className="cursor-pointer">
                    <Upload className="h-8 w-8 text-neutral-400 mx-auto mb-2" />
                    <p className="text-neutral-600">
                      {csvFile ? csvFile.name : 'Click to upload or drag and drop'}
                    </p>
                    <p className="text-sm text-neutral-400 mt-1">CSV or Excel files only</p>
                  </label>
                </div>
              </TabsContent>
              
              <TabsContent value="manual" className="space-y-4 mt-4">
                <div className="space-y-3">
                  {manualStudents.map((student, index) => (
                    <div key={index} className="flex items-center gap-2">
                      <Input
                        placeholder="Student Name"
                        value={student.name}
                        onChange={(e) => updateManualStudent(index, 'name', e.target.value)}
                        className="flex-1"
                      />
                      <Input
                        placeholder="IC/Passport"
                        value={student.ic}
                        onChange={(e) => updateManualStudent(index, 'ic', e.target.value)}
                        className="w-36"
                      />
                      <Input
                        placeholder="Email"
                        value={student.email}
                        onChange={(e) => updateManualStudent(index, 'email', e.target.value)}
                        className="flex-1"
                      />
                      {manualStudents.length > 1 && (
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => removeManualStudent(index)}
                          className="text-red-600"
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      )}
                    </div>
                  ))}
                </div>
                <Button variant="outline" size="sm" onClick={addManualStudent}>
                  <Plus className="h-4 w-4 mr-2" />
                  Add Student
                </Button>
              </TabsContent>
            </Tabs>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => { setUploadModal(false); resetUploadForm(); }}>
              Cancel
            </Button>
            <Button onClick={handleUpload} disabled={uploading} data-testid="submit-batch-btn">
              {uploading ? (
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              ) : (
                <Upload className="h-4 w-4 mr-2" />
              )}
              Upload Batch
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* View Batch Modal */}
      <Dialog open={viewModal} onOpenChange={setViewModal}>
        <DialogContent className="max-w-3xl">
          <DialogHeader>
            <DialogTitle>Batch Details: {selectedBatch?.batch_name}</DialogTitle>
            <DialogDescription>
              {selectedBatch && getStatusBadge(selectedBatch.status)}
            </DialogDescription>
          </DialogHeader>
          
          <div className="py-4 space-y-4">
            {/* Fee Breakdown Card */}
            {selectedBatch && (
              <Card className="bg-blue-50 border-blue-200">
                <CardContent className="p-4">
                  <h4 className="font-semibold text-blue-900 mb-3">Fee Breakdown</h4>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div>
                      <p className="text-blue-600">Exam Type</p>
                      <p className="font-medium">{selectedBatch.exam_type_name || 'N/A'}</p>
                    </div>
                    <div>
                      <p className="text-blue-600">Students</p>
                      <p className="font-medium">{selectedBatch.student_count || 0}</p>
                    </div>
                    <div>
                      <p className="text-blue-600">Fee per Student</p>
                      <p className="font-medium font-mono">
                        RM {calculateBatchFees(selectedBatch).perStudent.toFixed(2)}
                      </p>
                      <p className="text-xs text-blue-500">
                        (Exam: RM {calculateBatchFees(selectedBatch).examFee || 0} + Reg: RM {calculateBatchFees(selectedBatch).regFee || 0})
                      </p>
                    </div>
                    <div>
                      <p className="text-blue-600">Total Payable</p>
                      <p className="text-xl font-bold text-blue-900 font-mono">
                        RM {calculateBatchFees(selectedBatch).total.toFixed(2)}
                      </p>
                    </div>
                  </div>
                  
                  {/* Payment Status */}
                  {selectedBatch.payment_status === 'completed' && (
                    <div className="mt-3 pt-3 border-t border-blue-200">
                      <div className="flex items-center gap-2 text-green-700">
                        <CheckCircle className="h-4 w-4" />
                        <span className="font-medium">Payment Completed</span>
                        <span className="text-sm">- Ref: {selectedBatch.payment_reference}</span>
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            )}
            
            {/* Students Table */}
            {loadingStudents ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-8 w-8 animate-spin text-primary-900" />
              </div>
            ) : batchStudents.length === 0 ? (
              <div className="text-center py-8">
                <Users className="h-12 w-12 text-neutral-300 mx-auto mb-2" />
                <p className="text-neutral-500">No students in this batch</p>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Candidate ID</TableHead>
                    <TableHead>Name</TableHead>
                    <TableHead>IC/Passport</TableHead>
                    <TableHead>Email</TableHead>
                    <TableHead>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {batchStudents.map((student) => (
                    <TableRow key={student.id}>
                      <TableCell className="font-mono text-sm">{student.candidate_id || 'Pending'}</TableCell>
                      <TableCell className="font-medium">{student.name}</TableCell>
                      <TableCell>{student.ic}</TableCell>
                      <TableCell>{student.email}</TableCell>
                      <TableCell>
                        <Badge variant="outline" className="capitalize">{student.status || 'pending'}</Badge>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
            
            {/* Action Buttons */}
            {selectedBatch && (
              <div className="flex flex-col gap-3 pt-4 border-t">
                {/* Status-based workflow message */}
                {selectedBatch.status === 'draft' && (
                  <Alert className="border-yellow-200 bg-yellow-50">
                    <AlertTriangle className="h-4 w-4 text-yellow-600" />
                    <AlertDescription className="text-yellow-700">
                      This batch is in draft. Click &quot;Submit for Review&quot; to send it to ST Staff for approval.
                    </AlertDescription>
                  </Alert>
                )}
                
                {selectedBatch.status === 'submitted' && (
                  <Alert className="border-blue-200 bg-blue-50">
                    <Clock className="h-4 w-4 text-blue-600" />
                    <AlertDescription className="text-blue-700">
                      <strong>Pending Review.</strong> This batch has been submitted and is awaiting approval from ST Staff. 
                      Once approved, you will be able to make payment.
                    </AlertDescription>
                  </Alert>
                )}
                
                {selectedBatch.status === 'approved' && selectedBatch.payment_status !== 'completed' && (
                  <Alert className="border-green-200 bg-green-50">
                    <CheckCircle className="h-4 w-4 text-green-600" />
                    <AlertDescription className="text-green-700">
                      <strong>Approved!</strong> This batch has been approved. Please proceed with payment to activate student registrations.
                    </AlertDescription>
                  </Alert>
                )}
                
                {selectedBatch.status === 'approved' && selectedBatch.payment_status === 'completed' && (
                  <Alert className="border-green-200 bg-green-50">
                    <CheckCircle className="h-4 w-4 text-green-600" />
                    <AlertDescription className="text-green-700">
                      <strong>Payment Complete!</strong> All students in this batch are now registered for examination.
                    </AlertDescription>
                  </Alert>
                )}
                
                {selectedBatch.status === 'rejected' && (
                  <Alert className="border-red-200 bg-red-50">
                    <XCircle className="h-4 w-4 text-red-600" />
                    <AlertDescription className="text-red-700">
                      <strong>Rejected.</strong> This batch was not approved. {selectedBatch.review_notes && `Reason: ${selectedBatch.review_notes}`}
                    </AlertDescription>
                  </Alert>
                )}
                
                <div className="flex justify-end gap-2">
                  {selectedBatch.status === 'draft' && (
                    <Button 
                      onClick={() => submitBatchForReview(selectedBatch.id)}
                      disabled={submittingBatch}
                      data-testid="submit-for-review-btn"
                    >
                      {submittingBatch ? (
                        <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                      ) : (
                        <CheckCircle className="h-4 w-4 mr-2" />
                      )}
                      Submit for Review
                    </Button>
                  )}
                  {selectedBatch.status === 'approved' && selectedBatch.payment_status !== 'completed' && (
                    <Button 
                      onClick={() => payForBatch(selectedBatch)}
                      disabled={payingBatchId === selectedBatch.id}
                      className="bg-green-600 hover:bg-green-700"
                      data-testid="pay-batch-btn"
                    >
                      {payingBatchId === selectedBatch.id ? (
                        <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                      ) : (
                        <CheckCircle className="h-4 w-4 mr-2" />
                      )}
                      Pay RM {calculateBatchFees(selectedBatch).total.toFixed(2)}
                    </Button>
                  )}
                </div>
              </div>
            )}
          </div>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default StudentBatches;
