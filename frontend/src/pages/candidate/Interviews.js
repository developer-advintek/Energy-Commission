import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Badge } from '../../components/ui/badge';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  Calendar, MapPin, Clock, Users, CheckCircle, XCircle, 
  Loader2, Award, AlertTriangle, BookOpen, Bell
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const CandidateInterviews = () => {
  const { api } = useAuth();
  const [eligibleInterviews, setEligibleInterviews] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [eligibilityRes, bookingsRes] = await Promise.all([
        api.get('/candidate/interview-eligibility'),
        api.get('/candidate/interview-bookings')
      ]);
      // FIX #1: Check if interview is completed
      const eligData = eligibilityRes.data;
      setEligibleInterviews(eligData.interview_completed || eligData.interview_assigned ? [] : (eligData.eligible_interviews || []));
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
  const pendingAssignment = eligibleInterviews.length;

  return (
    <DashboardLayout>
      <div className="space-y-6" data-testid="candidate-interviews">
        {/* Header */}
        <div>
          <h1 className="heading-section">My Interviews</h1>
          <p className="text-neutral-600 mt-1">View your assigned interview sessions and results</p>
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
                  <p className="text-2xl font-heading font-bold">{pendingAssignment}</p>
                  <p className="text-sm text-neutral-500">Awaiting Assignment</p>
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
                  <p className="text-sm text-neutral-500">Assigned</p>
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

        {/* P0 FIX: Info about interview assignment process (no self-booking) */}
        {/* FIX #1: Only show if there are pending assignments AND no completed interview */}
        {pendingAssignment > 0 && (
          <Card className="border-yellow-200 bg-yellow-50">
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-2 text-yellow-800 text-lg">
                <Bell className="h-5 w-5" />
                Awaiting Interview Assignment
              </CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-yellow-700 mb-4">
                Congratulations on passing your written exam(s)! You are now eligible for an interview.
                <strong> ST Staff will contact you to assign your interview session.</strong>
              </p>
              <div className="space-y-2">
                {eligibleInterviews.map((eligible) => (
                  <div 
                    key={eligible.result_id || eligible.interview_app_id}
                    className="flex items-center justify-between p-3 bg-white rounded-lg border border-yellow-200"
                    data-testid={`eligible-interview-${eligible.result_id || eligible.interview_app_id}`}
                  >
                    <div>
                      <p className="font-medium">{eligible.exam_type_name}</p>
                      <p className="text-sm text-neutral-500">
                        Written Exam Score: <span className="text-green-600 font-medium">{eligible.written_score?.toFixed(1)}%</span>
                      </p>
                    </div>
                    <Badge className="bg-yellow-100 text-yellow-700">
                      <Clock className="h-3 w-3 mr-1" />
                      Pending Assignment
                    </Badge>
                  </div>
                ))}
              </div>
              <Alert className="mt-4 border-yellow-300 bg-yellow-100">
                <AlertTriangle className="h-4 w-4 text-yellow-600" />
                <AlertDescription className="text-yellow-700 text-sm">
                  Interview slots are managed by ST Energy Commission staff. You will receive a notification 
                  once your interview session has been assigned.
                </AlertDescription>
              </Alert>
            </CardContent>
          </Card>
        )}

        {/* Assigned Interview Bookings */}
        <Card>
          <CardHeader>
            <CardTitle>Assigned Interview Sessions</CardTitle>
            <CardDescription>Your scheduled and completed interview sessions assigned by ST Staff</CardDescription>
          </CardHeader>
          <CardContent>
            {bookings.length === 0 ? (
              <div className="text-center py-8">
                <Calendar className="h-12 w-12 text-neutral-300 mx-auto mb-4" />
                <p className="text-neutral-500">No interview sessions assigned yet</p>
                {pendingAssignment > 0 && (
                  <p className="text-sm text-neutral-400 mt-2">
                    You have {pendingAssignment} exam(s) where you are eligible for interview. 
                    Staff will assign your interview session soon.
                  </p>
                )}
              </div>
            ) : (
              <div className="space-y-4">
                {bookings.map((booking) => (
                  <Card key={booking.id} className="overflow-hidden" data-testid={`interview-booking-${booking.id}`}>
                    <div className="flex flex-col md:flex-row">
                      {/* Date Visual */}
                      <div className={`md:w-32 p-4 flex items-center justify-center ${
                        booking.result?.final_outcome === 'pass' 
                          ? 'bg-gradient-to-br from-green-500 to-green-600'
                          : booking.result?.final_outcome === 'fail'
                          ? 'bg-gradient-to-br from-red-500 to-red-600'
                          : 'bg-gradient-to-br from-purple-500 to-purple-600'
                      }`}>
                        <div className="text-center text-white">
                          <Users className="h-6 w-6 mx-auto mb-1" />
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
                            <div className="mt-3 flex items-center gap-2">
                              <Badge className={
                                booking.status === 'confirmed' ? 'bg-green-100 text-green-700' :
                                booking.status === 'evaluated' ? 'bg-blue-100 text-blue-700' :
                                'bg-neutral-100 text-neutral-600'
                              }>
                                {booking.status?.toUpperCase()}
                              </Badge>
                              <span className="text-xs text-neutral-400">
                                Assigned by ST Staff
                              </span>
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

        {/* Success Alert */}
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
    </DashboardLayout>
  );
};

export default CandidateInterviews;
