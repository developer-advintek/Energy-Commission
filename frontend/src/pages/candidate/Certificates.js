import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  Award, Download, ExternalLink, Loader2, Calendar, 
  CheckCircle, AlertTriangle, Clock, ShieldCheck, QrCode
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO, differenceInDays } from 'date-fns';

const CertificatesPage = () => {
  const { api } = useAuth();
  const [certificates, setCertificates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [downloadingId, setDownloadingId] = useState(null);

  useEffect(() => {
    const fetchCertificates = async () => {
      try {
        const response = await api.get('/candidate/certificates');
        setCertificates(response.data.certificates || []);
      } catch (error) {
        console.error('Failed to fetch certificates:', error);
        toast.error('Failed to load certificates');
      } finally {
        setLoading(false);
      }
    };
    fetchCertificates();
  }, [api]);

  const handleDownloadCertificate = async (certificate) => {
    setDownloadingId(certificate.id);
    try {
      const response = await api.get(`/candidate/certificates/${certificate.id}/pdf`, {
        responseType: 'blob'
      });
      
      // Create download link
      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `certificate_${certificate.certificate_number}.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      
      toast.success('Certificate downloaded successfully');
    } catch (error) {
      console.error('Download error:', error);
      toast.error('Failed to download certificate');
    } finally {
      setDownloadingId(null);
    }
  };

  const getStatusConfig = (status, expiryDate) => {
    // Check if expired by date
    const daysUntilExpiry = expiryDate ? differenceInDays(parseISO(expiryDate), new Date()) : 0;
    
    if (daysUntilExpiry < 0) {
      return { 
        badge: 'bg-red-100 text-red-700', 
        label: 'Expired', 
        icon: AlertTriangle,
        iconColor: 'text-red-600'
      };
    }
    
    if (daysUntilExpiry <= 60) {
      return { 
        badge: 'bg-yellow-100 text-yellow-700', 
        label: 'Expiring Soon', 
        icon: Clock,
        iconColor: 'text-yellow-600'
      };
    }
    
    switch (status) {
      case 'active':
        return { 
          badge: 'bg-green-100 text-green-700', 
          label: 'Active', 
          icon: CheckCircle,
          iconColor: 'text-green-600'
        };
      case 'suspended':
        return { 
          badge: 'bg-orange-100 text-orange-700', 
          label: 'Suspended', 
          icon: AlertTriangle,
          iconColor: 'text-orange-600'
        };
      case 'revoked':
        return { 
          badge: 'bg-red-100 text-red-700', 
          label: 'Revoked', 
          icon: AlertTriangle,
          iconColor: 'text-red-600'
        };
      default:
        return { 
          badge: 'bg-neutral-100 text-neutral-700', 
          label: status, 
          icon: Clock,
          iconColor: 'text-neutral-600'
        };
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    try {
      return format(parseISO(dateString), 'dd MMM yyyy');
    } catch {
      return dateString.slice(0, 10);
    }
  };

  const getDaysUntilExpiry = (expiryDate) => {
    if (!expiryDate) return null;
    try {
      return differenceInDays(parseISO(expiryDate), new Date());
    } catch {
      return null;
    }
  };

  // Count active certificates
  const activeCertificates = certificates.filter(c => {
    const days = getDaysUntilExpiry(c.expiry_date);
    return c.status === 'active' && (days === null || days >= 0);
  });

  const expiringCertificates = certificates.filter(c => {
    const days = getDaysUntilExpiry(c.expiry_date);
    return days !== null && days >= 0 && days <= 60;
  });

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
      <div className="space-y-6" data-testid="certificates-page">
        {/* Header */}
        <div>
          <h1 className="heading-section">My Certificates</h1>
          <p className="text-neutral-600 mt-1">View and download your competency certificates</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <Award className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{certificates.length}</p>
                  <p className="text-sm text-neutral-500">Total Certificates</p>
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
                  <p className="text-2xl font-heading font-bold">{activeCertificates.length}</p>
                  <p className="text-sm text-neutral-500">Active</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                  <Clock className="h-5 w-5 text-yellow-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{expiringCertificates.length}</p>
                  <p className="text-sm text-neutral-500">Expiring Soon</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <ShieldCheck className="h-5 w-5 text-blue-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">
                    {certificates.filter(c => c.status === 'active').length}
                  </p>
                  <p className="text-sm text-neutral-500">Valid</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Expiring Soon Alert */}
        {expiringCertificates.length > 0 && (
          <Alert className="border-yellow-200 bg-yellow-50">
            <AlertTriangle className="h-4 w-4 text-yellow-600" />
            <AlertDescription className="text-yellow-700">
              You have {expiringCertificates.length} certificate(s) expiring within the next 60 days. 
              Consider applying for renewal to maintain your competency status.
            </AlertDescription>
          </Alert>
        )}

        {/* Certificates List */}
        {certificates.length === 0 ? (
          <Card>
            <CardContent className="p-8 text-center">
              <Award className="h-16 w-16 mx-auto text-neutral-300 mb-4" />
              <h3 className="text-lg font-semibold text-neutral-700 mb-2">No Certificates Yet</h3>
              <p className="text-neutral-500 mb-4">
                Complete your exams to receive your competency certificates.
              </p>
              <Button variant="outline" onClick={() => window.location.href = '/candidate/applications'}>
                View My Applications
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="grid gap-4">
            {certificates.map((certificate) => {
              const statusConfig = getStatusConfig(certificate.status, certificate.expiry_date);
              const daysUntilExpiry = getDaysUntilExpiry(certificate.expiry_date);
              const StatusIcon = statusConfig.icon;

              return (
                <Card key={certificate.id} className="overflow-hidden" data-testid={`certificate-card-${certificate.id}`}>
                  <div className="flex flex-col lg:flex-row">
                    {/* Certificate Visual */}
                    <div className="lg:w-48 p-6 bg-gradient-to-br from-primary-900 to-primary-700 flex items-center justify-center">
                      <div className="text-center text-white">
                        <Award className="h-12 w-12 mx-auto mb-2" />
                        <p className="text-xs opacity-80">CERTIFICATE OF</p>
                        <p className="font-bold">COMPETENCY</p>
                      </div>
                    </div>

                    {/* Certificate Details */}
                    <div className="flex-1 p-6">
                      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-2">
                            <h3 className="text-lg font-semibold">{certificate.exam_type_name}</h3>
                            <Badge className={statusConfig.badge}>
                              <StatusIcon className={`h-3 w-3 mr-1 ${statusConfig.iconColor}`} />
                              {statusConfig.label}
                            </Badge>
                          </div>
                          
                          <p className="text-sm text-neutral-500 mb-4">
                            Competency Class: <span className="font-medium text-neutral-700">
                              {certificate.competency_class?.replace(/_/g, ' ').toUpperCase() || 'N/A'}
                            </span>
                          </p>

                          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-sm">
                            <div>
                              <p className="text-neutral-500">Certificate No.</p>
                              <p className="font-medium font-mono">{certificate.certificate_number}</p>
                            </div>
                            <div>
                              <p className="text-neutral-500">Issue Date</p>
                              <p className="font-medium">{formatDate(certificate.issue_date)}</p>
                            </div>
                            <div>
                              <p className="text-neutral-500">Valid Until</p>
                              <p className={`font-medium ${daysUntilExpiry !== null && daysUntilExpiry <= 60 ? 'text-yellow-600' : ''}`}>
                                {formatDate(certificate.expiry_date)}
                              </p>
                            </div>
                            <div>
                              <p className="text-neutral-500">Score</p>
                              <p className="font-medium text-green-600">{certificate.score?.toFixed(1)}%</p>
                            </div>
                            {daysUntilExpiry !== null && daysUntilExpiry >= 0 && (
                              <div className="col-span-2">
                                <p className="text-neutral-500">Time Remaining</p>
                                <p className={`font-medium ${daysUntilExpiry <= 60 ? 'text-yellow-600' : 'text-green-600'}`}>
                                  {daysUntilExpiry} days
                                </p>
                              </div>
                            )}
                          </div>
                        </div>

                        {/* Actions */}
                        <div className="flex flex-row sm:flex-col gap-2">
                          <Button
                            onClick={() => handleDownloadCertificate(certificate)}
                            disabled={downloadingId === certificate.id}
                            className="flex-1 sm:flex-none"
                            data-testid={`download-cert-${certificate.id}`}
                          >
                            {downloadingId === certificate.id ? (
                              <Loader2 className="h-4 w-4 animate-spin mr-2" />
                            ) : (
                              <Download className="h-4 w-4 mr-2" />
                            )}
                            Download PDF
                          </Button>
                          <Button
                            variant="outline"
                            onClick={() => window.open(`/verify/${certificate.certificate_number}`, '_blank')}
                            className="flex-1 sm:flex-none"
                          >
                            <QrCode className="h-4 w-4 mr-2" />
                            Verify
                          </Button>
                        </div>
                      </div>
                    </div>
                  </div>
                </Card>
              );
            })}
          </div>
        )}

        {/* Info Section */}
        <Card className="bg-blue-50 border-blue-200">
          <CardContent className="p-4">
            <div className="flex items-start gap-3">
              <ShieldCheck className="h-5 w-5 text-blue-600 mt-0.5" />
              <div>
                <h4 className="font-medium text-blue-900">Certificate Verification</h4>
                <p className="text-sm text-blue-700 mt-1">
                  All certificates include a QR code that can be scanned for instant verification. 
                  Third parties can also verify certificates using the certificate number at our 
                  public verification portal.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </DashboardLayout>
  );
};

export default CertificatesPage;
