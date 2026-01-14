import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { 
  FileText, CheckCircle, XCircle, Clock, ArrowRight, 
  User, Calendar, Search, Filter, Globe
} from 'lucide-react';
import { Input } from '../../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter } from '../../components/ui/dialog';
import { Textarea } from '../../components/ui/textarea';
import { toast } from 'sonner';

const StaffApplications = () => {
  const { api } = useAuth();
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('submitted');
  const [search, setSearch] = useState('');
  
  // Review dialog
  const [reviewDialog, setReviewDialog] = useState(false);
  const [selectedApp, setSelectedApp] = useState(null);
  const [reviewNotes, setReviewNotes] = useState('');
  const [amendmentNotes, setAmendmentNotes] = useState('');
  const [reviewLoading, setReviewLoading] = useState(false);

  const fetchApplications = async () => {
    try {
      const params = new URLSearchParams();
      if (filter !== 'all') params.append('status', filter);
      params.append('include_fcc', 'true');
      const response = await api.get(`/staff/applications?${params.toString()}`);
      setApplications(response.data.applications || []);
    } catch (error) {
      console.error('Failed to fetch applications:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchApplications();
  }, [api, filter]);

  const getStatusBadge = (status) => {
    const statusConfig = {
      submitted: { class: 'bg-blue-100 text-blue-700', label: 'Submitted' },
      under_review: { class: 'bg-yellow-100 text-yellow-700', label: 'Under Review' },
      amendment_required: { class: 'bg-red-100 text-red-700', label: 'Amendment Required' },
      approved: { class: 'bg-green-100 text-green-700', label: 'Approved' },
      rejected: { class: 'bg-red-100 text-red-700', label: 'Rejected' },
      payment_pending: { class: 'bg-orange-100 text-orange-700', label: 'Payment Pending' },
      payment_completed: { class: 'bg-green-100 text-green-700', label: 'Paid' },
    };
    const config = statusConfig[status] || { class: 'bg-neutral-100 text-neutral-600', label: status };
    return <Badge className={config.class}>{config.label}</Badge>;
  };

  const getSourceBadge = (app) => {
    if (app.is_fcc_application || app.application_source === 'fcc' || app.fcc_details) {
      return (
        <Badge className="bg-purple-100 text-purple-700 ml-2">
          <Globe className="h-3 w-3 mr-1" />
          FCC Application
        </Badge>
      );
    }
    return null;
  };

  const handleReview = async (decision) => {
    if (!selectedApp) return;
    
    setReviewLoading(true);
    try {
      // Use JSON body instead of query params
      await api.put(`/staff/applications/${selectedApp.id}/review`, {
        status: decision,
        review_notes: reviewNotes,
        amendment_notes: decision === 'amendment_required' ? amendmentNotes : null
      });
      
      const actionText = decision === 'approved' 
        ? 'approved - payment unlocked' 
        : decision === 'rejected' 
          ? 'rejected' 
          : 'sent for amendment';
      
      toast.success(`Application ${actionText}`);
      setReviewDialog(false);
      setSelectedApp(null);
      setReviewNotes('');
      setAmendmentNotes('');
      fetchApplications();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update application');
    } finally {
      setReviewLoading(false);
    }
  };

  const openReviewDialog = (app) => {
    setSelectedApp(app);
    setReviewDialog(true);
  };

  if (loading) {
    return (
      <DashboardLayout>
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-900"></div>
        </div>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout>
      <div className="space-y-6" data-testid="staff-applications-page">
        {/* Header */}
        <div>
          <h1 className="heading-section">Application Review</h1>
          <p className="text-neutral-600 mt-1">Review and process candidate applications</p>
        </div>

        {/* Filters */}
        <Card className="dashboard-card">
          <CardContent className="p-4">
            <div className="flex flex-col md:flex-row gap-4">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                <Input
                  placeholder="Search applications..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="pl-10"
                />
              </div>
              <Select value={filter} onValueChange={setFilter}>
                <SelectTrigger className="w-full md:w-48">
                  <Filter className="h-4 w-4 mr-2" />
                  <SelectValue placeholder="Filter by status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Status</SelectItem>
                  <SelectItem value="submitted">Submitted</SelectItem>
                  <SelectItem value="under_review">Under Review</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        {/* Applications */}
        {applications.length === 0 ? (
          <Card className="dashboard-card">
            <CardContent className="py-12 text-center">
              <FileText className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
              <h3 className="font-heading font-semibold text-lg mb-2">No Applications to Review</h3>
              <p className="text-neutral-500">All caught up! Check back later for new applications.</p>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {applications.map((app) => (
              <Card key={app.id} className="dashboard-card" data-testid={`application-${app.id}`}>
                <CardContent className="p-6">
                  <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                    <div className="flex items-start gap-4">
                      <div className={`w-12 h-12 rounded-lg flex items-center justify-center flex-shrink-0 ${
                        app.is_fcc_application || app.fcc_details ? 'bg-purple-100' : 'bg-primary-100'
                      }`}>
                        {app.is_fcc_application || app.fcc_details ? (
                          <Globe className="h-6 w-6 text-purple-700" />
                        ) : (
                          <FileText className="h-6 w-6 text-primary-900" />
                        )}
                      </div>
                      <div>
                        <div className="flex items-center gap-2 mb-1 flex-wrap">
                          <h3 className="font-semibold">{app.exam_type?.name || 'Examination'}</h3>
                          {getStatusBadge(app.status)}
                          {getSourceBadge(app)}
                        </div>
                        <p className="text-sm text-neutral-500 font-mono">{app.application_number}</p>
                        
                        {/* FCC Details */}
                        {app.fcc_details && (
                          <div className="mt-2 p-2 bg-purple-50 rounded text-sm">
                            <p><strong>Foreign Country:</strong> {app.fcc_details.foreign_country}</p>
                            <p><strong>Qualification:</strong> {app.fcc_details.foreign_qualification}</p>
                            <p><strong>Target Class:</strong> <span className="capitalize">{app.fcc_details.target_competency_class?.replace(/_/g, ' ')}</span></p>
                          </div>
                        )}
                        
                        {app.candidate?.user && (
                          <div className="flex items-center gap-4 mt-2 text-sm">
                            <span className="flex items-center gap-1 text-neutral-600">
                              <User className="h-4 w-4" />
                              {app.candidate.user.first_name} {app.candidate.user.last_name}
                            </span>
                            <span className="text-neutral-400">{app.candidate.user.email}</span>
                          </div>
                        )}
                        
                        <div className="flex items-center gap-4 mt-2 text-sm text-neutral-500">
                          <span className="flex items-center gap-1">
                            <Calendar className="h-4 w-4" />
                            Submitted: {new Date(app.created_at).toLocaleDateString()}
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-3">
                      {(app.status === 'submitted' || app.status === 'under_review') && (
                        <Link to={`/staff/applications/${app.id}`}>
                          <Button 
                            className="bg-primary-900 hover:bg-primary-800"
                            data-testid={`review-btn-${app.id}`}
                          >
                            Review
                          </Button>
                        </Link>
                      )}
                      <Link to={`/staff/applications/${app.id}`}>
                        <Button variant="outline" size="sm">
                          View Details <ArrowRight className="ml-1 h-4 w-4" />
                        </Button>
                      </Link>
                    </div>
                  </div>

                  {/* Applicant Details Preview */}
                  {app.applicant_details && (
                    <div className="mt-4 p-4 bg-neutral-50 rounded-lg">
                      <p className="text-sm font-semibold mb-2">Applicant Details</p>
                      <div className="grid md:grid-cols-3 gap-4 text-sm">
                        <div>
                          <span className="text-neutral-500">Name: </span>
                          <span>{app.applicant_details.full_name}</span>
                        </div>
                        <div>
                          <span className="text-neutral-500">IC/Passport: </span>
                          <span>{app.applicant_details.ic_passport}</span>
                        </div>
                        <div>
                          <span className="text-neutral-500">Phone: </span>
                          <span>{app.applicant_details.phone}</span>
                        </div>
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        {/* Review Dialog */}
        <Dialog open={reviewDialog} onOpenChange={setReviewDialog}>
          <DialogContent className="max-w-lg">
            <DialogHeader>
              <DialogTitle className="font-heading">Review Application</DialogTitle>
              <DialogDescription>
                {selectedApp?.application_number} - {selectedApp?.exam_type?.name}
              </DialogDescription>
            </DialogHeader>

            <div className="space-y-4">
              <div>
                <label className="text-sm font-medium">Review Notes</label>
                <Textarea
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  placeholder="Add any notes about this application..."
                  rows={3}
                  className="mt-1"
                />
              </div>

              <div>
                <label className="text-sm font-medium">Amendment Notes (if requesting amendment)</label>
                <Textarea
                  value={amendmentNotes}
                  onChange={(e) => setAmendmentNotes(e.target.value)}
                  placeholder="Specify what needs to be amended..."
                  rows={3}
                  className="mt-1"
                />
              </div>
            </div>

            <DialogFooter className="flex-col sm:flex-row gap-2">
              <Button
                variant="outline"
                onClick={() => handleReview('amendment_required')}
                disabled={reviewLoading || !amendmentNotes}
                className="text-yellow-600 border-yellow-600 hover:bg-yellow-50"
              >
                <Clock className="mr-2 h-4 w-4" />
                Request Amendment
              </Button>
              <Button
                variant="outline"
                onClick={() => handleReview('rejected')}
                disabled={reviewLoading}
                className="text-red-600 border-red-600 hover:bg-red-50"
              >
                <XCircle className="mr-2 h-4 w-4" />
                Reject
              </Button>
              <Button
                onClick={() => handleReview('approved')}
                disabled={reviewLoading}
                className="bg-secondary-700 hover:bg-secondary-800"
              >
                <CheckCircle className="mr-2 h-4 w-4" />
                Approve
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>
    </DashboardLayout>
  );
};

export default StaffApplications;
