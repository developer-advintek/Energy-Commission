import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Badge } from '../../components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter, DialogTrigger } from '../../components/ui/dialog';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { Calendar } from '../../components/ui/calendar';
import { Popover, PopoverContent, PopoverTrigger } from '../../components/ui/popover';
import { 
  Calendar as CalendarIcon, Plus, MapPin, Users, Clock, Filter, ExternalLink
} from 'lucide-react';
import { toast } from 'sonner';
import { format } from 'date-fns';
import { useNavigate } from 'react-router-dom';

const ExamSessionManagement = () => {
  const navigate = useNavigate();
  const { api } = useAuth();
  const [sessions, setSessions] = useState([]);
  const [examTypes, setExamTypes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('open');
  
  // Create dialog
  const [createDialog, setCreateDialog] = useState(false);
  const [createLoading, setCreateLoading] = useState(false);
  const [date, setDate] = useState(null);
  const [newSession, setNewSession] = useState({
    exam_type_id: '',
    session_date: '',
    start_time: '09:00',
    end_time: '12:00',
    venue: '',
    capacity: 30
  });

  const fetchSessions = async () => {
    try {
      const params = new URLSearchParams();
      if (filter !== 'all') params.append('status', filter);
      
      const response = await api.get(`/exam-sessions?${params.toString()}`);
      setSessions(response.data.sessions || []);
    } catch (error) {
      console.error('Failed to fetch sessions:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchExamTypes = async () => {
    try {
      const response = await api.get('/exam-types');
      setExamTypes(response.data.exam_types || []);
    } catch (error) {
      console.error('Failed to fetch exam types:', error);
    }
  };

  useEffect(() => {
    fetchSessions();
    fetchExamTypes();
  }, [api, filter]);

  const handleCreateSession = async (e) => {
    e.preventDefault();
    if (!date) {
      toast.error('Please select a date');
      return;
    }
    
    setCreateLoading(true);
    
    try {
      await api.post('/admin/exam-sessions', {
        ...newSession,
        session_date: format(date, 'yyyy-MM-dd')
      });
      toast.success('Exam session created successfully');
      setCreateDialog(false);
      setNewSession({
        exam_type_id: '',
        session_date: '',
        start_time: '09:00',
        end_time: '12:00',
        venue: '',
        capacity: 30
      });
      setDate(null);
      fetchSessions();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create session');
    } finally {
      setCreateLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    const statusConfig = {
      open: { class: 'bg-green-100 text-green-700', label: 'Open' },
      full: { class: 'bg-yellow-100 text-yellow-700', label: 'Full' },
      completed: { class: 'bg-blue-100 text-blue-700', label: 'Completed' },
      cancelled: { class: 'bg-red-100 text-red-700', label: 'Cancelled' }
    };
    const config = statusConfig[status] || { class: 'bg-gray-100 text-gray-700', label: status };
    return <Badge className={config.class}>{config.label}</Badge>;
  };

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
      <div className="space-y-6" data-testid="exam-session-management-page">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h1 className="heading-section">Exam Session Management</h1>
            <p className="text-neutral-600 mt-1">Schedule and manage examination sessions</p>
          </div>
          <Dialog open={createDialog} onOpenChange={setCreateDialog}>
            <DialogTrigger asChild>
              <Button className="bg-primary-900 hover:bg-primary-800" data-testid="create-session-btn">
                <Plus className="mr-2 h-4 w-4" />
                Schedule Session
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-lg">
              <DialogHeader>
                <DialogTitle className="font-heading">Schedule Exam Session</DialogTitle>
                <DialogDescription>Create a new examination session</DialogDescription>
              </DialogHeader>
              <form onSubmit={handleCreateSession} className="space-y-4">
                <div>
                  <Label htmlFor="exam_type">Exam Type</Label>
                  <Select
                    value={newSession.exam_type_id}
                    onValueChange={(value) => setNewSession({...newSession, exam_type_id: value})}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Select exam type" />
                    </SelectTrigger>
                    <SelectContent>
                      {examTypes.map((exam) => (
                        <SelectItem key={exam.id} value={exam.id}>
                          {exam.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label>Session Date</Label>
                  <Popover>
                    <PopoverTrigger asChild>
                      <Button
                        variant="outline"
                        className="w-full justify-start text-left font-normal"
                      >
                        <CalendarIcon className="mr-2 h-4 w-4" />
                        {date ? format(date, 'PPP') : 'Pick a date'}
                      </Button>
                    </PopoverTrigger>
                    <PopoverContent className="w-auto p-0">
                      <Calendar
                        mode="single"
                        selected={date}
                        onSelect={setDate}
                        initialFocus
                      />
                    </PopoverContent>
                  </Popover>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="start_time">Start Time</Label>
                    <Input
                      id="start_time"
                      type="time"
                      value={newSession.start_time}
                      onChange={(e) => setNewSession({...newSession, start_time: e.target.value})}
                    />
                  </div>
                  <div>
                    <Label htmlFor="end_time">End Time</Label>
                    <Input
                      id="end_time"
                      type="time"
                      value={newSession.end_time}
                      onChange={(e) => setNewSession({...newSession, end_time: e.target.value})}
                    />
                  </div>
                </div>
                <div>
                  <Label htmlFor="venue">Venue</Label>
                  <Input
                    id="venue"
                    value={newSession.venue}
                    onChange={(e) => setNewSession({...newSession, venue: e.target.value})}
                    placeholder="e.g., ST Training Center, Putrajaya"
                    required
                  />
                </div>
                <div>
                  <Label htmlFor="capacity">Capacity</Label>
                  <Input
                    id="capacity"
                    type="number"
                    value={newSession.capacity}
                    onChange={(e) => setNewSession({...newSession, capacity: parseInt(e.target.value)})}
                    min={1}
                    max={200}
                  />
                </div>
                <DialogFooter>
                  <Button type="button" variant="outline" onClick={() => setCreateDialog(false)}>
                    Cancel
                  </Button>
                  <Button type="submit" className="bg-primary-900" disabled={createLoading}>
                    {createLoading ? 'Creating...' : 'Schedule Session'}
                  </Button>
                </DialogFooter>
              </form>
            </DialogContent>
          </Dialog>
        </div>

        {/* Filter */}
        <Card className="dashboard-card">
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
                  <SelectItem value="completed">Completed</SelectItem>
                  <SelectItem value="cancelled">Cancelled</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-0">
              <p className="text-2xl font-heading font-bold">{sessions.length}</p>
              <p className="text-sm text-neutral-500">Total Sessions</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-0">
              <p className="text-2xl font-heading font-bold">{sessions.filter(s => s.status === 'open').length}</p>
              <p className="text-sm text-neutral-500">Open Sessions</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-0">
              <p className="text-2xl font-heading font-bold">
                {sessions.reduce((acc, s) => acc + (s.booked_count || 0), 0)}
              </p>
              <p className="text-sm text-neutral-500">Total Bookings</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-0">
              <p className="text-2xl font-heading font-bold">
                {sessions.reduce((acc, s) => acc + (s.capacity || 0), 0)}
              </p>
              <p className="text-sm text-neutral-500">Total Capacity</p>
            </CardContent>
          </Card>
        </div>

        {/* Sessions Table */}
        <Card className="dashboard-card">
          <CardHeader>
            <CardTitle className="font-heading">Exam Sessions</CardTitle>
          </CardHeader>
          <CardContent>
            {sessions.length === 0 ? (
              <div className="text-center py-12">
                <CalendarIcon className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                <h3 className="font-heading font-semibold text-lg mb-2">No Sessions Found</h3>
                <p className="text-neutral-500 mb-4">Create your first exam session to get started</p>
                <Button onClick={() => setCreateDialog(true)} className="bg-primary-900">
                  <Plus className="mr-2 h-4 w-4" />
                  Schedule Session
                </Button>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Exam Type</TableHead>
                      <TableHead>Date & Time</TableHead>
                      <TableHead>Venue</TableHead>
                      <TableHead className="text-center">Capacity</TableHead>
                      <TableHead className="text-center">Booked</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Actions</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {sessions.map((session) => (
                      <TableRow key={session.id}>
                        <TableCell>
                          <p className="font-medium">{session.exam_type?.name}</p>
                          <p className="text-xs text-neutral-500 capitalize">
                            {session.exam_type?.competency_class?.replace(/_/g, ' ')}
                          </p>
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
                          <div className="flex items-center justify-center gap-1">
                            <Users className="h-4 w-4 text-neutral-400" />
                            <span>{session.capacity}</span>
                          </div>
                        </TableCell>
                        <TableCell className="text-center">
                          <span className={`font-semibold ${session.booked_count >= session.capacity ? 'text-red-600' : 'text-green-600'}`}>
                            {session.booked_count || 0}
                          </span>
                        </TableCell>
                        <TableCell>
                          {getStatusBadge(session.status)}
                        </TableCell>
                        <TableCell>
                          <Button 
                            variant="ghost" 
                            size="sm"
                            onClick={() => navigate(`/staff/exam-sessions/${session.id}`)}
                            data-testid={`view-session-${session.id}`}
                          >
                            <ExternalLink className="h-4 w-4 mr-1" />
                            Manage
                          </Button>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </DashboardLayout>
  );
};

export default ExamSessionManagement;
