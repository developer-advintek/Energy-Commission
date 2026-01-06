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
import { Checkbox } from '../../components/ui/checkbox';
import { 
  Dialog, DialogContent, DialogDescription, DialogHeader, 
  DialogTitle, DialogFooter, DialogTrigger 
} from '../../components/ui/dialog';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { 
  Shield, Plus, Edit2, Trash2, Users, Loader2, CheckCircle,
  Settings, Lock, Eye, FileText, Calendar, CreditCard, Building2,
  BookOpen, AlertCircle
} from 'lucide-react';
import { toast } from 'sonner';

// Permission modules with their available actions
const PERMISSION_MODULES = [
  { 
    id: 'applications', 
    name: 'Applications', 
    icon: FileText,
    description: 'Manage exam applications'
  },
  { 
    id: 'exams', 
    name: 'Exams & Sessions', 
    icon: Calendar,
    description: 'Manage exam types and sessions'
  },
  { 
    id: 'payments', 
    name: 'Payments', 
    icon: CreditCard,
    description: 'View and manage payments'
  },
  { 
    id: 'hall_tickets', 
    name: 'Hall Tickets', 
    icon: FileText,
    description: 'Generate and manage hall tickets'
  },
  { 
    id: 'question_bank', 
    name: 'Question Bank', 
    icon: BookOpen,
    description: 'Manage exam questions'
  },
  { 
    id: 'institutions', 
    name: 'Institutions & Batches', 
    icon: Building2,
    description: 'Manage institutions and student batches'
  },
  { 
    id: 'users', 
    name: 'Users & Roles', 
    icon: Users,
    description: 'Manage users and role assignments'
  },
  { 
    id: 'certificates', 
    name: 'Certificates', 
    icon: Shield,
    description: 'Generate and verify certificates'
  },
  { 
    id: 'audit_logs', 
    name: 'Audit Logs', 
    icon: Eye,
    description: 'View system audit logs'
  },
];

const PERMISSION_ACTIONS = [
  { id: 'view', name: 'View', description: 'Can view records' },
  { id: 'create', name: 'Create', description: 'Can create new records' },
  { id: 'update', name: 'Update', description: 'Can edit existing records' },
  { id: 'approve', name: 'Approve', description: 'Can approve/reject items' },
  { id: 'delete', name: 'Delete', description: 'Can delete records' },
];

const RoleManagement = () => {
  const { api } = useAuth();
  const [roles, setRoles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingRole, setEditingRole] = useState(null);
  const [saving, setSaving] = useState(false);
  
  // Form state
  const [formData, setFormData] = useState({
    role_name: '',
    role_type: '',
    description: '',
    is_active: true,
    permissions: {}
  });

  const fetchRoles = useCallback(async () => {
    try {
      const response = await api.get('/admin/roles');
      setRoles(response.data.roles || []);
    } catch (error) {
      toast.error('Failed to fetch roles');
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    fetchRoles();
  }, [fetchRoles]);

  const resetForm = () => {
    setFormData({
      role_name: '',
      role_type: '',
      description: '',
      is_active: true,
      permissions: {}
    });
    setEditingRole(null);
  };

  const openCreateDialog = () => {
    resetForm();
    setDialogOpen(true);
  };

  const openEditDialog = (role) => {
    setEditingRole(role);
    
    // Convert permissions array to object for easier manipulation
    const permissionsObj = {};
    (role.permissions || []).forEach(p => {
      if (!permissionsObj[p.module_name]) {
        permissionsObj[p.module_name] = {};
      }
      permissionsObj[p.module_name] = {
        view: p.can_read || false,
        create: p.can_create || false,
        update: p.can_update || false,
        approve: p.can_approve || false,
        delete: p.can_delete || false,
      };
    });
    
    setFormData({
      role_name: role.role_name,
      role_type: role.role_type,
      description: role.description || '',
      is_active: role.is_active,
      permissions: permissionsObj
    });
    setDialogOpen(true);
  };

  const handlePermissionChange = (moduleId, actionId, checked) => {
    setFormData(prev => ({
      ...prev,
      permissions: {
        ...prev.permissions,
        [moduleId]: {
          ...prev.permissions[moduleId],
          [actionId]: checked
        }
      }
    }));
  };

  const handleSave = async () => {
    if (!formData.role_name || !formData.role_type) {
      toast.error('Role name and type are required');
      return;
    }

    setSaving(true);
    try {
      // Convert permissions object back to array format for backend
      const permissionsArray = Object.entries(formData.permissions).map(([moduleId, actions]) => ({
        module_name: moduleId,
        resource_type: 'all',
        can_read: actions.view || false,
        can_create: actions.create || false,
        can_update: actions.update || false,
        can_approve: actions.approve || false,
        can_delete: actions.delete || false,
        can_export: actions.view || false,
      }));

      const payload = {
        role_name: formData.role_name,
        role_type: formData.role_type,
        description: formData.description,
        is_active: formData.is_active,
        permissions: permissionsArray
      };

      if (editingRole) {
        await api.put(`/admin/roles/${editingRole.id}`, payload);
        toast.success('Role updated successfully');
      } else {
        await api.post('/admin/roles', payload);
        toast.success('Role created successfully');
      }
      
      setDialogOpen(false);
      resetForm();
      fetchRoles();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save role');
    } finally {
      setSaving(false);
    }
  };

  const handleToggleActive = async (role) => {
    try {
      await api.put(`/admin/roles/${role.id}`, {
        ...role,
        is_active: !role.is_active
      });
      toast.success(`Role ${role.is_active ? 'disabled' : 'enabled'} successfully`);
      fetchRoles();
    } catch (error) {
      toast.error('Failed to update role status');
    }
  };

  const getRoleTypeColor = (type) => {
    const colors = {
      super_admin: 'bg-red-100 text-red-700 border-red-200',
      st_staff: 'bg-blue-100 text-blue-700 border-blue-200',
      candidate: 'bg-green-100 text-green-700 border-green-200',
      institution_admin: 'bg-purple-100 text-purple-700 border-purple-200',
      interviewer: 'bg-orange-100 text-orange-700 border-orange-200',
      auditor: 'bg-cyan-100 text-cyan-700 border-cyan-200',
    };
    return colors[type] || 'bg-gray-100 text-gray-700 border-gray-200';
  };

  const countPermissions = (role) => {
    let count = 0;
    (role.permissions || []).forEach(p => {
      if (p.can_read) count++;
      if (p.can_create) count++;
      if (p.can_update) count++;
      if (p.can_approve) count++;
      if (p.can_delete) count++;
    });
    return count;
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
            <h1 className="text-2xl font-heading font-bold text-primary-900">Role Management</h1>
            <p className="text-neutral-600">Create and manage roles with custom permissions</p>
          </div>
          <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
            <DialogTrigger asChild>
              <Button onClick={openCreateDialog} className="bg-primary-900 hover:bg-primary-800" data-testid="create-role-btn">
                <Plus className="h-4 w-4 mr-2" />
                Create Role
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
              <DialogHeader>
                <DialogTitle>{editingRole ? 'Edit Role' : 'Create New Role'}</DialogTitle>
                <DialogDescription>
                  {editingRole ? 'Update role details and permissions' : 'Define a new role with custom permissions'}
                </DialogDescription>
              </DialogHeader>

              <Tabs defaultValue="details" className="mt-4">
                <TabsList className="grid w-full grid-cols-2">
                  <TabsTrigger value="details">Role Details</TabsTrigger>
                  <TabsTrigger value="permissions">Permissions Matrix</TabsTrigger>
                </TabsList>

                <TabsContent value="details" className="space-y-4 mt-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="role_name">Role Name *</Label>
                      <Input
                        id="role_name"
                        value={formData.role_name}
                        onChange={(e) => setFormData({ ...formData, role_name: e.target.value })}
                        placeholder="e.g., Senior Staff"
                        data-testid="role-name-input"
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="role_type">Role Type *</Label>
                      <Input
                        id="role_type"
                        value={formData.role_type}
                        onChange={(e) => setFormData({ ...formData, role_type: e.target.value.toLowerCase().replace(/\s+/g, '_') })}
                        placeholder="e.g., senior_staff"
                        disabled={editingRole?.is_system_role}
                        data-testid="role-type-input"
                      />
                      <p className="text-xs text-neutral-500">Lowercase with underscores (auto-formatted)</p>
                    </div>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="description">Description</Label>
                    <Textarea
                      id="description"
                      value={formData.description}
                      onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                      placeholder="Describe the role's responsibilities..."
                      rows={3}
                    />
                  </div>

                  <div className="flex items-center justify-between p-4 border rounded-lg">
                    <div>
                      <Label>Active Status</Label>
                      <p className="text-sm text-neutral-500">Enable or disable this role</p>
                    </div>
                    <Switch
                      checked={formData.is_active}
                      onCheckedChange={(checked) => setFormData({ ...formData, is_active: checked })}
                    />
                  </div>
                </TabsContent>

                <TabsContent value="permissions" className="mt-4">
                  <Alert className="mb-4">
                    <AlertCircle className="h-4 w-4" />
                    <AlertDescription>
                      Select the permissions this role should have for each module.
                    </AlertDescription>
                  </Alert>

                  <div className="border rounded-lg overflow-hidden">
                    <table className="w-full">
                      <thead className="bg-neutral-50">
                        <tr>
                          <th className="text-left p-3 font-semibold">Module</th>
                          {PERMISSION_ACTIONS.map(action => (
                            <th key={action.id} className="text-center p-3 font-semibold w-20">
                              {action.name}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {PERMISSION_MODULES.map((module, idx) => {
                          const Icon = module.icon;
                          return (
                            <tr key={module.id} className={idx % 2 === 0 ? 'bg-white' : 'bg-neutral-50'}>
                              <td className="p-3">
                                <div className="flex items-center gap-2">
                                  <Icon className="h-4 w-4 text-neutral-500" />
                                  <div>
                                    <p className="font-medium">{module.name}</p>
                                    <p className="text-xs text-neutral-500">{module.description}</p>
                                  </div>
                                </div>
                              </td>
                              {PERMISSION_ACTIONS.map(action => (
                                <td key={action.id} className="text-center p-3">
                                  <Checkbox
                                    checked={formData.permissions[module.id]?.[action.id] || false}
                                    onCheckedChange={(checked) => handlePermissionChange(module.id, action.id, checked)}
                                    data-testid={`perm-${module.id}-${action.id}`}
                                  />
                                </td>
                              ))}
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </TabsContent>
              </Tabs>

              <DialogFooter className="mt-6">
                <Button variant="outline" onClick={() => setDialogOpen(false)}>
                  Cancel
                </Button>
                <Button 
                  onClick={handleSave} 
                  disabled={saving}
                  className="bg-primary-900 hover:bg-primary-800"
                  data-testid="save-role-btn"
                >
                  {saving ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <CheckCircle className="h-4 w-4 mr-2" />}
                  {editingRole ? 'Update Role' : 'Create Role'}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>

        {/* Roles Grid */}
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {roles.map((role) => (
            <Card key={role.id} className={`dashboard-card ${!role.is_active ? 'opacity-60' : ''}`}>
              <CardHeader className="pb-2">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-primary-100 rounded-lg flex items-center justify-center">
                      <Shield className="h-5 w-5 text-primary-900" />
                    </div>
                    <div>
                      <CardTitle className="text-lg">{role.role_name}</CardTitle>
                      <Badge variant="outline" className={`mt-1 ${getRoleTypeColor(role.role_type)}`}>
                        {role.role_type}
                      </Badge>
                    </div>
                  </div>
                  <Switch
                    checked={role.is_active}
                    onCheckedChange={() => handleToggleActive(role)}
                    disabled={role.is_system_role}
                  />
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-neutral-600 mb-4">{role.description || 'No description'}</p>
                
                <div className="flex items-center justify-between text-sm">
                  <div className="flex items-center gap-4">
                    <span className="flex items-center gap-1 text-neutral-500">
                      <Lock className="h-4 w-4" />
                      {countPermissions(role)} permissions
                    </span>
                    <span className="flex items-center gap-1 text-neutral-500">
                      <Users className="h-4 w-4" />
                      {role.user_count || 0} users
                    </span>
                  </div>
                  
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => openEditDialog(role)}
                    data-testid={`edit-role-${role.role_type}`}
                  >
                    <Edit2 className="h-4 w-4 mr-1" />
                    Edit
                  </Button>
                </div>

                {role.is_system_role && (
                  <Badge variant="outline" className="mt-3 bg-amber-50 text-amber-700 border-amber-200">
                    System Role
                  </Badge>
                )}
              </CardContent>
            </Card>
          ))}
        </div>

        {roles.length === 0 && (
          <Card className="text-center py-12">
            <CardContent>
              <Shield className="h-12 w-12 text-neutral-300 mx-auto mb-4" />
              <p className="text-neutral-600">No roles found. Create your first role to get started.</p>
            </CardContent>
          </Card>
        )}
      </div>
    </DashboardLayout>
  );
};

export default RoleManagement;
