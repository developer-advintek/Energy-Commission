import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Textarea } from '../../components/ui/textarea';
import { Badge } from '../../components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogFooter, DialogTrigger } from '../../components/ui/dialog';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { 
  BookOpen, Plus, Edit, Trash2, Clock, DollarSign, CheckCircle
} from 'lucide-react';
import { toast } from 'sonner';

const ExamTypeManagement = () => {
  const { api } = useAuth();
  const [examTypes, setExamTypes] = useState([]);
  const [loading, setLoading] = useState(true);
  
  // Create dialog
  const [createDialog, setCreateDialog] = useState(false);
  const [createLoading, setCreateLoading] = useState(false);
  const [newExamType, setNewExamType] = useState({
    name: '',
    competency_class: 'gas_fitter_iii',
    description: '',
    duration_minutes: 120,
    passing_score: 60,
    eligibility_requirements: ''
  });

  const fetchExamTypes = async () => {
    try {
      const response = await api.get('/exam-types?active_only=false');
      setExamTypes(response.data.exam_types || []);
    } catch (error) {
      console.error('Failed to fetch exam types:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchExamTypes();
  }, [api]);

  const handleCreateExamType = async (e) => {
    e.preventDefault();
    setCreateLoading(true);
    
    try {
      await api.post('/admin/exam-types', newExamType);
      toast.success('Exam type created successfully');
      setCreateDialog(false);
      setNewExamType({
        name: '',
        competency_class: 'gas_fitter_iii',
        description: '',
        duration_minutes: 120,
        passing_score: 60,
        eligibility_requirements: ''
      });
      fetchExamTypes();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create exam type');
    } finally {
      setCreateLoading(false);
    }
  };

  const getClassBadgeColor = (competencyClass) => {
    const colors = {
      gas_engineer: 'bg-red-100 text-red-700',
      gas_engineer_supervisor: 'bg-orange-100 text-orange-700',
      gas_fitter_i: 'bg-blue-100 text-blue-700',
      gas_fitter_ii: 'bg-green-100 text-green-700',
      gas_fitter_iii: 'bg-yellow-100 text-yellow-700'
    };
    return colors[competencyClass] || 'bg-gray-100 text-gray-700';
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
      <div className="space-y-6" data-testid="exam-type-management-page">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h1 className="heading-section">Exam Type Management</h1>
            <p className="text-neutral-600 mt-1">Configure examination types and fees</p>
          </div>
          <Dialog open={createDialog} onOpenChange={setCreateDialog}>
            <DialogTrigger asChild>
              <Button className="bg-primary-900 hover:bg-primary-800" data-testid="create-exam-type-btn">
                <Plus className="mr-2 h-4 w-4" />
                Add Exam Type
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-lg">
              <DialogHeader>
                <DialogTitle className="font-heading">Create Exam Type</DialogTitle>
                <DialogDescription>Add a new examination type to the system</DialogDescription>
              </DialogHeader>
              <form onSubmit={handleCreateExamType} className="space-y-4">
                <div>
                  <Label htmlFor="name">Exam Name</Label>
                  <Input
                    id="name"
                    value={newExamType.name}
                    onChange={(e) => setNewExamType({...newExamType, name: e.target.value})}
                    placeholder="e.g., Gas Fitter Class III Examination"
                    required
                  />
                </div>
                <div>
                  <Label htmlFor="competency_class">Competency Class</Label>
                  <Select
                    value={newExamType.competency_class}
                    onValueChange={(value) => setNewExamType({...newExamType, competency_class: value})}
                  >
                    <SelectTrigger>
                      <SelectValue placeholder="Select class" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="gas_engineer">Gas Engineer</SelectItem>
                      <SelectItem value="gas_engineer_supervisor">Gas Engineer Supervisor</SelectItem>
                      <SelectItem value="gas_fitter_i">Gas Fitter Class I</SelectItem>
                      <SelectItem value="gas_fitter_ii">Gas Fitter Class II</SelectItem>
                      <SelectItem value="gas_fitter_iii">Gas Fitter Class III</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div>
                  <Label htmlFor="description">Description</Label>
                  <Textarea
                    id="description"
                    value={newExamType.description}
                    onChange={(e) => setNewExamType({...newExamType, description: e.target.value})}
                    placeholder="Brief description of the exam"
                    rows={2}
                  />
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="duration">Duration (minutes)</Label>
                    <Input
                      id="duration"
                      type="number"
                      value={newExamType.duration_minutes}
                      onChange={(e) => setNewExamType({...newExamType, duration_minutes: parseInt(e.target.value)})}
                      min={30}
                      max={300}
                    />
                  </div>
                  <div>
                    <Label htmlFor="passing_score">Passing Score (%)</Label>
                    <Input
                      id="passing_score"
                      type="number"
                      value={newExamType.passing_score}
                      onChange={(e) => setNewExamType({...newExamType, passing_score: parseInt(e.target.value)})}
                      min={0}
                      max={100}
                    />
                  </div>
                </div>
                <div>
                  <Label htmlFor="eligibility">Eligibility Requirements</Label>
                  <Textarea
                    id="eligibility"
                    value={newExamType.eligibility_requirements}
                    onChange={(e) => setNewExamType({...newExamType, eligibility_requirements: e.target.value})}
                    placeholder="Requirements to be eligible for this exam"
                    rows={2}
                  />
                </div>
                <DialogFooter>
                  <Button type="button" variant="outline" onClick={() => setCreateDialog(false)}>
                    Cancel
                  </Button>
                  <Button type="submit" className="bg-primary-900" disabled={createLoading}>
                    {createLoading ? 'Creating...' : 'Create Exam Type'}
                  </Button>
                </DialogFooter>
              </form>
            </DialogContent>
          </Dialog>
        </div>

        {/* Exam Types Grid */}
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {examTypes.map((exam) => (
            <Card key={exam.id} className="dashboard-card">
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div>
                    <Badge className={getClassBadgeColor(exam.competency_class)}>
                      {exam.competency_class.replace(/_/g, ' ').toUpperCase()}
                    </Badge>
                    <CardTitle className="font-heading text-lg mt-2">{exam.name}</CardTitle>
                    <CardDescription className="mt-1">{exam.description}</CardDescription>
                  </div>
                  {exam.is_active ? (
                    <Badge className="bg-green-100 text-green-700">Active</Badge>
                  ) : (
                    <Badge variant="outline">Inactive</Badge>
                  )}
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-neutral-600 flex items-center gap-2">
                      <DollarSign className="h-4 w-4" />
                      Exam Fee
                    </span>
                    <span className="font-mono font-semibold">RM {exam.exam_fee?.toFixed(2)}</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-neutral-600 flex items-center gap-2">
                      <DollarSign className="h-4 w-4" />
                      Registration Fee
                    </span>
                    <span className="font-mono font-semibold">RM {exam.registration_fee?.toFixed(2)}</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-neutral-600 flex items-center gap-2">
                      <Clock className="h-4 w-4" />
                      Duration
                    </span>
                    <span className="font-mono">{exam.duration_minutes} min</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-neutral-600 flex items-center gap-2">
                      <CheckCircle className="h-4 w-4" />
                      Passing Score
                    </span>
                    <span className="font-mono">{exam.passing_score}%</span>
                  </div>
                  
                  <div className="pt-3 border-t">
                    <p className="text-sm font-semibold text-primary-900">
                      Total: RM {((exam.exam_fee || 0) + (exam.registration_fee || 0)).toFixed(2)}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* Fee Summary Table */}
        <Card className="dashboard-card">
          <CardHeader>
            <CardTitle className="font-heading">Fee Summary (Gas Supply Regulations 1997)</CardTitle>
            <CardDescription>Standard fees for all competency classes</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Competency Class</TableHead>
                    <TableHead className="text-right">Exam Fee</TableHead>
                    <TableHead className="text-right">Registration Fee</TableHead>
                    <TableHead className="text-right">Total</TableHead>
                    <TableHead>Eligibility</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {examTypes.map((exam) => (
                    <TableRow key={exam.id}>
                      <TableCell>
                        <Badge className={getClassBadgeColor(exam.competency_class)}>
                          {exam.competency_class.replace(/_/g, ' ')}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right font-mono">RM {exam.exam_fee?.toFixed(2)}</TableCell>
                      <TableCell className="text-right font-mono">RM {exam.registration_fee?.toFixed(2)}</TableCell>
                      <TableCell className="text-right font-mono font-semibold">
                        RM {((exam.exam_fee || 0) + (exam.registration_fee || 0)).toFixed(2)}
                      </TableCell>
                      <TableCell className="text-sm text-neutral-600 max-w-xs truncate">
                        {exam.eligibility_requirements}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
      </div>
    </DashboardLayout>
  );
};

export default ExamTypeManagement;
