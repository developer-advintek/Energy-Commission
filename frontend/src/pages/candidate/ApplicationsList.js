import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { 
  FileText, Plus, ArrowRight, Search, Filter, 
  Calendar, Clock, CheckCircle, AlertTriangle
} from 'lucide-react';
import { Input } from '../../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';

const ApplicationsList = () => {
  const { api } = useAuth();
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');
  const [search, setSearch] = useState('');

  useEffect(() => {
    const fetchApplications = async () => {
      try {
        const response = await api.get('/candidate/applications');
        setApplications(response.data.applications || []);
      } catch (error) {
        console.error('Failed to fetch applications:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchApplications();
  }, [api]);

  const getStatusBadge = (status) => {
    const statusConfig = {
      draft: { class: 'badge-neutral', label: 'Draft' },
      submitted: { class: 'badge-primary', label: 'Submitted' },
      under_review: { class: 'badge-warning', label: 'Under Review' },
      amendment_required: { class: 'badge-error', label: 'Amendment Required' },
      approved: { class: 'badge-success', label: 'Approved' },
      rejected: { class: 'badge-error', label: 'Rejected' },
      payment_pending: { class: 'badge-warning', label: 'Payment Pending' },
      payment_completed: { class: 'badge-success', label: 'Paid' },
    };
    const config = statusConfig[status] || { class: 'badge-neutral', label: status };
    return <span className={config.class}>{config.label}</span>;
  };

  const filteredApplications = applications.filter(app => {
    const matchesFilter = filter === 'all' || app.status === filter;
    const matchesSearch = search === '' || 
      app.application_number?.toLowerCase().includes(search.toLowerCase()) ||
      app.exam_type?.name?.toLowerCase().includes(search.toLowerCase());
    return matchesFilter && matchesSearch;
  });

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
      <div className="space-y-6" data-testid="applications-list-page">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h1 className="heading-section">My Applications</h1>
            <p className="text-neutral-600 mt-1">Manage your examination applications</p>
          </div>
          <Link to="/candidate/applications/new">
            <Button className="bg-primary-900 hover:bg-primary-800" data-testid="new-application-btn">
              <Plus className="mr-2 h-4 w-4" />
              New Application
            </Button>
          </Link>
        </div>

        {/* Filters */}
        <Card className="dashboard-card">
          <CardContent className="p-4">
            <div className="flex flex-col md:flex-row gap-4">
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                <Input
                  placeholder="Search by application number or exam type..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="pl-10"
                  data-testid="search-input"
                />
              </div>
              <Select value={filter} onValueChange={setFilter}>
                <SelectTrigger className="w-full md:w-48" data-testid="filter-select">
                  <Filter className="h-4 w-4 mr-2" />
                  <SelectValue placeholder="Filter by status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Status</SelectItem>
                  <SelectItem value="submitted">Submitted</SelectItem>
                  <SelectItem value="under_review">Under Review</SelectItem>
                  <SelectItem value="payment_pending">Payment Pending</SelectItem>
                  <SelectItem value="payment_completed">Paid</SelectItem>
                  <SelectItem value="amendment_required">Amendment Required</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        {/* Applications List */}
        {filteredApplications.length === 0 ? (
          <Card className="dashboard-card">
            <CardContent className="py-12 text-center">
              <FileText className="h-16 w-16 text-neutral-300 mx-auto mb-4" />
              <h3 className="font-heading font-semibold text-lg mb-2">No Applications Found</h3>
              <p className="text-neutral-500 mb-6">
                {search || filter !== 'all' 
                  ? 'No applications match your search criteria'
                  : 'Start by creating your first examination application'
                }
              </p>
              {!search && filter === 'all' && (
                <Link to="/candidate/applications/new">
                  <Button className="bg-primary-900 hover:bg-primary-800">
                    <Plus className="mr-2 h-4 w-4" />
                    Create Application
                  </Button>
                </Link>
              )}
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {filteredApplications.map((app) => (
              <Card key={app.id} className="dashboard-card" data-testid={`application-${app.id}`}>
                <CardContent className="p-6">
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                    <div className="flex items-start gap-4">
                      <div className="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center flex-shrink-0">
                        <FileText className="h-6 w-6 text-primary-900" />
                      </div>
                      <div>
                        <h3 className="font-semibold">{app.exam_type?.name || 'Examination'}</h3>
                        <p className="text-sm text-neutral-500 font-mono">{app.application_number}</p>
                        <div className="flex items-center gap-4 mt-2 text-sm text-neutral-500">
                          <span className="flex items-center gap-1">
                            <Calendar className="h-4 w-4" />
                            {new Date(app.created_at).toLocaleDateString()}
                          </span>
                          {app.payment_amount && (
                            <span className="font-mono">
                              RM {app.payment_amount.toFixed(2)}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-4">
                      {getStatusBadge(app.status)}
                      
                      {app.status === 'payment_pending' && (
                        <Link to={`/candidate/applications/${app.id}/pay`}>
                          <Button size="sm" className="bg-secondary-700 hover:bg-secondary-800">
                            Pay Now
                          </Button>
                        </Link>
                      )}
                      
                      {app.status === 'payment_completed' && !app.booking && (
                        <Link to={`/candidate/applications/${app.id}/book`}>
                          <Button size="sm" className="bg-primary-900 hover:bg-primary-800">
                            Book Exam
                          </Button>
                        </Link>
                      )}
                      
                      <Link to={`/candidate/applications/${app.id}`}>
                        <Button variant="outline" size="sm">
                          View <ArrowRight className="ml-1 h-4 w-4" />
                        </Button>
                      </Link>
                    </div>
                  </div>

                  {/* Booking Info */}
                  {app.booking && (
                    <div className="mt-4 p-4 bg-secondary-50 rounded-lg">
                      <div className="flex items-center gap-2 text-secondary-700">
                        <CheckCircle className="h-4 w-4" />
                        <span className="font-semibold text-sm">Exam Booked</span>
                      </div>
                      <div className="mt-2 text-sm text-secondary-900">
                        <p>Docket: <span className="font-mono">{app.booking.docket_number}</span></p>
                        {app.booking.session && (
                          <>
                            <p>Date: {app.booking.session.session_date} at {app.booking.session.start_time}</p>
                            <p>Venue: {app.booking.session.venue}</p>
                          </>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Amendment Notice */}
                  {app.status === 'amendment_required' && app.amendment_notes && (
                    <div className="mt-4 p-4 bg-red-50 rounded-lg border border-red-200">
                      <div className="flex items-center gap-2 text-red-700">
                        <AlertTriangle className="h-4 w-4" />
                        <span className="font-semibold text-sm">Amendment Required</span>
                      </div>
                      <p className="mt-2 text-sm text-red-600">{app.amendment_notes}</p>
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};

export default ApplicationsList;
