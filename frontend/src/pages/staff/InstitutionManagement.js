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
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { 
  Building2, CheckCircle, XCircle, Clock, Search, Loader2, 
  Eye, FileText, Shield, AlertTriangle, Users, Calendar, Award
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const InstitutionManagement = () => {
  const { api } = useAuth();
  const [institutions, setInstitutions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [processingId, setProcessingId] = useState(null);
  
  // Detail modal
  const [detailModal, setDetailModal] = useState(false);
  const [selectedInstitution, setSelectedInstitution] = useState(null);
  
  // Approval modal
  const [approvalModal, setApprovalModal] = useState(false);
  const [approvalAction, setApprovalAction] = useState(null);
  const [approvalNotes, setApprovalNotes] = useState('');
  
  // Certificate modal
  const [certificateModal, setCertificateModal] = useState(false);
  const [issuingCertificate, setIssuingCertificate] = useState(false);

  const fetchInstitutions = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get('/staff/institutions');
      let list = response.data.institutions || [];
      
      // Apply filters
      if (statusFilter !== 'all') {
        list = list.filter(i => i.accreditation_status === statusFilter);
      }
      
      if (searchTerm) {
        const term = searchTerm.toLowerCase();
        list = list.filter(i => 
          i.name?.toLowerCase().includes(term) ||
          i.registration_number?.toLowerCase().includes(term) ||
          i.contact_email?.toLowerCase().includes(term)
        );
      }
      
      setInstitutions(list);
    } catch (error) {
      console.error('Failed to fetch institutions:', error);
      toast.error('Failed to load institutions');
    } finally {
      setLoading(false);
    }
  }, [api, statusFilter, searchTerm]);

  useEffect(() => {
    fetchInstitutions();
  }, [fetchInstitutions]);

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
      active: { class: 'bg-blue-100 text-blue-700', label: 'Active (Awaiting Audit)', icon: CheckCircle },
      under_review: { class: 'bg-purple-100 text-purple-700', label: 'Under Review', icon: Clock },
      approved: { class: 'bg-green-100 text-green-700', label: 'Approved (Awaiting Certificate)', icon: CheckCircle },
      accredited: { class: 'bg-green-100 text-green-700', label: 'Accredited', icon: CheckCircle },
      rejected: { class: 'bg-red-100 text-red-700', label: 'Rejected', icon: XCircle },
      suspended: { class: 'bg-orange-100 text-orange-700', label: 'Suspended', icon: AlertTriangle },
      revoked: { class: 'bg-red-100 text-red-700', label: 'Revoked', icon: XCircle }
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

  const openDetailModal = (institution) => {
    setSelectedInstitution(institution);
    setDetailModal(true);
  };

  const openApprovalModal = (institution, action) => {
    setSelectedInstitution(institution);
    setApprovalAction(action);
    setApprovalNotes('');
    setApprovalModal(true);
  };

  const handleApproval = async () => {
    if (!selectedInstitution || !approvalAction) return;
    
    setProcessingId(selectedInstitution.id);
    try {
      await api.put(`/staff/institutions/${selectedInstitution.id}/accreditation`, {
        status: approvalAction,
        notes: approvalNotes
      });
      
      toast.success(`Institution ${approvalAction === 'approved' ? 'accredited' : approvalAction}`);
      setApprovalModal(false);
      fetchInstitutions();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update status');
    } finally {
      setProcessingId(null);
    }
  };

  const handleIssueCertificate = async () => {
    if (!selectedInstitution) return;
    
    setIssuingCertificate(true);
    try {
      const response = await api.post(`/staff/institutions/${selectedInstitution.id}/issue-accreditation-certificate`);
      toast.success(`Certificate ${response.data.certificate_number} issued successfully!`);
      setCertificateModal(false);
      fetchInstitutions();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to issue certificate');
    } finally {
      setIssuingCertificate(false);
    }
  };

  const openCertificateModal = (institution) => {
    setSelectedInstitution(institution);
    setCertificateModal(true);
  };

  // Stats
  const pendingCount = institutions.filter(i => i.accreditation_status === 'pending').length;
  const accreditedCount = institutions.filter(i => i.accreditation_status === 'approved').length;
  const suspendedCount = institutions.filter(i => i.accreditation_status === 'suspended').length;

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
      <div className="space-y-6" data-testid="institution-management">
        {/* Header */}
        <div>
          <h1 className="heading-section">Institution Management</h1>
          <p className="text-neutral-600 mt-1">Review and manage institution accreditation applications</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <Building2 className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{institutions.length}</p>
                  <p className="text-sm text-neutral-500">Total</p>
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
                  <p className="text-2xl font-heading font-bold text-yellow-700">{pendingCount}</p>
                  <p className="text-sm text-neutral-500">Pending</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                  <Shield className="h-5 w-5 text-green-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-green-700">{accreditedCount}</p>
                  <p className="text-sm text-neutral-500">Accredited</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-orange-100 rounded-lg flex items-center justify-center">
                  <AlertTriangle className="h-5 w-5 text-orange-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-orange-700">{suspendedCount}</p>
                  <p className="text-sm text-neutral-500">Suspended</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Pending Alert */}
        {pendingCount > 0 && (
          <Card className="border-yellow-200 bg-yellow-50">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <AlertTriangle className="h-5 w-5 text-yellow-600" />
                <p className="text-yellow-700">
                  <strong>{pendingCount}</strong> institution(s) pending accreditation review.
                </p>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Filters */}
        <Card>
          <CardContent className="p-4">
            <div className="flex flex-col md:flex-row gap-4">
              <div className="flex-1">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-neutral-400" />
                  <Input
                    placeholder="Search by name, registration number, or email..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="pl-10"
                    data-testid="search-input"
                  />
                </div>
              </div>
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-40" data-testid="status-filter">
                  <SelectValue placeholder="Status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Status</SelectItem>
                  <SelectItem value="pending">Pending</SelectItem>
                  <SelectItem value="approved">Accredited</SelectItem>
                  <SelectItem value="suspended">Suspended</SelectItem>
                  <SelectItem value="rejected">Rejected</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        {/* Institutions Table */}
        <Card>
          <CardHeader>
            <CardTitle>Registered Institutions</CardTitle>
            <CardDescription>Manage institution accreditation status</CardDescription>
          </CardHeader>
          <CardContent>
            {institutions.length === 0 ? (
              <div className="text-center py-12">
                <Building2 className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
                <h3 className="font-heading font-semibold text-lg mb-2">No Institutions Found</h3>
                <p className="text-neutral-500">
                  {searchTerm || statusFilter !== 'all'
                    ? 'Try adjusting your filters'
                    : 'No institutions have registered yet.'}
                </p>
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Institution</TableHead>
                    <TableHead>Registration No.</TableHead>
                    <TableHead>Contact</TableHead>
                    <TableHead>Registered</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {institutions.map((inst) => (
                    <TableRow key={inst.id} data-testid={`inst-row-${inst.id}`}>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center">
                            <Building2 className="h-4 w-4 text-primary-700" />
                          </div>
                          <div>
                            <p className="font-medium">{inst.name}</p>
                            <p className="text-xs text-neutral-500">{inst.type || 'Training Center'}</p>
                          </div>
                        </div>
                      </TableCell>
                      <TableCell>
                        <span className="font-mono text-sm">{inst.registration_number}</span>
                      </TableCell>
                      <TableCell>
                        <p className="text-sm">{inst.contact_email}</p>
                        <p className="text-xs text-neutral-500">{inst.contact_phone}</p>
                      </TableCell>
                      <TableCell>
                        <span className="text-sm text-neutral-500">
                          {formatDate(inst.created_at)}
                        </span>
                      </TableCell>
                      <TableCell>{getStatusBadge(inst.accreditation_status)}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-1">
                          <Button size="sm" variant="ghost" onClick={() => openDetailModal(inst)} title="View Details">
                            <Eye className="h-4 w-4" />
                          </Button>
                          {/* Step 1: Pending -> Activate Account */}
                          {inst.accreditation_status === 'pending' && (
                            <>
                              <Button
                                size="sm"
                                variant="outline"
                                className="text-blue-600 hover:bg-blue-50"
                                onClick={() => openApprovalModal(inst, 'active')}
                                data-testid={`activate-btn-${inst.id}`}
                              >
                                <CheckCircle className="h-4 w-4 mr-1" />
                                Activate
                              </Button>
                              <Button
                                size="sm"
                                variant="outline"
                                className="text-red-600 hover:bg-red-50"
                                onClick={() => openApprovalModal(inst, 'rejected')}
                              >
                                <XCircle className="h-4 w-4 mr-1" />
                                Reject
                              </Button>
                            </>
                          )}
                          {/* Step 3: After Audit -> Approve Accreditation */}
                          {inst.accreditation_status === 'under_review' && (
                            <>
                              <Button
                                size="sm"
                                variant="outline"
                                className="text-green-600 hover:bg-green-50"
                                onClick={() => openApprovalModal(inst, 'approved')}
                                data-testid={`approve-btn-${inst.id}`}
                              >
                                <CheckCircle className="h-4 w-4 mr-1" />
                                Approve Accreditation
                              </Button>
                              <Button
                                size="sm"
                                variant="outline"
                                className="text-red-600 hover:bg-red-50"
                                onClick={() => openApprovalModal(inst, 'rejected')}
                              >
                                <XCircle className="h-4 w-4 mr-1" />
                                Reject
                              </Button>
                            </>
                          )}
                          {/* Step 4: Approved -> Issue Certificate */}
                          {inst.accreditation_status === 'approved' && !inst.accreditation_certificate_number && (
                            <Button
                              size="sm"
                              variant="outline"
                              className="text-blue-600 hover:bg-blue-50"
                              onClick={() => openCertificateModal(inst)}
                              data-testid={`issue-cert-btn-${inst.id}`}
                            >
                              <Award className="h-4 w-4 mr-1" />
                              Issue Certificate
                            </Button>
                          )}
                          {/* Suspend action for active/approved/accredited */}
                          {['active', 'under_review', 'approved', 'accredited'].includes(inst.accreditation_status) && (
                            <Button
                              size="sm"
                              variant="outline"
                              className="text-orange-600 hover:bg-orange-50"
                              onClick={() => openApprovalModal(inst, 'suspended')}
                            >
                              <AlertTriangle className="h-4 w-4 mr-1" />
                              Suspend
                            </Button>
                          )}
                          {/* Reinstate suspended */}
                          {inst.accreditation_status === 'suspended' && (
                            <Button
                              size="sm"
                              variant="outline"
                              className="text-green-600 hover:bg-green-50"
                              onClick={() => openApprovalModal(inst, 'active')}
                            >
                              <CheckCircle className="h-4 w-4 mr-1" />
                              Reinstate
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
      </div>

      {/* Detail Modal */}
      <Dialog open={detailModal} onOpenChange={setDetailModal}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle>Institution Details</DialogTitle>
          </DialogHeader>
          
          {selectedInstitution && (
            <div className="space-y-4 py-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Institution Name</p>
                  <p className="font-medium">{selectedInstitution.name}</p>
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Registration Number</p>
                  <p className="font-mono">{selectedInstitution.registration_number}</p>
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Type</p>
                  <p className="font-medium">{selectedInstitution.type || 'Training Center'}</p>
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Status</p>
                  {getStatusBadge(selectedInstitution.accreditation_status)}
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg col-span-2">
                  <p className="text-xs text-neutral-500">Address</p>
                  <p className="font-medium">{selectedInstitution.address || 'N/A'}</p>
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Contact Email</p>
                  <p className="font-medium">{selectedInstitution.contact_email}</p>
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Contact Phone</p>
                  <p className="font-medium">{selectedInstitution.contact_phone || 'N/A'}</p>
                </div>
                <div className="p-3 bg-neutral-50 rounded-lg">
                  <p className="text-xs text-neutral-500">Registered On</p>
                  <p className="font-medium">{formatDate(selectedInstitution.created_at)}</p>
                </div>
                {selectedInstitution.approved_at && (
                  <div className="p-3 bg-neutral-50 rounded-lg">
                    <p className="text-xs text-neutral-500">Accredited On</p>
                    <p className="font-medium">{formatDate(selectedInstitution.approved_at)}</p>
                  </div>
                )}
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Approval Modal */}
      <Dialog open={approvalModal} onOpenChange={setApprovalModal}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>
              {approvalAction === 'active' && 'Activate Institution Account'}
              {approvalAction === 'approved' && 'Approve Accreditation'}
              {approvalAction === 'rejected' && 'Reject Institution'}
              {approvalAction === 'suspended' && 'Suspend Institution'}
            </DialogTitle>
            <DialogDescription>
              {approvalAction === 'active' && 'This will activate the institution account. The institution admin can log in and an audit will be scheduled.'}
              {approvalAction === 'approved' && 'This will approve the institution for accreditation after successful audit. A certificate can then be issued.'}
              {approvalAction === 'rejected' && 'This institution will not be activated or accredited.'}
              {approvalAction === 'suspended' && 'This institution will be temporarily suspended from operations.'}
            </DialogDescription>
          </DialogHeader>
          
          {selectedInstitution && (
            <div className="space-y-4 py-4">
              <div className="p-3 bg-neutral-50 rounded-lg">
                <p className="font-medium">{selectedInstitution.name}</p>
                <p className="text-sm text-neutral-500">{selectedInstitution.registration_number}</p>
              </div>

              <div className="space-y-2">
                <label className="font-medium text-sm">Notes (Optional)</label>
                <Textarea
                  placeholder="Add any notes..."
                  value={approvalNotes}
                  onChange={(e) => setApprovalNotes(e.target.value)}
                  rows={3}
                />
              </div>
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setApprovalModal(false)}>Cancel</Button>
            <Button
              onClick={handleApproval}
              disabled={processingId === selectedInstitution?.id}
              className={
                approvalAction === 'active' ? 'bg-blue-600 hover:bg-blue-700' :
                approvalAction === 'approved' ? 'bg-green-600 hover:bg-green-700' :
                approvalAction === 'rejected' ? 'bg-red-600 hover:bg-red-700' :
                'bg-orange-600 hover:bg-orange-700'
              }
            >
              {processingId === selectedInstitution?.id ? (
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
              ) : approvalAction === 'active' ? (
                <CheckCircle className="h-4 w-4 mr-2" />
              ) : approvalAction === 'approved' ? (
                <CheckCircle className="h-4 w-4 mr-2" />
              ) : approvalAction === 'rejected' ? (
                <XCircle className="h-4 w-4 mr-2" />
              ) : (
                <AlertTriangle className="h-4 w-4 mr-2" />
              )}
              Confirm
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Issue Certificate Modal */}
      <Dialog open={certificateModal} onOpenChange={setCertificateModal}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Award className="h-5 w-5 text-blue-600" />
              Issue Accreditation Certificate
            </DialogTitle>
            <DialogDescription>
              Issue an official accreditation certificate to this institution.
            </DialogDescription>
          </DialogHeader>
          
          {selectedInstitution && (
            <div className="space-y-4 py-4">
              <div className="p-4 bg-blue-50 rounded-lg border border-blue-200">
                <p className="font-medium text-blue-900">{selectedInstitution.name}</p>
                <p className="text-sm text-blue-700">{selectedInstitution.registration_number}</p>
              </div>

              <Alert className="border-amber-200 bg-amber-50">
                <AlertTriangle className="h-4 w-4 text-amber-600" />
                <AlertDescription className="text-amber-700">
                  This will generate an official accreditation certificate valid for 3 years.
                  The institution will be notified and can download their certificate.
                </AlertDescription>
              </Alert>

              <div className="text-sm text-neutral-600 space-y-1">
                <p><strong>Certificate validity:</strong> 3 years from issue date</p>
                <p><strong>Features enabled:</strong> Student batch uploads, exam registrations</p>
              </div>
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setCertificateModal(false)}>Cancel</Button>
            <Button
              onClick={handleIssueCertificate}
              disabled={issuingCertificate}
              className="bg-blue-600 hover:bg-blue-700"
            >
              {issuingCertificate ? (
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
              ) : (
                <Award className="h-4 w-4 mr-2" />
              )}
              Issue Certificate
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default InstitutionManagement;
