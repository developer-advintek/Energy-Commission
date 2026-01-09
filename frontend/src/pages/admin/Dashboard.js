import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { 
  Users, FileText, Building2, Award, Calendar, Shield,
  TrendingUp, ArrowRight, Activity, ClipboardCheck
} from 'lucide-react';

const AdminDashboard = () => {
  const { user, api } = useAuth();
  const [stats, setStats] = useState({});
  const [recentLogs, setRecentLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsRes, logsRes] = await Promise.all([
          api.get('/dashboard/stats'),
          api.get('/admin/audit-logs?limit=5')
        ]);
        setStats(statsRes.data.stats || {});
        setRecentLogs(logsRes.data.logs || []);
      } catch (error) {
        console.error('Failed to fetch dashboard data:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [api]);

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
      <div className="space-y-8" data-testid="admin-dashboard">
        {/* Welcome Section */}
        <div>
          <h1 className="heading-section">Admin Dashboard</h1>
          <p className="text-neutral-600 mt-1">System overview and management</p>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-0">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                  <FileText className="h-5 w-5 text-yellow-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.pending_applications || 0}</p>
                  <p className="text-sm text-neutral-500">Pending Applications</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-0">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <Users className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.total_candidates || 0}</p>
                  <p className="text-sm text-neutral-500">Total Candidates</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-0">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-secondary-100 rounded-lg flex items-center justify-center">
                  <Building2 className="h-5 w-5 text-secondary-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.total_institutions || 0}</p>
                  <p className="text-sm text-neutral-500">Institutions</p>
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
                  <p className="text-2xl font-heading font-bold">{stats.active_certificates || 0}</p>
                  <p className="text-sm text-neutral-500">Active Certificates</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="grid lg:grid-cols-3 gap-6">
          {/* Quick Actions */}
          <div className="lg:col-span-2">
            <Card className="dashboard-card">
              <CardHeader>
                <CardTitle className="font-heading">Quick Actions</CardTitle>
                <CardDescription>Common administrative tasks</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid md:grid-cols-2 gap-4">
                  <Link to="/admin/users">
                    <div className="p-4 border rounded-lg hover:bg-neutral-50 transition-colors cursor-pointer">
                      <div className="flex items-center gap-3">
                        <Users className="h-5 w-5 text-primary-900" />
                        <div>
                          <p className="font-semibold text-sm">Manage Users</p>
                          <p className="text-xs text-neutral-500">Create and manage user accounts</p>
                        </div>
                      </div>
                    </div>
                  </Link>

                  <Link to="/admin/roles">
                    <div className="p-4 border rounded-lg hover:bg-neutral-50 transition-colors cursor-pointer">
                      <div className="flex items-center gap-3">
                        <Shield className="h-5 w-5 text-primary-900" />
                        <div>
                          <p className="font-semibold text-sm">Role Management</p>
                          <p className="text-xs text-neutral-500">Configure roles and permissions</p>
                        </div>
                      </div>
                    </div>
                  </Link>

                  <Link to="/admin/exam-sessions">
                    <div className="p-4 border rounded-lg hover:bg-neutral-50 transition-colors cursor-pointer">
                      <div className="flex items-center gap-3">
                        <Calendar className="h-5 w-5 text-primary-900" />
                        <div>
                          <p className="font-semibold text-sm">Exam Sessions</p>
                          <p className="text-xs text-neutral-500">{stats.upcoming_sessions || 0} upcoming sessions</p>
                        </div>
                      </div>
                    </div>
                  </Link>

                  <Link to="/admin/audit-logs">
                    <div className="p-4 border rounded-lg hover:bg-neutral-50 transition-colors cursor-pointer">
                      <div className="flex items-center gap-3">
                        <ClipboardCheck className="h-5 w-5 text-primary-900" />
                        <div>
                          <p className="font-semibold text-sm">Audit Logs</p>
                          <p className="text-xs text-neutral-500">View system activity logs</p>
                        </div>
                      </div>
                    </div>
                  </Link>
                </div>
              </CardContent>
            </Card>

            {/* Recent Activity */}
            <Card className="dashboard-card mt-6">
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle className="font-heading">Recent Activity</CardTitle>
                  <CardDescription>Latest system events</CardDescription>
                </div>
                <Link to="/admin/audit-logs">
                  <Button variant="ghost" size="sm">
                    View All <ArrowRight className="ml-1 h-4 w-4" />
                  </Button>
                </Link>
              </CardHeader>
              <CardContent>
                {recentLogs.length === 0 ? (
                  <p className="text-center text-neutral-500 py-8">No recent activity</p>
                ) : (
                  <div className="space-y-3">
                    {recentLogs.map((log) => (
                      <div key={log.id} className="flex items-start gap-3 p-3 bg-neutral-50 rounded-lg">
                        <Activity className="h-4 w-4 text-neutral-400 mt-1" />
                        <div className="flex-1 min-w-0">
                          <p className="text-sm">
                            <span className="font-medium">{log.user_email}</span>
                            {' '}{log.action_type.toLowerCase()}{' '}
                            <span className="text-neutral-500">{log.entity_type}</span>
                          </p>
                          <p className="text-xs text-neutral-500 mt-1">
                            {new Date(log.created_at).toLocaleString()}
                          </p>
                        </div>
                        <Badge variant="outline" className="text-xs">
                          {log.module}
                        </Badge>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          {/* System Status */}
          <div>
            <Card className="dashboard-card">
              <CardHeader>
                <CardTitle className="font-heading">System Status</CardTitle>
                <CardDescription>Current system metrics</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between p-3 bg-green-50 rounded-lg">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                    <span className="text-sm font-medium">API Server</span>
                  </div>
                  <span className="text-xs text-green-700">Operational</span>
                </div>
                <div className="flex items-center justify-between p-3 bg-green-50 rounded-lg">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                    <span className="text-sm font-medium">Database</span>
                  </div>
                  <span className="text-xs text-green-700">Connected</span>
                </div>
                <div className="flex items-center justify-between p-3 bg-yellow-50 rounded-lg">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 bg-yellow-500 rounded-full"></div>
                    <span className="text-sm font-medium">Notifications</span>
                  </div>
                  <span className="text-xs text-yellow-700">Mock Mode</span>
                </div>
                <div className="flex items-center justify-between p-3 bg-yellow-50 rounded-lg">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 bg-yellow-500 rounded-full"></div>
                    <span className="text-sm font-medium">Payment Gateway</span>
                  </div>
                  <span className="text-xs text-yellow-700">Mock Mode</span>
                </div>
              </CardContent>
            </Card>

            {/* Quick Stats - Enhanced */}
            <Card className="dashboard-card mt-6">
              <CardHeader>
                <CardTitle className="font-heading">System Overview</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <p className="text-xs font-medium text-neutral-500 uppercase">Institutions</p>
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-neutral-600">Total Institutions</span>
                    <span className="font-semibold">{stats.total_institutions || 0}</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-neutral-600">Pending Activation</span>
                    <Badge className="bg-yellow-100 text-yellow-700">{stats.pending_institutions || 0}</Badge>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-neutral-600">Under Audit</span>
                    <Badge className="bg-purple-100 text-purple-700">{stats.under_review_institutions || 0}</Badge>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-neutral-600">Accredited</span>
                    <Badge className="bg-green-100 text-green-700">{stats.accredited_institutions || 0}</Badge>
                  </div>
                </div>
                
                <div className="border-t pt-4 space-y-2">
                  <p className="text-xs font-medium text-neutral-500 uppercase">Certificates</p>
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-neutral-600">Candidate Certificates</span>
                    <span className="font-semibold">{stats.active_certificates || 0}</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-neutral-600">Institution Certificates</span>
                    <span className="font-semibold">{stats.institution_certificates || 0}</span>
                  </div>
                </div>
                
                <div className="border-t pt-4 space-y-2">
                  <p className="text-xs font-medium text-neutral-500 uppercase">Audits</p>
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-neutral-600">Scheduled</span>
                    <Badge className="bg-blue-100 text-blue-700">{stats.scheduled_audits || 0}</Badge>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-neutral-600">Completed</span>
                    <span className="font-semibold">{stats.completed_audits || 0}</span>
                  </div>
                </div>
                
                <div className="border-t pt-4 space-y-2">
                  <p className="text-xs font-medium text-neutral-500 uppercase">Actions</p>
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-neutral-600">Active Enforcements</span>
                    <Badge className="bg-orange-100 text-orange-700">{stats.active_enforcements || 0}</Badge>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-neutral-600">Pending Appeals</span>
                    <Badge className="bg-red-100 text-red-700">{stats.pending_appeals || 0}</Badge>
                  </div>
                </div>
                
                <div className="border-t pt-4 space-y-2">
                  <p className="text-xs font-medium text-neutral-500 uppercase">Users</p>
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-neutral-600">Total Users</span>
                    <span className="font-semibold">{stats.total_users || 0}</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-sm text-neutral-600">Total Candidates</span>
                    <span className="font-semibold">{stats.total_candidates || 0}</span>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};

export default AdminDashboard;
