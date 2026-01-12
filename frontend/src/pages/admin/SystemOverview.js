import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Badge } from '../../components/ui/badge';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { 
  BarChart3, Users, Building2, FileText, Award, ClipboardCheck,
  Bell, Shield, Loader2, Search, Download, RefreshCw, Eye,
  CheckCircle, XCircle, Clock, AlertTriangle, Globe, Mail
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const SystemOverview = () => {
  const { api } = useAuth();
  const [loading, setLoading] = useState(true);
  const [overview, setOverview] = useState({});
  const [notificationLogs, setNotificationLogs] = useState([]);
  const [notificationStats, setNotificationStats] = useState({});
  const [allApplications, setAllApplications] = useState({ normal: [], fcc: [] });
  const [users, setUsers] = useState([]);
  const [activeTab, setActiveTab] = useState('overview');
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [overviewRes, logsRes, appsRes, usersRes] = await Promise.all([
        api.get('/admin/system-overview'),
        api.get('/admin/notification-logs?limit=200'),
        api.get('/admin/all-applications'),
        api.get('/admin/users?limit=200')
      ]);
      setOverview(overviewRes.data.overview || {});
      setNotificationLogs(logsRes.data.logs || []);
      setNotificationStats(logsRes.data.stats || {});
      setAllApplications({
        normal: appsRes.data.normal_applications || [],
        fcc: appsRes.data.fcc_applications || []
      });
      setUsers(usersRes.data.users || []);
    } catch (error) {
      console.error('Failed to fetch system overview:', error);
      toast.error('Failed to load system data');
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const formatDate = (dateStr) => {
    if (!dateStr) return 'N/A';
    try {
      return format(parseISO(dateStr), 'dd MMM yyyy HH:mm');
    } catch {
      return dateStr;
    }
  };

  const getDeliveryBadge = (status) => {
    const config = {
      delivered: { class: 'bg-green-100 text-green-700', icon: CheckCircle },
      sent: { class: 'bg-blue-100 text-blue-700', icon: Mail },
      failed: { class: 'bg-red-100 text-red-700', icon: XCircle },
      pending: { class: 'bg-yellow-100 text-yellow-700', icon: Clock }
    };
    const c = config[status] || { class: 'bg-neutral-100', icon: Clock };
    const Icon = c.icon;
    return (
      <Badge className={c.class}>
        <Icon className="h-3 w-3 mr-1" />
        {status}
      </Badge>
    );
  };

  const filteredUsers = users.filter(user => {
    const matchesSearch = 
      user.email?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      user.first_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      user.last_name?.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === 'all' || 
      (statusFilter === 'active' && user.is_active) ||
      (statusFilter === 'inactive' && !user.is_active);
    return matchesSearch && matchesStatus;
  });

  const exportNotificationLogs = () => {
    const blob = new Blob([JSON.stringify(notificationLogs, null, 2)], { type: 'application/json' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `notification_logs_${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    toast.success('Notification logs exported');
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
      <div className="space-y-6" data-testid="system-overview-page">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="heading-section flex items-center gap-2">
              <BarChart3 className="h-6 w-6" />
              System Overview
            </h1>
            <p className="text-neutral-600 mt-1">Complete visibility of all system modules and workflows</p>
          </div>
          <Button variant="outline" onClick={fetchData}>
            <RefreshCw className="h-4 w-4 mr-2" />
            Refresh Data
          </Button>
        </div>

        {/* Summary Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-neutral-500">Total Users</p>
                  <p className="text-2xl font-bold">{overview.users?.total || 0}</p>
                  <p className="text-xs text-green-600">{overview.users?.active || 0} active</p>
                </div>
                <Users className="h-8 w-8 text-neutral-300" />
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-neutral-500">Institutions</p>
                  <p className="text-2xl font-bold">{overview.institutions?.total || 0}</p>
                  <p className="text-xs text-green-600">{overview.institutions?.accredited || 0} accredited</p>
                </div>
                <Building2 className="h-8 w-8 text-neutral-300" />
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-neutral-500">Applications</p>
                  <p className="text-2xl font-bold">{overview.candidates?.applications || 0}</p>
                  <p className="text-xs text-blue-600">Normal</p>
                </div>
                <FileText className="h-8 w-8 text-neutral-300" />
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-neutral-500">FCC Apps</p>
                  <p className="text-2xl font-bold">{overview.fcc?.total || 0}</p>
                  <p className="text-xs text-purple-600">{overview.fcc?.in_progress || 0} in progress</p>
                </div>
                <Globe className="h-8 w-8 text-neutral-300" />
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-neutral-500">Certificates</p>
                  <p className="text-2xl font-bold">{(overview.certificates?.candidate_certs || 0) + (overview.certificates?.institution_certs || 0)}</p>
                  <p className="text-xs text-green-600">{overview.certificates?.valid || 0} valid</p>
                </div>
                <Award className="h-8 w-8 text-neutral-300" />
              </div>
            </CardContent>
          </Card>

          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-neutral-500">Audits</p>
                  <p className="text-2xl font-bold">{overview.audits?.total || 0}</p>
                  <p className="text-xs text-blue-600">{overview.audits?.scheduled || 0} scheduled</p>
                </div>
                <ClipboardCheck className="h-8 w-8 text-neutral-300" />
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList>
            <TabsTrigger value="overview">Module Overview</TabsTrigger>
            <TabsTrigger value="applications">All Applications</TabsTrigger>
            <TabsTrigger value="users">Users</TabsTrigger>
            <TabsTrigger value="notifications">Notification Logs</TabsTrigger>
          </TabsList>

          {/* Overview Tab */}
          <TabsContent value="overview" className="mt-4">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {/* Users Module */}
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base flex items-center gap-2">
                    <Users className="h-4 w-4" />
                    Users & Candidates
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Total Users</span>
                    <span className="font-medium">{overview.users?.total}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Active Users</span>
                    <Badge className="bg-green-100 text-green-700">{overview.users?.active}</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Verified Users</span>
                    <span className="font-medium">{overview.users?.verified}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Total Candidates</span>
                    <span className="font-medium">{overview.candidates?.total}</span>
                  </div>
                </CardContent>
              </Card>

              {/* Institutions Module */}
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base flex items-center gap-2">
                    <Building2 className="h-4 w-4" />
                    Institutions
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Total</span>
                    <span className="font-medium">{overview.institutions?.total}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Pending Activation</span>
                    <Badge className="bg-yellow-100 text-yellow-700">{overview.institutions?.pending}</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Under Review</span>
                    <Badge className="bg-purple-100 text-purple-700">{overview.institutions?.under_review}</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Accredited</span>
                    <Badge className="bg-green-100 text-green-700">{overview.institutions?.accredited}</Badge>
                  </div>
                </CardContent>
              </Card>

              {/* Audits Module */}
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base flex items-center gap-2">
                    <ClipboardCheck className="h-4 w-4" />
                    Audits
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Total Audits</span>
                    <span className="font-medium">{overview.audits?.total}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Scheduled</span>
                    <Badge className="bg-blue-100 text-blue-700">{overview.audits?.scheduled}</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">In Progress</span>
                    <Badge className="bg-yellow-100 text-yellow-700">{overview.audits?.in_progress}</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Completed</span>
                    <span className="font-medium">{overview.audits?.completed}</span>
                  </div>
                </CardContent>
              </Card>

              {/* FCC Module */}
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base flex items-center gap-2">
                    <Globe className="h-4 w-4" />
                    Foreign Competency (FCC)
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Total Applications</span>
                    <span className="font-medium">{overview.fcc?.total}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">In Progress</span>
                    <Badge className="bg-blue-100 text-blue-700">{overview.fcc?.in_progress}</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Approved</span>
                    <Badge className="bg-green-100 text-green-700">{overview.fcc?.approved}</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Failed</span>
                    <Badge className="bg-red-100 text-red-700">{overview.fcc?.failed}</Badge>
                  </div>
                </CardContent>
              </Card>

              {/* Enforcements & Appeals */}
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base flex items-center gap-2">
                    <Shield className="h-4 w-4" />
                    Enforcements & Appeals
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Active Enforcements</span>
                    <Badge className="bg-orange-100 text-orange-700">{overview.enforcements?.active}</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Total Enforcements</span>
                    <span className="font-medium">{overview.enforcements?.total}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Pending Appeals</span>
                    <Badge className="bg-red-100 text-red-700">{overview.appeals?.pending}</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Total Appeals</span>
                    <span className="font-medium">{overview.appeals?.total}</span>
                  </div>
                </CardContent>
              </Card>

              {/* Notifications */}
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base flex items-center gap-2">
                    <Bell className="h-4 w-4" />
                    Notifications
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Total Notifications</span>
                    <span className="font-medium">{overview.notifications?.total}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Unread</span>
                    <Badge className="bg-blue-100 text-blue-700">{overview.notifications?.unread}</Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-neutral-600">Delivery Logs</span>
                    <span className="font-medium">{overview.notifications?.delivery_logs}</span>
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Applications Tab */}
          <TabsContent value="applications" className="mt-4">
            <div className="space-y-6">
              {/* Normal Applications */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <FileText className="h-5 w-5" />
                    Normal Candidate Applications ({allApplications.normal.length})
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Application #</TableHead>
                        <TableHead>Candidate</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead>Submitted</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {allApplications.normal.slice(0, 10).map((app) => (
                        <TableRow key={app.id}>
                          <TableCell className="font-mono text-sm">{app.application_number}</TableCell>
                          <TableCell>{app.candidate_name}</TableCell>
                          <TableCell>
                            <Badge variant="outline">{app.status}</Badge>
                          </TableCell>
                          <TableCell>{formatDate(app.created_at)}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </CardContent>
              </Card>

              {/* FCC Applications */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Globe className="h-5 w-5" />
                    FCC Applications ({allApplications.fcc.length})
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Application #</TableHead>
                        <TableHead>Candidate</TableHead>
                        <TableHead>Country</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead>Submitted</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {allApplications.fcc.slice(0, 10).map((app) => (
                        <TableRow key={app.id}>
                          <TableCell className="font-mono text-sm">{app.application_number}</TableCell>
                          <TableCell>{app.candidate_name}</TableCell>
                          <TableCell>{app.foreign_country}</TableCell>
                          <TableCell>
                            <Badge variant="outline">{app.status}</Badge>
                          </TableCell>
                          <TableCell>{formatDate(app.submitted_at)}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Users Tab */}
          <TabsContent value="users" className="mt-4">
            <Card>
              <CardHeader>
                <div className="flex flex-col md:flex-row gap-4 justify-between">
                  <CardTitle>All Users ({users.length})</CardTitle>
                  <div className="flex gap-2">
                    <div className="relative">
                      <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                      <Input
                        placeholder="Search users..."
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        className="pl-10 w-64"
                      />
                    </div>
                    <Select value={statusFilter} onValueChange={setStatusFilter}>
                      <SelectTrigger className="w-32">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="all">All</SelectItem>
                        <SelectItem value="active">Active</SelectItem>
                        <SelectItem value="inactive">Inactive</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                <CardDescription>
                  User details shown securely (passwords are not exposed)
                </CardDescription>
              </CardHeader>
              <CardContent>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Name</TableHead>
                      <TableHead>Email (Username)</TableHead>
                      <TableHead>Roles</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Last Login</TableHead>
                      <TableHead>Created</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {filteredUsers.slice(0, 50).map((user) => (
                      <TableRow key={user.id}>
                        <TableCell>{user.first_name} {user.last_name}</TableCell>
                        <TableCell className="font-mono text-sm">{user.email}</TableCell>
                        <TableCell>
                          <div className="flex flex-wrap gap-1">
                            {user.roles?.map((r, i) => (
                              <Badge key={i} variant="outline" className="text-xs">{r.role_name}</Badge>
                            ))}
                          </div>
                        </TableCell>
                        <TableCell>
                          {user.is_active ? (
                            <Badge className="bg-green-100 text-green-700">Active</Badge>
                          ) : (
                            <Badge className="bg-red-100 text-red-700">Inactive</Badge>
                          )}
                        </TableCell>
                        <TableCell>{formatDate(user.last_login)}</TableCell>
                        <TableCell>{formatDate(user.created_at)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Notification Logs Tab */}
          <TabsContent value="notifications" className="mt-4">
            <Card>
              <CardHeader>
                <div className="flex justify-between items-center">
                  <div>
                    <CardTitle className="flex items-center gap-2">
                      <Bell className="h-5 w-5" />
                      Notification Delivery Logs
                    </CardTitle>
                    <CardDescription>
                      Track all notification deliveries and failures
                    </CardDescription>
                  </div>
                  <Button variant="outline" onClick={exportNotificationLogs}>
                    <Download className="h-4 w-4 mr-2" />
                    Export Logs
                  </Button>
                </div>

                {/* Notification Stats */}
                <div className="flex gap-4 mt-4">
                  <div className="p-3 bg-neutral-50 rounded-lg">
                    <p className="text-xs text-neutral-500">Total</p>
                    <p className="text-lg font-bold">{notificationStats.total || 0}</p>
                  </div>
                  <div className="p-3 bg-green-50 rounded-lg">
                    <p className="text-xs text-green-600">Delivered</p>
                    <p className="text-lg font-bold text-green-700">{notificationStats.delivered || 0}</p>
                  </div>
                  <div className="p-3 bg-blue-50 rounded-lg">
                    <p className="text-xs text-blue-600">Sent</p>
                    <p className="text-lg font-bold text-blue-700">{notificationStats.sent || 0}</p>
                  </div>
                  <div className="p-3 bg-red-50 rounded-lg">
                    <p className="text-xs text-red-600">Failed</p>
                    <p className="text-lg font-bold text-red-700">{notificationStats.failed || 0}</p>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Event Type</TableHead>
                      <TableHead>Subject</TableHead>
                      <TableHead>Recipient</TableHead>
                      <TableHead>Method</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Time</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {notificationLogs.slice(0, 50).map((log) => (
                      <TableRow key={log.id}>
                        <TableCell className="capitalize">{log.event_type?.replace(/_/g, ' ') || 'N/A'}</TableCell>
                        <TableCell className="max-w-xs truncate">{log.subject}</TableCell>
                        <TableCell>
                          <div>
                            <p className="font-medium">{log.user_name || 'N/A'}</p>
                            <p className="text-xs text-neutral-500">{log.user_email}</p>
                          </div>
                        </TableCell>
                        <TableCell>
                          <Badge variant="outline">{log.delivery_method}</Badge>
                        </TableCell>
                        <TableCell>{getDeliveryBadge(log.delivery_status)}</TableCell>
                        <TableCell className="text-sm">{formatDate(log.created_at)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </DashboardLayout>
  );
};

export default SystemOverview;
