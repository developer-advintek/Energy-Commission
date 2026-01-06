import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../../components/ui/dialog';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  Calendar, MapPin, Clock, Users, CheckCircle, XCircle, 
  Loader2, Award, AlertTriangle, BookOpen
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const CandidateInterviews = () => {
  const { api } = useAuth();
  const [eligibleInterviews, setEligibleInterviews] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  
  // Booking dialog
  const [bookingDialog, setBookingDialog] = useState(false);
  const [selectedEligible, setSelectedEligible] = useState(null);
  const [availableSessions, setAvailableSessions] = useState([]);
  const [selectedSession, setSelectedSession] = useState('');
  const [bookingLoading, setBookingLoading] = useState(false);
  const [sessionsLoading, setSessionsLoading] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [eligibilityRes, bookingsRes] = await Promise.all([
        api.get('/candidate/interview-eligibility'),
        api.get('/candidate/interview-bookings')
      ]);
      setEligibleInterviews(eligibilityRes.data.eligible_interviews || []);
      setBookings(bookingsRes.data.bookings || []);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const openBookingDialog = async (eligible) => {
    setSelectedEligible(eligible);
    setSelectedSession('');
    setBookingDialog(true);
    setSessionsLoading(true);
    
    try {
      const response = await api.get(`/candidate/interview-sessions?exam_type_id=${eligible.exam_type_id}`);
      setAvailableSessions(response.data.sessions || []);
    } catch (error) {
      toast.error('Failed to load available sessions');
    } finally {
      setSessionsLoading(false);
    }
  };

  const handleBookInterview = async () => {
    if (!selectedEligible || !selectedSession) {
      toast.error('Please select a session');
      return;
    }
    
    setBookingLoading(true);
    try {
      await api.post('/candidate/interview-bookings', {
        interview_app_id: selectedEligible.interview_app_id,
        interview_session_id: selectedSession
      });
      toast.success('Interview booked successfully');
      setBookingDialog(false);
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to book interview');
    } finally {
      setBookingLoading(false);
    }
  };

  const getResultBadge = (result) => {
    if (!result) return null;
    if (result.final_outcome === 'pass') {
      return (
        <Badge className="bg-green-100 text-green-700">
          <CheckCircle className="h-3 w-3 mr-1" />
          PASS - {result.average_score}%
        </Badge>
      );
    }
    return (
      <Badge className="bg-red-100 text-red-700">
        <XCircle className="h-3 w-3 mr-1" />
        FAIL - {result.average_score}%
      </Badge>
    );
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return 'N/A';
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

  const passedInterviews = bookings.filter(b => b.result?.final_outcome === 'pass').length;

  return (
    <DashboardLayout>
      <div className="space-y-6" data-testid="candidate-interviews">
        {/* Header */}
        <div>
          <h1 className="heading-section">My Interviews</h1>
          <p className="text-neutral-600 mt-1">Book and track your interview sessions</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                  <BookOpen className="h-5 w-5 text-yellow-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{eligibleInterviews.length}</p>
                  <p className="text-sm text-neutral-500">Eligible</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <Calendar className="h-5 w-5 text-blue-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{bookings.length}</p>
                  <p className="text-sm text-neutral-500">Booked</p>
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
                  <p className="text-2xl font-heading font-bold text-green-600">{passedInterviews}</p>
                  <p className="text-sm text-neutral-500">Passed</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-purple-100 rounded-lg flex items-center justify-center">
                  <Award className="h-5 w-5 text-purple-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{passedInterviews}</p>
                  <p className="text-sm text-neutral-500">Cert. Eligible</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Eligible Interviews */}
        {eligibleInterviews.length > 0 && (
          <Card className="border-yellow-200 bg-yellow-50">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-yellow-800">
                <AlertTriangle className="h-5 w-5" />
                Pending Interview Bookings
              </CardTitle>
              <CardDescription className="text-yellow-700">
                You have passed the written exam. Book your interview to complete certification.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {eligibleInterviews.map((eligible) => (
                  <div 
                    key={eligible.interview_app_id}
                    className="flex items-center justify-between p-4 bg-white rounded-lg border"
                  >
                    <div>
                      <p className="font-medium">{eligible.exam_type_name}</p>
                      <p className="text-sm text-neutral-500">
                        Written Exam Score: <span className="text-green-600 font-medium">{eligible.written_score}%</span>
                      </p>
                    </div>
                    <Button onClick={() => openBookingDialog(eligible)} data-testid={`book-interview-${eligible.interview_app_id}`}>
                      <Calendar className="h-4 w-4 mr-2" />
                      Book Interview
                    </Button>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Booked Interviews */}
        <Card>
          <CardHeader>
            <CardTitle>Interview Bookings</CardTitle>
            <CardDescription>Your scheduled and completed interviews</CardDescription>
          </CardHeader>
          <CardContent>
            {bookings.length === 0 ? (
              <div className="text-center py-8">
                <Calendar className="h-12 w-12 text-neutral-300 mx-auto mb-4" />
                <p className="text-neutral-500">No interview bookings yet</p>
                {eligibleInterviews.length > 0 && (
                  <p className="text-sm text-neutral-400 mt-2">
                    You have {eligibleInterviews.length} eligible interview(s) to book
                  </p>
                )}
              </div>
            ) : (
              <div className="space-y-4">
                {bookings.map((booking) => (
                  <Card key={booking.id} className="overflow-hidden">
                    <div className="flex flex-col md:flex-row">
                      {/* Date Visual */}
                      <div className={`md:w-32 p-4 flex items-center justify-center ${
                        booking.result?.final_outcome === 'pass' 
                          ? 'bg-gradient-to-br from-green-500 to-green-600'
                          : booking.result?.final_outcome === 'fail'
                          ? 'bg-gradient-to-br from-red-500 to-red-600'
                          : 'bg-gradient-to-br from-blue-500 to-blue-600'
                      }`}>
                        <div className="text-center text-white">
                          <Calendar className="h-6 w-6 mx-auto mb-1" />
                          <p className="text-sm font-medium">{formatDate(booking.session_date)}</p>
                        </div>
                      </div>

                      {/* Booking Details */}
                      <div className="flex-1 p-4">
                        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
                          <div>
                            <h3 className="font-semibold">{booking.exam_type_name}</h3>
                            <div className="flex flex-wrap items-center gap-3 mt-2 text-sm text-neutral-500">
                              <span className="flex items-center gap-1">
                                <Clock className="h-4 w-4" />
                                {booking.start_time} - {booking.end_time}
                              </span>
                              <span className="flex items-center gap-1">
                                <MapPin className="h-4 w-4" />
                                {booking.venue}
                              </span>
                            </div>
                            <div className="mt-3">
                              <Badge className={
                                booking.status === 'confirmed' ? 'bg-green-100 text-green-700' :
                                booking.status === 'evaluated' ? 'bg-blue-100 text-blue-700' :
                                'bg-neutral-100 text-neutral-600'
                              }>
                                {booking.status?.toUpperCase()}
                              </Badge>
                            </div>
                          </div>

                          {/* Result */}
                          {booking.result && (
                            <div className="text-right">
                              {getResultBadge(booking.result)}
                              {booking.result.final_outcome === 'pass' && booking.result.is_published && (
                                <p className="text-xs text-green-600 mt-2">
                                  You are now eligible for certification!
                                </p>
                              )}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Info Alert */}
        {passedInterviews > 0 && (
          <Alert className="border-green-200 bg-green-50">
            <Award className="h-4 w-4 text-green-600" />
            <AlertDescription className="text-green-700">
              Congratulations! You have passed {passedInterviews} interview(s) and are eligible for certification. 
              Visit the <a href="/candidate/certificates" className="font-medium underline">Certificates page</a> to download your certificate.
            </AlertDescription>
          </Alert>
        )}
      </div>

      {/* Booking Dialog */}
      <Dialog open={bookingDialog} onOpenChange={setBookingDialog}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Book Interview Session</DialogTitle>
            <DialogDescription>
              Select an available session for {selectedEligible?.exam_type_name}
            </DialogDescription>
          </DialogHeader>
          
          <div className="py-4">
            {sessionsLoading ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-6 w-6 animate-spin text-primary-900" />
              </div>
            ) : availableSessions.length === 0 ? (
              <div className="text-center py-8">
                <Calendar className="h-12 w-12 text-neutral-300 mx-auto mb-4" />
                <p className="text-neutral-500">No available sessions at this time</p>
                <p className="text-sm text-neutral-400 mt-2">
                  Please check back later or contact support
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                {availableSessions.map((session) => (
                  <div
                    key={session.id}
                    className={`p-4 border rounded-lg cursor-pointer transition-colors ${
                      selectedSession === session.id
                        ? 'border-primary-500 bg-primary-50'
                        : 'border-neutral-200 hover:border-neutral-300'
                    }`}
                    onClick={() => setSelectedSession(session.id)}
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-medium">{formatDate(session.session_date)}</p>
                        <p className="text-sm text-neutral-500">
                          {session.start_time} - {session.end_time}
                        </p>
                        <p className="text-sm text-neutral-500 flex items-center gap-1 mt-1">
                          <MapPin className="h-3 w-3" />
                          {session.venue}
                        </p>
                      </div>
                      <div className="text-right">
                        <Badge variant="outline">
                          {session.available_slots} slots
                        </Badge>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setBookingDialog(false)}>Cancel</Button>
            <Button 
              onClick={handleBookInterview} 
              disabled={!selectedSession || bookingLoading}
              data-testid="confirm-booking-btn"
            >
              {bookingLoading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
              Confirm Booking
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default CandidateInterviews;
