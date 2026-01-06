import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Badge } from '../../components/ui/badge';
import { 
  Calendar, MapPin, Clock, FileText, Users, Loader2, CheckCircle, XCircle
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const BookingsPage = () => {
  const { api } = useAuth();
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchBookings = async () => {
      try {
        const response = await api.get('/candidate/bookings');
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
      confirmed: { class: 'bg-green-100 text-green-700', label: 'Booked' },
      completed: { class: 'bg-blue-100 text-blue-700', label: 'Completed' },
      evaluated: { class: 'bg-blue-100 text-blue-700', label: 'Evaluated' },
      cancelled: { class: 'bg-red-100 text-red-700', label: 'Cancelled' }
    };
    const c = config[status] || { class: 'bg-neutral-100 text-neutral-600', label: status };
    return <Badge className={c.class}>{c.label}</Badge>;
  };

  const getTypeBadge = (type) => {
    if (type === 'exam') {
      return <Badge className="bg-primary-100 text-primary-700">Written Exam</Badge>;
    }
    return <Badge className="bg-purple-100 text-purple-700">Interview</Badge>;
  };

  // Stats
  const examBookings = bookings.filter(b => b.type === 'exam');
  const interviewBookings = bookings.filter(b => b.type === 'interview');
  const upcomingBookings = bookings.filter(b => b.status === 'confirmed');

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
          <h1 className="heading-section">My Bookings</h1>
          <p className="text-neutral-600 mt-1">View all your confirmed exam and interview bookings</p>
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
                  <p className="text-2xl font-heading font-bold">{examBookings.length}</p>
                  <p className="text-sm text-neutral-500">Exam Bookings</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center">
                  <Users className="h-5 w-5 text-purple-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{interviewBookings.length}</p>
                  <p className="text-sm text-neutral-500">Interview Bookings</p>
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
                  <p className="text-2xl font-heading font-bold">{upcomingBookings.length}</p>
                  <p className="text-sm text-neutral-500">Upcoming</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Bookings List */}
        <Card>
          <CardHeader>
            <CardTitle>All Bookings</CardTitle>
            <CardDescription>Your confirmed exam and interview sessions</CardDescription>
          </CardHeader>
          <CardContent>
            {bookings.length === 0 ? (
              <div className="text-center py-12">
                <Calendar className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                <h3 className="font-heading font-semibold text-lg mb-2">No Bookings Yet</h3>
                <p className="text-neutral-500">
                  Your confirmed exam and interview bookings will appear here.
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {bookings.map((booking) => (
                  <Card key={booking.id} className="overflow-hidden" data-testid={`booking-card-${booking.id}`}>
                    <div className="flex flex-col md:flex-row">
                      {/* Type Visual */}
                      <div className={`md:w-32 p-4 flex items-center justify-center ${
                        booking.type === 'exam' 
                          ? 'bg-gradient-to-br from-primary-500 to-primary-600'
                          : 'bg-gradient-to-br from-purple-500 to-purple-600'
                      }`}>
                        <div className="text-center text-white">
                          {booking.type === 'exam' ? (
                            <FileText className="h-8 w-8 mx-auto mb-1" />
                          ) : (
                            <Users className="h-8 w-8 mx-auto mb-1" />
                          )}
                          <p className="text-xs font-medium">{booking.type_label}</p>
                        </div>
                      </div>

                      {/* Booking Details */}
                      <div className="flex-1 p-4">
                        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
                          <div>
                            <div className="flex items-center gap-2 mb-2">
                              <h3 className="font-semibold">{booking.exam_type_name}</h3>
                              {getTypeBadge(booking.type)}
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

                          {/* Status indicator */}
                          <div className="text-right">
                            {booking.application_status === 'passed' && booking.type === 'exam' && (
                              <Badge className="bg-green-100 text-green-700">
                                <CheckCircle className="h-3 w-3 mr-1" />
                                Exam Passed
                              </Badge>
                            )}
                            {booking.interview_result?.final_outcome === 'pass' && (
                              <Badge className="bg-green-100 text-green-700">
                                <CheckCircle className="h-3 w-3 mr-1" />
                                Interview Passed
                              </Badge>
                            )}
                            {booking.interview_result?.final_outcome === 'fail' && (
                              <Badge className="bg-red-100 text-red-700">
                                <XCircle className="h-3 w-3 mr-1" />
                                Interview Failed
                              </Badge>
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
