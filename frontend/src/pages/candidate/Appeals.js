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
  Shield, AlertTriangle, Clock, CheckCircle, XCircle, Loader2, 
  FileText, RefreshCw
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const CandidateAppeals = () => {
  const { api } = useAuth();
  const [loading, setLoading] = useState(true);
  const [enforcements, setEnforcements] = useState([]);
  const [appeals, setAppeals] = useState([]);
  
  // Appeal modal
  const [appealModal, setAppealModal] = useState(false);
  const [selectedEnforcement, setSelectedEnforcement] = useState(null);
  const [appealReason, setAppealReason] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [enfRes, appRes] = await Promise.all([
        api.get('/candidate/enforcements'),
        api.get('/candidate/appeals')
      ]);
      setEnforcements(enfRes.data.enforcements || []);
      setAppeals(appRes.data.appeals || []);
    } catch (error) {
      console.error('Failed to fetch data:', error);
      toast.error('Failed to load data');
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
      submitted: { class: 'bg-yellow-100 text-yellow-700', label: 'Pending Review', icon: Clock },
      under_review: { class: 'bg-blue-100 text-blue-700', label: 'Under Review', icon: RefreshCw },
      approved: { class: 'bg-green-100 text-green-700', label: 'Approved', icon: CheckCircle },
      rejected: { class: 'bg-red-100 text-red-700', label: 'Rejected', icon: XCircle }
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

  const getActionBadge = (action) => {
    const config = {
      suspension: { class: 'bg-orange-100 text-orange-700', label: 'Suspension' },
      cancellation: { class: 'bg-red-100 text-red-700', label: 'Cancellation' },
      warning: { class: 'bg-yellow-100 text-yellow-700', label: 'Warning' }
    };
    const c = config[action] || { class: 'bg-neutral-100 text-neutral-600', label: action };
    return <Badge className={c.class}>{c.label}</Badge>;
  };

  const canAppeal = (enforcement) => {
    // Can only appeal active enforcements without a pending appeal
    if (enforcement.status !== 'active') return false;
    
    const hasActiveAppeal = appeals.some(
      a => a.enforcement_id === enforcement.id && 
           (a.status === 'submitted' || a.status === 'under_review')
    );
    return !hasActiveAppeal;
  };

  const handleSubmitAppeal = async () => {
    if (!appealReason.trim()) {
      toast.error('Please provide a reason for your appeal');
      return;
    }
    
    setSubmitting(true);
    try {
      await api.post('/candidate/appeals', {
        enforcement_id: selectedEnforcement.id,
        reason: appealReason
      });
      toast.success('Appeal submitted successfully');
      setAppealModal(false);
      setSelectedEnforcement(null);
      setAppealReason('');
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to submit appeal');
    } finally {
      setSubmitting(false);
    }
  };

  // Stats
  const activeEnforcements = enforcements.filter(e => e.status === 'active').length;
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
      <div className="space-y-6" data-testid="candidate-appeals">
        {/* Header */}
        <div>
          <h1 className="heading-section">Enforcements & Appeals</h1>
          <p className="text-neutral-600 mt-1">View enforcement actions and submit appeals</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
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
                  <p className="text-2xl font-heading font-bold text-red-700">{activeEnforcements}</p>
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
                  <p className="text-2xl font-heading font-bold text-yellow-700">{pendingAppeals}</p>
                  <p className="text-sm text-neutral-500">Pending Appeals</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Active Enforcements Alert */}
        {activeEnforcements > 0 && (
          <Alert className="border-red-200 bg-red-50">
            <AlertTriangle className="h-4 w-4 text-red-600" />
            <AlertDescription className="text-red-700">
              You have <strong>{activeEnforcements}</strong> active enforcement(s). Some features may be restricted.
              You can submit an appeal if you believe this action was in error.
            </AlertDescription>
          </Alert>
        )}

        {/* Enforcements */}
        <Card>
          <CardHeader>
            <CardTitle>Enforcement Actions</CardTitle>
            <CardDescription>Actions issued against your account</CardDescription>
          </CardHeader>
          <CardContent>
            {enforcements.length === 0 ? (
              <div className="text-center py-12">
                <CheckCircle className="h-16 w-16 text-green-300 mx-auto mb-4" />
                <h3 className="font-heading font-semibold text-lg mb-2 text-green-700">No Enforcements</h3>
                <p className="text-neutral-500">Your account is in good standing.</p>
              </div>
            ) : (
              <div className="space-y-4">
                {enforcements.map((e) => (
                  <Card key={e.id} className="overflow-hidden" data-testid={`enforcement-${e.id}`}>
                    <div className="flex flex-col md:flex-row">
                      <div className={`md:w-2 ${e.status === 'active' ? 'bg-red-500' : e.status === 'lifted' ? 'bg-green-500' : 'bg-yellow-500'}`} />
                      <div className="flex-1 p-4">
                        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                          <div>
                            <div className="flex items-center gap-2 mb-2">
                              {getActionBadge(e.action_type)}
                              {getStatusBadge(e.status)}
                            </div>
                            <p className="text-neutral-700">{e.reason}</p>
                            <p className="text-sm text-neutral-500 mt-1">
                              Effective: {formatDate(e.effective_date)}
                              {e.end_date && ` - ${formatDate(e.end_date)}`}
                            </p>
                          </div>
                          <div className="flex-shrink-0">
                            {canAppeal(e) && (
                              <Button
                                onClick={() => { setSelectedEnforcement(e); setAppealModal(true); }}
                                data-testid={`appeal-btn-${e.id}`}
                              >
                                <FileText className="h-4 w-4 mr-2" />
                                Submit Appeal
                              </Button>
                            )}
                            {e.status === 'appealed' && (
                              <Badge className="bg-yellow-100 text-yellow-700">
                                <Clock className="h-3 w-3 mr-1" />
                                Appeal Pending
                              </Badge>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Appeals History */}
        {appeals.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle>Your Appeals</CardTitle>
              <CardDescription>History of appeals you have submitted</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {appeals.map((a) => (
                  <Card key={a.id} className="overflow-hidden" data-testid={`appeal-${a.id}`}>
                    <div className="p-4">
                      <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-2">
                            {getAppealStatusBadge(a.status)}
                            <span className="text-sm text-neutral-500">
                              Submitted {formatDate(a.created_at)}
                            </span>
                          </div>
                          <p className="font-medium">Your Appeal:</p>
                          <p className="text-neutral-700">{a.reason}</p>
                          
                          {a.enforcement && (
                            <div className="mt-3 p-3 bg-neutral-50 rounded-lg">
                              <p className="text-sm text-neutral-500">Original Enforcement:</p>
                              <div className="flex items-center gap-2 mt-1">
                                {getActionBadge(a.enforcement.action_type)}
                              </div>
                              <p className="text-sm text-neutral-600 mt-1">{a.enforcement.reason}</p>
                            </div>
                          )}
                          
                          {a.decision_notes && (
                            <div className="mt-3 p-3 bg-blue-50 rounded-lg">
                              <p className="text-sm text-blue-700 font-medium">Decision Notes:</p>
                              <p className="text-sm text-blue-600">{a.decision_notes}</p>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  </Card>
                ))}
              </div>
            </CardContent>
          </Card>
        )}

        {/* Info */}
        <Card className="bg-blue-50 border-blue-200">
          <CardContent className="p-4">
            <div className="flex items-start gap-3">
              <Shield className="h-5 w-5 text-blue-600 mt-0.5" />
              <div>
                <h4 className="font-medium text-blue-900">About Appeals</h4>
                <p className="text-sm text-blue-700 mt-1">
                  If you believe an enforcement action was issued in error, you can submit an appeal.
                  Appeals are reviewed by ST Energy Commission staff and you will be notified of the decision.
                  If approved, the enforcement will be lifted and your access restored.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Submit Appeal Modal */}
      <Dialog open={appealModal} onOpenChange={setAppealModal}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Submit Appeal</DialogTitle>
            <DialogDescription>
              Explain why you believe this enforcement should be lifted
            </DialogDescription>
          </DialogHeader>
          
          {selectedEnforcement && (
            <div className="space-y-4 py-4">
              <div className="p-3 bg-red-50 rounded-lg">
                <p className="text-xs text-neutral-500">Enforcement Being Appealed</p>
                <div className="flex items-center gap-2 mt-1">
                  {getActionBadge(selectedEnforcement.action_type)}
                </div>
                <p className="text-sm text-neutral-700 mt-1">{selectedEnforcement.reason}</p>
              </div>
              
              <div className="space-y-2">
                <Label>Reason for Appeal *</Label>
                <Textarea
                  placeholder="Explain why you believe this enforcement should be lifted..."
                  value={appealReason}
                  onChange={(e) => setAppealReason(e.target.value)}
                  rows={4}
                />
              </div>
            </div>
          )}

          <DialogFooter>
            <Button variant="outline" onClick={() => setAppealModal(false)}>Cancel</Button>
            <Button onClick={handleSubmitAppeal} disabled={submitting}>
              {submitting ? (
                <Loader2 className="h-4 w-4 animate-spin mr-2" />
              ) : (
                <FileText className="h-4 w-4 mr-2" />
              )}
              Submit Appeal
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default CandidateAppeals;
