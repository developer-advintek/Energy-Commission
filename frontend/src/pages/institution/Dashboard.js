import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  Building2, Users, FileText, Award, Calendar, AlertTriangle,
  Loader2, CheckCircle, Clock, XCircle, Upload
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';
import { useNavigate } from 'react-router-dom';

const InstitutionDashboard = () => {
  const { api } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [institution, setInstitution] = useState(null);
  const [stats, setStats] = useState({});

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get('/institution/dashboard');
      setInstitution(response.data.institution);
      setStats(response.data.stats || {});
    } catch (error) {
      console.error('Failed to fetch dashboard:', error);
      toast.error('Failed to load dashboard');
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
      return format(parseISO(dateStr), 'dd MMM yyyy');
    } catch {
      return dateStr;
    }
  };

  const getStatusBadge = (status) => {
    const config = {
      pending: { class: 'bg-yellow-100 text-yellow-700', label: 'Pending Activation', icon: Clock },
      active: { class: 'bg-blue-100 text-blue-700', label: 'Account Activated', icon: CheckCircle },
      under_review: { class: 'bg-purple-100 text-purple-700', label: 'Under Review (Audit)', icon: Clock },
      approved: { class: 'bg-green-100 text-green-700', label: 'Accreditation Approved', icon: CheckCircle },
      accredited: { class: 'bg-green-100 text-green-700', label: 'Accredited Institution', icon: Award },
      rejected: { class: 'bg-red-100 text-red-700', label: 'Rejected', icon: XCircle },
      suspended: { class: 'bg-orange-100 text-orange-700', label: 'Suspended', icon: AlertTriangle },
      revoked: { class: 'bg-red-100 text-red-700', label: 'Revoked', icon: XCircle }
    };
    const c = config[status] || { class: 'bg-neutral-100 text-neutral-600', label: status, icon: Clock };
    const Icon = c.icon;
    return (
      <Badge className={`${c.class} text-sm px-3 py-1`}>
        <Icon className="h-4 w-4 mr-1" />
        {c.label}
      </Badge>
    );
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

  if (!institution) {
    return (
      <DashboardLayout>
        <div className="text-center py-12">
          <Building2 className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
          <h3 className="font-heading font-semibold text-lg mb-2">No Institution Found</h3>
          <p className="text-neutral-500">Your account is not linked to an institution.</p>
        </div>
      </DashboardLayout>
    );
  }

  const isPending = institution.accreditation_status === 'pending';
  const isAccredited = institution.accreditation_status === 'approved' || institution.accreditation_status === 'accredited';

  return (
    <DashboardLayout>
      <div className="space-y-6" data-testid="institution-dashboard">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="heading-section">{institution.name}</h1>
            <div className="flex items-center gap-3 mt-2">
              {getStatusBadge(institution.accreditation_status)}
              <span className="text-sm text-neutral-500">ID: {institution.id}</span>
            </div>
          </div>
          {isAccredited && (
            <Button onClick={() => navigate('/institution/batches/new')}>
              <Upload className="h-4 w-4 mr-2" />
              Upload Student Batch
            </Button>
          )}
        </div>

        {/* Pending Status Alert */}
        {isPending && (
          <Alert className="border-yellow-200 bg-yellow-50">
            <Clock className="h-4 w-4 text-yellow-600" />
            <AlertDescription className="text-yellow-700">
              Your institution registration is pending approval by ST Energy Commission.
              You will be notified once your application is reviewed.
            </AlertDescription>
          </Alert>
        )}

        {/* Stats Cards */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <Building2 className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.active_courses || 0}</p>
                  <p className="text-sm text-neutral-500">Accredited Courses</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <Users className="h-5 w-5 text-blue-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.total_students || 0}</p>
                  <p className="text-sm text-neutral-500">Total Students</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                  <FileText className="h-5 w-5 text-green-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.student_batches || 0}</p>
                  <p className="text-sm text-neutral-500">Student Batches</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                  <Calendar className="h-5 w-5 text-yellow-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{stats.pending_audits || 0}</p>
                  <p className="text-sm text-neutral-500">Pending Audits</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Institution Details */}
        <Card>
          <CardHeader>
            <CardTitle>Institution Details</CardTitle>
            <CardDescription>Your registered institution information</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-4">
                <div>
                  <p className="text-sm text-neutral-500">Institution ID</p>
                  <p className="font-mono font-medium">{institution.id}</p>
                </div>
                <div>
                  <p className="text-sm text-neutral-500">Registration Number</p>
                  <p className="font-medium">{institution.registration_number}</p>
                </div>
                <div>
                  <p className="text-sm text-neutral-500">Contact Person</p>
                  <p className="font-medium">{institution.contact_person}</p>
                </div>
                <div>
                  <p className="text-sm text-neutral-500">Phone</p>
                  <p className="font-medium">{institution.phone}</p>
                </div>
              </div>
              <div className="space-y-4">
                <div>
                  <p className="text-sm text-neutral-500">Email</p>
                  <p className="font-medium">{institution.email}</p>
                </div>
                <div>
                  <p className="text-sm text-neutral-500">Website</p>
                  <p className="font-medium">{institution.website || 'N/A'}</p>
                </div>
                <div>
                  <p className="text-sm text-neutral-500">Address</p>
                  <p className="font-medium">{institution.address}</p>
                </div>
                <div>
                  <p className="text-sm text-neutral-500">Registered Date</p>
                  <p className="font-medium">{formatDate(institution.created_at)}</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Quick Actions */}
        {isAccredited && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card className="hover:shadow-md transition-shadow cursor-pointer" onClick={() => navigate('/institution/batches')}>
              <CardContent className="p-6 text-center">
                <Users className="h-8 w-8 text-primary-700 mx-auto mb-3" />
                <h3 className="font-heading font-semibold">Student Batches</h3>
                <p className="text-sm text-neutral-500 mt-1">Manage student batch uploads</p>
              </CardContent>
            </Card>
            
            <Card className="hover:shadow-md transition-shadow cursor-pointer" onClick={() => navigate('/institution/audits')}>
              <CardContent className="p-6 text-center">
                <FileText className="h-8 w-8 text-blue-700 mx-auto mb-3" />
                <h3 className="font-heading font-semibold">Audit Records</h3>
                <p className="text-sm text-neutral-500 mt-1">View audit schedules and reports</p>
              </CardContent>
            </Card>
            
            <Card className="hover:shadow-md transition-shadow cursor-pointer" onClick={() => navigate('/institution/certificate')}>
              <CardContent className="p-6 text-center">
                <Award className="h-8 w-8 text-green-700 mx-auto mb-3" />
                <h3 className="font-heading font-semibold">Accreditation Certificate</h3>
                <p className="text-sm text-neutral-500 mt-1">Download your certificate</p>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};

export default InstitutionDashboard;
