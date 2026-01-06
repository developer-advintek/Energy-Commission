import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { 
  Award, CheckCircle, XCircle, Clock, Loader2, Calendar,
  FileText, TrendingUp, BarChart3, AlertCircle
} from 'lucide-react';
import { toast } from 'sonner';
import { format, parseISO } from 'date-fns';

const ResultsPage = () => {
  const { api } = useAuth();
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchResults = async () => {
      try {
        const response = await api.get('/candidate/results');
        setResults(response.data.results || []);
      } catch (error) {
        console.error('Failed to fetch results:', error);
        toast.error('Failed to load results');
      } finally {
        setLoading(false);
      }
    };
    fetchResults();
  }, [api]);

  const formatDate = (dateStr) => {
    if (!dateStr) return 'N/A';
    try {
      return format(parseISO(dateStr), 'dd MMM yyyy');
    } catch {
      return dateStr.slice(0, 10);
    }
  };

  const getResultBadge = (status) => {
    if (status === 'pass') {
      return (
        <Badge className="bg-green-100 text-green-700 text-base px-4 py-1">
          <CheckCircle className="h-4 w-4 mr-1" />
          PASS
        </Badge>
      );
    }
    return (
      <Badge className="bg-red-100 text-red-700 text-base px-4 py-1">
        <XCircle className="h-4 w-4 mr-1" />
        FAIL
      </Badge>
    );
  };

  // Calculate stats
  const passedCount = results.filter(r => r.status === 'pass').length;
  const failedCount = results.filter(r => r.status === 'fail').length;
  const avgScore = results.length > 0 
    ? (results.reduce((sum, r) => sum + r.percentage, 0) / results.length).toFixed(1)
    : 0;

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
      <div className="space-y-6" data-testid="results-page">
        {/* Header */}
        <div>
          <h1 className="heading-section">My Exam Results</h1>
          <p className="text-neutral-600 mt-1">View your exam performance and scores</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                  <BarChart3 className="h-5 w-5 text-primary-900" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{results.length}</p>
                  <p className="text-sm text-neutral-500">Total Exams</p>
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
                  <p className="text-2xl font-heading font-bold text-green-600">{passedCount}</p>
                  <p className="text-sm text-neutral-500">Passed</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-red-100 rounded-lg flex items-center justify-center">
                  <XCircle className="h-5 w-5 text-red-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold text-red-600">{failedCount}</p>
                  <p className="text-sm text-neutral-500">Failed</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <TrendingUp className="h-5 w-5 text-blue-700" />
                </div>
                <div>
                  <p className="text-2xl font-heading font-bold">{avgScore}%</p>
                  <p className="text-sm text-neutral-500">Avg Score</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Results List */}
        {results.length === 0 ? (
          <Card>
            <CardContent className="p-8 text-center">
              <Award className="h-16 w-16 mx-auto text-neutral-300 mb-4" />
              <h3 className="text-lg font-semibold text-neutral-700 mb-2">No Results Yet</h3>
              <p className="text-neutral-500 mb-4">
                Your exam results will appear here once they are published.
              </p>
              <Button variant="outline" onClick={() => window.location.href = '/candidate/applications'}>
                View My Applications
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {results.map((result) => (
              <Card key={result.id} className="overflow-hidden" data-testid={`result-card-${result.id}`}>
                <div className="flex flex-col lg:flex-row">
                  {/* Score Visual */}
                  <div className={`lg:w-48 p-6 flex items-center justify-center ${
                    result.status === 'pass' 
                      ? 'bg-gradient-to-br from-green-500 to-green-600' 
                      : 'bg-gradient-to-br from-red-500 to-red-600'
                  }`}>
                    <div className="text-center text-white">
                      <p className="text-4xl font-bold">{result.percentage}%</p>
                      <p className="text-sm opacity-80 mt-1">Score</p>
                    </div>
                  </div>

                  {/* Result Details */}
                  <div className="flex-1 p-6">
                    <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
                      <div className="flex-1">
                        <div className="flex items-center gap-3 mb-3">
                          <h3 className="text-lg font-semibold">{result.exam_type_name}</h3>
                          {getResultBadge(result.status)}
                        </div>

                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
                          <div>
                            <p className="text-neutral-500">Score</p>
                            <p className="font-medium">{result.score} / {result.total_marks}</p>
                          </div>
                          <div>
                            <p className="text-neutral-500">Passing Score</p>
                            <p className="font-medium">{result.passing_score || 60}%</p>
                          </div>
                          <div>
                            <p className="text-neutral-500">Exam Date</p>
                            <p className="font-medium">{formatDate(result.exam_date)}</p>
                          </div>
                          <div>
                            <p className="text-neutral-500">Published</p>
                            <p className="font-medium">{formatDate(result.published_at || result.graded_at)}</p>
                          </div>
                        </div>

                        {result.status === 'pass' && (
                          <div className="mt-4 p-3 bg-green-50 rounded-lg border border-green-200">
                            <div className="flex items-center gap-2 text-green-700">
                              <Award className="h-5 w-5" />
                              <span className="font-medium">Congratulations! You have passed.</span>
                            </div>
                            <p className="text-sm text-green-600 mt-1">
                              You can now download your certificate from the Certificates page.
                            </p>
                          </div>
                        )}

                        {result.status === 'fail' && (
                          <div className="mt-4 p-3 bg-red-50 rounded-lg border border-red-200">
                            <div className="flex items-center gap-2 text-red-700">
                              <AlertCircle className="h-5 w-5" />
                              <span className="font-medium">You did not pass this exam.</span>
                            </div>
                            <p className="text-sm text-red-600 mt-1">
                              You may re-apply for this exam after the cooldown period.
                            </p>
                          </div>
                        )}
                      </div>

                      {/* Score Breakdown */}
                      <div className="w-32 text-center">
                        <div className="relative">
                          <svg className="w-24 h-24 mx-auto" viewBox="0 0 100 100">
                            <circle
                              className="text-neutral-200"
                              strokeWidth="8"
                              stroke="currentColor"
                              fill="transparent"
                              r="42"
                              cx="50"
                              cy="50"
                            />
                            <circle
                              className={result.status === 'pass' ? 'text-green-500' : 'text-red-500'}
                              strokeWidth="8"
                              strokeLinecap="round"
                              stroke="currentColor"
                              fill="transparent"
                              r="42"
                              cx="50"
                              cy="50"
                              style={{
                                strokeDasharray: `${result.percentage * 2.64} 264`,
                                transform: 'rotate(-90deg)',
                                transformOrigin: '50% 50%'
                              }}
                            />
                          </svg>
                          <div className="absolute inset-0 flex items-center justify-center">
                            <span className={`text-lg font-bold ${
                              result.status === 'pass' ? 'text-green-600' : 'text-red-600'
                            }`}>
                              {result.percentage}%
                            </span>
                          </div>
                        </div>
                        <p className="text-xs text-neutral-500 mt-2">
                          {result.score} correct answers
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}

        {/* Info Section */}
        {passedCount > 0 && (
          <Card className="bg-blue-50 border-blue-200">
            <CardContent className="p-4">
              <div className="flex items-start gap-3">
                <Award className="h-5 w-5 text-blue-600 mt-0.5" />
                <div>
                  <h4 className="font-medium text-blue-900">Certificate Available</h4>
                  <p className="text-sm text-blue-700 mt-1">
                    You have {passedCount} passed exam(s). Visit the Certificates page to download 
                    your competency certificate(s).
                  </p>
                  <Button 
                    size="sm" 
                    className="mt-2"
                    onClick={() => window.location.href = '/candidate/certificates'}
                  >
                    View Certificates
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </DashboardLayout>
  );
};

export default ResultsPage;
