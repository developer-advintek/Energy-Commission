import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { Calendar } from '../../components/ui/calendar';
import { 
  ArrowLeft, Calendar as CalendarIcon, Clock, MapPin, Users,
  CheckCircle, AlertCircle, Loader2, FileText
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO, isSameDay } from 'date-fns';

const ExamBooking = () => {
  const { id: applicationId } = useParams();
  const { api } = useAuth();
  const navigate = useNavigate();
  
  const [application, setApplication] = useState(null);
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [booking, setBooking] = useState(false);
  const [selectedDate, setSelectedDate] = useState(null);
  const [selectedSession, setSelectedSession] = useState(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        // Get application details
        const appRes = await api.get(`/candidate/applications/${applicationId}`);
        setApplication(appRes.data);
        
        // Check if already booked
        if (appRes.data.booking) {
          toast.info('This application already has a booking');
          navigate(`/candidate/applications/${applicationId}`);
          return;
        }
        
        // Check if payment completed
        if (appRes.data.payment_status !== 'completed') {
          toast.error('Payment must be completed before booking');
          navigate(`/candidate/applications/${applicationId}`);
          return;
        }
        
        // Get available sessions for this exam type
        const sessionsRes = await api.get('/exam-sessions', {
          params: {
            exam_type_id: appRes.data.exam_type_id,
            status: 'open'
          }
        });
        setSessions(sessionsRes.data.sessions || []);
      } catch (error) {
        console.error('Failed to fetch data:', error);
        toast.error('Failed to load booking data');
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [api, applicationId, navigate]);

  const handleBookSession = async () => {
    if (!selectedSession) {
      toast.error('Please select a session');
      return;
    }
    
    setBooking(true);
    try {
      const response = await api.post(`/candidate/applications/${applicationId}/book`, {
        session_id: selectedSession.id
      });
      
      toast.success(`Exam booked successfully! Docket: ${response.data.docket_number}`);
      navigate(`/candidate/applications/${applicationId}`);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to book session');
    } finally {
      setBooking(false);
    }
  };

  // Get dates that have available sessions
  const availableDates = sessions.map(s => parseISO(s.session_date));
  
  // Filter sessions for selected date
  const sessionsForDate = selectedDate 
    ? sessions.filter(s => isSameDay(parseISO(s.session_date), selectedDate))
    : [];

  if (loading) {
    return (
      <DashboardLayout>
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-900"></div>
        </div>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout>
      <div className="max-w-4xl mx-auto space-y-6" data-testid="exam-booking-page">
        {/* Header */}
        <div>
          <Link to={`/candidate/applications/${applicationId}`} className="inline-flex items-center gap-2 text-neutral-600 hover:text-neutral-900 mb-2">
            <ArrowLeft size={16} />
            Back to Application
          </Link>
          <h1 className="heading-section">Book Exam Session</h1>
          <p className="text-neutral-600 mt-1">
            Select a date and time slot for your examination
          </p>
        </div>

        {/* Application Info */}
        <Card className="dashboard-card bg-primary-50 border-primary-200">
          <CardContent className="p-4">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center">
                <FileText className="h-6 w-6 text-primary-900" />
              </div>
              <div>
                <p className="font-semibold">{application?.exam_type?.name}</p>
                <p className="text-sm text-neutral-600">{application?.application_number}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        {sessions.length === 0 ? (
          <Alert>
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>
              No exam sessions are currently available for this exam type. Please check back later or contact the administrator.
            </AlertDescription>
          </Alert>
        ) : (
          <div className="grid lg:grid-cols-2 gap-6">
            {/* Calendar */}
            <Card className="dashboard-card">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <CalendarIcon className="h-5 w-5" />
                  Select Date
                </CardTitle>
                <CardDescription>
                  Dates with available sessions are highlighted
                </CardDescription>
              </CardHeader>
              <CardContent>
                <Calendar
                  mode="single"
                  selected={selectedDate}
                  onSelect={(date) => {
                    setSelectedDate(date);
                    setSelectedSession(null);
                  }}
                  disabled={(date) => {
                    // Disable dates without sessions and past dates
                    const now = new Date();
                    now.setHours(0, 0, 0, 0);
                    if (date < now) return true;
                    return !availableDates.some(d => isSameDay(d, date));
                  }}
                  modifiers={{
                    available: availableDates
                  }}
                  modifiersStyles={{
                    available: { 
                      backgroundColor: '#e0f2fe',
                      fontWeight: 'bold'
                    }
                  }}
                  className="rounded-md border"
                />
              </CardContent>
            </Card>

            {/* Available Sessions */}
            <Card className="dashboard-card">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Clock className="h-5 w-5" />
                  Available Sessions
                </CardTitle>
                <CardDescription>
                  {selectedDate 
                    ? `Sessions for ${format(selectedDate, 'EEEE, MMMM d, yyyy')}`
                    : 'Select a date to see available sessions'
                  }
                </CardDescription>
              </CardHeader>
              <CardContent>
                {!selectedDate ? (
                  <div className="text-center py-8 text-neutral-500">
                    <CalendarIcon className="h-12 w-12 mx-auto mb-3 text-neutral-300" />
                    <p>Select a date from the calendar</p>
                  </div>
                ) : sessionsForDate.length === 0 ? (
                  <div className="text-center py-8 text-neutral-500">
                    <AlertCircle className="h-12 w-12 mx-auto mb-3 text-neutral-300" />
                    <p>No sessions available for this date</p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {sessionsForDate.map((session) => {
                      const availableSeats = session.capacity - (session.booked_count || 0);
                      const isSelected = selectedSession?.id === session.id;
                      
                      return (
                        <div
                          key={session.id}
                          onClick={() => availableSeats > 0 && setSelectedSession(session)}
                          className={`
                            p-4 border rounded-lg cursor-pointer transition-all
                            ${isSelected 
                              ? 'border-primary-900 bg-primary-50 ring-2 ring-primary-200' 
                              : availableSeats > 0 
                                ? 'border-neutral-200 hover:border-neutral-300' 
                                : 'border-neutral-100 bg-neutral-50 opacity-60 cursor-not-allowed'
                            }
                          `}
                          data-testid={`session-${session.id}`}
                        >
                          <div className="flex justify-between items-start">
                            <div>
                              <div className="flex items-center gap-2 mb-2">
                                <Clock className="h-4 w-4 text-primary-900" />
                                <span className="font-semibold">
                                  {session.start_time} - {session.end_time}
                                </span>
                                {isSelected && (
                                  <Badge className="bg-primary-100 text-primary-700">Selected</Badge>
                                )}
                              </div>
                              <div className="flex items-center gap-2 text-sm text-neutral-600">
                                <MapPin className="h-4 w-4" />
                                <span>{session.venue}</span>
                              </div>
                            </div>
                            <div className="text-right">
                              <div className="flex items-center gap-1 text-sm">
                                <Users className="h-4 w-4" />
                                <span className={availableSeats <= 5 ? 'text-red-600 font-semibold' : ''}>
                                  {availableSeats} / {session.capacity}
                                </span>
                              </div>
                              <p className="text-xs text-neutral-500">seats available</p>
                            </div>
                          </div>
                          {availableSeats === 0 && (
                            <Badge className="mt-2 bg-red-100 text-red-700">Full</Badge>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        )}

        {/* Booking Confirmation */}
        {selectedSession && (
          <Card className="dashboard-card border-green-200 bg-green-50">
            <CardContent className="p-6">
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                <div>
                  <p className="font-semibold text-green-800 mb-2">Ready to Book</p>
                  <div className="flex flex-wrap items-center gap-4 text-sm text-green-700">
                    <span className="flex items-center gap-1">
                      <CalendarIcon className="h-4 w-4" />
                      {format(selectedDate, 'MMMM d, yyyy')}
                    </span>
                    <span className="flex items-center gap-1">
                      <Clock className="h-4 w-4" />
                      {selectedSession.start_time} - {selectedSession.end_time}
                    </span>
                    <span className="flex items-center gap-1">
                      <MapPin className="h-4 w-4" />
                      {selectedSession.venue}
                    </span>
                  </div>
                </div>
                <Button
                  onClick={handleBookSession}
                  disabled={booking}
                  className="bg-green-600 hover:bg-green-700"
                  data-testid="confirm-booking-btn"
                >
                  {booking ? (
                    <><Loader2 className="h-4 w-4 animate-spin mr-2" /> Booking...</>
                  ) : (
                    <><CheckCircle className="h-4 w-4 mr-2" /> Confirm Booking</>
                  )}
                </Button>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </DashboardLayout>
  );
};

export default ExamBooking;
