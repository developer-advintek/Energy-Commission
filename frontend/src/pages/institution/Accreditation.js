import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  Award, Building2, FileText, CheckCircle, Clock, XCircle,
  Loader2, Download, AlertTriangle, Upload, Calendar
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const InstitutionAccreditation = () => {
  const { api } = useAuth();
  const [loading, setLoading] = useState(true);
  const [institution, setInstitution] = useState(null);
  const [applications, setApplications] = useState([]);
  const [certificate, setCertificate] = useState(null);
  const [downloading, setDownloading] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [dashRes, appsRes, certRes] = await Promise.all([
        api.get('/institution/dashboard'),
        api.get('/institution/accreditation-applications').catch(() => ({ data: { applications: [] } })),
        api.get('/institution/accreditation-certificate').catch(() => ({ data: { certificate: null } }))
      ]);
      setInstitution(dashRes.data.institution);
      setApplications(appsRes.data.applications || []);
      setCertificate(certRes.data.certificate);
    } catch (error) {
      console.error('Failed to fetch data:', error);
      toast.error('Failed to load accreditation data');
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
      pending: { class: 'bg-yellow-100 text-yellow-700', label: 'Pending Review', icon: Clock },
      approved: { class: 'bg-green-100 text-green-700', label: 'Accredited', icon: CheckCircle },
      accredited: { class: 'bg-green-100 text-green-700', label: 'Accredited', icon: CheckCircle },
      rejected: { class: 'bg-red-100 text-red-700', label: 'Rejected', icon: XCircle },
      suspended: { class: 'bg-orange-100 text-orange-700', label: 'Suspended', icon: AlertTriangle },
      revoked: { class: 'bg-red-100 text-red-700', label: 'Revoked', icon: XCircle },
      amendment_required: { class: 'bg-blue-100 text-blue-700', label: 'Amendment Required', icon: FileText }
    };
    const c = config[status] || { class: 'bg-neutral-100 text-neutral-600', label: status, icon: Clock };
    const Icon = c.icon;
    return (
      <Badge className={c.class}>
        <Icon className="h-3 w-3 mr-1" />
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

  const status = institution.accreditation_status;
  const isAccredited = status === 'approved' || status === 'accredited';
  const isPending = status === 'pending';
  const isRejected = status === 'rejected';
  const isSuspended = status === 'suspended' || status === 'revoked';

  const handleDownloadCertificate = async () => {
    setDownloading(true);
    try {
      const response = await api.get('/institution/accreditation-certificate/pdf', {
        responseType: 'blob'
      });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `accreditation_certificate_${certificate?.certificate_number || 'cert'}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      toast.success('Certificate downloaded successfully');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to download certificate');
    } finally {
      setDownloading(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-6" data-testid="institution-accreditation">
        {/* Header */}
        <div>
          <h1 className="heading-section">Accreditation Status</h1>
          <p className="text-neutral-600 mt-1">View your institution accreditation status and certificates</p>
        </div>

        {/* Current Status Card */}
        <Card className={`border-2 ${isAccredited ? 'border-green-200 bg-green-50' : isPending ? 'border-yellow-200 bg-yellow-50' : isSuspended ? 'border-red-200 bg-red-50' : 'border-neutral-200'}`}>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className={`w-16 h-16 rounded-xl flex items-center justify-center ${isAccredited ? 'bg-green-100' : isPending ? 'bg-yellow-100' : 'bg-neutral-100'}`}>
                  <Award className={`h-8 w-8 ${isAccredited ? 'text-green-700' : isPending ? 'text-yellow-700' : 'text-neutral-500'}`} />
                </div>
                <div>
                  <CardTitle className="text-xl">{institution.name}</CardTitle>
                  <CardDescription>Registration No: {institution.registration_number}</CardDescription>
                </div>
              </div>
              {getStatusBadge(status)}
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div>
                <p className="text-sm text-neutral-500">Institution ID</p>
                <p className="font-mono font-medium text-sm">{institution.id}</p>
              </div>
              <div>
                <p className="text-sm text-neutral-500">Registration Date</p>
                <p className="font-medium">{formatDate(institution.created_at)}</p>
              </div>
              <div>
                <p className="text-sm text-neutral-500">Contact Person</p>
                <p className="font-medium">{institution.contact_person}</p>
              </div>
            </div>

            {/* Status-specific messages */}
            {isPending && (
              <Alert className="mt-4 border-yellow-200 bg-yellow-50">
                <Clock className="h-4 w-4 text-yellow-600" />
                <AlertDescription className="text-yellow-700">
                  Your institution registration is being reviewed by ST Energy Commission.
                  You will be notified once a decision is made.
                </AlertDescription>
              </Alert>
            )}

            {isAccredited && (
              <Alert className="mt-4 border-green-200 bg-green-50">
                <CheckCircle className="h-4 w-4 text-green-600" />
                <AlertDescription className="text-green-700">
                  Your institution is accredited by ST Energy Commission.
                  You can upload student batches and access all institution features.
                </AlertDescription>
              </Alert>
            )}

            {isRejected && (
              <Alert className="mt-4 border-red-200 bg-red-50">
                <XCircle className="h-4 w-4 text-red-600" />
                <AlertDescription className="text-red-700">
                  Your accreditation application was rejected.
                  {institution.accreditation_notes && (
                    <span className="block mt-1">Reason: {institution.accreditation_notes}</span>
                  )}
                  Please contact ST Energy Commission for more information.
                </AlertDescription>
              </Alert>
            )}

            {isSuspended && (
              <Alert className="mt-4 border-red-200 bg-red-50">
                <AlertTriangle className="h-4 w-4 text-red-600" />
                <AlertDescription className="text-red-700">
                  Your institution accreditation has been {status}.
                  {institution.accreditation_notes && (
                    <span className="block mt-1">Reason: {institution.accreditation_notes}</span>
                  )}
                  Please contact ST Energy Commission to resolve this issue.
                </AlertDescription>
              </Alert>
            )}
          </CardContent>
        </Card>

        {/* Accreditation Certificate Download (if accredited) */}
        {isAccredited && certificate && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Award className="h-5 w-5 text-green-600" />
                Accreditation Certificate
              </CardTitle>
              <CardDescription>Download your official accreditation certificate</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex items-center justify-between p-4 bg-green-50 rounded-lg border border-green-200">
                <div className="flex items-center gap-4">
                  <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center">
                    <FileText className="h-6 w-6 text-green-700" />
                  </div>
                  <div>
                    <p className="font-medium">Accreditation Certificate</p>
                    <p className="text-sm text-neutral-500">
                      Certificate No: {certificate.certificate_number}
                    </p>
                    <p className="text-sm text-neutral-500">
                      Valid until: {formatDate(certificate.expiry_date)}
                    </p>
                  </div>
                </div>
                <Button 
                  className="bg-green-600 hover:bg-green-700"
                  onClick={handleDownloadCertificate}
                  disabled={downloading}
                >
                  {downloading ? (
                    <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  ) : (
                    <Download className="h-4 w-4 mr-2" />
                  )}
                  Download PDF
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Certificate pending (accredited but no certificate yet) */}
        {isAccredited && !certificate && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Award className="h-5 w-5 text-yellow-600" />
                Accreditation Certificate
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Alert className="border-yellow-200 bg-yellow-50">
                <Clock className="h-4 w-4 text-yellow-600" />
                <AlertDescription className="text-yellow-700">
                  Your institution has been approved. The accreditation certificate will be issued by ST Energy Commission shortly.
                </AlertDescription>
              </Alert>
            </CardContent>
          </Card>
        )}

        {/* Institution Details */}
        <Card>
          <CardHeader>
            <CardTitle>Institution Details</CardTitle>
            <CardDescription>Information submitted during registration</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-4">
                <div>
                  <p className="text-sm text-neutral-500">Address</p>
                  <p className="font-medium">{institution.address}</p>
                </div>
                <div>
                  <p className="text-sm text-neutral-500">Phone</p>
                  <p className="font-medium">{institution.phone}</p>
                </div>
                <div>
                  <p className="text-sm text-neutral-500">Email</p>
                  <p className="font-medium">{institution.email}</p>
                </div>
              </div>
              <div className="space-y-4">
                <div>
                  <p className="text-sm text-neutral-500">Website</p>
                  <p className="font-medium">{institution.website || 'N/A'}</p>
                </div>
                <div>
                  <p className="text-sm text-neutral-500">Contact Person</p>
                  <p className="font-medium">{institution.contact_person}</p>
                </div>
                {institution.accreditation_notes && (
                  <div>
                    <p className="text-sm text-neutral-500">Notes from ST Commission</p>
                    <p className="font-medium">{institution.accreditation_notes}</p>
                  </div>
                )}
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Accreditation History */}
        {applications.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle>Accreditation History</CardTitle>
              <CardDescription>Previous applications and status changes</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {applications.map((app) => (
                  <div key={app.id} className="flex items-center justify-between p-4 bg-neutral-50 rounded-lg">
                    <div className="flex items-center gap-4">
                      <Calendar className="h-5 w-5 text-neutral-400" />
                      <div>
                        <p className="font-medium">{app.course_name || 'General Accreditation'}</p>
                        <p className="text-sm text-neutral-500">Applied: {formatDate(app.created_at)}</p>
                      </div>
                    </div>
                    {getStatusBadge(app.status)}
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Help Card */}
        <Card className="bg-blue-50 border-blue-200">
          <CardContent className="p-4">
            <div className="flex items-start gap-3">
              <Building2 className="h-5 w-5 text-blue-600 mt-0.5" />
              <div>
                <h4 className="font-medium text-blue-900">Need Help?</h4>
                <p className="text-sm text-blue-700 mt-1">
                  For questions about your accreditation status or to request amendments,
                  please contact ST Energy Commission at{' '}
                  <a href="mailto:accreditation@st.gov.my" className="underline">accreditation@st.gov.my</a>
                  {' '}or call +60-3-8870-8888.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </DashboardLayout>
  );
};

export default InstitutionAccreditation;
