import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Badge } from '../../components/ui/badge';
import { Button } from '../../components/ui/button';
import { 
  Calendar, MapPin, Clock, FileText, Loader2, CheckCircle, 
  Download, AlertTriangle
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const BookingsPage = () => {
  const { api } = useAuth();
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState(null);

  useEffect(() => {
    const fetchBookings = async () => {
      try {
        const response = await api.get('/candidate/bookings');
        // P0 Fix: Backend now only returns exam bookings
        setBookings(response.data.bookings || []);
      } catch (error) {
        console.error('Failed to fetch bookings:', error);
        toast.error('Failed to load bookings');
      } finally {
        setLoading(false);
      }
    };
    fetchBookings();
  }, [api]);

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
      cancelled: { class: 'bg-red-100 text-red-700', label: 'Cancelled' }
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

  // Stats - only exam bookings now
  const confirmedBookings = bookings.filter(b => b.status === 'confirmed');
  const completedBookings = bookings.filter(b => b.status === 'completed');
  const passedExams = bookings.filter(b => 
    b.application_status === 'passed' || b.application_status === 'eligible_for_interview'
  );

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
            View your confirmed written exam sessions. For interviews, check the "My Interviews" page.
          </p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <Calendar className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{bookings.length}</p>
                  <p className="text-sm text-neutral-500">Total Bookings</p>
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

        {/* Bookings List */}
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
                          </div>

                          {/* Status and Actions */}
                          <div className="flex flex-col items-end gap-2">
                            {getApplicationStatusBadge(booking.application_status)}
                            
                            {booking.status === 'confirmed' && (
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
                            )}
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
      </div>
    </DashboardLayout>
  );
};

export default BookingsPage;
