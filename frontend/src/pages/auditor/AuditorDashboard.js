import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../../components/ui/dialog';
import { Textarea } from '../../components/ui/textarea';
import { Label } from '../../components/ui/label';
import { RadioGroup, RadioGroupItem } from '../../components/ui/radio-group';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  ClipboardCheck, Building2, Calendar, CheckCircle, Clock, XCircle,
  Loader2, Play, FileText, AlertTriangle, ChevronRight
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';
import { useNavigate } from 'react-router-dom';

const AuditorDashboard = () => {
  const { api } = useAuth();
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [audits, setAudits] = useState([]);
  
  // Audit detail modal
  const [selectedAudit, setSelectedAudit] = useState(null);
  const [detailModal, setDetailModal] = useState(false);
  const [checklistResponses, setChecklistResponses] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [overallRemarks, setOverallRemarks] = useState('');
  const [recommendations, setRecommendations] = useState('');

  const fetchAudits = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get('/auditor/audits');
      setAudits(response.data.audits || []);
    } catch (error) {
      console.error('Failed to fetch audits:', error);
      toast.error('Failed to load audits');
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    fetchAudits();
  }, [fetchAudits]);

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

  const openAuditDetail = async (audit) => {
    setSelectedAudit(audit);
    setDetailModal(true);
    
    // Initialize checklist responses
    const responses = {};
    const template = audit.checklist_template || [];
    template.forEach(section => {
      section.items.forEach(item => {
        responses[item.id] = { response: '', remarks: '' };
      });
    });
    setChecklistResponses(responses);
    setOverallRemarks('');
    setRecommendations('');
  };

  const startAudit = async (auditId) => {
    try {
      await api.put(`/auditor/audits/${auditId}/start`);
      toast.success('Audit started');
      fetchAudits();
      setDetailModal(false);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to start audit');
    }
  };

  const updateResponse = (itemId, field, value) => {
    setChecklistResponses(prev => ({
      ...prev,
      [itemId]: { ...prev[itemId], [field]: value }
    }));
  };

  const submitReport = async () => {
    if (!selectedAudit) return;
    
    // Validate all items have responses
    const template = selectedAudit.checklist_template || [];
    let allFilled = true;
    template.forEach(section => {
      section.items.forEach(item => {
        if (!checklistResponses[item.id]?.response) {
          allFilled = false;
        }
      });
    });
    
    if (!allFilled) {
      toast.error('Please complete all checklist items');
      return;
    }
    
    setSubmitting(true);
    try {
      const responses = Object.entries(checklistResponses).map(([itemId, data]) => ({
        item_id: itemId,
        response: data.response,
        remarks: data.remarks || null
      }));
      
      const result = await api.post(`/auditor/audits/${selectedAudit.id}/submit-report`, {
        checklist_responses: responses,
        overall_remarks: overallRemarks,
        recommendations: recommendations
      });
      
      toast.success(`Report submitted. Score: ${result.data.score}%`);
      setDetailModal(false);
      fetchAudits();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit report');
    } finally {
      setSubmitting(false);
    }
  };

  // Stats
  const scheduled = audits.filter(a => a.status === 'scheduled').length;
  const inProgress = audits.filter(a => a.status === 'in_progress').length;
  const completed = audits.filter(a => a.status === 'completed').length;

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
      <div className="space-y-6" data-testid="auditor-dashboard">
        {/* Header */}
        <div>
          <h1 className="heading-section">Auditor Dashboard</h1>
          <p className="text-neutral-600 mt-1">Manage your assigned audits and submit reports</p>
        </div>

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
                  <p className="text-sm text-neutral-500">Scheduled</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card border-yellow-200">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                  <Clock className="h-5 w-5 text-yellow-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-yellow-700">{inProgress}</p>
                  <p className="text-sm text-neutral-500">In Progress</p>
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
                  <p className="text-sm text-neutral-500">Completed</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Audits List */}
        <Card>
          <CardHeader>
            <CardTitle>My Audits</CardTitle>
            <CardDescription>Audits assigned to you</CardDescription>
          </CardHeader>
          <CardContent>
            {audits.length === 0 ? (
              <div className="text-center py-12">
                <ClipboardCheck className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                <h3 className="font-heading font-semibold text-lg mb-2">No Audits Assigned</h3>
                <p className="text-neutral-500">You have no audits assigned at this time.</p>
              </div>
            ) : (
              <div className="space-y-4">
                {audits.map((audit) => (
                  <Card 
                    key={audit.id} 
                    className="hover:shadow-md transition-shadow cursor-pointer"
                    onClick={() => openAuditDetail(audit)}
                    data-testid={`audit-card-${audit.id}`}
                  >
                    <CardContent className="p-4">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-4">
                          <div className="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center">
                            <Building2 className="h-6 w-6 text-primary-700" />
                          </div>
                          <div>
                            <h4 className="font-medium">{audit.institution?.name || 'Unknown Institution'}</h4>
                            <p className="text-sm text-neutral-500">
                              {audit.audit_type === 'routine' ? 'Routine Audit' : audit.audit_type === 'follow_up' ? 'Follow-up Audit' : 'Special Audit'}
                            </p>
                            <p className="text-sm text-neutral-400">{audit.institution?.address}</p>
                          </div>
                        </div>
                        <div className="flex items-center gap-4">
                          <div className="text-right">
                            {getStatusBadge(audit.status)}
                            <p className="text-sm text-neutral-500 mt-1">
                              {formatDate(audit.scheduled_date)}
                            </p>
                          </div>
                          <ChevronRight className="h-5 w-5 text-neutral-400" />
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Audit Detail Modal */}
      <Dialog open={detailModal} onOpenChange={setDetailModal}>
        <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Audit Details</DialogTitle>
            <DialogDescription>
              {selectedAudit?.institution?.name} - {formatDate(selectedAudit?.scheduled_date)}
            </DialogDescription>
          </DialogHeader>
          
          {selectedAudit && (
            <div className="space-y-6 py-4">
              {/* Status and Actions */}
              <div className="flex items-center justify-between p-4 bg-neutral-50 rounded-lg">
                <div className="flex items-center gap-3">
                  {getStatusBadge(selectedAudit.status)}
                  <span className="text-sm text-neutral-500">
                    Type: {selectedAudit.audit_type}
                  </span>
                </div>
                {selectedAudit.status === 'scheduled' && (
                  <Button onClick={() => startAudit(selectedAudit.id)}>
                    <Play className="h-4 w-4 mr-2" />
                    Start Audit
                  </Button>
                )}
              </div>

              {/* Checklist (only for in_progress) */}
              {selectedAudit.status === 'in_progress' && (
                <>
                  <Alert className="bg-blue-50 border-blue-200">
                    <ClipboardCheck className="h-4 w-4 text-blue-600" />
                    <AlertDescription className="text-blue-700">
                      Complete the checklist below and submit your audit report.
                    </AlertDescription>
                  </Alert>

                  {(selectedAudit.checklist_template || []).map((section, sIdx) => (
                    <Card key={sIdx}>
                      <CardHeader className="pb-2">
                        <CardTitle className="text-lg">{section.section}</CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-4">
                        {section.items.map((item) => (
                          <div key={item.id} className="p-3 bg-neutral-50 rounded-lg">
                            <p className="font-medium mb-2">{item.question}</p>
                            <div className="flex flex-col md:flex-row md:items-center gap-4">
                              <RadioGroup
                                value={checklistResponses[item.id]?.response || ''}
                                onValueChange={(v) => updateResponse(item.id, 'response', v)}
                                className="flex gap-4"
                              >
                                <div className="flex items-center space-x-2">
                                  <RadioGroupItem value="yes" id={`${item.id}-yes`} />
                                  <Label htmlFor={`${item.id}-yes`} className="text-green-700">Yes</Label>
                                </div>
                                <div className="flex items-center space-x-2">
                                  <RadioGroupItem value="no" id={`${item.id}-no`} />
                                  <Label htmlFor={`${item.id}-no`} className="text-red-700">No</Label>
                                </div>
                                <div className="flex items-center space-x-2">
                                  <RadioGroupItem value="na" id={`${item.id}-na`} />
                                  <Label htmlFor={`${item.id}-na`} className="text-neutral-500">N/A</Label>
                                </div>
                              </RadioGroup>
                              <input
                                type="text"
                                placeholder="Remarks (optional)"
                                className="flex-1 px-3 py-1.5 border rounded-md text-sm"
                                value={checklistResponses[item.id]?.remarks || ''}
                                onChange={(e) => updateResponse(item.id, 'remarks', e.target.value)}
                              />
                            </div>
                          </div>
                        ))}
                      </CardContent>
                    </Card>
                  ))}

                  {/* Overall Remarks */}
                  <Card>
                    <CardHeader className="pb-2">
                      <CardTitle className="text-lg">Overall Assessment</CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-4">
                      <div>
                        <Label>Overall Remarks</Label>
                        <Textarea
                          placeholder="General observations and findings..."
                          value={overallRemarks}
                          onChange={(e) => setOverallRemarks(e.target.value)}
                          rows={3}
                        />
                      </div>
                      <div>
                        <Label>Recommendations</Label>
                        <Textarea
                          placeholder="Recommendations for improvement..."
                          value={recommendations}
                          onChange={(e) => setRecommendations(e.target.value)}
                          rows={3}
                        />
                      </div>
                    </CardContent>
                  </Card>
                </>
              )}

              {/* Completed Report Summary */}
              {selectedAudit.status === 'completed' && selectedAudit.report && (
                <Card className="bg-green-50 border-green-200">
                  <CardContent className="p-4">
                    <div className="flex items-center gap-3 mb-4">
                      <CheckCircle className="h-6 w-6 text-green-600" />
                      <h4 className="font-medium text-green-800">Audit Completed</h4>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-sm text-neutral-500">Compliance Score</p>
                        <p className="text-2xl font-bold text-green-700">{selectedAudit.report.overall_score}%</p>
                      </div>
                      <div>
                        <p className="text-sm text-neutral-500">Status</p>
                        <Badge className={selectedAudit.report.compliance_status === 'compliant' ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'}>
                          {selectedAudit.report.compliance_status}
                        </Badge>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              )}
            </div>
          )}

          {selectedAudit?.status === 'in_progress' && (
            <DialogFooter>
              <Button variant="outline" onClick={() => setDetailModal(false)}>
                Save & Close
              </Button>
              <Button onClick={submitReport} disabled={submitting}>
                {submitting ? (
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <FileText className="h-4 w-4 mr-2" />
                )}
                Submit Report
              </Button>
            </DialogFooter>
          )}
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default AuditorDashboard;
