import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Textarea } from '../../components/ui/textarea';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../../components/ui/dialog';
import { Slider } from '../../components/ui/slider';
import { 
  Calendar, MapPin, Clock, Users, ClipboardCheck, Award, 
  Loader2, CheckCircle, AlertCircle
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const EVALUATION_CRITERIA = [
  { id: 'technical_knowledge', name: 'Technical Knowledge', maxScore: 10, weight: 30, description: 'Understanding of gas engineering concepts and regulations' },
  { id: 'communication', name: 'Communication Skills', maxScore: 10, weight: 20, description: 'Clarity in explaining concepts and answering questions' },
  { id: 'safety_awareness', name: 'Safety Awareness', maxScore: 10, weight: 30, description: 'Knowledge of safety protocols and hazard prevention' },
  { id: 'overall_impression', name: 'Overall Impression', maxScore: 10, weight: 20, description: 'Professional demeanor and suitability' }
];

const InterviewerDashboard = () => {
  const { api } = useAuth();
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  
  // Evaluation dialog
  const [evalDialog, setEvalDialog] = useState(false);
  const [selectedBooking, setSelectedBooking] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [scores, setScores] = useState({});
  const [comments, setComments] = useState({});
  const [overallComment, setOverallComment] = useState('');

  useEffect(() => {
    const fetchDashboard = async () => {
      try {
        const response = await api.get('/interviewer/dashboard');
        setDashboard(response.data);
      } catch (error) {
        console.error('Failed to fetch dashboard:', error);
        toast.error('Failed to load dashboard');
      } finally {
        setLoading(false);
      }
    };
    fetchDashboard();
  }, [api]);

  const openEvaluationDialog = (booking) => {
    setSelectedBooking(booking);
    // Initialize scores
    const initialScores = {};
    const initialComments = {};
    EVALUATION_CRITERIA.forEach(c => {
      initialScores[c.id] = 5;
      initialComments[c.id] = '';
    });
    setScores(initialScores);
    setComments(initialComments);
    setOverallComment('');
    setEvalDialog(true);
  };

  const handleSubmitEvaluation = async () => {
    if (!selectedBooking) return;
    
    setSubmitting(true);
    try {
      const criteriaScores = EVALUATION_CRITERIA.map(c => ({
        criteria_id: c.id,
        score: scores[c.id],
        comment: comments[c.id] || null
      }));
      
      const response = await api.post(`/interviewer/bookings/${selectedBooking.id}/evaluate`, {
        criteria_scores: criteriaScores,
        overall_comment: overallComment || null
      });
      
      toast.success(`Evaluation submitted: ${response.data.outcome.toUpperCase()} (${response.data.total_score}%)`);
      setEvalDialog(false);
      
      // Refresh dashboard
      const dashResponse = await api.get('/interviewer/dashboard');
      setDashboard(dashResponse.data);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit evaluation');
    } finally {
      setSubmitting(false);
    }
  };

  const calculateTotalScore = () => {
    let totalWeighted = 0;
    let totalWeight = 0;
    EVALUATION_CRITERIA.forEach(c => {
      const weighted = (scores[c.id] / c.maxScore) * c.weight;
      totalWeighted += weighted;
      totalWeight += c.weight;
    });
    return totalWeight > 0 ? ((totalWeighted / totalWeight) * 100).toFixed(1) : 0;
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

  const stats = dashboard?.stats || {};
  const upcomingSessions = dashboard?.upcoming_sessions || [];
  const pendingEvaluations = dashboard?.pending_evaluations || [];

  return (
    <DashboardLayout>
      <div className="space-y-6" data-testid="interviewer-dashboard">
        {/* Header */}
        <div>
          <h1 className="heading-section">Interviewer Dashboard</h1>
          <p className="text-neutral-600 mt-1">
            Welcome back! You have {stats.pending_evaluations || 0} pending evaluations.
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
                  <p className="text-2xl font-heading font-bold">{stats.assigned_sessions || 0}</p>
                  <p className="text-sm text-neutral-500">Assigned Sessions</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <Clock className="h-5 w-5 text-blue-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.upcoming_count || 0}</p>
                  <p className="text-sm text-neutral-500">Upcoming</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                  <AlertCircle className="h-5 w-5 text-yellow-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-yellow-600">{stats.pending_evaluations || 0}</p>
                  <p className="text-sm text-neutral-500">Pending Evals</p>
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
                  <p className="text-2xl font-heading font-bold">{stats.completed_evaluations || 0}</p>
                  <p className="text-sm text-neutral-500">Completed</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="grid lg:grid-cols-2 gap-6">
          {/* Pending Evaluations */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <ClipboardCheck className="h-5 w-5" />
                Pending Evaluations
              </CardTitle>
              <CardDescription>
                Candidates waiting for your evaluation
              </CardDescription>
            </CardHeader>
            <CardContent>
              {pendingEvaluations.length === 0 ? (
                <div className="text-center py-8">
                  <CheckCircle className="h-12 w-12 text-green-300 mx-auto mb-4" />
                  <p className="text-neutral-500">All evaluations complete!</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {pendingEvaluations.map((booking) => (
                    <div 
                      key={booking.id}
                      className="p-4 border rounded-lg hover:border-primary-300 transition-colors"
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="font-medium">{booking.candidate_name}</p>
                          <p className="text-sm text-neutral-500">
                            {booking.session_date} at {booking.session_time}
                          </p>
                        </div>
                        <Button 
                          size="sm" 
                          onClick={() => openEvaluationDialog(booking)}
                          data-testid={`evaluate-btn-${booking.id}`}
                        >
                          <ClipboardCheck className="h-4 w-4 mr-1" />
                          Evaluate
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Upcoming Sessions */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Calendar className="h-5 w-5" />
                Upcoming Sessions
              </CardTitle>
              <CardDescription>
                Your assigned interview sessions
              </CardDescription>
            </CardHeader>
            <CardContent>
              {upcomingSessions.length === 0 ? (
                <div className="text-center py-8">
                  <Calendar className="h-12 w-12 text-neutral-300 mx-auto mb-4" />
                  <p className="text-neutral-500">No upcoming sessions</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {upcomingSessions.map((session) => (
                    <div 
                      key={session.id}
                      className="p-4 border rounded-lg"
                    >
                      <p className="font-medium">{session.exam_type_name}</p>
                      <div className="flex items-center gap-4 mt-2 text-sm text-neutral-500">
                        <span className="flex items-center gap-1">
                          <Calendar className="h-3 w-3" />
                          {formatDate(session.session_date)}
                        </span>
                        <span className="flex items-center gap-1">
                          <Clock className="h-3 w-3" />
                          {session.start_time}
                        </span>
                        <span className="flex items-center gap-1">
                          <MapPin className="h-3 w-3" />
                          {session.venue}
                        </span>
                      </div>
                      <div className="flex items-center gap-2 mt-2">
                        <Badge variant="outline">
                          <Users className="h-3 w-3 mr-1" />
                          {session.booked_count} candidates
                        </Badge>
                        <Badge className={session.status === 'open' ? 'bg-green-100 text-green-700' : 'bg-blue-100 text-blue-700'}>
                          {session.status}
                        </Badge>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Evaluation Dialog */}
      <Dialog open={evalDialog} onOpenChange={setEvalDialog}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Interview Evaluation</DialogTitle>
            <DialogDescription>
              Evaluating: {selectedBooking?.candidate_name}
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-6 py-4">
            {/* Score Preview */}
            <div className="text-center p-4 bg-neutral-50 rounded-lg">
              <p className="text-sm text-neutral-500 mb-1">Calculated Score</p>
              <p className={`text-4xl font-bold ${parseFloat(calculateTotalScore()) >= 60 ? 'text-green-600' : 'text-red-600'}`}>
                {calculateTotalScore()}%
              </p>
              <p className="text-sm mt-1">
                {parseFloat(calculateTotalScore()) >= 60 ? (
                  <span className="text-green-600">PASS (≥60%)</span>
                ) : (
                  <span className="text-red-600">FAIL (&lt;60%)</span>
                )}
              </p>
            </div>

            {/* Criteria Scoring */}
            {EVALUATION_CRITERIA.map((criteria) => (
              <div key={criteria.id} className="space-y-3 p-4 border rounded-lg">
                <div className="flex items-center justify-between">
                  <div>
                    <Label className="text-base font-medium">{criteria.name}</Label>
                    <p className="text-xs text-neutral-500">{criteria.description}</p>
                    <Badge variant="outline" className="mt-1 text-xs">
                      Weight: {criteria.weight}%
                    </Badge>
                  </div>
                  <div className="text-right">
                    <span className="text-2xl font-bold">{scores[criteria.id]}</span>
                    <span className="text-neutral-400">/{criteria.maxScore}</span>
                  </div>
                </div>
                <Slider
                  value={[scores[criteria.id]]}
                  onValueChange={(value) => setScores({ ...scores, [criteria.id]: value[0] })}
                  max={criteria.maxScore}
                  min={0}
                  step={1}
                  className="w-full"
                />
                <Input
                  placeholder={`Comment on ${criteria.name.toLowerCase()} (optional)`}
                  value={comments[criteria.id]}
                  onChange={(e) => setComments({ ...comments, [criteria.id]: e.target.value })}
                />
              </div>
            ))}

            {/* Overall Comment */}
            <div className="space-y-2">
              <Label>Overall Comments (Optional)</Label>
              <Textarea
                value={overallComment}
                onChange={(e) => setOverallComment(e.target.value)}
                placeholder="Any additional observations or recommendations..."
                rows={3}
              />
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setEvalDialog(false)}>Cancel</Button>
            <Button onClick={handleSubmitEvaluation} disabled={submitting} data-testid="submit-evaluation-btn">
              {submitting ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Award className="h-4 w-4 mr-2" />}
              Submit Evaluation
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default InterviewerDashboard;
