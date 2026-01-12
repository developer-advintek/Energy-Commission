import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../../context/AuthContext';
import { DashboardLayout } from '../../components/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Badge } from '../../components/ui/badge';
import { Alert, AlertDescription } from '../../components/ui/alert';
import { Separator } from '../../components/ui/separator';
import { 
  User, Mail, Phone, MapPin, Calendar, Globe, Save,
  Loader2, CheckCircle, Shield, Key, Copy, Eye, EyeOff
} from 'lucide-react';
import { toast } from 'sonner';

const ProfilePage = () => {
  const { api, user: authUser } = useAuth();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [profile, setProfile] = useState(null);
  const [formData, setFormData] = useState({
    first_name: '',
    last_name: '',
    phone: '',
    address: '',
    date_of_birth: '',
    nationality: ''
  });
  const [showSystemIds, setShowSystemIds] = useState(false);

  const fetchProfile = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get('/auth/me');
      setProfile(response.data);
      setFormData({
        first_name: response.data.first_name || '',
        last_name: response.data.last_name || '',
        phone: response.data.phone || '',
        address: response.data.address || '',
        date_of_birth: response.data.date_of_birth || '',
        nationality: response.data.nationality || ''
      });
    } catch (error) {
      console.error('Failed to fetch profile:', error);
      toast.error('Failed to load profile');
    } finally {
      setLoading(false);
    }
  }, [api]);

  useEffect(() => {
    fetchProfile();
  }, [fetchProfile]);

  const handleInputChange = (field, value) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.put('/auth/profile', formData);
      toast.success('Profile updated successfully');
      fetchProfile();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to update profile');
    } finally {
      setSaving(false);
    }
  };

  const copyToClipboard = (text, label) => {
    navigator.clipboard.writeText(text);
    toast.success(`${label} copied to clipboard`);
  };

  const getRoleBadges = () => {
    if (!profile?.roles) return null;
    return profile.roles.map((role, idx) => (
      <Badge key={idx} className="bg-primary-100 text-primary-800">
        {role.role_name}
      </Badge>
    ));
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
      <div className="space-y-6 max-w-4xl" data-testid="profile-page">
        {/* Header */}
        <div>
          <h1 className="heading-section">Profile & Settings</h1>
          <p className="text-neutral-600 mt-1">Manage your account information and view system identifiers</p>
        </div>

        {/* Profile Overview Card */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className="w-16 h-16 bg-primary-100 rounded-full flex items-center justify-center">
                  <User className="h-8 w-8 text-primary-700" />
                </div>
                <div>
                  <CardTitle>{profile?.first_name} {profile?.last_name}</CardTitle>
                  <CardDescription>{profile?.email}</CardDescription>
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                {getRoleBadges()}
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div>
                <p className="text-neutral-500">Account Status</p>
                <div className="flex items-center gap-1 mt-1">
                  <CheckCircle className="h-4 w-4 text-green-600" />
                  <span className="text-green-700 font-medium">
                    {profile?.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>
              </div>
              <div>
                <p className="text-neutral-500">Verified</p>
                <p className="font-medium mt-1">{profile?.is_verified ? 'Yes' : 'No'}</p>
              </div>
              <div>
                <p className="text-neutral-500">MFA Enabled</p>
                <p className="font-medium mt-1">{profile?.mfa_enabled ? 'Yes' : 'No'}</p>
              </div>
              <div>
                <p className="text-neutral-500">Member Since</p>
                <p className="font-medium mt-1">
                  {profile?.created_at ? new Date(profile.created_at).toLocaleDateString() : 'N/A'}
                </p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* System IDs Card */}
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Key className="h-5 w-5 text-neutral-600" />
                <CardTitle>System Identifiers</CardTitle>
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setShowSystemIds(!showSystemIds)}
              >
                {showSystemIds ? (
                  <>
                    <EyeOff className="h-4 w-4 mr-2" />
                    Hide
                  </>
                ) : (
                  <>
                    <Eye className="h-4 w-4 mr-2" />
                    Show
                  </>
                )}
              </Button>
            </div>
            <CardDescription>
              Your unique system identifiers. These are read-only and used for reference.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {/* Always visible Candidate/Institution ID */}
            {profile?.system_ids?.candidate_id && (
              <div className="mb-4 p-4 bg-primary-50 border border-primary-200 rounded-lg">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-xs text-primary-600 font-medium uppercase">Candidate ID</p>
                    <p className="font-mono text-lg font-bold text-primary-900" data-testid="candidate-id-display">
                      {profile.system_ids.candidate_id}
                    </p>
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => copyToClipboard(profile.system_ids.candidate_id, 'Candidate ID')}
                    className="border-primary-300"
                  >
                    <Copy className="h-4 w-4 mr-1" />
                    Copy
                  </Button>
                </div>
              </div>
            )}
            {profile?.system_ids?.institution_id && (
              <div className="mb-4 p-4 bg-secondary-50 border border-secondary-200 rounded-lg">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-xs text-secondary-600 font-medium uppercase">Institution ID</p>
                    <p className="font-mono text-lg font-bold text-secondary-900" data-testid="institution-id-display">
                      {profile.system_ids.institution_id}
                    </p>
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => copyToClipboard(profile.system_ids.institution_id, 'Institution ID')}
                    className="border-secondary-300"
                  >
                    <Copy className="h-4 w-4 mr-1" />
                    Copy
                  </Button>
                </div>
              </div>
            )}
            
            {showSystemIds ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {profile?.system_ids && Object.entries(profile.system_ids)
                  .filter(([key]) => key !== 'candidate_id' && key !== 'institution_id')
                  .map(([key, value]) => (
                  <div key={key} className="flex items-center justify-between p-3 bg-neutral-50 rounded-lg">
                    <div>
                      <p className="text-xs text-neutral-500 uppercase">{key.replace(/_/g, ' ')}</p>
                      <p className="font-mono text-sm truncate max-w-[200px]" title={value}>
                        {value}
                      </p>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => copyToClipboard(value, key.replace(/_/g, ' '))}
                    >
                      <Copy className="h-4 w-4" />
                    </Button>
                  </div>
                ))}
              </div>
            ) : (
              <Alert className="border-neutral-200 bg-neutral-50">
                <Shield className="h-4 w-4" />
                <AlertDescription>
                  Click &quot;Show&quot; to reveal additional system identifiers. These IDs are used for support and reference purposes.
                </AlertDescription>
              </Alert>
            )}
          </CardContent>
        </Card>

        {/* Edit Profile Card */}
        <Card>
          <CardHeader>
            <CardTitle>Edit Profile</CardTitle>
            <CardDescription>Update your personal information</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-2">
                <Label htmlFor="first_name">First Name</Label>
                <div className="relative">
                  <User className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                  <Input
                    id="first_name"
                    value={formData.first_name}
                    onChange={(e) => handleInputChange('first_name', e.target.value)}
                    className="pl-10"
                    placeholder="Enter first name"
                  />
                </div>
              </div>

              <div className="space-y-2">
                <Label htmlFor="last_name">Last Name</Label>
                <div className="relative">
                  <User className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                  <Input
                    id="last_name"
                    value={formData.last_name}
                    onChange={(e) => handleInputChange('last_name', e.target.value)}
                    className="pl-10"
                    placeholder="Enter last name"
                  />
                </div>
              </div>

              <div className="space-y-2">
                <Label htmlFor="phone">Phone Number</Label>
                <div className="relative">
                  <Phone className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                  <Input
                    id="phone"
                    value={formData.phone}
                    onChange={(e) => handleInputChange('phone', e.target.value)}
                    className="pl-10"
                    placeholder="+60-12-345-6789"
                  />
                </div>
              </div>

              <div className="space-y-2">
                <Label htmlFor="date_of_birth">Date of Birth</Label>
                <div className="relative">
                  <Calendar className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                  <Input
                    id="date_of_birth"
                    type="date"
                    value={formData.date_of_birth}
                    onChange={(e) => handleInputChange('date_of_birth', e.target.value)}
                    className="pl-10"
                  />
                </div>
              </div>

              <div className="space-y-2">
                <Label htmlFor="nationality">Nationality</Label>
                <div className="relative">
                  <Globe className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                  <Input
                    id="nationality"
                    value={formData.nationality}
                    onChange={(e) => handleInputChange('nationality', e.target.value)}
                    className="pl-10"
                    placeholder="Malaysian"
                  />
                </div>
              </div>

              <div className="space-y-2 md:col-span-2">
                <Label htmlFor="address">Address</Label>
                <div className="relative">
                  <MapPin className="absolute left-3 top-3 h-4 w-4 text-neutral-400" />
                  <Input
                    id="address"
                    value={formData.address}
                    onChange={(e) => handleInputChange('address', e.target.value)}
                    className="pl-10"
                    placeholder="Enter your address"
                  />
                </div>
              </div>
            </div>

            <Separator className="my-6" />

            {/* Email - Read only */}
            <div className="space-y-2 mb-6">
              <Label>Email Address</Label>
              <div className="relative">
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-neutral-400" />
                <Input
                  value={profile?.email || ''}
                  className="pl-10 bg-neutral-50"
                  disabled
                />
              </div>
              <p className="text-xs text-neutral-500">Email address cannot be changed. Contact support if needed.</p>
            </div>

            <div className="flex justify-end">
              <Button onClick={handleSave} disabled={saving}>
                {saving ? (
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <Save className="h-4 w-4 mr-2" />
                )}
                Save Changes
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Security Notice */}
        <Card className="bg-blue-50 border-blue-200">
          <CardContent className="p-4">
            <div className="flex items-start gap-3">
              <Shield className="h-5 w-5 text-blue-600 mt-0.5" />
              <div>
                <h4 className="font-medium text-blue-900">Security & Privacy</h4>
                <p className="text-sm text-blue-700 mt-1">
                  For security-related changes like password reset or enabling MFA, 
                  please contact ST Energy Commission support at{' '}
                  <a href="mailto:support@st.gov.my" className="underline">support@st.gov.my</a>.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </DashboardLayout>
  );
};

export default ProfilePage;
