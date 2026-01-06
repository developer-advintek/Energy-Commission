import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '../../components/ui/table';
import { 
  Shield, Users, Clock, CheckCircle, XCircle
} from 'lucide-react';

const RoleManagement = () => {
  const { api } = useAuth();
  const [roles, setRoles] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchRoles = async () => {
      try {
        const response = await api.get('/admin/roles');
        setRoles(response.data.roles || []);
      } catch (error) {
        console.error('Failed to fetch roles:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchRoles();
  }, [api]);

  const getRoleColor = (roleType) => {
    const colors = {
      super_admin: 'bg-red-100 text-red-700 border-red-200',
      st_staff: 'bg-blue-100 text-blue-700 border-blue-200',
      candidate: 'bg-green-100 text-green-700 border-green-200',
      institution_admin: 'bg-purple-100 text-purple-700 border-purple-200',
      interviewer: 'bg-yellow-100 text-yellow-700 border-yellow-200',
      auditor: 'bg-orange-100 text-orange-700 border-orange-200'
    };
    return colors[roleType] || 'bg-gray-100 text-gray-700 border-gray-200';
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
      <div className="space-y-6" data-testid="role-management-page">
        {/* Header */}
        <div>
          <h1 className="heading-section">Role Management</h1>
          <p className="text-neutral-600 mt-1">View and manage system roles and permissions</p>
        </div>

        {/* Roles Grid */}
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {roles.map((role) => (
            <Card key={role.id} className="dashboard-card">
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${getRoleColor(role.role_type)}`}>
                      <Shield className="h-5 w-5" />
                    </div>
                    <div>
                      <CardTitle className="font-heading text-lg">{role.role_name}</CardTitle>
                      <CardDescription>{role.description}</CardDescription>
                    </div>
                  </div>
                  {role.is_system_role && (
                    <Badge variant="outline" className="text-xs">System</Badge>
                  )}
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-neutral-600 flex items-center gap-2">
                      <Clock className="h-4 w-4" />
                      Session Timeout
                    </span>
                    <span className="font-mono">{role.session_timeout_minutes} min</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-neutral-600 flex items-center gap-2">
                      <Shield className="h-4 w-4" />
                      MFA Required
                    </span>
                    {role.requires_mfa ? (
                      <CheckCircle className="h-4 w-4 text-green-600" />
                    ) : (
                      <XCircle className="h-4 w-4 text-neutral-400" />
                    )}
                  </div>
                  
                  {/* Permissions */}
                  <div className="pt-3 border-t">
                    <p className="text-sm font-semibold mb-2">Permissions</p>
                    <div className="flex flex-wrap gap-1">
                      {role.permissions?.slice(0, 3).map((perm, i) => (
                        <Badge key={i} variant="outline" className="text-xs">
                          {perm.module_name}
                        </Badge>
                      ))}
                      {role.permissions?.length > 3 && (
                        <Badge variant="outline" className="text-xs">
                          +{role.permissions.length - 3} more
                        </Badge>
                      )}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* Permission Matrix */}
        <Card className="dashboard-card">
          <CardHeader>
            <CardTitle className="font-heading">Permission Matrix</CardTitle>
            <CardDescription>Overview of role permissions across modules</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Role</TableHead>
                    <TableHead className="text-center">Create</TableHead>
                    <TableHead className="text-center">Read</TableHead>
                    <TableHead className="text-center">Update</TableHead>
                    <TableHead className="text-center">Delete</TableHead>
                    <TableHead className="text-center">Approve</TableHead>
                    <TableHead className="text-center">Export</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {roles.map((role) => {
                    // Aggregate permissions
                    const hasCreate = role.permissions?.some(p => p.can_create);
                    const hasRead = role.permissions?.some(p => p.can_read);
                    const hasUpdate = role.permissions?.some(p => p.can_update);
                    const hasDelete = role.permissions?.some(p => p.can_delete);
                    const hasApprove = role.permissions?.some(p => p.can_approve);
                    const hasExport = role.permissions?.some(p => p.can_export);
                    
                    return (
                      <TableRow key={role.id}>
                        <TableCell>
                          <Badge className={getRoleColor(role.role_type)}>
                            {role.role_name}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-center">
                          {hasCreate ? <CheckCircle className="h-4 w-4 text-green-600 mx-auto" /> : <XCircle className="h-4 w-4 text-neutral-300 mx-auto" />}
                        </TableCell>
                        <TableCell className="text-center">
                          {hasRead ? <CheckCircle className="h-4 w-4 text-green-600 mx-auto" /> : <XCircle className="h-4 w-4 text-neutral-300 mx-auto" />}
                        </TableCell>
                        <TableCell className="text-center">
                          {hasUpdate ? <CheckCircle className="h-4 w-4 text-green-600 mx-auto" /> : <XCircle className="h-4 w-4 text-neutral-300 mx-auto" />}
                        </TableCell>
                        <TableCell className="text-center">
                          {hasDelete ? <CheckCircle className="h-4 w-4 text-green-600 mx-auto" /> : <XCircle className="h-4 w-4 text-neutral-300 mx-auto" />}
                        </TableCell>
                        <TableCell className="text-center">
                          {hasApprove ? <CheckCircle className="h-4 w-4 text-green-600 mx-auto" /> : <XCircle className="h-4 w-4 text-neutral-300 mx-auto" />}
                        </TableCell>
                        <TableCell className="text-center">
                          {hasExport ? <CheckCircle className="h-4 w-4 text-green-600 mx-auto" /> : <XCircle className="h-4 w-4 text-neutral-300 mx-auto" />}
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
      </div>
    </DashboardLayout>
  );
};

export default RoleManagement;
