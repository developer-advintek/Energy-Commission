import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Badge } from '../../components/ui/badge';
import { Button } from '../../components/ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../../components/ui/dialog';
import { Textarea } from '../../components/ui/textarea';
import { Label } from '../../components/ui/label';
import { Input } from '../../components/ui/input';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { 
  Calendar, MapPin, Clock, FileText, Loader2, CheckCircle, 
  Download, AlertTriangle, RefreshCw, Upload, X
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const BookingsPage = () => {
  const { api } = useAuth();
  const [bookings, setBookings] = useState([]);
  const [rescheduleRequests, setRescheduleRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState(null);
  const [activeTab, setActiveTab] = useState('bookings');
  
  // Reschedule modal state
  const [rescheduleModal, setRescheduleModal] = useState(false);
  const [selectedBooking, setSelectedBooking] = useState(null);
  const [rescheduleReason, setRescheduleReason] = useState('');
  const [supportingDoc, setSupportingDoc] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [bookingsRes, requestsRes] = await Promise.all([
        api.get('/candidate/bookings'),
        api.get('/candidate/reschedule-requests')
      ]);
      setBookings(bookingsRes.data.bookings || []);
      setRescheduleRequests(requestsRes.data.requests || []);
    } catch (error) {
      console.error('Failed to fetch data:', error);
      toast.error('Failed to load bookings');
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
      confirmed: { class: 'bg-green-100 text-green-700', label: 'Confirmed' },
      completed: { class: 'bg-blue-100 text-blue-700', label: 'Completed' },
      cancelled: { class: 'bg-red-100 text-red-700', label: 'Cancelled' },
      rescheduled: { class: 'bg-yellow-100 text-yellow-700', label: 'Rescheduled' }
    };
    const c = config[status] || { class: 'bg-neutral-100 text-neutral-600', label: status };
    return <Badge className={c.class}>{c.label}</Badge>;
  };

  const getRescheduleStatusBadge = (status) => {
    const config = {
      pending: { class: 'bg-yellow-100 text-yellow-700', label: 'Pending Review' },
      approved: { class: 'bg-green-100 text-green-700', label: 'Approved' },
      rejected: { class: 'bg-red-100 text-red-700', label: 'Rejected' }
    };
    const c = config[status] || { class: 'bg-neutral-100 text-neutral-600', label: status };
    return <Badge className={c.class}>{c.label}</Badge>;
  };

  const getApplicationStatusBadge = (status) => {
    if (status === 'passed' || status === 'eligible_for_interview') {
      return (
        <Badge className="bg-green-100 text-green-700">
          <CheckCircle className="h-3 w-3 mr-1" />
          Exam Passed
        </Badge>
      );
    }
    if (status === 'failed') {
      return <Badge className="bg-red-100 text-red-700">Exam Failed</Badge>;
    }
    return null;
  };

  const handleDownloadHallTicket = async (booking) => {
    setDownloadingId(booking.id);
    try {
      const response = await api.get(`/candidate/bookings/${booking.id}/hall-ticket`, {
        responseType: 'blob'
      });
      
      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `hall_ticket_${booking.docket_number}.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      
      toast.success('Hall ticket downloaded');
    } catch (error) {
      toast.error('Failed to download hall ticket');
    } finally {
      setDownloadingId(null);
    }
  };

  const openRescheduleModal = (booking) => {
    setSelectedBooking(booking);
    setRescheduleReason('');
    setSupportingDoc(null);
    setRescheduleModal(true);
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      if (file.size > 5 * 1024 * 1024) {
        toast.error('File size must be less than 5MB');
        return;
      }
      setSupportingDoc(file);
    }
  };

  const handleSubmitReschedule = async () => {
    if (!rescheduleReason.trim()) {
      toast.error('Please provide a reason for rescheduling');
      return;
    }

    setSubmitting(true);
    try {
      let documentUrl = null;
      
      // Upload supporting document if provided
      if (supportingDoc) {
        const formData = new FormData();
        formData.append('file', supportingDoc);
        const uploadRes = await api.post('/documents/upload', formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });
        documentUrl = uploadRes.data.url || uploadRes.data.file_url;
      }

      await api.post('/candidate/reschedule-requests', {
        booking_id: selectedBooking.id,
        booking_type: 'exam',
        reason: rescheduleReason,
        document_url: documentUrl
      });

      toast.success('Reschedule request submitted successfully');
      setRescheduleModal(false);
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit reschedule request');
    } finally {
      setSubmitting(false);
    }
  };

  // Check if booking has a pending reschedule request
  const hasPendingRequest = (bookingId) => {
    return rescheduleRequests.some(r => r.booking_id === bookingId && r.status === 'pending');
  };

  // Stats
  const confirmedBookings = bookings.filter(b => b.status === 'confirmed');
  const completedBookings = bookings.filter(b => b.status === 'completed');
  const passedExams = bookings.filter(b => 
    b.application_status === 'passed' || b.application_status === 'eligible_for_interview'
  );
  const pendingRequests = rescheduleRequests.filter(r => r.status === 'pending');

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
      <div className="space-y-6" data-testid="bookings-page">
        {/* Header */}
        <div>
          <h1 className="heading-section">My Written Exam Bookings</h1>
          <p className="text-neutral-600 mt-1">
            View your confirmed written exam sessions. For interviews, check the My Interviews page.
          </p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <Calendar className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{bookings.length}</p>
                  <p className="text-sm text-neutral-500">Total</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <FileText className="h-5 w-5 text-blue-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{confirmedBookings.length}</p>
                  <p className="text-sm text-neutral-500">Upcoming</p>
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
                  <p className="text-2xl font-heading font-bold">{passedExams.length}</p>
                  <p className="text-sm text-neutral-500">Passed</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-neutral-100 rounded-lg flex items-center justify-center">
                  <Clock className="h-5 w-5 text-neutral-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{completedBookings.length}</p>
                  <p className="text-sm text-neutral-500">Completed</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                  <RefreshCw className="h-5 w-5 text-yellow-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{pendingRequests.length}</p>
                  <p className="text-sm text-neutral-500">Reschedule Pending</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Info Alert */}
        {passedExams.length > 0 && (
          <Card className="border-green-200 bg-green-50">
            <CardContent className="p-4">
              <div className="flex items-start gap-3">
                <CheckCircle className="h-5 w-5 text-green-600 mt-0.5" />
                <div>
                  <h4 className="font-medium text-green-900">Passed Exams</h4>
                  <p className="text-sm text-green-700 mt-1">
                    You have passed {passedExams.length} written exam(s). ST Staff will contact you to schedule your interview.
                    Check the <a href="/candidate/interviews" className="font-medium underline">My Interviews</a> page for your assigned interview schedule.
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList>
            <TabsTrigger value="bookings">Exam Bookings ({bookings.length})</TabsTrigger>
            <TabsTrigger value="reschedule">
              Reschedule Requests ({rescheduleRequests.length})
              {pendingRequests.length > 0 && (
                <Badge className="ml-2 bg-yellow-100 text-yellow-700">{pendingRequests.length}</Badge>
              )}
            </TabsTrigger>
          </TabsList>

          {/* Bookings Tab */}
          <TabsContent value="bookings" className="mt-4">
            <Card>
              <CardHeader>
                <CardTitle>Written Exam Bookings</CardTitle>
                <CardDescription>Your confirmed written exam sessions</CardDescription>
              </CardHeader>
              <CardContent>
                {bookings.length === 0 ? (
                  <div className="text-center py-12">
                    <Calendar className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                    <h3 className="font-heading font-semibold text-lg mb-2">No Exam Bookings Yet</h3>
                    <p className="text-neutral-500 mb-4">
                      Your confirmed written exam bookings will appear here once you complete an application.
                    </p>
                    <Button 
                      variant="outline" 
                      onClick={() => window.location.href = '/candidate/applications'}
                    >
                      View My Applications
                    </Button>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {bookings.map((booking) => (
                      <Card key={booking.id} className="overflow-hidden" data-testid={`booking-card-${booking.id}`}>
                        <div className="flex flex-col md:flex-row">
                          {/* Type Visual - Written Exam Only */}
                          <div className="md:w-32 p-4 flex items-center justify-center bg-gradient-to-br from-primary-500 to-primary-600">
                            <div className="text-center text-white">
                              <FileText className="h-8 w-8 mx-auto mb-1" />
                              <p className="text-xs font-medium">Written Exam</p>
                            </div>
                          </div>

                          {/* Booking Details */}
                          <div className="flex-1 p-4">
                            <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
                              <div className="flex-1">
                                <div className="flex items-center gap-2 mb-2">
                                  <h3 className="font-semibold">{booking.exam_type_name}</h3>
                                  {getStatusBadge(booking.status)}
                                </div>
                                
                                <div className="flex flex-wrap items-center gap-4 text-sm text-neutral-500">
                                  <span className="flex items-center gap-1">
                                    <Calendar className="h-4 w-4" />
                                    {formatDate(booking.session_date)}
                                  </span>
                                  <span className="flex items-center gap-1">
                                    <Clock className="h-4 w-4" />
                                    {booking.start_time} - {booking.end_time}
                                  </span>
                                  <span className="flex items-center gap-1">
                                    <MapPin className="h-4 w-4" />
                                    {booking.venue}
                                  </span>
                                </div>

                                {booking.docket_number && (
                                  <p className="text-sm text-neutral-600 mt-2">
                                    Docket: <span className="font-mono font-medium">{booking.docket_number}</span>
                                  </p>
                                )}

                                {hasPendingRequest(booking.id) && (
                                  <Badge className="mt-2 bg-yellow-100 text-yellow-700">
                                    <RefreshCw className="h-3 w-3 mr-1" />
                                    Reschedule Request Pending
                                  </Badge>
                                )}
                              </div>

                              {/* Status and Actions */}
                              <div className="flex flex-col items-end gap-2">
                                {getApplicationStatusBadge(booking.application_status)}
                                
                                <div className="flex gap-2">
                                  {booking.status === 'confirmed' && (
                                    <>
                                      <Button
                                        size="sm"
                                        variant="outline"
                                        onClick={() => handleDownloadHallTicket(booking)}
                                        disabled={downloadingId === booking.id}
                                        data-testid={`download-hall-ticket-${booking.id}`}
                                      >
                                        {downloadingId === booking.id ? (
                                          <Loader2 className="h-4 w-4 animate-spin mr-1" />
                                        ) : (
                                          <Download className="h-4 w-4 mr-1" />
                                        )}
                                        Hall Ticket
                                      </Button>
                                      {/* RULE: No reschedule for PASSED exams */}
                                      {!hasPendingRequest(booking.id) && 
                                       booking.application_status !== 'passed' && 
                                       booking.application_status !== 'eligible_for_interview' && (
                                        <Button
                                          size="sm"
                                          variant="outline"
                                          onClick={() => openRescheduleModal(booking)}
                                          data-testid={`reschedule-btn-${booking.id}`}
                                        >
                                          <RefreshCw className="h-4 w-4 mr-1" />
                                          Reschedule
                                        </Button>
                                      )}
                                    </>
                                  )}
                                </div>
                              </div>
                            </div>
                          </div>
                        </div>
                      </Card>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Reschedule Requests Tab */}
          <TabsContent value="reschedule" className="mt-4">
            <Card>
              <CardHeader>
                <CardTitle>Reschedule Requests</CardTitle>
                <CardDescription>Track the status of your reschedule requests</CardDescription>
              </CardHeader>
              <CardContent>
                {rescheduleRequests.length === 0 ? (
                  <div className="text-center py-12">
                    <RefreshCw className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                    <h3 className="font-heading font-semibold text-lg mb-2">No Reschedule Requests</h3>
                    <p className="text-neutral-500">
                      You have not submitted any reschedule requests yet.
                    </p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {rescheduleRequests.map((request) => (
                      <Card key={request.id} className="p-4" data-testid={`reschedule-request-${request.id}`}>
                        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
                          <div className="flex-1">
                            <div className="flex items-center gap-2 mb-2">
                              <h3 className="font-semibold capitalize">{request.booking_type} Exam Reschedule</h3>
                              {getRescheduleStatusBadge(request.status)}
                            </div>
                            <p className="text-sm text-neutral-600 mb-2">
                              <strong>Reason:</strong> {request.reason}
                            </p>
                            <p className="text-xs text-neutral-500">
                              Submitted: {formatDate(request.created_at)}
                            </p>
                            {request.reviewed_at && (
                              <p className="text-xs text-neutral-500">
                                Reviewed: {formatDate(request.reviewed_at)}
                              </p>
                            )}
                            {request.review_notes && (
                              <p className="text-sm text-neutral-600 mt-2">
                                <strong>Staff Notes:</strong> {request.review_notes}
                              </p>
                            )}
                          </div>
                          {request.document_url && (
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => window.open(request.document_url, '_blank')}
                            >
                              <FileText className="h-4 w-4 mr-1" />
                              View Document
                            </Button>
                          )}
                        </div>
                        
                        {request.status === 'approved' && (
                          <div className="mt-4 p-3 bg-green-50 rounded-lg border border-green-200">
                            <div className="flex items-start justify-between gap-4">
                              <div>
                                <p className="text-sm text-green-700 font-medium">
                                  <CheckCircle className="h-4 w-4 inline mr-1" />
                                  Reschedule Approved
                                </p>
                                <p className="text-sm text-green-600 mt-1">
                                  Your original booking has been cancelled. Please select and book a new exam session.
                                </p>
                              </div>
                              <Button
                                size="sm"
                                onClick={() => window.location.href = '/candidate/applications'}
                                data-testid={`book-new-session-${request.id}`}
                              >
                                <Calendar className="h-4 w-4 mr-1" />
                                Book New Session
                              </Button>
                            </div>
                          </div>
                        )}
                        
                        {request.status === 'rejected' && (
                          <div className="mt-4 p-3 bg-red-50 rounded-lg border border-red-200">
                            <p className="text-sm text-red-700">
                              <X className="h-4 w-4 inline mr-1" />
                              Your reschedule request was not approved. Please attend your originally scheduled exam.
                            </p>
                          </div>
                        )}
                      </Card>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>

      {/* Reschedule Request Modal */}
      <Dialog open={rescheduleModal} onOpenChange={setRescheduleModal}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Request Exam Reschedule</DialogTitle>
            <DialogDescription>
              Submit a request to reschedule your exam. Staff will review your request.
            </DialogDescription>
          </DialogHeader>
          
          {selectedBooking && (
            <div className="space-y-4 py-4">
              <div className="p-3 bg-neutral-50 rounded-lg">
                <p className="font-medium">{selectedBooking.exam_type_name}</p>
                <p className="text-sm text-neutral-500">
                  {formatDate(selectedBooking.session_date)} at {selectedBooking.start_time}
                </p>
                <p className="text-sm text-neutral-500">{selectedBooking.venue}</p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="reason">Reason for Reschedule *</Label>
                <Textarea
                  id="reason"
                  placeholder="Please explain why you need to reschedule your exam..."
                  value={rescheduleReason}
                  onChange={(e) => setRescheduleReason(e.target.value)}
                  rows={4}
                  data-testid="reschedule-reason-input"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="document">Supporting Document (Optional)</Label>
                <div className="flex items-center gap-2">
                  <Input
                    id="document"
                    type="file"
                    accept=".pdf,.jpg,.jpeg,.png"
                    onChange={handleFileChange}
                    className="flex-1"
                    data-testid="reschedule-document-input"
                  />
                </div>
                {supportingDoc && (
                  <div className="flex items-center gap-2 text-sm text-neutral-600">
                    <FileText className="h-4 w-4" />
                    <span>{supportingDoc.name}</span>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setSupportingDoc(null)}
                    >
                      <X className="h-4 w-4" />
                    </Button>
                  </div>
                )}
                <p className="text-xs text-neutral-500">
                  Upload medical certificate or other supporting documents (PDF, JPG, PNG - max 5MB)
                </p>
              </div>

              <div className="p-3 bg-yellow-50 rounded-lg border border-yellow-200">
                <p className="text-sm text-yellow-700">
                  <AlertTriangle className="h-4 w-4 inline mr-1" />
                  Reschedule requests are subject to approval by ST Energy Commission staff. 
                  Please provide valid reasons and supporting documents if applicable.
                </p>
              </div>
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setRescheduleModal(false)} disabled={submitting}>
              Cancel
            </Button>
            <Button 
              onClick={handleSubmitReschedule} 
              disabled={submitting || !rescheduleReason.trim()}
              data-testid="submit-reschedule-btn"
            >
              {submitting ? (
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
              ) : (
                <RefreshCw className="h-4 w-4 mr-2" />
              )}
              Submit Request
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default BookingsPage;
