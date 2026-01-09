import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  QrCode, Search, CheckCircle, XCircle, AlertTriangle, 
  Calendar, Award, User, ArrowLeft, Shield
} from 'lucide-react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const VerifyCertificate = () => {
  const [certificateNumber, setCertificateNumber] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleVerify = async (e) => {
    e.preventDefault();
    if (!certificateNumber.trim()) {
      setError('Please enter a certificate number');
      return;
    }

    setError('');
    setLoading(true);
    setResult(null);

    try {
      // Determine the verification endpoint based on certificate prefix
      const certNum = certificateNumber.trim();
      let endpoint = `/api/verify/${certNum}`;
      
      // If it starts with ACC-, it's an institution accreditation certificate
      if (certNum.toUpperCase().startsWith('ACC-')) {
        endpoint = `/api/verify/institution/${certNum}`;
      }
      
      const response = await axios.get(`${BACKEND_URL}${endpoint}`);
      setResult(response.data);
    } catch (err) {
      if (err.response?.status === 404) {
        setResult({ valid: false, message: 'Certificate not found' });
      } else {
        setError('Failed to verify certificate. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadge = (status) => {
    const statusLower = status?.toLowerCase();
    switch (statusLower) {
      case 'valid':
      case 'active':
        return (
          <span className="badge-success flex items-center gap-1">
            <CheckCircle className="h-3 w-3" />
            Valid
          </span>
        );
      case 'expired':
        return (
          <span className="badge-warning flex items-center gap-1">
            <AlertTriangle className="h-3 w-3" />
            Expired
          </span>
        );
      case 'suspended':
        return (
          <span className="badge-error flex items-center gap-1">
            <AlertTriangle className="h-3 w-3" />
            Suspended
          </span>
        );
      case 'cancelled':
      case 'revoked':
        return (
          <span className="badge-error flex items-center gap-1">
            <XCircle className="h-3 w-3" />
            {status}
          </span>
        );
      default:
        return (
          <span className="badge-neutral">{status || 'Unknown'}</span>
        );
    }
  };

  return (
    <div className="min-h-screen bg-neutral-50">
      {/* Header */}
      <header className="glass-header">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-3">
            <div className="w-10 h-10 bg-primary-900 rounded-lg flex items-center justify-center">
              <span className="text-white font-heading font-bold text-lg">ST</span>
            </div>
            <div className="hidden sm:block">
              <p className="font-heading font-bold text-primary-900 text-sm leading-tight">Suruhanjaya Tenaga</p>
              <p className="text-xs text-neutral-500">Energy Commission</p>
            </div>
          </Link>
          
          <div className="flex items-center gap-3">
            <Link to="/login">
              <Button variant="ghost">Sign In</Button>
            </Link>
            <Link to="/register">
              <Button className="bg-primary-900 hover:bg-primary-800">Register</Button>
            </Link>
          </div>
        </div>
      </header>

      <main className="py-12">
        <div className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8">
          <Link to="/" className="inline-flex items-center gap-2 text-neutral-600 hover:text-neutral-900 mb-8">
            <ArrowLeft size={16} />
            Back to Home
          </Link>

          <div className="text-center mb-8">
            <div className="w-16 h-16 bg-primary-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <QrCode className="h-8 w-8 text-primary-900" />
            </div>
            <h1 className="heading-section mb-2">Verify Certificate</h1>
            <p className="text-neutral-600">
              Enter the certificate number or scan the QR code to verify authenticity
            </p>
          </div>

          <Card className="mb-8">
            <CardContent className="pt-6">
              <form onSubmit={handleVerify} className="space-y-4">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-neutral-400" />
                  <Input
                    placeholder="Enter certificate number (e.g., ST-COMP-2024-XXXXXXXX)"
                    value={certificateNumber}
                    onChange={(e) => setCertificateNumber(e.target.value)}
                    className="pl-10 h-12"
                    data-testid="cert-number-input"
                  />
                </div>
                <Button 
                  type="submit" 
                  className="w-full bg-primary-900 hover:bg-primary-800 h-12"
                  disabled={loading}
                  data-testid="verify-btn"
                >
                  {loading ? 'Verifying...' : 'Verify Certificate'}
                </Button>
              </form>
            </CardContent>
          </Card>

          {error && (
            <Alert variant="destructive" className="mb-6">
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          {result && (
            <Card data-testid="verification-result">
              <CardHeader className={`${result.valid ? 'bg-secondary-50' : 'bg-red-50'} rounded-t-lg`}>
                <div className="flex items-center justify-between">
                  <CardTitle className="font-heading flex items-center gap-2">
                    {result.valid ? (
                      <>
                        <CheckCircle className="h-6 w-6 text-secondary-600" />
                        Certificate Verified
                      </>
                    ) : (
                      <>
                        <XCircle className="h-6 w-6 text-red-600" />
                        Verification Failed
                      </>
                    )}
                  </CardTitle>
                  {result.status && getStatusBadge(result.status)}
                </div>
                {!result.valid && (
                  <CardDescription className="text-red-600">
                    {result.message || 'This certificate could not be verified'}
                  </CardDescription>
                )}
              </CardHeader>
              
              {result.valid && (
                <CardContent className="pt-6">
                  <div className="space-y-4">
                    <div className="flex items-start gap-3">
                      <Award className="h-5 w-5 text-primary-900 mt-0.5" />
                      <div>
                        <p className="text-sm text-neutral-500">Certificate Number</p>
                        <p className="font-mono font-semibold" data-testid="result-cert-number">
                          {result.certificate_number}
                        </p>
                      </div>
                    </div>

                    <div className="flex items-start gap-3">
                      <User className="h-5 w-5 text-primary-900 mt-0.5" />
                      <div>
                        <p className="text-sm text-neutral-500">
                          {result.institution_name ? 'Institution Name' : 'Certificate Holder'}
                        </p>
                        <p className="font-semibold" data-testid="result-holder-name">
                          {result.institution_name || result.holder_name}
                        </p>
                      </div>
                    </div>

                    {result.registration_number && (
                      <div className="flex items-start gap-3">
                        <Shield className="h-5 w-5 text-primary-900 mt-0.5" />
                        <div>
                          <p className="text-sm text-neutral-500">Registration Number</p>
                          <p className="font-semibold" data-testid="result-reg-number">
                            {result.registration_number}
                          </p>
                        </div>
                      </div>
                    )}

                    {result.competency_class && (
                      <div className="flex items-start gap-3">
                        <Shield className="h-5 w-5 text-primary-900 mt-0.5" />
                        <div>
                          <p className="text-sm text-neutral-500">Competency Class</p>
                          <p className="font-semibold capitalize" data-testid="result-class">
                            {result.competency_class.replace(/_/g, ' ')}
                          </p>
                        </div>
                      </div>
                    )}

                    {result.institution_address && (
                      <div className="flex items-start gap-3">
                        <Shield className="h-5 w-5 text-primary-900 mt-0.5" />
                        <div>
                          <p className="text-sm text-neutral-500">Institution Address</p>
                          <p className="font-medium text-sm" data-testid="result-address">
                            {result.institution_address}
                          </p>
                        </div>
                      </div>
                    )}

                    <div className="grid grid-cols-2 gap-4 pt-4 border-t">
                      <div className="flex items-start gap-3">
                        <Calendar className="h-5 w-5 text-secondary-700 mt-0.5" />
                        <div>
                          <p className="text-sm text-neutral-500">Issue Date</p>
                          <p className="font-medium" data-testid="result-issue-date">
                            {new Date(result.issue_date).toLocaleDateString('en-MY', {
                              year: 'numeric',
                              month: 'long',
                              day: 'numeric'
                            })}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-start gap-3">
                        <Calendar className="h-5 w-5 text-red-600 mt-0.5" />
                        <div>
                          <p className="text-sm text-neutral-500">Expiry Date</p>
                          <p className="font-medium" data-testid="result-expiry-date">
                            {new Date(result.expiry_date).toLocaleDateString('en-MY', {
                              year: 'numeric',
                              month: 'long',
                              day: 'numeric'
                            })}
                          </p>
                        </div>
                      </div>
                    </div>
                  </div>
                </CardContent>
              )}
            </Card>
          )}

          {/* Info Section */}
          <div className="mt-12 text-center">
            <h3 className="font-heading font-semibold mb-4">How to Verify</h3>
            <div className="grid md:grid-cols-2 gap-4 text-left">
              <Card className="dashboard-card">
                <CardContent className="p-4">
                  <div className="flex items-start gap-3">
                    <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center flex-shrink-0">
                      <span className="text-primary-900 font-bold text-sm">1</span>
                    </div>
                    <div>
                      <p className="font-semibold text-sm">Scan QR Code</p>
                      <p className="text-xs text-neutral-600">Use your phone camera to scan the QR code on the certificate</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
              <Card className="dashboard-card">
                <CardContent className="p-4">
                  <div className="flex items-start gap-3">
                    <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center flex-shrink-0">
                      <span className="text-primary-900 font-bold text-sm">2</span>
                    </div>
                    <div>
                      <p className="font-semibold text-sm">Enter Number</p>
                      <p className="text-xs text-neutral-600">Or manually enter the certificate number in the search box above</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};

export default VerifyCertificate;
