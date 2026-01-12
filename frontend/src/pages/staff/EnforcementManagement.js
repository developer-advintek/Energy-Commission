import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Input } from '../../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter, DialogDescription } from '../../components/ui/dialog';
import { Textarea } from '../../components/ui/textarea';
import { Label } from '../../components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  Shield, AlertTriangle, Ban, CheckCircle, Clock, Search, Loader2, 
  Plus, Eye, UserX, Building2, RefreshCw
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const EnforcementManagement = () => {
  const { api } = useAuth();
  const [activeTab, setActiveTab] = useState('enforcements');
  const [loading, setLoading] = useState(true);
  const [enforcements, setEnforcements] = useState([]);
  const [appeals, setAppeals] = useState([]);
  const [statusFilter, setStatusFilter] = useState('all');
  const [entityFilter, setEntityFilter] = useState('all');
  
  // Create enforcement modal
  const [createModal, setCreateModal] = useState(false);
  const [creating, setCreating] = useState(false);
  const [newEnforcement, setNewEnforcement] = useState({
    entity_type: 'candidate',
    entity_id: '',
    action_type: 'suspension',
    reason: '',
    effective_date: new Date().toISOString().slice(0, 10),
    end_date: ''
  });
  
  // Detail modal
  const [detailModal, setDetailModal] = useState(false);
  const [selectedItem, setSelectedItem] = useState(null);
  
  // Appeal decision modal
  const [decisionModal, setDecisionModal] = useState(false);
  const [selectedAppeal, setSelectedAppeal] = useState(null);
  const [decision, setDecision] = useState('approved');
  const [decisionNotes, setDecisionNotes] = useState('');
  const [decidingId, setDecidingId] = useState(null);
  
  // Lift enforcement state
  const [liftingId, setLiftingId] = useState(null);

  const fetchEnforcements = useCallback(async () => {
    try {
      const params = new URLSearchParams();
      if (statusFilter !== 'all') params.append('status', statusFilter);
      if (entityFilter !== 'all') params.append('entity_type', entityFilter);
      
      const response = await api.get(`/staff/enforcements?${params}`);
      setEnforcements(response.data.enforcements || []);
    } catch (error) {
      console.error('Failed to fetch enforcements:', error);
    }
  }, [api, statusFilter, entityFilter]);

  const fetchAppeals = useCallback(async () => {
    try {
      const response = await api.get('/staff/appeals');
      setAppeals(response.data.appeals || []);
    } catch (error) {
      console.error('Failed to fetch appeals:', error);
    }
  }, [api]);

  const fetchData = useCallback(async () => {
    setLoading(true);
    await Promise.all([fetchEnforcements(), fetchAppeals()]);
    setLoading(false);
  }, [fetchEnforcements, fetchAppeals]);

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
      active: { class: 'bg-red-100 text-red-700', label: 'Active', icon: AlertTriangle },
      lifted: { class: 'bg-green-100 text-green-700', label: 'Lifted', icon: CheckCircle },
      appealed: { class: 'bg-yellow-100 text-yellow-700', label: 'Under Appeal', icon: Clock }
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

  const getAppealStatusBadge = (status) => {
    const config = {
      submitted: { class: 'bg-yellow-100 text-yellow-700', label: 'Pending Review' },
      under_review: { class: 'bg-blue-100 text-blue-700', label: 'Under Review' },
      approved: { class: 'bg-green-100 text-green-700', label: 'Approved' },
      rejected: { class: 'bg-red-100 text-red-700', label: 'Rejected' }
    };
    const c = config[status] || { class: 'bg-neutral-100 text-neutral-600', label: status };
    return <Badge className={c.class}>{c.label}</Badge>;
  };

  const getActionBadge = (action) => {
    const config = {
      suspension: { class: 'bg-orange-100 text-orange-700', label: 'Suspension' },
      cancellation: { class: 'bg-red-100 text-red-700', label: 'Cancellation' },
      warning: { class: 'bg-yellow-100 text-yellow-700', label: 'Warning' }
    };
    const c = config[action] || { class: 'bg-neutral-100 text-neutral-600', label: action };
    return <Badge className={c.class}>{c.label}</Badge>;
  };

  const handleCreateEnforcement = async () => {
    if (!newEnforcement.entity_id || !newEnforcement.reason) {
      toast.error('Please fill in all required fields');
      return;
    }
    
    setCreating(true);
    try {
      await api.post('/staff/enforcements', newEnforcement);
      toast.success('Enforcement action created');
      setCreateModal(false);
      setNewEnforcement({
        entity_type: 'candidate',
        entity_id: '',
        action_type: 'suspension',
        reason: '',
        effective_date: new Date().toISOString().slice(0, 10),
        end_date: ''
      });
      fetchEnforcements();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create enforcement');
    } finally {
      setCreating(false);
    }
  };

  const handleLiftEnforcement = async (enforcementId) => {
    setLiftingId(enforcementId);
    try {
      await api.put(`/staff/enforcements/${enforcementId}/lift`);
      toast.success('Enforcement lifted');
      fetchEnforcements();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to lift enforcement');
    } finally {
      setLiftingId(null);
    }
  };

  const handleDecideAppeal = async () => {
    if (!selectedAppeal) return;
    
    setDecidingId(selectedAppeal.id);
    try {
      await api.put(`/staff/appeals/${selectedAppeal.id}/decide`, {
        decision,
        decision_notes: decisionNotes
      });
      toast.success(`Appeal ${decision}`);
      setDecisionModal(false);
      setSelectedAppeal(null);
      setDecisionNotes('');
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to decide appeal');
    } finally {
      setDecidingId(null);
    }
  };

  // Stats
  const activeCount = enforcements.filter(e => e.status === 'active').length;
  const appealedCount = enforcements.filter(e => e.status === 'appealed').length;
  const pendingAppeals = appeals.filter(a => a.status === 'submitted' || a.status === 'under_review').length;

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
      <div className="space-y-6" data-testid="enforcement-management">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="heading-section">Enforcement & Appeals</h1>
            <p className="text-neutral-600 mt-1">Manage enforcement actions and review appeals</p>
          </div>
          <Button onClick={() => setCreateModal(true)} data-testid="create-enforcement-btn">
            <Plus className="h-4 w-4 mr-2" />
            New Enforcement
          </Button>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <Shield className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{enforcements.length}</p>
                  <p className="text-sm text-neutral-500">Total Enforcements</p>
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
                  <p className="text-2xl font-heading font-bold text-red-700">{activeCount}</p>
                  <p className="text-sm text-neutral-500">Active</p>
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
                  <p className="text-2xl font-heading font-bold text-yellow-700">{appealedCount}</p>
                  <p className="text-sm text-neutral-500">Under Appeal</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card border-blue-200">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <RefreshCw className="h-5 w-5 text-blue-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-blue-700">{pendingAppeals}</p>
                  <p className="text-sm text-neutral-500">Pending Appeals</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Pending Appeals Alert */}
        {pendingAppeals > 0 && (
          <Alert className="border-yellow-200 bg-yellow-50">
            <AlertTriangle className="h-4 w-4 text-yellow-600" />
            <AlertDescription className="text-yellow-700">
              <strong>{pendingAppeals}</strong> appeal(s) pending review. Click the Appeals tab to review.
            </AlertDescription>
          </Alert>
        )}

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList>
            <TabsTrigger value="enforcements">Enforcements</TabsTrigger>
            <TabsTrigger value="appeals">
              Appeals
              {pendingAppeals > 0 && (
                <Badge className="ml-2 bg-yellow-100 text-yellow-700">{pendingAppeals}</Badge>
              )}
            </TabsTrigger>
          </TabsList>

          {/* Enforcements Tab */}
          <TabsContent value="enforcements">
            <Card>
              <CardHeader>
                <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div>
                    <CardTitle>Enforcement Actions</CardTitle>
                    <CardDescription>Suspensions, cancellations, and warnings</CardDescription>
                  </div>
                  <div className="flex gap-2">
                    <Select value={entityFilter} onValueChange={setEntityFilter}>
                      <SelectTrigger className="w-32">
                        <SelectValue placeholder="Entity" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="all">All Entities</SelectItem>
                        <SelectItem value="candidate">Candidates</SelectItem>
                        <SelectItem value="institution">Institutions</SelectItem>
                      </SelectContent>
                    </Select>
                    <Select value={statusFilter} onValueChange={setStatusFilter}>
                      <SelectTrigger className="w-32">
                        <SelectValue placeholder="Status" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="all">All Status</SelectItem>
                        <SelectItem value="active">Active</SelectItem>
                        <SelectItem value="lifted">Lifted</SelectItem>
                        <SelectItem value="appealed">Appealed</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                {enforcements.length === 0 ? (
                  <div className="text-center py-12">
                    <Shield className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                    <h3 className="font-heading font-semibold text-lg mb-2">No Enforcements</h3>
                    <p className="text-neutral-500">No enforcement actions have been issued yet.</p>
                  </div>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Entity</TableHead>
                        <TableHead>Type</TableHead>
                        <TableHead>Action</TableHead>
                        <TableHead>Reason</TableHead>
                        <TableHead>Effective Date</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {enforcements.map((e) => (
                        <TableRow key={e.id} data-testid={`enforcement-row-${e.id}`}>
                          <TableCell>
                            <div className="flex items-center gap-2">
                              {e.entity_type === 'candidate' ? (
                                <UserX className="h-4 w-4 text-neutral-500" />
                              ) : (
                                <Building2 className="h-4 w-4 text-neutral-500" />
                              )}
                              <div>
                                <p className="font-medium">{e.entity_name || 'Unknown'}</p>
                                <p className="text-xs text-neutral-500">{e.entity_email}</p>
                              </div>
                            </div>
                          </TableCell>
                          <TableCell>
                            <Badge variant="outline" className="capitalize">{e.entity_type}</Badge>
                          </TableCell>
                          <TableCell>{getActionBadge(e.action_type)}</TableCell>
                          <TableCell className="max-w-xs truncate">{e.reason}</TableCell>
                          <TableCell>{formatDate(e.effective_date)}</TableCell>
                          <TableCell>{getStatusBadge(e.status)}</TableCell>
                          <TableCell className="text-right">
                            <div className="flex justify-end gap-1">
                              <Button 
                                size="sm" 
                                variant="ghost" 
                                onClick={() => { setSelectedItem(e); setDetailModal(true); }}
                              >
                                <Eye className="h-4 w-4" />
                              </Button>
                              {e.status === 'active' && (
                                <Button
                                  size="sm"
                                  variant="outline"
                                  className="text-green-600 hover:bg-green-50"
                                  onClick={() => handleLiftEnforcement(e.id)}
                                  disabled={liftingId === e.id}
                                  data-testid={`lift-btn-${e.id}`}
                                >
                                  {liftingId === e.id ? (
                                    <Loader2 className="h-4 w-4 animate-spin" />
                                  ) : (
                                    <CheckCircle className="h-4 w-4 mr-1" />
                                  )}
                                  Lift
                                </Button>
                              )}
                            </div>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Appeals Tab */}
          <TabsContent value="appeals">
            <Card>
              <CardHeader>
                <CardTitle>Appeals</CardTitle>
                <CardDescription>Review and decide on appeals against enforcement actions</CardDescription>
              </CardHeader>
              <CardContent>
                {appeals.length === 0 ? (
                  <div className="text-center py-12">
                    <RefreshCw className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                    <h3 className="font-heading font-semibold text-lg mb-2">No Appeals</h3>
                    <p className="text-neutral-500">No appeals have been submitted yet.</p>
                  </div>
                ) : (
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead>Appellant</TableHead>
                        <TableHead>Enforcement</TableHead>
                        <TableHead>Appeal Reason</TableHead>
                        <TableHead>Submitted</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {appeals.map((a) => (
                        <TableRow key={a.id} data-testid={`appeal-row-${a.id}`}>
                          <TableCell>
                            <div>
                              <p className="font-medium">{a.appellant_name || 'Unknown'}</p>
                              <p className="text-xs text-neutral-500">{a.appellant_email}</p>
                            </div>
                          </TableCell>
                          <TableCell>
                            {a.enforcement ? (
                              <div>
                                {getActionBadge(a.enforcement.action_type)}
                                <p className="text-xs text-neutral-500 mt-1 truncate max-w-[150px]">
                                  {a.enforcement.reason}
                                </p>
                              </div>
                            ) : (
                              'N/A'
                            )}
                          </TableCell>
                          <TableCell className="max-w-xs truncate">{a.reason}</TableCell>
                          <TableCell>{formatDate(a.created_at)}</TableCell>
                          <TableCell>{getAppealStatusBadge(a.status)}</TableCell>
                          <TableCell className="text-right">
                            {(a.status === 'submitted' || a.status === 'under_review') && (
                              <Button
                                size="sm"
                                onClick={() => { setSelectedAppeal(a); setDecisionModal(true); }}
                                data-testid={`decide-btn-${a.id}`}
                              >
                                Decide
                              </Button>
                            )}
                            {(a.status === 'approved' || a.status === 'rejected') && (
                              <span className="text-sm text-neutral-500">
                                {a.decision_notes || 'Decided'}
                              </span>
                            )}
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>

      {/* Create Enforcement Modal */}
      <Dialog open={createModal} onOpenChange={setCreateModal}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Create Enforcement Action</DialogTitle>
            <DialogDescription>Issue a suspension, cancellation, or warning</DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label>Entity Type</Label>
              <Select 
                value={newEnforcement.entity_type} 
                onValueChange={(v) => setNewEnforcement({...newEnforcement, entity_type: v, entity_id: ''})}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="candidate">Candidate</SelectItem>
                  <SelectItem value="institution">Institution</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div className="space-y-2">
              <Label>{newEnforcement.entity_type === 'candidate' ? 'Application ID *' : 'Institution ID *'}</Label>
              <Input
                placeholder={newEnforcement.entity_type === 'candidate' 
                  ? "Enter Application ID (from Applications list)" 
                  : "Enter Institution ID (e.g., INST-001)"}
                value={newEnforcement.entity_id}
                onChange={(e) => setNewEnforcement({...newEnforcement, entity_id: e.target.value})}
                data-testid="enforcement-entity-id-input"
              />
              <p className="text-xs text-neutral-500">
                {newEnforcement.entity_type === 'candidate' 
                  ? "Use the Application ID from the candidate's application record" 
                  : "Use the Institution ID from the institutions list (e.g., INST-001)"}
              </p>
            </div>
            
            <div className="space-y-2">
              <Label>Action Type</Label>
              <Select 
                value={newEnforcement.action_type} 
                onValueChange={(v) => setNewEnforcement({...newEnforcement, action_type: v})}
              >
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="warning">Warning</SelectItem>
                  <SelectItem value="suspension">Suspension</SelectItem>
                  <SelectItem value="cancellation">Cancellation</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div className="space-y-2">
              <Label>Reason *</Label>
              <Textarea
                placeholder="Enter the reason for this enforcement action"
                value={newEnforcement.reason}
                onChange={(e) => setNewEnforcement({...newEnforcement, reason: e.target.value})}
                rows={3}
              />
            </div>
            
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Effective Date</Label>
                <Input
                  type="date"
                  value={newEnforcement.effective_date}
                  onChange={(e) => setNewEnforcement({...newEnforcement, effective_date: e.target.value})}
                />
              </div>
              <div className="space-y-2">
                <Label>End Date (Suspension only)</Label>
                <Input
                  type="date"
                  value={newEnforcement.end_date}
                  onChange={(e) => setNewEnforcement({...newEnforcement, end_date: e.target.value})}
                />
              </div>
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateModal(false)}>Cancel</Button>
            <Button 
              onClick={handleCreateEnforcement} 
              disabled={creating}
              className="bg-red-600 hover:bg-red-700"
            >
              {creating ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Ban className="h-4 w-4 mr-2" />}
              Create Enforcement
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Detail Modal */}
      <Dialog open={detailModal} onOpenChange={setDetailModal}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Enforcement Details</DialogTitle>
          </DialogHeader>
          
          {selectedItem && (
            <div className="space-y-4 py-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Entity</p>
                  <p className="font-medium">{selectedItem.entity_name || 'Unknown'}</p>
                  <p className="text-sm text-neutral-500">{selectedItem.entity_type}</p>
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Status</p>
                  {getStatusBadge(selectedItem.status)}
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Action Type</p>
                  {getActionBadge(selectedItem.action_type)}
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Effective Date</p>
                  <p className="font-medium">{formatDate(selectedItem.effective_date)}</p>
                </div>
                {selectedItem.end_date && (
                  <div className="p-3 bg-neutral-50 rounded-lg">
                    <p className="text-xs text-neutral-500">End Date</p>
                    <p className="font-medium">{formatDate(selectedItem.end_date)}</p>
                  </div>
                )}
                <div className="p-3 bg-neutral-50 rounded-lg col-span-2">
                  <p className="text-xs text-neutral-500">Reason</p>
                  <p className="font-medium">{selectedItem.reason}</p>
                </div>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Appeal Decision Modal */}
      <Dialog open={decisionModal} onOpenChange={setDecisionModal}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Decide Appeal</DialogTitle>
            <DialogDescription>Review and make a decision on this appeal</DialogDescription>
          </DialogHeader>
          
          {selectedAppeal && (
            <div className="space-y-4 py-4">
              <div className="p-3 bg-neutral-50 rounded-lg">
                <p className="text-xs text-neutral-500">Appellant</p>
                <p className="font-medium">{selectedAppeal.appellant_name}</p>
              </div>
              
              <div className="p-3 bg-neutral-50 rounded-lg">
                <p className="text-xs text-neutral-500">Appeal Reason</p>
                <p className="font-medium">{selectedAppeal.reason}</p>
              </div>
              
              {selectedAppeal.enforcement && (
                <div className="p-3 bg-red-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Original Enforcement</p>
                  <p className="font-medium">{selectedAppeal.enforcement.action_type}</p>
                  <p className="text-sm text-neutral-600">{selectedAppeal.enforcement.reason}</p>
                </div>
              )}
              
              <div className="space-y-2">
                <Label>Decision</Label>
                <Select value={decision} onValueChange={setDecision}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="approved">Approve (Lift Enforcement)</SelectItem>
                    <SelectItem value="rejected">Reject (Maintain Enforcement)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              
              <div className="space-y-2">
                <Label>Decision Notes</Label>
                <Textarea
                  placeholder="Add notes explaining your decision..."
                  value={decisionNotes}
                  onChange={(e) => setDecisionNotes(e.target.value)}
                  rows={3}
                />
              </div>
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setDecisionModal(false)}>Cancel</Button>
            <Button 
              onClick={handleDecideAppeal} 
              disabled={decidingId === selectedAppeal?.id}
              className={decision === 'approved' ? 'bg-green-600 hover:bg-green-700' : 'bg-red-600 hover:bg-red-700'}
            >
              {decidingId === selectedAppeal?.id ? (
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
              ) : decision === 'approved' ? (
                <CheckCircle className="h-4 w-4 mr-2" />
              ) : (
                <Ban className="h-4 w-4 mr-2" />
              )}
              {decision === 'approved' ? 'Approve Appeal' : 'Reject Appeal'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default EnforcementManagement;
