import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { 
  FileText, Calendar, Award, Building2, ArrowRight,
  Clock, CheckCircle, AlertCircle, Users
} from 'lucide-react';

const StaffDashboard = () => {
  const { user, api } = useAuth();
  const [stats, setStats] = useState({});
  const [pendingApps, setPendingApps] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsRes, appsRes] = await Promise.all([
          api.get('/dashboard/stats'),
          api.get('/staff/applications?limit=5')
        ]);
        setStats(statsRes.data.stats || {});
        setPendingApps(appsRes.data.applications?.slice(0, 5) || []);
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
      <div className="space-y-8" data-testid="staff-dashboard">
        {/* Welcome Section */}
        <div>
          <h1 className="heading-section">Staff Dashboard</h1>
          <p className="text-neutral-600 mt-1">Review applications and manage certification processes</p>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-0">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                  <Clock className="h-5 w-5 text-yellow-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.pending_applications || 0}</p>
                  <p className="text-sm text-neutral-500">Pending Review</p>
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
                  <p className="text-sm text-neutral-500">Candidates</p>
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
                  <p className="text-2xl font-heading font-bold">{stats.upcoming_sessions || 0}</p>
                  <p className="text-sm text-neutral-500">Upcoming Sessions</p>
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
          {/* Pending Applications */}
          <div className="lg:col-span-2">
            <Card className="dashboard-card">
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle className="font-heading">Pending Applications</CardTitle>
                  <CardDescription>Applications awaiting review</CardDescription>
                </div>
                <Link to="/staff/applications">
                  <Button variant="ghost" size="sm">
                    View All <ArrowRight className="ml-1 h-4 w-4" />
                  </Button>
                </Link>
              </CardHeader>
              <CardContent>
                {pendingApps.length === 0 ? (
                  <div className="text-center py-8">
                    <CheckCircle className="h-12 w-12 text-green-300 mx-auto mb-3" />
                    <p className="text-neutral-500">All caught up! No pending applications.</p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {pendingApps.map((app) => (
                      <div 
                        key={app.id}
                        className="flex items-center justify-between p-4 bg-neutral-50 rounded-lg"
                      >
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                            <FileText className="h-5 w-5 text-primary-900" />
                          </div>
                          <div>
                            <p className="font-semibold text-sm">{app.exam_type?.name || 'Exam Application'}</p>
                            <p className="text-xs text-neutral-500">{app.application_number}</p>
                            <p className="text-xs text-neutral-400">
                              {app.candidate?.user?.first_name} {app.candidate?.user?.last_name}
                            </p>
                          </div>
                        </div>
                        <Link to="/staff/applications">
                          <Button size="sm" className="bg-primary-900 hover:bg-primary-800">
                            Review
                          </Button>
                        </Link>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Quick Actions */}
          <div>
            <Card className="dashboard-card">
              <CardHeader>
                <CardTitle className="font-heading">Quick Actions</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <Link to="/staff/applications" className="block">
                  <div className="p-4 border rounded-lg hover:bg-neutral-50 transition-colors">
                    <div className="flex items-center gap-3">
                      <FileText className="h-5 w-5 text-primary-900" />
                      <div>
                        <p className="font-semibold text-sm">Review Applications</p>
                        <p className="text-xs text-neutral-500">{stats.pending_applications || 0} pending</p>
                      </div>
                    </div>
                  </div>
                </Link>

                <Link to="/staff/exam-sessions" className="block">
                  <div className="p-4 border rounded-lg hover:bg-neutral-50 transition-colors">
                    <div className="flex items-center gap-3">
                      <Calendar className="h-5 w-5 text-primary-900" />
                      <div>
                        <p className="font-semibold text-sm">Manage Sessions</p>
                        <p className="text-xs text-neutral-500">Schedule & view exams</p>
                      </div>
                    </div>
                  </div>
                </Link>

                <Link to="/staff/certificates" className="block">
                  <div className="p-4 border rounded-lg hover:bg-neutral-50 transition-colors">
                    <div className="flex items-center gap-3">
                      <Award className="h-5 w-5 text-primary-900" />
                      <div>
                        <p className="font-semibold text-sm">Issue Certificates</p>
                        <p className="text-xs text-neutral-500">Generate & manage</p>
                      </div>
                    </div>
                  </div>
                </Link>

                <Link to="/staff/institutions" className="block">
                  <div className="p-4 border rounded-lg hover:bg-neutral-50 transition-colors">
                    <div className="flex items-center gap-3">
                      <Building2 className="h-5 w-5 text-primary-900" />
                      <div>
                        <p className="font-semibold text-sm">Institutions</p>
                        <p className="text-xs text-neutral-500">{stats.total_institutions || 0} registered</p>
                      </div>
                    </div>
                  </div>
                </Link>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};

export default StaffDashboard;
