import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { 
  FileText, Calendar, Award, Clock, Plus, ArrowRight, 
  CheckCircle, AlertTriangle, Bell
} from 'lucide-react';

const CandidateDashboard = () => {
  const { user, api } = useAuth();
  const [stats, setStats] = useState({});
  const [applications, setApplications] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsRes, appsRes, notifRes] = await Promise.all([
          api.get('/dashboard/stats'),
          api.get('/candidate/applications'),
          api.get('/notifications?unread_only=true&limit=5')
        ]);
        setStats(statsRes.data.stats || {});
        setApplications(appsRes.data.applications?.slice(0, 3) || []);
        setNotifications(notifRes.data.notifications || []);
      } catch (error) {
        console.error('Failed to fetch dashboard data:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [api]);

  const getStatusBadge = (status) => {
    const statusConfig = {
      draft: { class: 'badge-neutral', label: 'Draft' },
      submitted: { class: 'badge-primary', label: 'Submitted' },
      under_review: { class: 'badge-warning', label: 'Under Review' },
      amendment_required: { class: 'badge-error', label: 'Amendment Required' },
      approved: { class: 'badge-success', label: 'Approved' },
      rejected: { class: 'badge-error', label: 'Rejected' },
      payment_pending: { class: 'badge-warning', label: 'Payment Pending' },
      payment_completed: { class: 'badge-success', label: 'Paid' },
      booked: { class: 'badge-primary', label: 'Exam Booked' },
      passed: { class: 'bg-green-100 text-green-700 px-2 py-1 rounded text-xs font-medium', label: 'Passed - Book Interview' },
      failed: { class: 'badge-error', label: 'Not Passed' },
    };
    const config = statusConfig[status] || { class: 'badge-neutral', label: status };
    return <span className={config.class}>{config.label}</span>;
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
      <div className="space-y-8" data-testid="candidate-dashboard">
        {/* Welcome Section */}
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h1 className="heading-section">Welcome back, {user?.first_name}!</h1>
            <p className="text-neutral-600 mt-1">Manage your certification applications and track your progress</p>
          </div>
          <Link to="/candidate/applications/new">
            <Button className="bg-primary-900 hover:bg-primary-800" data-testid="new-application-btn">
              <Plus className="mr-2 h-4 w-4" />
              New Application
            </Button>
          </Link>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-0">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <FileText className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.my_applications || 0}</p>
                  <p className="text-sm text-neutral-500">Applications</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-0">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-secondary-100 rounded-lg flex items-center justify-center">
                  <Calendar className="h-5 w-5 text-secondary-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.upcoming_exams || 0}</p>
                  <p className="text-sm text-neutral-500">Upcoming Exams</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-0">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                  <Clock className="h-5 w-5 text-yellow-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.pending_interviews || 0}</p>
                  <p className="text-sm text-neutral-500">Pending Interviews</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-0">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                  <Award className="h-5 w-5 text-green-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.my_certificates || 0}</p>
                  <p className="text-sm text-neutral-500">Certificates</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="grid lg:grid-cols-3 gap-6">
          {/* Recent Applications */}
          <div className="lg:col-span-2">
            <Card className="dashboard-card">
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle className="font-heading">Recent Applications</CardTitle>
                  <CardDescription>Your latest exam applications</CardDescription>
                </div>
                <Link to="/candidate/applications">
                  <Button variant="ghost" size="sm">
                    View All <ArrowRight className="ml-1 h-4 w-4" />
                  </Button>
                </Link>
              </CardHeader>
              <CardContent>
                {applications.length === 0 ? (
                  <div className="text-center py-8">
                    <FileText className="h-12 w-12 text-neutral-300 mx-auto mb-3" />
                    <p className="text-neutral-500 mb-4">No applications yet</p>
                    <Link to="/candidate/applications/new">
                      <Button variant="outline" size="sm">Start Your First Application</Button>
                    </Link>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {applications.map((app) => (
                      <div 
                        key={app.id} 
                        className="flex items-center justify-between p-4 bg-neutral-50 rounded-lg hover:bg-neutral-100 transition-colors"
                      >
                        <div className="flex items-center gap-4">
                          <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                            <FileText className="h-5 w-5 text-primary-900" />
                          </div>
                          <div>
                            <p className="font-semibold text-sm">
                              {app.exam_type?.name || 'Exam Application'}
                            </p>
                            <p className="text-xs text-neutral-500 font-mono">
                              {app.application_number}
                            </p>
                          </div>
                        </div>
                        <div className="flex items-center gap-3">
                          {getStatusBadge(app.status)}
                          <Link to={`/candidate/applications/${app.id}`}>
                            <Button variant="ghost" size="sm">
                              <ArrowRight className="h-4 w-4" />
                            </Button>
                          </Link>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Notifications */}
          <div>
            <Card className="dashboard-card">
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle className="font-heading">Notifications</CardTitle>
                  <CardDescription>Recent updates</CardDescription>
                </div>
                <Badge variant="secondary">{notifications.length} new</Badge>
              </CardHeader>
              <CardContent>
                {notifications.length === 0 ? (
                  <div className="text-center py-8">
                    <Bell className="h-12 w-12 text-neutral-300 mx-auto mb-3" />
                    <p className="text-neutral-500">No new notifications</p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {notifications.map((notif) => (
                      <div 
                        key={notif.id}
                        className="p-3 bg-neutral-50 rounded-lg border-l-4 border-primary-900"
                      >
                        <p className="text-sm font-semibold">{notif.subject}</p>
                        <p className="text-xs text-neutral-600 mt-1 line-clamp-2">{notif.message}</p>
                        <p className="text-xs text-neutral-400 mt-2">
                          {new Date(notif.sent_at).toLocaleDateString()}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </div>

        {/* Quick Actions */}
        <div>
          <h2 className="font-heading font-semibold text-lg mb-4">Quick Actions</h2>
          <div className="grid md:grid-cols-3 gap-4">
            <Link to="/candidate/applications/new">
              <Card className="action-card group">
                <CardContent className="p-6 flex items-center gap-4">
                  <div className="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center group-hover:bg-primary-200 transition-colors">
                    <Plus className="h-6 w-6 text-primary-900" />
                  </div>
                  <div>
                    <p className="font-semibold">New Application</p>
                    <p className="text-sm text-neutral-500">Apply for certification</p>
                  </div>
                </CardContent>
              </Card>
            </Link>

            <Link to="/candidate/bookings">
              <Card className="action-card group">
                <CardContent className="p-6 flex items-center gap-4">
                  <div className="w-12 h-12 bg-secondary-100 rounded-lg flex items-center justify-center group-hover:bg-secondary-200 transition-colors">
                    <Calendar className="h-6 w-6 text-secondary-700" />
                  </div>
                  <div>
                    <p className="font-semibold">View Bookings</p>
                    <p className="text-sm text-neutral-500">Check exam schedules</p>
                  </div>
                </CardContent>
              </Card>
            </Link>

            <Link to="/candidate/certificates">
              <Card className="action-card group">
                <CardContent className="p-6 flex items-center gap-4">
                  <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center group-hover:bg-green-200 transition-colors">
                    <Award className="h-6 w-6 text-green-700" />
                  </div>
                  <div>
                    <p className="font-semibold">My Certificates</p>
                    <p className="text-sm text-neutral-500">Download certificates</p>
                  </div>
                </CardContent>
              </Card>
            </Link>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};

export default CandidateDashboard;
