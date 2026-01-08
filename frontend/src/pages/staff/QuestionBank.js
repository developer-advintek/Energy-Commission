import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Textarea } from '../../components/ui/textarea';
import { Badge } from '../../components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { 
  Dialog, DialogContent, DialogDescription, DialogHeader, 
  DialogTitle, DialogFooter 
} from '../../components/ui/dialog';
import { 
  BookOpen, Plus, Edit2, Trash2, Loader2, Search, Filter, ChevronLeft,
  CheckCircle, Circle, ToggleLeft, ToggleRight, AlertTriangle, Database,
  Upload, Download, History, FileSpreadsheet
} from 'lucide-react';
import { toast } from 'sonner';
import { Alert, AlertDescription } from '../../components/ui/alert';

const DIFFICULTY_OPTIONS = [
  { value: 'easy', label: 'Easy', color: 'bg-green-100 text-green-700' },
  { value: 'medium', label: 'Medium', color: 'bg-yellow-100 text-yellow-700' },
  { value: 'hard', label: 'Hard', color: 'bg-red-100 text-red-700' },
];

const STATUS_OPTIONS = [
  { value: 'draft', label: 'Draft', color: 'bg-neutral-100 text-neutral-700' },
  { value: 'approved', label: 'Approved', color: 'bg-blue-100 text-blue-700' },
  { value: 'active', label: 'Active', color: 'bg-green-100 text-green-700' },
];

const QuestionBankPage = () => {
  const { api } = useAuth();
  
  // State management
  const [view, setView] = useState('list'); // list, bank, create-bank
  const [selectedBank, setSelectedBank] = useState(null);
  
  // Question Banks state
  const [questionBanks, setQuestionBanks] = useState([]);
  const [examTypes, setExamTypes] = useState([]);
  const [loading, setLoading] = useState(true);
  
  // Bank form state
  const [bankDialogOpen, setBankDialogOpen] = useState(false);
  const [editingBank, setEditingBank] = useState(null);
  const [bankFormData, setBankFormData] = useState({
    name: '',
    exam_type_id: '',
    version: '1.0'
  });
  
  // Question form state
  const [questionDialogOpen, setQuestionDialogOpen] = useState(false);
  const [editingQuestion, setEditingQuestion] = useState(null);
  const [questionFormData, setQuestionFormData] = useState({
    question_text: '',
    question_type: 'mcq',
    options: [
      { id: 'A', text: '', is_correct: false },
      { id: 'B', text: '', is_correct: false },
      { id: 'C', text: '', is_correct: false },
      { id: 'D', text: '', is_correct: false },
    ],
    correct_answer: '',
    difficulty: 'medium',
    category: '',
    marks: 1
  });
  
  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [filterDifficulty, setFilterDifficulty] = useState('all');
  const [filterStatus, setFilterStatus] = useState('all');
  
  // Bank details
  const [bankDetails, setBankDetails] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [bankStats, setBankStats] = useState({});
  
  const [saving, setSaving] = useState(false);
  
  // Bulk import state
  const [importDialogOpen, setImportDialogOpen] = useState(false);
  const [importFile, setImportFile] = useState(null);
  const [importing, setImporting] = useState(false);
  const [importResult, setImportResult] = useState(null);
  
  // Version history modal
  const [historyDialogOpen, setHistoryDialogOpen] = useState(false);
  const [selectedQuestionHistory, setSelectedQuestionHistory] = useState(null);
  const [loadingHistory, setLoadingHistory] = useState(false);

  // Fetch exam types
  const fetchExamTypes = useCallback(async () => {
    try {
      const response = await api.get('/exam-types?active_only=false');
      setExamTypes(response.data.exam_types || []);
    } catch (error) {
      console.error('Failed to fetch exam types:', error);
    }
  }, [api]);

  // Fetch question banks
  const fetchQuestionBanks = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get('/staff/question-banks');
      setQuestionBanks(response.data.question_banks || []);
    } catch (error) {
      toast.error('Failed to fetch question banks');
    } finally {
      setLoading(false);
    }
  }, [api]);

  // Fetch bank details with questions
  const fetchBankDetails = useCallback(async (bankId) => {
    setLoading(true);
    try {
      const response = await api.get(`/staff/question-banks/${bankId}`);
      setBankDetails(response.data.bank);
      setQuestions(response.data.questions || []);
      setBankStats(response.data.stats || {});
    } catch (error) {
      toast.error('Failed to fetch bank details');
      setView('list');
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    fetchExamTypes();
    fetchQuestionBanks();
  }, [fetchExamTypes, fetchQuestionBanks]);

  useEffect(() => {
    if (selectedBank) {
      fetchBankDetails(selectedBank.id);
    }
  }, [selectedBank, fetchBankDetails]);

  // Bank CRUD operations
  const resetBankForm = () => {
    setBankFormData({ name: '', exam_type_id: '', version: '1.0' });
    setEditingBank(null);
  };

  const openCreateBankDialog = () => {
    resetBankForm();
    setBankDialogOpen(true);
  };

  const openEditBankDialog = (bank) => {
    setEditingBank(bank);
    setBankFormData({
      name: bank.name,
      exam_type_id: bank.exam_type_id,
      version: bank.version
    });
    setBankDialogOpen(true);
  };

  const handleSaveBank = async () => {
    if (!bankFormData.name || !bankFormData.exam_type_id) {
      toast.error('Name and exam type are required');
      return;
    }

    setSaving(true);
    try {
      if (editingBank) {
        await api.put(`/staff/question-banks/${editingBank.id}`, bankFormData);
        toast.success('Question bank updated');
      } else {
        await api.post('/staff/question-banks', bankFormData);
        toast.success('Question bank created');
      }
      setBankDialogOpen(false);
      resetBankForm();
      fetchQuestionBanks();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save question bank');
    } finally {
      setSaving(false);
    }
  };

  const handleUpdateBankStatus = async (bankId, newStatus) => {
    try {
      await api.put(`/staff/question-banks/${bankId}/status?status=${newStatus}`);
      toast.success(`Bank status updated to ${newStatus}`);
      fetchQuestionBanks();
      if (selectedBank?.id === bankId) {
        fetchBankDetails(bankId);
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update status');
    }
  };

  // Question CRUD operations
  const resetQuestionForm = () => {
    setQuestionFormData({
      question_text: '',
      question_type: 'mcq',
      options: [
        { id: 'A', text: '', is_correct: false },
        { id: 'B', text: '', is_correct: false },
        { id: 'C', text: '', is_correct: false },
        { id: 'D', text: '', is_correct: false },
      ],
      correct_answer: '',
      difficulty: 'medium',
      category: '',
      marks: 1
    });
    setEditingQuestion(null);
  };

  const openCreateQuestionDialog = () => {
    resetQuestionForm();
    setQuestionDialogOpen(true);
  };

  const openEditQuestionDialog = (question) => {
    setEditingQuestion(question);
    setQuestionFormData({
      question_text: question.question_text,
      question_type: question.question_type,
      options: question.options?.length > 0 ? question.options : [
        { id: 'A', text: '', is_correct: false },
        { id: 'B', text: '', is_correct: false },
        { id: 'C', text: '', is_correct: false },
        { id: 'D', text: '', is_correct: false },
      ],
      correct_answer: question.correct_answer,
      difficulty: question.difficulty,
      category: question.category || '',
      marks: question.marks
    });
    setQuestionDialogOpen(true);
  };

  const handleOptionChange = (index, field, value) => {
    const newOptions = [...questionFormData.options];
    newOptions[index][field] = value;
    
    // If setting this option as correct, update correct_answer
    if (field === 'is_correct' && value) {
      newOptions.forEach((opt, i) => {
        if (i !== index) opt.is_correct = false;
      });
      setQuestionFormData({
        ...questionFormData,
        options: newOptions,
        correct_answer: newOptions[index].id
      });
    } else {
      setQuestionFormData({ ...questionFormData, options: newOptions });
    }
  };

  const handleSaveQuestion = async () => {
    if (!questionFormData.question_text || !questionFormData.correct_answer) {
      toast.error('Question text and correct answer are required');
      return;
    }

    setSaving(true);
    try {
      const payload = {
        ...questionFormData,
        options: questionFormData.options.map(opt => ({
          id: opt.id,
          text: opt.text,
          is_correct: opt.id === questionFormData.correct_answer
        }))
      };

      if (editingQuestion) {
        await api.put(`/staff/questions/${editingQuestion.id}`, payload);
        toast.success('Question updated');
      } else {
        await api.post(`/staff/question-banks/${selectedBank.id}/questions`, payload);
        toast.success('Question created');
      }
      setQuestionDialogOpen(false);
      resetQuestionForm();
      fetchBankDetails(selectedBank.id);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save question');
    } finally {
      setSaving(false);
    }
  };

  const handleToggleQuestion = async (questionId) => {
    try {
      await api.put(`/staff/questions/${questionId}/toggle`);
      toast.success('Question status updated');
      fetchBankDetails(selectedBank.id);
    } catch (error) {
      toast.error('Failed to update question');
    }
  };

  const handleDeleteQuestion = async (questionId) => {
    if (!window.confirm('Are you sure you want to delete this question?')) return;
    
    try {
      await api.delete(`/staff/questions/${questionId}`);
      toast.success('Question deleted');
      fetchBankDetails(selectedBank.id);
    } catch (error) {
      toast.error('Failed to delete question');
    }
  };

  // Bulk Import Functions
  const handleBulkImport = async () => {
    if (!importFile) {
      toast.error('Please select a file');
      return;
    }
    
    setImporting(true);
    setImportResult(null);
    
    try {
      const formData = new FormData();
      formData.append('file', importFile);
      
      const response = await api.post(
        `/staff/question-banks/${selectedBank.id}/bulk-import`,
        formData,
        { headers: { 'Content-Type': 'multipart/form-data' } }
      );
      
      setImportResult(response.data);
      
      if (response.data.imported > 0) {
        toast.success(`Imported ${response.data.imported} questions`);
        fetchBankDetails(selectedBank.id);
      }
      
      if (response.data.errors?.length > 0) {
        toast.warning(`${response.data.errors.length} rows had errors`);
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to import questions');
    } finally {
      setImporting(false);
    }
  };

  const downloadTemplate = () => {
    const csvContent = `question_text,option_a,option_b,option_c,option_d,correct_answer,difficulty,category,marks
"What is the maximum voltage for low voltage systems?","230V","415V","1000V","11kV","C","easy","Electrical Safety",1
"Which gas is used in SF6 circuit breakers?","Nitrogen","Sulfur Hexafluoride","Carbon Dioxide","Argon","B","medium","Circuit Breakers",1`;
    
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', 'question_import_template.csv');
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
    toast.success('Template downloaded');
  };

  // Version History
  const handleViewHistory = async (question) => {
    setLoadingHistory(true);
    setHistoryDialogOpen(true);
    
    try {
      const response = await api.get(`/staff/questions/${question.id}/history`);
      setSelectedQuestionHistory({
        question,
        ...response.data
      });
    } catch (error) {
      toast.error('Failed to load version history');
    } finally {
      setLoadingHistory(false);
    }
  };

  // Filter questions
  const filteredQuestions = questions.filter(q => {
    const matchesSearch = q.question_text.toLowerCase().includes(searchTerm.toLowerCase()) ||
                          (q.category && q.category.toLowerCase().includes(searchTerm.toLowerCase()));
    const matchesDifficulty = filterDifficulty === 'all' || q.difficulty === filterDifficulty;
    const matchesStatus = filterStatus === 'all' || 
                          (filterStatus === 'active' && q.is_active) ||
                          (filterStatus === 'inactive' && !q.is_active);
    return matchesSearch && matchesDifficulty && matchesStatus;
  });

  const getDifficultyBadge = (difficulty) => {
    const config = DIFFICULTY_OPTIONS.find(d => d.value === difficulty) || DIFFICULTY_OPTIONS[1];
    return <Badge className={config.color}>{config.label}</Badge>;
  };

  const getStatusBadge = (status) => {
    const config = STATUS_OPTIONS.find(s => s.value === status) || STATUS_OPTIONS[0];
    return <Badge className={config.color}>{config.label}</Badge>;
  };

  // List View
  if (view === 'list') {
    return (
      <DashboardLayout>
        <div className="space-y-6" data-testid="question-bank-list">
          {/* Header */}
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h1 className="heading-section">Question Bank</h1>
              <p className="text-neutral-600 mt-1">Manage exam questions by competency class</p>
            </div>
            <Button onClick={openCreateBankDialog} data-testid="create-bank-btn">
              <Plus className="h-4 w-4 mr-2" />
              Create Question Bank
            </Button>
          </div>

          {/* Stats Overview */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <Card className="stat-card">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                    <Database className="h-5 w-5 text-primary-900" />
                  </div>
                  <div>
                    <p className="text-2xl font-heading font-bold">{questionBanks.length}</p>
                    <p className="text-sm text-neutral-500">Total Banks</p>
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
                    <p className="text-2xl font-heading font-bold">
                      {questionBanks.filter(b => b.status === 'active').length}
                    </p>
                    <p className="text-sm text-neutral-500">Active Banks</p>
                  </div>
                </div>
              </CardContent>
            </Card>
            <Card className="stat-card">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-yellow-100 rounded-lg flex items-center justify-center">
                    <BookOpen className="h-5 w-5 text-yellow-700" />
                  </div>
                  <div>
                    <p className="text-2xl font-heading font-bold">
                      {questionBanks.reduce((sum, b) => sum + (b.question_count || 0), 0)}
                    </p>
                    <p className="text-sm text-neutral-500">Total Questions</p>
                  </div>
                </div>
              </CardContent>
            </Card>
            <Card className="stat-card">
              <CardContent className="p-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                    <AlertTriangle className="h-5 w-5 text-blue-700" />
                  </div>
                  <div>
                    <p className="text-2xl font-heading font-bold">
                      {questionBanks.filter(b => b.status === 'draft').length}
                    </p>
                    <p className="text-sm text-neutral-500">Draft Banks</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Question Banks List */}
          {loading ? (
            <div className="flex items-center justify-center h-64">
              <Loader2 className="h-8 w-8 animate-spin text-primary-900" />
            </div>
          ) : questionBanks.length === 0 ? (
            <Card>
              <CardContent className="p-8 text-center">
                <Database className="h-12 w-12 mx-auto text-neutral-300 mb-4" />
                <p className="text-neutral-600">No question banks created yet.</p>
                <Button onClick={openCreateBankDialog} className="mt-4">
                  <Plus className="h-4 w-4 mr-2" />
                  Create Your First Question Bank
                </Button>
              </CardContent>
            </Card>
          ) : (
            <div className="grid gap-4">
              {questionBanks.map((bank) => (
                <Card 
                  key={bank.id} 
                  className="hover:shadow-md transition-shadow cursor-pointer"
                  onClick={() => { setSelectedBank(bank); setView('bank'); }}
                  data-testid={`bank-card-${bank.id}`}
                >
                  <CardContent className="p-4">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-4">
                        <div className="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center">
                          <BookOpen className="h-6 w-6 text-primary-900" />
                        </div>
                        <div>
                          <h3 className="font-semibold text-lg">{bank.name}</h3>
                          <p className="text-sm text-neutral-500">
                            {bank.exam_type_name} • Version {bank.version}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center gap-4">
                        <div className="text-right">
                          <p className="text-2xl font-bold">{bank.question_count || 0}</p>
                          <p className="text-xs text-neutral-500">questions</p>
                        </div>
                        {getStatusBadge(bank.status)}
                        <Button 
                          variant="ghost" 
                          size="icon"
                          onClick={(e) => { e.stopPropagation(); openEditBankDialog(bank); }}
                        >
                          <Edit2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>

        {/* Create/Edit Bank Dialog */}
        <Dialog open={bankDialogOpen} onOpenChange={setBankDialogOpen}>
          <DialogContent className="sm:max-w-md">
            <DialogHeader>
              <DialogTitle>{editingBank ? 'Edit Question Bank' : 'Create Question Bank'}</DialogTitle>
              <DialogDescription>
                {editingBank ? 'Update question bank details' : 'Create a new question bank for an exam type'}
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-4 py-4">
              <div className="space-y-2">
                <Label htmlFor="bank-name">Bank Name *</Label>
                <Input
                  id="bank-name"
                  value={bankFormData.name}
                  onChange={(e) => setBankFormData({ ...bankFormData, name: e.target.value })}
                  placeholder="e.g., Gas Engineer Questions 2024"
                  data-testid="bank-name-input"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="exam-type">Exam Type *</Label>
                <Select
                  value={bankFormData.exam_type_id}
                  onValueChange={(value) => setBankFormData({ ...bankFormData, exam_type_id: value })}
                  disabled={!!editingBank}
                >
                  <SelectTrigger data-testid="exam-type-select">
                    <SelectValue placeholder="Select exam type" />
                  </SelectTrigger>
                  <SelectContent>
                    {examTypes.map((type) => (
                      <SelectItem key={type.id} value={type.id}>
                        {type.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="version">Version</Label>
                <Input
                  id="version"
                  value={bankFormData.version}
                  onChange={(e) => setBankFormData({ ...bankFormData, version: e.target.value })}
                  placeholder="1.0"
                />
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => setBankDialogOpen(false)}>Cancel</Button>
              <Button onClick={handleSaveBank} disabled={saving} data-testid="save-bank-btn">
                {saving ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
                {editingBank ? 'Update' : 'Create'}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </DashboardLayout>
    );
  }

  // Bank Detail View
  return (
    <DashboardLayout>
      <div className="space-y-6" data-testid="question-bank-detail">
        {/* Header with Back Button */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="flex items-center gap-4">
            <Button variant="ghost" onClick={() => { setView('list'); setSelectedBank(null); }}>
              <ChevronLeft className="h-4 w-4 mr-1" />
              Back
            </Button>
            <div>
              <h1 className="heading-section">{bankDetails?.name || 'Question Bank'}</h1>
              <p className="text-neutral-600 mt-1">
                {bankDetails?.exam_type?.name} • Version {bankDetails?.version}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {getStatusBadge(bankDetails?.status)}
            <Select
              value={bankDetails?.status}
              onValueChange={(value) => handleUpdateBankStatus(selectedBank.id, value)}
            >
              <SelectTrigger className="w-36">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {STATUS_OPTIONS.map((opt) => (
                  <SelectItem key={opt.value} value={opt.value}>{opt.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button variant="outline" onClick={() => setImportDialogOpen(true)} data-testid="bulk-import-btn">
              <Upload className="h-4 w-4 mr-2" />
              Bulk Import
            </Button>
            <Button onClick={openCreateQuestionDialog} data-testid="add-question-btn">
              <Plus className="h-4 w-4 mr-2" />
              Add Question
            </Button>
          </div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold">{bankStats.total || 0}</p>
              <p className="text-sm text-neutral-500">Total</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-green-600">{bankStats.easy || 0}</p>
              <p className="text-sm text-neutral-500">Easy</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-yellow-600">{bankStats.medium || 0}</p>
              <p className="text-sm text-neutral-500">Medium</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-red-600">{bankStats.hard || 0}</p>
              <p className="text-sm text-neutral-500">Hard</p>
            </CardContent>
          </Card>
          <Card className="stat-card">
            <CardContent className="p-4 text-center">
              <p className="text-2xl font-bold text-primary-900">{bankStats.active || 0}</p>
              <p className="text-sm text-neutral-500">Active</p>
            </CardContent>
          </Card>
        </div>

        {/* Filters */}
        <Card>
          <CardContent className="p-4">
            <div className="flex flex-col sm:flex-row gap-4">
              <div className="flex-1 relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                <Input
                  className="pl-10"
                  placeholder="Search questions or categories..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  data-testid="search-questions"
                />
              </div>
              <Select value={filterDifficulty} onValueChange={setFilterDifficulty}>
                <SelectTrigger className="w-40">
                  <Filter className="h-4 w-4 mr-2" />
                  <SelectValue placeholder="Difficulty" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Difficulties</SelectItem>
                  {DIFFICULTY_OPTIONS.map((opt) => (
                    <SelectItem key={opt.value} value={opt.value}>{opt.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Select value={filterStatus} onValueChange={setFilterStatus}>
                <SelectTrigger className="w-32">
                  <SelectValue placeholder="Status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Status</SelectItem>
                  <SelectItem value="active">Active</SelectItem>
                  <SelectItem value="inactive">Inactive</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        {/* Questions List */}
        {loading ? (
          <div className="flex items-center justify-center h-64">
            <Loader2 className="h-8 w-8 animate-spin text-primary-900" />
          </div>
        ) : filteredQuestions.length === 0 ? (
          <Card>
            <CardContent className="p-8 text-center">
              <BookOpen className="h-12 w-12 mx-auto text-neutral-300 mb-4" />
              <p className="text-neutral-600">
                {questions.length === 0 ? 'No questions in this bank yet.' : 'No questions match your filters.'}
              </p>
              {questions.length === 0 && (
                <Button onClick={openCreateQuestionDialog} className="mt-4">
                  <Plus className="h-4 w-4 mr-2" />
                  Add First Question
                </Button>
              )}
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-3">
            {filteredQuestions.map((question, index) => (
              <Card key={question.id} className="hover:shadow-sm transition-shadow" data-testid={`question-card-${question.id}`}>
                <CardContent className="p-4">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <span className="text-xs font-medium text-neutral-400">Q{index + 1}</span>
                        {getDifficultyBadge(question.difficulty)}
                        {question.category && (
                          <Badge variant="outline" className="text-xs">{question.category}</Badge>
                        )}
                        <Badge variant="outline" className="text-xs">{question.marks} mark{question.marks > 1 ? 's' : ''}</Badge>
                        {question.version > 1 && (
                          <Badge variant="outline" className="text-xs bg-blue-50 text-blue-700">v{question.version}</Badge>
                        )}
                        {!question.is_active && (
                          <Badge className="bg-neutral-200 text-neutral-600">Inactive</Badge>
                        )}
                      </div>
                      <p className="text-sm font-medium mb-3">{question.question_text}</p>
                      {question.options && question.options.length > 0 && (
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                          {question.options.map((opt) => (
                            <div 
                              key={opt.id} 
                              className={`flex items-center gap-2 p-2 rounded text-sm ${
                                opt.id === question.correct_answer 
                                  ? 'bg-green-50 text-green-700 border border-green-200' 
                                  : 'bg-neutral-50'
                              }`}
                            >
                              {opt.id === question.correct_answer ? (
                                <CheckCircle className="h-4 w-4 text-green-600" />
                              ) : (
                                <Circle className="h-4 w-4 text-neutral-300" />
                              )}
                              <span className="font-medium">{opt.id}.</span>
                              <span>{opt.text}</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                    <div className="flex items-center gap-1">
                      <Button 
                        variant="ghost" 
                        size="icon"
                        onClick={() => handleToggleQuestion(question.id)}
                        title={question.is_active ? 'Disable' : 'Enable'}
                      >
                        {question.is_active ? (
                          <ToggleRight className="h-5 w-5 text-green-600" />
                        ) : (
                          <ToggleLeft className="h-5 w-5 text-neutral-400" />
                        )}
                      </Button>
                      {question.version > 1 && (
                        <Button 
                          variant="ghost" 
                          size="icon"
                          onClick={() => handleViewHistory(question)}
                          title="View History"
                        >
                          <History className="h-4 w-4 text-blue-600" />
                        </Button>
                      )}
                      <Button 
                        variant="ghost" 
                        size="icon"
                        onClick={() => openEditQuestionDialog(question)}
                      >
                        <Edit2 className="h-4 w-4" />
                      </Button>
                      <Button 
                        variant="ghost" 
                        size="icon"
                        onClick={() => handleDeleteQuestion(question.id)}
                        className="text-red-600 hover:text-red-700"
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Create/Edit Question Dialog */}
      <Dialog open={questionDialogOpen} onOpenChange={setQuestionDialogOpen}>
        <DialogContent className="sm:max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>{editingQuestion ? 'Edit Question' : 'Add New Question'}</DialogTitle>
            <DialogDescription>
              {editingQuestion ? 'Update the question details' : 'Create a new question for this bank'}
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 py-4">
            {/* Question Text */}
            <div className="space-y-2">
              <Label htmlFor="question-text">Question Text *</Label>
              <Textarea
                id="question-text"
                value={questionFormData.question_text}
                onChange={(e) => setQuestionFormData({ ...questionFormData, question_text: e.target.value })}
                placeholder="Enter the question..."
                rows={3}
                data-testid="question-text-input"
              />
            </div>

            {/* Question Type and Difficulty Row */}
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Question Type</Label>
                <Select
                  value={questionFormData.question_type}
                  onValueChange={(value) => setQuestionFormData({ ...questionFormData, question_type: value })}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="mcq">Multiple Choice</SelectItem>
                    <SelectItem value="true_false">True / False</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>Difficulty</Label>
                <Select
                  value={questionFormData.difficulty}
                  onValueChange={(value) => setQuestionFormData({ ...questionFormData, difficulty: value })}
                >
                  <SelectTrigger data-testid="difficulty-select">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {DIFFICULTY_OPTIONS.map((opt) => (
                      <SelectItem key={opt.value} value={opt.value}>{opt.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            {/* Category and Marks Row */}
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="category">Category</Label>
                <Input
                  id="category"
                  value={questionFormData.category}
                  onChange={(e) => setQuestionFormData({ ...questionFormData, category: e.target.value })}
                  placeholder="e.g., Safety, Regulations"
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="marks">Marks</Label>
                <Input
                  id="marks"
                  type="number"
                  min="1"
                  value={questionFormData.marks}
                  onChange={(e) => setQuestionFormData({ ...questionFormData, marks: parseInt(e.target.value) || 1 })}
                />
              </div>
            </div>

            {/* Options */}
            <div className="space-y-2">
              <Label>Options (Select correct answer) *</Label>
              <div className="space-y-2">
                {questionFormData.options.map((opt, index) => (
                  <div key={opt.id} className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleOptionChange(index, 'is_correct', true)}
                      className={`w-8 h-8 rounded-full border-2 flex items-center justify-center transition-colors ${
                        questionFormData.correct_answer === opt.id
                          ? 'border-green-500 bg-green-500 text-white'
                          : 'border-neutral-300 hover:border-green-500'
                      }`}
                    >
                      {questionFormData.correct_answer === opt.id ? (
                        <CheckCircle className="h-5 w-5" />
                      ) : (
                        <span className="text-sm font-medium">{opt.id}</span>
                      )}
                    </button>
                    <Input
                      value={opt.text}
                      onChange={(e) => handleOptionChange(index, 'text', e.target.value)}
                      placeholder={`Option ${opt.id}`}
                      className="flex-1"
                      data-testid={`option-${opt.id}-input`}
                    />
                  </div>
                ))}
              </div>
              <p className="text-xs text-neutral-500 mt-1">Click the circle to mark the correct answer</p>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setQuestionDialogOpen(false)}>Cancel</Button>
            <Button onClick={handleSaveQuestion} disabled={saving} data-testid="save-question-btn">
              {saving ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
              {editingQuestion ? 'Update Question' : 'Add Question'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Bulk Import Dialog */}
      <Dialog open={importDialogOpen} onOpenChange={(open) => {
        setImportDialogOpen(open);
        if (!open) {
          setImportFile(null);
          setImportResult(null);
        }
      }}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Upload className="h-5 w-5" />
              Bulk Import Questions
            </DialogTitle>
            <DialogDescription>
              Upload a CSV or Excel file to import multiple questions at once.
            </DialogDescription>
          </DialogHeader>
          
          <div className="space-y-4 py-4">
            {/* Template Download */}
            <Alert className="border-blue-200 bg-blue-50">
              <FileSpreadsheet className="h-4 w-4 text-blue-600" />
              <AlertDescription className="text-blue-700">
                <button 
                  onClick={downloadTemplate}
                  className="underline font-medium hover:text-blue-800"
                >
                  Download template
                </button>
                {' '}to see the required format. Include columns: question_text, option_a, option_b, option_c, option_d, correct_answer, difficulty, category, marks.
              </AlertDescription>
            </Alert>

            {/* File Input */}
            <div className="space-y-2">
              <Label>Select File</Label>
              <Input
                type="file"
                accept=".csv,.xlsx"
                onChange={(e) => setImportFile(e.target.files?.[0] || null)}
              />
              <p className="text-xs text-neutral-500">Supported formats: CSV, XLSX</p>
            </div>

            {/* Import Result */}
            {importResult && (
              <div className="space-y-2">
                <Alert className={importResult.errors?.length > 0 ? 'border-yellow-200 bg-yellow-50' : 'border-green-200 bg-green-50'}>
                  <CheckCircle className={`h-4 w-4 ${importResult.errors?.length > 0 ? 'text-yellow-600' : 'text-green-600'}`} />
                  <AlertDescription>
                    <strong>{importResult.imported}</strong> of <strong>{importResult.total_rows}</strong> questions imported successfully.
                  </AlertDescription>
                </Alert>

                {importResult.errors?.length > 0 && (
                  <div className="max-h-32 overflow-y-auto border rounded p-2 text-xs">
                    <p className="font-medium text-red-600 mb-1">Errors:</p>
                    {importResult.errors.map((err, idx) => (
                      <p key={idx} className="text-red-600">Row {err.row}: {err.error}</p>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setImportDialogOpen(false)}>Close</Button>
            <Button onClick={handleBulkImport} disabled={importing || !importFile}>
              {importing ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <Upload className="h-4 w-4 mr-2" />}
              Import
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Version History Dialog */}
      <Dialog open={historyDialogOpen} onOpenChange={setHistoryDialogOpen}>
        <DialogContent className="max-w-2xl">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <History className="h-5 w-5" />
              Question Version History
            </DialogTitle>
          </DialogHeader>
          
          {loadingHistory ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin" />
            </div>
          ) : selectedQuestionHistory && (
            <div className="space-y-4 py-4">
              <div className="p-3 bg-neutral-50 rounded-lg">
                <p className="text-sm font-medium">Current Version: v{selectedQuestionHistory.current_version}</p>
                <p className="text-sm text-neutral-600 mt-1">{selectedQuestionHistory.question?.question_text}</p>
              </div>

              {selectedQuestionHistory.history?.length > 0 ? (
                <div className="space-y-3">
                  <p className="font-medium text-sm">Previous Versions</p>
                  {selectedQuestionHistory.history.slice().reverse().map((ver, idx) => (
                    <Card key={idx} className="p-3">
                      <div className="flex items-center justify-between mb-2">
                        <Badge variant="outline">v{ver.version}</Badge>
                        <span className="text-xs text-neutral-500">
                          {ver.updated_at ? new Date(ver.updated_at).toLocaleString() : 'N/A'}
                        </span>
                      </div>
                      <p className="text-sm text-neutral-700">{ver.question_text}</p>
                      <div className="mt-2 text-xs text-neutral-500">
                        Correct Answer: {ver.correct_answer} | Difficulty: {ver.difficulty}
                      </div>
                    </Card>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-neutral-500 text-center py-4">No previous versions</p>
              )}
            </div>
          )}
        </DialogContent>
      </Dialog>
    </DashboardLayout>
  );
};

export default QuestionBankPage;
