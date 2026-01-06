import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Textarea } from '../../components/ui/textarea';
import { Badge } from '../../components/ui/badge';
import { Switch } from '../../components/ui/switch';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { 
  Dialog, DialogContent, DialogDescription, DialogHeader, 
  DialogTitle, DialogFooter, DialogTrigger 
} from '../../components/ui/dialog';
import { 
  BookOpen, Plus, Edit2, Loader2, CheckCircle, Clock, 
  DollarSign, Target, Users, ToggleLeft, ToggleRight
} from 'lucide-react';
import { toast } from 'sonner';

const COMPETENCY_CLASSES = [
  { value: 'class_a', label: 'Class A - Advanced', description: 'Advanced gas competency' },
  { value: 'class_b', label: 'Class B - Intermediate', description: 'Intermediate gas competency' },
  { value: 'class_c', label: 'Class C - Basic', description: 'Basic gas competency' },
  { value: 'class_d', label: 'Class D - Entry', description: 'Entry level gas competency' },
  { value: 'class_e', label: 'Class E - Specialist', description: 'Specialist certifications' },
];

const ExamManagement = () => {
  const { api } = useAuth();
  const [examTypes, setExamTypes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingExam, setEditingExam] = useState(null);
  const [saving, setSaving] = useState(false);
  
  const [formData, setFormData] = useState({
    name: '',
    competency_class: '',
    description: '',
    duration_minutes: 120,
    passing_score: 60,
    eligibility_requirements: ''
  });

  const fetchExamTypes = useCallback(async () => {
    try {
      const response = await api.get('/exam-types?active_only=false');
      setExamTypes(response.data.exam_types || []);
    } catch (error) {
      toast.error('Failed to fetch exam types');
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    fetchExamTypes();
  }, [fetchExamTypes]);

  const resetForm = () => {
    setFormData({
      name: '',
      competency_class: '',
      description: '',
      duration_minutes: 120,
      passing_score: 60,
      eligibility_requirements: ''
    });
    setEditingExam(null);
  };

  const openCreateDialog = () => {
    resetForm();
    setDialogOpen(true);
  };

  const openEditDialog = (exam) => {
    setEditingExam(exam);
    setFormData({
      name: exam.name,
      competency_class: exam.competency_class,
      description: exam.description || '',
      duration_minutes: exam.duration_minutes,
      passing_score: exam.passing_score,
      eligibility_requirements: exam.eligibility_requirements || ''
    });
    setDialogOpen(true);
  };

  const handleSave = async () => {
    if (!formData.name || !formData.competency_class) {
      toast.error('Name and competency class are required');
      return;
    }

    setSaving(true);
    try {
      if (editingExam) {
        await api.put(`/admin/exam-types/${editingExam.id}`, formData);
        toast.success('Exam type updated successfully');
      } else {
        await api.post('/admin/exam-types', formData);
        toast.success('Exam type created successfully');
      }
      
      setDialogOpen(false);
      resetForm();
      fetchExamTypes();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save exam type');
    } finally {
      setSaving(false);
    }
  };

  const handleToggle = async (exam) => {
    try {
      await api.put(`/admin/exam-types/${exam.id}/toggle`);
      toast.success(`Exam type ${exam.is_active ? 'disabled' : 'enabled'}`);
      fetchExamTypes();
    } catch (error) {
      toast.error('Failed to update exam status');
    }
  };

  const getClassColor = (classType) => {
    const colors = {
      class_a: 'bg-red-100 text-red-700 border-red-200',
      class_b: 'bg-orange-100 text-orange-700 border-orange-200',
      class_c: 'bg-yellow-100 text-yellow-700 border-yellow-200',
      class_d: 'bg-green-100 text-green-700 border-green-200',
      class_e: 'bg-purple-100 text-purple-700 border-purple-200',
    };
    return colors[classType] || 'bg-gray-100 text-gray-700';
  };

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
      <div className="space-y-6">
        {/* Header */}
        <div className="flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-heading font-bold text-primary-900">Exam Management</h1>
            <p className="text-neutral-600">Create and configure examination types</p>
          </div>
          <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
            <DialogTrigger asChild>
              <Button onClick={openCreateDialog} className="bg-primary-900 hover:bg-primary-800" data-testid="create-exam-btn">
                <Plus className="h-4 w-4 mr-2" />
                Create Exam Type
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-2xl">
              <DialogHeader>
                <DialogTitle>{editingExam ? 'Edit Exam Type' : 'Create Exam Type'}</DialogTitle>
                <DialogDescription>
                  {editingExam ? 'Update exam configuration' : 'Define a new examination type'}
                </DialogDescription>
              </DialogHeader>

              <div className="space-y-4 mt-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="name">Exam Name *</Label>
                    <Input
                      id="name"
                      value={formData.name}
                      onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                      placeholder="e.g., Gas Engineer Examination"
                      data-testid="exam-name-input"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="competency_class">Competency Class *</Label>
                    <Select 
                      value={formData.competency_class}
                      onValueChange={(value) => setFormData({ ...formData, competency_class: value })}
                    >
                      <SelectTrigger data-testid="competency-class-select">
                        <SelectValue placeholder="Select class" />
                      </SelectTrigger>
                      <SelectContent>
                        {COMPETENCY_CLASSES.map(cls => (
                          <SelectItem key={cls.value} value={cls.value}>
                            {cls.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="description">Description</Label>
                  <Textarea
                    id="description"
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    placeholder="Describe the examination..."
                    rows={3}
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="duration">Duration (minutes)</Label>
                    <Input
                      id="duration"
                      type="number"
                      value={formData.duration_minutes}
                      onChange={(e) => setFormData({ ...formData, duration_minutes: parseInt(e.target.value) || 120 })}
                      min={30}
                      max={300}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="passing_score">Passing Score (%)</Label>
                    <Input
                      id="passing_score"
                      type="number"
                      value={formData.passing_score}
                      onChange={(e) => setFormData({ ...formData, passing_score: parseInt(e.target.value) || 60 })}
                      min={1}
                      max={100}
                    />
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="eligibility">Eligibility Requirements</Label>
                  <Textarea
                    id="eligibility"
                    value={formData.eligibility_requirements}
                    onChange={(e) => setFormData({ ...formData, eligibility_requirements: e.target.value })}
                    placeholder="List eligibility requirements..."
                    rows={2}
                  />
                </div>
              </div>

              <DialogFooter className="mt-6">
                <Button variant="outline" onClick={() => setDialogOpen(false)}>
                  Cancel
                </Button>
                <Button 
                  onClick={handleSave} 
                  disabled={saving}
                  className="bg-primary-900 hover:bg-primary-800"
                  data-testid="save-exam-btn"
                >
                  {saving ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <CheckCircle className="h-4 w-4 mr-2" />}
                  {editingExam ? 'Update' : 'Create'}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-3 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
                <BookOpen className="h-6 w-6 text-blue-600" />
              </div>
              <div>
                <p className="text-2xl font-bold">{examTypes.length}</p>
                <p className="text-sm text-neutral-500">Total Exam Types</p>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center">
                <ToggleRight className="h-6 w-6 text-green-600" />
              </div>
              <div>
                <p className="text-2xl font-bold">{examTypes.filter(e => e.is_active).length}</p>
                <p className="text-sm text-neutral-500">Active Exams</p>
              </div>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 flex items-center gap-4">
              <div className="w-12 h-12 bg-red-100 rounded-lg flex items-center justify-center">
                <ToggleLeft className="h-6 w-6 text-red-600" />
              </div>
              <div>
                <p className="text-2xl font-bold">{examTypes.filter(e => !e.is_active).length}</p>
                <p className="text-sm text-neutral-500">Disabled Exams</p>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Exam Types Grid */}
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {examTypes.map((exam) => (
            <Card key={exam.id} className={`dashboard-card ${!exam.is_active ? 'opacity-60' : ''}`}>
              <CardHeader className="pb-2">
                <div className="flex items-start justify-between">
                  <div>
                    <CardTitle className="text-lg">{exam.name}</CardTitle>
                    <Badge variant="outline" className={`mt-1 ${getClassColor(exam.competency_class)}`}>
                      {exam.competency_class?.replace('_', ' ').toUpperCase()}
                    </Badge>
                  </div>
                  <Switch
                    checked={exam.is_active}
                    onCheckedChange={() => handleToggle(exam)}
                  />
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-neutral-600 mb-4 line-clamp-2">
                  {exam.description || 'No description'}
                </p>
                
                <div className="grid grid-cols-2 gap-3 text-sm mb-4">
                  <div className="flex items-center gap-2 text-neutral-500">
                    <Clock className="h-4 w-4" />
                    <span>{exam.duration_minutes} mins</span>
                  </div>
                  <div className="flex items-center gap-2 text-neutral-500">
                    <Target className="h-4 w-4" />
                    <span>{exam.passing_score}% pass</span>
                  </div>
                  <div className="flex items-center gap-2 text-neutral-500">
                    <DollarSign className="h-4 w-4" />
                    <span>RM {(exam.exam_fee || 0) + (exam.registration_fee || 0)}</span>
                  </div>
                </div>
                
                <Button
                  variant="outline"
                  size="sm"
                  className="w-full"
                  onClick={() => openEditDialog(exam)}
                  data-testid={`edit-exam-${exam.id}`}
                >
                  <Edit2 className="h-4 w-4 mr-2" />
                  Edit Configuration
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>

        {examTypes.length === 0 && (
          <Card className="text-center py-12">
            <CardContent>
              <BookOpen className="h-12 w-12 text-neutral-300 mx-auto mb-4" />
              <p className="text-neutral-600">No exam types found. Create your first exam type to get started.</p>
            </CardContent>
          </Card>
        )}
      </div>
    </DashboardLayout>
  );
};

export default ExamManagement;
