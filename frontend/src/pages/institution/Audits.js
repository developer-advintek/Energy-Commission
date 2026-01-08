import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../../components/ui/dialog';
import { Textarea } from '../../components/ui/textarea';
import { Label } from '../../components/ui/label';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  ClipboardCheck, Calendar, CheckCircle, Clock, XCircle,
  Loader2, FileText, AlertTriangle, Upload, User, MapPin, Phone, Mail, Info
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const InstitutionAudits = () => {
  const { api } = useAuth();
  const [loading, setLoading] = useState(true);
  const [audits, setAudits] = useState([]);
  const [cars, setCars] = useState([]);
  
  // Evidence modal
  const [evidenceModal, setEvidenceModal] = useState(false);
  const [selectedCar, setSelectedCar] = useState(null);
  const [evidenceDescription, setEvidenceDescription] = useState('');
  const [evidenceFile, setEvidenceFile] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [auditsRes, carsRes] = await Promise.all([
        api.get('/institution/audits'),
        api.get('/institution/cars').catch(() => ({ data: { cars: [] } }))
      ]);
      setAudits(auditsRes.data.audits || []);
      setCars(carsRes.data.cars || []);
    } catch (error) {
      console.error('Failed to fetch data:', error);
      toast.error('Failed to load audit data');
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
      scheduled: { class: 'bg-blue-100 text-blue-700', label: 'Scheduled', icon: Calendar },
      in_progress: { class: 'bg-yellow-100 text-yellow-700', label: 'In Progress', icon: Clock },
      completed: { class: 'bg-green-100 text-green-700', label: 'Completed', icon: CheckCircle },
      cancelled: { class: 'bg-red-100 text-red-700', label: 'Cancelled', icon: XCircle }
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

  const getCARStatusBadge = (status) => {
    const config = {
      open: { class: 'bg-red-100 text-red-700', label: 'Open' },
      evidence_submitted: { class: 'bg-blue-100 text-blue-700', label: 'Evidence Submitted' },
      under_review: { class: 'bg-yellow-100 text-yellow-700', label: 'Under Review' },
      closed: { class: 'bg-green-100 text-green-700', label: 'Closed' },
      reopened: { class: 'bg-orange-100 text-orange-700', label: 'Reopened' }
    };
    const c = config[status] || { class: 'bg-neutral-100 text-neutral-600', label: status };
    return <Badge className={c.class}>{c.label}</Badge>;
  };

  const openEvidenceModal = (car) => {
    setSelectedCar(car);
    setEvidenceDescription('');
    setEvidenceFile(null);
    setEvidenceModal(true);
  };

  const submitEvidence = async () => {
    if (!evidenceFile || !evidenceDescription.trim()) {
      toast.error('Please provide description and file');
      return;
    }
    
    setSubmitting(true);
    try {
      const formData = new FormData();
      formData.append('file', evidenceFile);
      formData.append('description', evidenceDescription);
      
      await api.post(`/institution/cars/${selectedCar.id}/evidence?description=${encodeURIComponent(evidenceDescription)}`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      toast.success('Evidence submitted successfully');
      setEvidenceModal(false);
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit evidence');
    } finally {
      setSubmitting(false);
    }
  };

  // Stats
  const scheduled = audits.filter(a => a.status === 'scheduled').length;
  const completed = audits.filter(a => a.status === 'completed').length;
  const openCars = cars.filter(c => c.status === 'open' || c.status === 'reopened').length;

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
      <div className="space-y-6" data-testid="institution-audits">
        {/* Header */}
        <div>
          <h1 className="heading-section">Audit Records</h1>
          <p className="text-neutral-600 mt-1">View your audit history and respond to corrective actions</p>
        </div>

        {/* Open CARs Alert */}
        {openCars > 0 && (
          <Alert className="border-red-200 bg-red-50">
            <AlertTriangle className="h-4 w-4 text-red-600" />
            <AlertDescription className="text-red-700">
              You have <strong>{openCars}</strong> open Corrective Action Request(s) requiring attention.
              Please submit evidence to address the non-compliance issues.
            </AlertDescription>
          </Alert>
        )}

        {/* Stats */}
        <div className="grid grid-cols-3 gap-4">
          <Card className="stat-card border-blue-200">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <Calendar className="h-5 w-5 text-blue-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-blue-700">{scheduled}</p>
                  <p className="text-sm text-neutral-500">Upcoming Audits</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card border-green-200">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                  <CheckCircle className="h-5 w-5 text-green-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-green-700">{completed}</p>
                  <p className="text-sm text-neutral-500">Completed Audits</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card border-red-200">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-red-100 rounded-lg flex items-center justify-center">
                  <AlertTriangle className="h-5 w-5 text-red-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-red-700">{openCars}</p>
                  <p className="text-sm text-neutral-500">Open CARs</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* CARs Section */}
        {cars.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <AlertTriangle className="h-5 w-5 text-red-600" />
                Corrective Action Requests
              </CardTitle>
              <CardDescription>Non-compliance issues requiring your response</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {cars.map((car) => (
                  <Card key={car.id} className="bg-neutral-50" data-testid={`car-${car.id}`}>
                    <CardContent className="p-4">
                      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-2">
                            {getCARStatusBadge(car.status)}
                            <Badge className={car.severity === 'critical' ? 'bg-red-100 text-red-700' : car.severity === 'high' ? 'bg-orange-100 text-orange-700' : 'bg-yellow-100 text-yellow-700'}>
                              {car.severity} severity
                            </Badge>
                          </div>
                          <p className="font-medium">{car.non_compliance_description}</p>
                          <p className="text-sm text-neutral-500 mt-1">
                            Due: {formatDate(car.due_date)}
                          </p>
                        </div>
                        {(car.status === 'open' || car.status === 'reopened') && (
                          <Button onClick={() => openEvidenceModal(car)} data-testid={`submit-evidence-${car.id}`}>
                            <Upload className="h-4 w-4 mr-2" />
                            Submit Evidence
                          </Button>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Audits List */}
        <Card>
          <CardHeader>
            <CardTitle>Audit History</CardTitle>
            <CardDescription>Scheduled and completed audits for your institution</CardDescription>
          </CardHeader>
          <CardContent>
            {audits.length === 0 ? (
              <div className="text-center py-12">
                <ClipboardCheck className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                <h3 className="font-heading font-semibold text-lg mb-2">No Audits</h3>
                <p className="text-neutral-500">No audits have been scheduled for your institution yet.</p>
              </div>
            ) : (
              <div className="space-y-4">
                {audits.map((audit) => (
                  <Card key={audit.id} className="overflow-hidden" data-testid={`audit-${audit.id}`}>
                    <div className="flex">
                      <div className={`w-2 ${audit.status === 'scheduled' ? 'bg-blue-500' : audit.status === 'completed' ? 'bg-green-500' : 'bg-yellow-500'}`} />
                      <CardContent className="p-4 flex-1">
                        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                          <div>
                            <div className="flex items-center gap-2 mb-2">
                              {getStatusBadge(audit.status)}
                              <Badge variant="outline" className="capitalize">{audit.audit_type}</Badge>
                            </div>
                            <p className="text-neutral-500">
                              <Calendar className="h-4 w-4 inline mr-1" />
                              {formatDate(audit.scheduled_date)}
                            </p>
                            {audit.auditor_name && (
                              <p className="text-sm text-neutral-400 mt-1">
                                Auditor: {audit.auditor_name}
                              </p>
                            )}
                          </div>
                          {audit.report && (
                            <div className="text-right">
                              <p className="text-sm text-neutral-500">Score</p>
                              <p className="text-2xl font-bold text-primary-700">{audit.report.overall_score}%</p>
                              <Badge className={audit.report.compliance_status === 'compliant' ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'}>
                                {audit.report.compliance_status}
                              </Badge>
                            </div>
                          )}
                        </div>
                      </CardContent>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Evidence Submission Modal */}
      <Dialog open={evidenceModal} onOpenChange={setEvidenceModal}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Submit Evidence</DialogTitle>
            <DialogDescription>
              Provide evidence to address the non-compliance issue
            </DialogDescription>
          </DialogHeader>
          
          {selectedCar && (
            <div className="space-y-4 py-4">
              <div className="p-3 bg-red-50 rounded-lg">
                <p className="text-sm text-neutral-500">Non-Compliance Issue</p>
                <p className="font-medium">{selectedCar.non_compliance_description}</p>
                <p className="text-sm text-neutral-500 mt-1">Due: {formatDate(selectedCar.due_date)}</p>
              </div>
              
              <div className="space-y-2">
                <Label>Description *</Label>
                <Textarea
                  placeholder="Describe the corrective action taken..."
                  value={evidenceDescription}
                  onChange={(e) => setEvidenceDescription(e.target.value)}
                  rows={3}
                />
              </div>
              
              <div className="space-y-2">
                <Label>Evidence File *</Label>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png,.doc,.docx"
                  onChange={(e) => setEvidenceFile(e.target.files[0])}
                  className="w-full p-2 border rounded-md"
                />
                <p className="text-xs text-neutral-500">PDF, images, or documents</p>
              </div>
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setEvidenceModal(false)}>Cancel</Button>
            <Button onClick={submitEvidence} disabled={submitting}>
              {submitting ? (
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              ) : (
                <Upload className="h-4 w-4 mr-2" />
              )}
              Submit Evidence
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default InstitutionAudits;
