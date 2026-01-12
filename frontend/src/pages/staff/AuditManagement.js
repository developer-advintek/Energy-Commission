import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../../components/ui/dialog';
import { Textarea } from '../../components/ui/textarea';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { 
  ClipboardCheck, Building2, Calendar, CheckCircle, Clock, XCircle,
  Loader2, Plus, Eye, AlertTriangle, User, FileText
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const AuditManagement = () => {
  const { api } = useAuth();
  const [loading, setLoading] = useState(true);
  const [audits, setAudits] = useState([]);
  const [institutions, setInstitutions] = useState([]);
  const [auditors, setAuditors] = useState([]);
  const [activeTab, setActiveTab] = useState('audits');
  const [statusFilter, setStatusFilter] = useState('all');
  
  // Create modal
  const [createModal, setCreateModal] = useState(false);
  const [creating, setCreating] = useState(false);
  const [newAudit, setNewAudit] = useState({
    institution_id: '',
    auditor_id: '',
    audit_type: 'routine',
    scheduled_date: '',
    notes: ''
  });
  
  // Detail modal
  const [detailModal, setDetailModal] = useState(false);
  const [selectedAudit, setSelectedAudit] = useState(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const params = statusFilter !== 'all' ? `?status=${statusFilter}` : '';
      const [auditsRes, instsRes, auditorsRes] = await Promise.all([
        api.get(`/staff/audits${params}`),
        api.get('/staff/institutions'),
        api.get('/staff/auditors').catch(() => ({ data: { auditors: [] } }))
      ]);
      setAudits(auditsRes.data.audits || []);
      setInstitutions(instsRes.data.institutions || []);
      setAuditors(auditorsRes.data.auditors || []);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setLoading(false);
    }
  }, [api, statusFilter]);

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

  const handleCreate = async () => {
    if (!newAudit.institution_id || !newAudit.auditor_id || !newAudit.scheduled_date) {
      toast.error('Please fill in all required fields');
      return;
    }
    
    setCreating(true);
    try {
      await api.post('/staff/audits', newAudit);
      toast.success('Audit scheduled successfully');
      setCreateModal(false);
      setNewAudit({
        institution_id: '',
        auditor_id: '',
        audit_type: 'routine',
        scheduled_date: '',
        notes: ''
      });
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create audit');
    } finally {
      setCreating(false);
    }
  };

  const openDetail = async (audit) => {
    setSelectedAudit(audit);
    setDetailModal(true);
    setLoadingDetail(true);
    
    try {
      const response = await api.get(`/staff/audits/${audit.id}`);
      setSelectedAudit(response.data);
    } catch (error) {
      toast.error('Failed to load audit details');
    } finally {
      setLoadingDetail(false);
    }
  };

  const cancelAudit = async (auditId) => {
    const reason = prompt('Enter cancellation reason:');
    if (!reason) return;
    
    try {
      await api.put(`/staff/audits/${auditId}/cancel?reason=${encodeURIComponent(reason)}`);
      toast.success('Audit cancelled');
      fetchData();
      setDetailModal(false);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to cancel audit');
    }
  };

  const rescheduleAudit = async (auditId) => {
    const newDate = prompt('Enter new date (YYYY-MM-DD):');
    if (!newDate) return;
    
    try {
      await api.put(`/staff/audits/${auditId}/reschedule?new_date=${newDate}`);
      toast.success('Audit rescheduled');
      fetchData();
      setDetailModal(false);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to reschedule audit');
    }
  };

  // CAR modal
  const [carModal, setCarModal] = useState(false);
  const [carAuditId, setCarAuditId] = useState(null);
  const [creatingCar, setCreatingCar] = useState(false);
  const [newCar, setNewCar] = useState({
    non_compliance_description: '',
    severity: 'medium',
    due_days: 30
  });

  const openCarModal = (auditId) => {
    setCarAuditId(auditId);
    setNewCar({
      non_compliance_description: '',
      severity: 'medium',
      due_days: 30
    });
    setCarModal(true);
  };

  const handleCreateCar = async () => {
    if (!newCar.non_compliance_description.trim()) {
      toast.error('Please enter non-compliance description');
      return;
    }
    
    setCreatingCar(true);
    try {
      await api.post(`/staff/audits/${carAuditId}/car`, newCar);
      toast.success('CAR created successfully');
      setCarModal(false);
      openDetail(selectedAudit);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create CAR');
    } finally {
      setCreatingCar(false);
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
      <div className="space-y-6" data-testid="audit-management">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="heading-section">Audit Management</h1>
            <p className="text-neutral-600 mt-1">Schedule and manage institution audits</p>
          </div>
          <Button onClick={() => setCreateModal(true)} data-testid="schedule-audit-btn">
            <Plus className="h-4 w-4 mr-2" />
            Schedule Audit
          </Button>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <ClipboardCheck className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{audits.length}</p>
                  <p className="text-sm text-neutral-500">Total Audits</p>
                </div>
              </div>
            </CardContent>
          </Card>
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

        {/* Audits Table */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>All Audits</CardTitle>
                <CardDescription>Scheduled and completed audits</CardDescription>
              </div>
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-40">
                  <SelectValue placeholder="Filter" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Status</SelectItem>
                  <SelectItem value="scheduled">Scheduled</SelectItem>
                  <SelectItem value="in_progress">In Progress</SelectItem>
                  <SelectItem value="completed">Completed</SelectItem>
                  <SelectItem value="cancelled">Cancelled</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardHeader>
          <CardContent>
            {audits.length === 0 ? (
              <div className="text-center py-12">
                <ClipboardCheck className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                <h3 className="font-heading font-semibold text-lg mb-2">No Audits</h3>
                <p className="text-neutral-500 mb-4">No audits scheduled yet</p>
                <Button onClick={() => setCreateModal(true)}>
                  <Plus className="h-4 w-4 mr-2" />
                  Schedule Audit
                </Button>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Institution</TableHead>
                    <TableHead>Auditor</TableHead>
                    <TableHead>Type</TableHead>
                    <TableHead>Date</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {audits.map((audit) => (
                    <TableRow key={audit.id} data-testid={`audit-row-${audit.id}`}>
                      <TableCell className="font-medium">{audit.institution_name}</TableCell>
                      <TableCell>{audit.auditor_name}</TableCell>
                      <TableCell>
                        <Badge variant="outline" className="capitalize">{audit.audit_type}</Badge>
                      </TableCell>
                      <TableCell>{formatDate(audit.scheduled_date)}</TableCell>
                      <TableCell>{getStatusBadge(audit.status)}</TableCell>
                      <TableCell className="text-right">
                        <Button size="sm" variant="ghost" onClick={() => openDetail(audit)}>
                          <Eye className="h-4 w-4 mr-1" />
                          View
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Create Modal */}
      <Dialog open={createModal} onOpenChange={setCreateModal}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Schedule New Audit</DialogTitle>
            <DialogDescription>Assign an auditor to inspect an institution</DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Institution *</Label>
              <Select 
                value={newAudit.institution_id} 
                onValueChange={(v) => setNewAudit({...newAudit, institution_id: v})}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select institution" />
                </SelectTrigger>
                <SelectContent>
                  {institutions.filter(i => ['active', 'under_review'].includes(i.accreditation_status)).map((inst) => (
                    <SelectItem key={inst.id} value={inst.id}>{inst.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {institutions.filter(i => ['active', 'under_review'].includes(i.accreditation_status)).length === 0 && (
                <p className="text-sm text-yellow-600">No active institutions available for audit. Activate pending institutions first.</p>
              )}
            </div>
            
            <div className="space-y-2">
              <Label>Auditor *</Label>
              <Select 
                value={newAudit.auditor_id} 
                onValueChange={(v) => setNewAudit({...newAudit, auditor_id: v})}
              >
                <SelectTrigger>
                  <SelectValue placeholder="Select auditor" />
                </SelectTrigger>
                <SelectContent>
                  {auditors.map((auditor) => (
                    <SelectItem key={auditor.id} value={auditor.id}>
                      {auditor.user?.first_name} {auditor.user?.last_name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {auditors.length === 0 && (
                <p className="text-sm text-yellow-600">No auditors available. Create an auditor user first.</p>
              )}
            </div>
            
            <div className="space-y-2">
              <Label>Audit Type</Label>
              <Select 
                value={newAudit.audit_type} 
                onValueChange={(v) => setNewAudit({...newAudit, audit_type: v})}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="routine">Routine</SelectItem>
                  <SelectItem value="follow_up">Follow-up</SelectItem>
                  <SelectItem value="special">Special</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div className="space-y-2">
              <Label>Scheduled Date *</Label>
              <Input
                type="date"
                value={newAudit.scheduled_date}
                onChange={(e) => setNewAudit({...newAudit, scheduled_date: e.target.value})}
              />
            </div>
            
            <div className="space-y-2">
              <Label>Notes</Label>
              <Textarea
                placeholder="Additional notes..."
                value={newAudit.notes}
                onChange={(e) => setNewAudit({...newAudit, notes: e.target.value})}
                rows={2}
              />
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateModal(false)}>Cancel</Button>
            <Button onClick={handleCreate} disabled={creating}>
              {creating ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Calendar className="h-4 w-4 mr-2" />}
              Schedule Audit
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Detail Modal */}
      <Dialog open={detailModal} onOpenChange={setDetailModal}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Audit Details</DialogTitle>
          </DialogHeader>
          
          {loadingDetail ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-8 w-8 animate-spin text-primary-900" />
            </div>
          ) : selectedAudit && (
            <div className="space-y-4 py-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Institution</p>
                  <p className="font-medium">{selectedAudit.institution?.name}</p>
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Status</p>
                  {getStatusBadge(selectedAudit.status)}
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Auditor</p>
                  <p className="font-medium">
                    {selectedAudit.auditor?.user?.first_name} {selectedAudit.auditor?.user?.last_name}
                  </p>
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Scheduled Date</p>
                  <p className="font-medium">{formatDate(selectedAudit.scheduled_date)}</p>
                </div>
              </div>

              {/* Report Summary */}
              {selectedAudit.report && (
                <Card className="bg-blue-50 border-blue-200">
                  <CardContent className="p-4">
                    <h4 className="font-medium mb-3">Audit Report</h4>
                    <div className="grid grid-cols-3 gap-4">
                      <div>
                        <p className="text-sm text-neutral-500">Score</p>
                        <p className="text-xl font-bold">{selectedAudit.report.overall_score}%</p>
                      </div>
                      <div>
                        <p className="text-sm text-neutral-500">Compliance</p>
                        <Badge className={selectedAudit.report.compliance_status === 'compliant' ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'}>
                          {selectedAudit.report.compliance_status}
                        </Badge>
                      </div>
                      <div>
                        <p className="text-sm text-neutral-500">Findings</p>
                        <p className="font-medium">{selectedAudit.report.findings?.length || 0} issues</p>
                      </div>
                    </div>
                    {selectedAudit.report.recommendations && (
                      <div className="mt-3 pt-3 border-t border-blue-200">
                        <p className="text-sm text-neutral-500">Recommendations</p>
                        <p className="text-sm">{selectedAudit.report.recommendations}</p>
                      </div>
                    )}
                  </CardContent>
                </Card>
              )}

              {/* CARs */}
              {selectedAudit.cars && selectedAudit.cars.length > 0 && (
                <Card>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-lg">Corrective Action Requests</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-2">
                      {selectedAudit.cars.map((car) => (
                        <div key={car.id} className="p-3 bg-red-50 rounded-lg flex items-center justify-between">
                          <div>
                            <Badge className={car.severity === 'critical' ? 'bg-red-100 text-red-700' : car.severity === 'high' ? 'bg-orange-100 text-orange-700' : 'bg-yellow-100 text-yellow-700'}>
                              {car.severity}
                            </Badge>
                            <p className="text-sm mt-1">{car.non_compliance_description}</p>
                            <p className="text-xs text-neutral-500">Due: {formatDate(car.due_date)}</p>
                          </div>
                          <Badge variant="outline">{car.status}</Badge>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              )}

              {/* Actions */}
              <div className="flex gap-2 justify-end">
                {selectedAudit.status === 'scheduled' && (
                  <>
                    <Button variant="outline" onClick={() => rescheduleAudit(selectedAudit.id)}>
                      Reschedule
                    </Button>
                    <Button variant="destructive" onClick={() => cancelAudit(selectedAudit.id)}>
                      Cancel
                    </Button>
                  </>
                )}
                {selectedAudit.status === 'completed' && selectedAudit.report && (
                  <Button onClick={() => openCarModal(selectedAudit.id)} data-testid="create-car-btn">
                    <AlertTriangle className="h-4 w-4 mr-2" />
                    Create CAR
                  </Button>
                )}
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Create CAR Modal */}
      <Dialog open={carModal} onOpenChange={setCarModal}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Create Corrective Action Request (CAR)</DialogTitle>
            <DialogDescription>Issue a CAR for audit findings that require corrective action</DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Non-Compliance Description *</Label>
              <Textarea
                placeholder="Describe the non-compliance issue found during the audit..."
                value={newCar.non_compliance_description}
                onChange={(e) => setNewCar({...newCar, non_compliance_description: e.target.value})}
                rows={4}
                data-testid="car-description-input"
              />
            </div>
            
            <div className="space-y-2">
              <Label>Severity</Label>
              <Select 
                value={newCar.severity} 
                onValueChange={(v) => setNewCar({...newCar, severity: v})}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="low">Low</SelectItem>
                  <SelectItem value="medium">Medium</SelectItem>
                  <SelectItem value="high">High</SelectItem>
                  <SelectItem value="critical">Critical</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div className="space-y-2">
              <Label>Due in (days)</Label>
              <Select 
                value={newCar.due_days.toString()} 
                onValueChange={(v) => setNewCar({...newCar, due_days: parseInt(v)})}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="7">7 days</SelectItem>
                  <SelectItem value="14">14 days</SelectItem>
                  <SelectItem value="30">30 days</SelectItem>
                  <SelectItem value="60">60 days</SelectItem>
                  <SelectItem value="90">90 days</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setCarModal(false)}>Cancel</Button>
            <Button 
              onClick={handleCreateCar} 
              disabled={creatingCar}
              className="bg-orange-600 hover:bg-orange-700"
              data-testid="submit-car-btn"
            >
              {creatingCar ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <AlertTriangle className="h-4 w-4 mr-2" />}
              Create CAR
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default AuditManagement;
