import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Badge } from '../../components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter } from '../../components/ui/dialog';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { Calendar } from '../../components/ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from '../../components/ui/popover';
import { Checkbox } from '../../components/ui/checkbox';
import { 
  Calendar as CalendarIcon, Plus, MapPin, Users, Clock, 
  ExternalLink, UserCheck, Loader2, Filter
} from 'lucide-react';
import { toast } from 'sonner';
import { format } from 'date-fns';
import { useNavigate } from 'react-router-dom';

const InterviewSessionManagement = () => {
  const { api } = useAuth();
  const navigate = useNavigate();
  
  const [sessions, setSessions] = useState([]);
  const [examTypes, setExamTypes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');
  
  // Create dialog
  const [createDialog, setCreateDialog] = useState(false);
  const [createLoading, setCreateLoading] = useState(false);
  const [date, setDate] = useState(null);
  const [newSession, setNewSession] = useState({
    exam_type_id: '',
    start_time: '09:00',
    end_time: '12:00',
    venue: '',
    capacity: 10
  });
  
  // Panel assignment dialog
  const [panelDialog, setPanelDialog] = useState(false);
  const [selectedSession, setSelectedSession] = useState(null);
  const [interviewers, setInterviewers] = useState([]);
  const [selectedInterviewers, setSelectedInterviewers] = useState([]);
  const [savingPanel, setSavingPanel] = useState(false);

  const fetchSessions = useCallback(async () => {
    try {
      const params = new URLSearchParams();
      if (filter !== 'all') params.append('status', filter);
      
      const response = await api.get(`/staff/interview-sessions?${params.toString()}`);
      setSessions(response.data.sessions || []);
    } catch (error) {
      console.error('Failed to fetch sessions:', error);
    } finally {
      setLoading(false);
    }
  }, [api, filter]);

  const fetchExamTypes = useCallback(async () => {
    try {
      const response = await api.get('/exam-types');
      setExamTypes(response.data.exam_types || []);
    } catch (error) {
      console.error('Failed to fetch exam types:', error);
    }
  }, [api]);

  const fetchInterviewers = useCallback(async () => {
    try {
      const response = await api.get('/admin/interviewers');
      setInterviewers(response.data.interviewers || []);
    } catch (error) {
      console.error('Failed to fetch interviewers:', error);
    }
  }, [api]);

  useEffect(() => {
    fetchSessions();
    fetchExamTypes();
    fetchInterviewers();
  }, [fetchSessions, fetchExamTypes, fetchInterviewers]);

  const handleCreateSession = async (e) => {
    e.preventDefault();
    if (!date || !newSession.exam_type_id || !newSession.venue) {
      toast.error('Please fill all required fields');
      return;
    }
    
    setCreateLoading(true);
    try {
      await api.post('/staff/interview-sessions', {
        ...newSession,
        session_date: format(date, 'yyyy-MM-dd')
      });
      toast.success('Interview session created');
      setCreateDialog(false);
      setNewSession({
        exam_type_id: '',
        start_time: '09:00',
        end_time: '12:00',
        venue: '',
        capacity: 10
      });
      setDate(null);
      fetchSessions();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create session');
    } finally {
      setCreateLoading(false);
    }
  };

  const openPanelDialog = (session) => {
    setSelectedSession(session);
    setSelectedInterviewers(session.panel_members || []);
    setPanelDialog(true);
  };

  const handleToggleInterviewer = (interviewerId) => {
    setSelectedInterviewers(prev => {
      if (prev.includes(interviewerId)) {
        return prev.filter(id => id !== interviewerId);
      } else {
        return [...prev, interviewerId];
      }
    });
  };

  const handleSavePanel = async () => {
    if (!selectedSession) return;
    
    setSavingPanel(true);
    try {
      await api.put(`/staff/interview-sessions/${selectedSession.id}/panel`, {
        interviewer_ids: selectedInterviewers
      });
      toast.success('Panel members updated');
      setPanelDialog(false);
      fetchSessions();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update panel');
    } finally {
      setSavingPanel(false);
    }
  };

  const getStatusBadge = (status) => {
    const config = {
      open: { class: 'bg-green-100 text-green-700', label: 'Open' },
      full: { class: 'bg-yellow-100 text-yellow-700', label: 'Full' },
      in_progress: { class: 'bg-blue-100 text-blue-700', label: 'In Progress' },
      completed: { class: 'bg-neutral-100 text-neutral-600', label: 'Completed' },
      cancelled: { class: 'bg-red-100 text-red-700', label: 'Cancelled' }
    };
    const c = config[status] || config.open;
    return <Badge className={c.class}>{c.label}</Badge>;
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
      <div className="space-y-6" data-testid="interview-session-management">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h1 className="heading-section">Interview Sessions</h1>
            <p className="text-neutral-600 mt-1">Schedule and manage interview sessions</p>
          </div>
          <Button onClick={() => setCreateDialog(true)} data-testid="create-interview-session-btn">
            <Plus className="mr-2 h-4 w-4" />
            Schedule Session
          </Button>
        </div>

        {/* Filter */}
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-4">
              <Filter className="h-4 w-4 text-neutral-400" />
              <Select value={filter} onValueChange={setFilter}>
                <SelectTrigger className="w-48">
                  <SelectValue placeholder="Filter by status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Sessions</SelectItem>
                  <SelectItem value="open">Open</SelectItem>
                  <SelectItem value="full">Full</SelectItem>
                  <SelectItem value="in_progress">In Progress</SelectItem>
                  <SelectItem value="completed">Completed</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <p className="text-2xl font-heading font-bold">{sessions.length}</p>
              <p className="text-sm text-neutral-500">Total Sessions</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <p className="text-2xl font-heading font-bold text-green-600">
                {sessions.filter(s => s.status === 'open').length}
              </p>
              <p className="text-sm text-neutral-500">Open Sessions</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <p className="text-2xl font-heading font-bold">
                {sessions.reduce((acc, s) => acc + (s.booked_count || 0), 0)}
              </p>
              <p className="text-sm text-neutral-500">Total Bookings</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <p className="text-2xl font-heading font-bold">
                {sessions.filter(s => (s.panel_members?.length || 0) > 0).length}
              </p>
              <p className="text-sm text-neutral-500">With Panel</p>
            </CardContent>
          </Card>
        </div>

        {/* Sessions Table */}
        <Card>
          <CardHeader>
            <CardTitle>Interview Sessions</CardTitle>
          </CardHeader>
          <CardContent>
            {sessions.length === 0 ? (
              <div className="text-center py-12">
                <CalendarIcon className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                <h3 className="font-heading font-semibold text-lg mb-2">No Sessions Found</h3>
                <p className="text-neutral-500 mb-4">Schedule your first interview session</p>
                <Button onClick={() => setCreateDialog(true)}>
                  <Plus className="mr-2 h-4 w-4" />
                  Schedule Session
                </Button>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Exam Type</TableHead>
                    <TableHead>Date & Time</TableHead>
                    <TableHead>Venue</TableHead>
                    <TableHead className="text-center">Bookings</TableHead>
                    <TableHead>Panel</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {sessions.map((session) => (
                    <TableRow key={session.id}>
                      <TableCell>
                        <p className="font-medium">{session.exam_type_name}</p>
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <CalendarIcon className="h-4 w-4 text-neutral-400" />
                          <div>
                            <p className="font-medium">{session.session_date}</p>
                            <p className="text-xs text-neutral-500">
                              {session.start_time} - {session.end_time}
                            </p>
                          </div>
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <MapPin className="h-4 w-4 text-neutral-400" />
                          <span>{session.venue}</span>
                        </div>
                      </TableCell>
                      <TableCell className="text-center">
                        <span className={`font-semibold ${session.booked_count >= session.capacity ? 'text-red-600' : 'text-green-600'}`}>
                          {session.booked_count || 0}
                        </span>
                        <span className="text-neutral-400"> / {session.capacity}</span>
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <UserCheck className="h-4 w-4 text-neutral-400" />
                          <span>{session.panel_members?.length || 0} members</span>
                        </div>
                      </TableCell>
                      <TableCell>{getStatusBadge(session.status)}</TableCell>
                      <TableCell>
                        <div className="flex items-center gap-1">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => openPanelDialog(session)}
                          >
                            <UserCheck className="h-4 w-4 mr-1" />
                            Panel
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => navigate(`/staff/interview-sessions/${session.id}`)}
                          >
                            <ExternalLink className="h-4 w-4 mr-1" />
                            Manage
                          </Button>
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

      {/* Create Session Dialog */}
      <Dialog open={createDialog} onOpenChange={setCreateDialog}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Schedule Interview Session</DialogTitle>
            <DialogDescription>Create a new interview session for candidates</DialogDescription>
          </DialogHeader>
          <form onSubmit={handleCreateSession} className="space-y-4">
            <div className="space-y-2">
              <Label>Exam Type *</Label>
              <Select
                value={newSession.exam_type_id}
                onValueChange={(value) => setNewSession({ ...newSession, exam_type_id: value })}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select exam type" />
                </SelectTrigger>
                <SelectContent>
                  {examTypes.map((exam) => (
                    <SelectItem key={exam.id} value={exam.id}>{exam.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Session Date *</Label>
              <Popover>
                <PopoverTrigger asChild>
                  <Button variant="outline" className="w-full justify-start text-left font-normal">
                    <CalendarIcon className="mr-2 h-4 w-4" />
                    {date ? format(date, 'PPP') : 'Pick a date'}
                  </Button>
                </PopoverTrigger>
                <PopoverContent className="w-auto p-0">
                  <Calendar mode="single" selected={date} onSelect={setDate} initialFocus />
                </PopoverContent>
              </Popover>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Start Time</Label>
                <Input
                  type="time"
                  value={newSession.start_time}
                  onChange={(e) => setNewSession({ ...newSession, start_time: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <Label>End Time</Label>
                <Input
                  type="time"
                  value={newSession.end_time}
                  onChange={(e) => setNewSession({ ...newSession, end_time: e.target.value })}
                />
              </div>
            </div>
            <div className="space-y-2">
              <Label>Venue *</Label>
              <Input
                value={newSession.venue}
                onChange={(e) => setNewSession({ ...newSession, venue: e.target.value })}
                placeholder="Interview Room A, ST Building"
              />
            </div>
            <div className="space-y-2">
              <Label>Capacity</Label>
              <Input
                type="number"
                value={newSession.capacity}
                onChange={(e) => setNewSession({ ...newSession, capacity: parseInt(e.target.value) })}
                min={1}
                max={50}
              />
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setCreateDialog(false)}>Cancel</Button>
              <Button type="submit" disabled={createLoading}>
                {createLoading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
                Create Session
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Panel Assignment Dialog */}
      <Dialog open={panelDialog} onOpenChange={setPanelDialog}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Assign Panel Members</DialogTitle>
            <DialogDescription>
              Select interviewers for this session ({selectedSession?.session_date})
            </DialogDescription>
          </DialogHeader>
          <div className="py-4 max-h-80 overflow-y-auto">
            {interviewers.length === 0 ? (
              <p className="text-neutral-500 text-center py-4">No interviewers available</p>
            ) : (
              <div className="space-y-2">
                {interviewers.map((interviewer) => (
                  <div
                    key={interviewer.id}
                    className={`flex items-center gap-3 p-3 rounded-lg border cursor-pointer transition-colors ${
                      selectedInterviewers.includes(interviewer.id)
                        ? 'border-primary-500 bg-primary-50'
                        : 'border-neutral-200 hover:border-neutral-300'
                    }`}
                    onClick={() => handleToggleInterviewer(interviewer.id)}
                  >
                    <Checkbox checked={selectedInterviewers.includes(interviewer.id)} />
                    <div className="flex-1">
                      <p className="font-medium">{interviewer.name}</p>
                      <p className="text-xs text-neutral-500">{interviewer.email}</p>
                      {interviewer.specialization && (
                        <Badge variant="outline" className="mt-1 text-xs">
                          {interviewer.specialization}
                        </Badge>
                      )}
                    </div>
                    <span className="text-xs text-neutral-400">
                      {interviewer.assigned_sessions || 0} sessions
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setPanelDialog(false)}>Cancel</Button>
            <Button onClick={handleSavePanel} disabled={savingPanel}>
              {savingPanel ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
              Save Panel ({selectedInterviewers.length})
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default InterviewSessionManagement;
