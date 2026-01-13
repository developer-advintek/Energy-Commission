import React, { useState, useEffect, useCallback } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { 
  LayoutDashboard, FileText, Calendar, Award, Users, Building2, 
  ClipboardCheck, Shield, Bell, LogOut, Menu, X, ChevronDown,
  Settings, User, BookOpen, AlertTriangle, CheckCheck, RefreshCw, Globe
} from 'lucide-react';
import { Button } from './ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from './ui/dropdown-menu';
import { Badge } from './ui/badge';
import { formatDistanceToNow } from 'date-fns';

const Logo = () => (
  <Link to="/" className="flex items-center gap-3">
    <div className="w-10 h-10 bg-primary-900 rounded-lg flex items-center justify-center">
      <span className="text-white font-heading font-bold text-lg">ST</span>
    </div>
    <div className="hidden sm:block">
      <p className="font-heading font-bold text-primary-900 text-sm leading-tight">Suruhanjaya Tenaga</p>
      <p className="text-xs text-neutral-500">Energy Commission</p>
    </div>
  </Link>
);

const navItems = {
  super_admin: [
    { label: 'Dashboard', icon: LayoutDashboard, path: '/admin' },
    { label: 'System Overview', icon: Shield, path: '/admin/system-overview' },
    { label: 'Users', icon: Users, path: '/admin/users' },
    { label: 'Roles', icon: Shield, path: '/admin/roles' },
    { label: 'Exams', icon: BookOpen, path: '/admin/exams' },
    { label: 'Exam Sessions', icon: Calendar, path: '/admin/exam-sessions' },
    { label: 'FCC Management', icon: Globe, path: '/staff/fcc' },
    { label: 'Audit Logs', icon: ClipboardCheck, path: '/admin/audit-logs' },
  ],
  st_staff: [
    { label: 'Dashboard', icon: LayoutDashboard, path: '/staff' },
    { label: 'Applications', icon: FileText, path: '/staff/applications' },
    { label: 'Question Bank', icon: BookOpen, path: '/staff/question-bank' },
    { label: 'Batches', icon: Users, path: '/staff/batches' },
    { label: 'Exam Sessions', icon: Calendar, path: '/staff/exam-sessions' },
    { label: 'Exam Results', icon: Award, path: '/staff/results' },
    { label: 'Interviews', icon: Users, path: '/staff/interview-sessions' },
    { label: 'Interview Results', icon: CheckCheck, path: '/staff/interview-results' },
    { label: 'Reschedule', icon: RefreshCw, path: '/staff/reschedule-requests' },
    { label: 'Institutions', icon: Building2, path: '/staff/institutions' },
    { label: 'FCC Management', icon: Globe, path: '/staff/fcc' },
    { label: 'Audits', icon: ClipboardCheck, path: '/staff/audits' },
    { label: 'Enforcement', icon: AlertTriangle, path: '/staff/enforcement' },
  ],
  // Normal candidates - NO FCC menu
  candidate: [
    { label: 'Dashboard', icon: LayoutDashboard, path: '/candidate' },
    { label: 'My Applications', icon: FileText, path: '/candidate/applications' },
    { label: 'My Bookings', icon: Calendar, path: '/candidate/bookings' },
    { label: 'My Interviews', icon: Users, path: '/candidate/interviews' },
    { label: 'My Results', icon: Award, path: '/candidate/results' },
    { label: 'My Certificates', icon: Award, path: '/candidate/certificates' },
    { label: 'Appeals', icon: Shield, path: '/candidate/appeals' },
  ],
  // FCC candidates - ONLY FCC Application menu (no normal applications)
  candidate_fcc: [
    { label: 'Dashboard', icon: LayoutDashboard, path: '/candidate' },
    { label: 'FCC Application', icon: Globe, path: '/candidate/fcc' },
    { label: 'My Bookings', icon: Calendar, path: '/candidate/bookings' },
    { label: 'My Interviews', icon: Users, path: '/candidate/interviews' },
    { label: 'My Results', icon: Award, path: '/candidate/results' },
    { label: 'My Certificates', icon: Award, path: '/candidate/certificates' },
    { label: 'Appeals', icon: Shield, path: '/candidate/appeals' },
  ],
  institution_admin: [
    { label: 'Dashboard', icon: LayoutDashboard, path: '/institution' },
    { label: 'Student Batches', icon: Users, path: '/institution/batches' },
    { label: 'Accreditation', icon: Award, path: '/institution/accreditation' },
    { label: 'Audits', icon: ClipboardCheck, path: '/institution/audits' },
    { label: 'Appeals', icon: Shield, path: '/institution/appeals' },
  ],
  interviewer: [
    { label: 'Dashboard', icon: LayoutDashboard, path: '/interviewer' },
  ],
  auditor: [
    { label: 'Dashboard', icon: LayoutDashboard, path: '/auditor' },
  ],
};

export const DashboardLayout = ({ children }) => {
  const { user, logout, getUserRole, api } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const role = getUserRole();
  
  // Determine effective nav items based on role and registration type
  const getNavItems = () => {
    // For candidates, check if they are FCC candidates
    if (role === 'candidate') {
      const registrationType = user?.registration_type || user?.system_ids?.registration_type;
      if (registrationType === 'fcc') {
        return navItems['candidate_fcc'] || navItems['candidate'];
      }
      return navItems['candidate'];
    }
    return navItems[role] || [];
  };
  
  const items = getNavItems();

  // Fetch user-specific notifications
  const fetchNotifications = useCallback(async () => {
    try {
      const response = await api.get('/notifications?limit=5');
      setNotifications(response.data.notifications || []);
      setUnreadCount(response.data.unread_count || 0);
    } catch (error) {
      console.error('Failed to fetch notifications:', error);
    }
  }, [api]);

  useEffect(() => {
    if (user) {
      fetchNotifications();
      // Refresh notifications every 30 seconds
      const interval = setInterval(fetchNotifications, 30000);
      return () => clearInterval(interval);
    }
  }, [user, fetchNotifications]);

  const handleMarkAllRead = async () => {
    try {
      await api.put('/notifications/read-all');
      fetchNotifications();
    } catch (error) {
      console.error('Failed to mark notifications as read:', error);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <div className="min-h-screen bg-neutral-50">
      {/* Header */}
      <header className="glass-header h-16 px-4 lg:px-6">
        <div className="h-full flex items-center justify-between max-w-[1920px] mx-auto">
          <div className="flex items-center gap-4">
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden"
              onClick={() => setSidebarOpen(!sidebarOpen)}
              data-testid="mobile-menu-toggle"
            >
              {sidebarOpen ? <X size={20} /> : <Menu size={20} />}
            </Button>
            <Logo />
          </div>

          <div className="flex items-center gap-2">
            {/* Notifications - User Specific */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="icon" className="relative" data-testid="notifications-btn">
                  <Bell size={20} />
                  {unreadCount > 0 && (
                    <span className="absolute -top-1 -right-1 w-5 h-5 bg-red-500 text-white text-xs rounded-full flex items-center justify-center">
                      {unreadCount > 9 ? '9+' : unreadCount}
                    </span>
                  )}
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-80">
                <div className="p-3 border-b flex justify-between items-center">
                  <p className="font-semibold">Notifications</p>
                  {unreadCount > 0 && (
                    <Button 
                      variant="ghost" 
                      size="sm" 
                      className="text-xs text-primary-900"
                      onClick={handleMarkAllRead}
                    >
                      <CheckCheck size={14} className="mr-1" />
                      Mark all read
                    </Button>
                  )}
                </div>
                <div className="max-h-64 overflow-y-auto">
                  {notifications.length === 0 ? (
                    <div className="p-4 text-center text-neutral-500 text-sm">
                      No notifications yet
                    </div>
                  ) : (
                    notifications.map((notif) => (
                      <DropdownMenuItem 
                        key={notif.id} 
                        className={`flex flex-col items-start gap-1 p-3 cursor-pointer ${!notif.is_read ? 'bg-primary-50' : ''}`}
                      >
                        <p className={`text-sm ${!notif.is_read ? 'font-semibold' : ''}`}>{notif.subject}</p>
                        <p className="text-xs text-neutral-600 line-clamp-2">{notif.message}</p>
                        <p className="text-xs text-neutral-400">
                          {notif.sent_at ? formatDistanceToNow(new Date(notif.sent_at), { addSuffix: true }) : ''}
                        </p>
                      </DropdownMenuItem>
                    ))
                  )}
                </div>
                <DropdownMenuSeparator />
                <DropdownMenuItem className="justify-center text-primary-900" onClick={() => navigate('/notifications')}>
                  View all notifications
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>

            {/* User Menu */}
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" className="gap-2" data-testid="user-menu-btn">
                  <div className="w-8 h-8 bg-primary-900 rounded-full flex items-center justify-center">
                    <span className="text-white text-sm font-medium">
                      {user?.first_name?.[0]}{user?.last_name?.[0]}
                    </span>
                  </div>
                  <span className="hidden md:inline text-sm">{user?.first_name}</span>
                  <ChevronDown size={16} />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-56">
                <div className="p-3 border-b">
                  <p className="font-semibold">{user?.first_name} {user?.last_name}</p>
                  <p className="text-sm text-neutral-500">{user?.email}</p>
                  <Badge variant="outline" className="mt-2 capitalize">
                    {role?.replace('_', ' ')}
                  </Badge>
                </div>
                <DropdownMenuItem onClick={() => navigate('/profile')}>
                  <User size={16} className="mr-2" />
                  Profile
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => navigate('/settings')}>
                  <Settings size={16} className="mr-2" />
                  Settings
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={handleLogout} className="text-red-600">
                  <LogOut size={16} className="mr-2" />
                  Logout
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </div>
      </header>

      <div className="flex">
        {/* Sidebar */}
        <aside className={`
          fixed lg:static inset-y-0 left-0 z-40 w-64 bg-white border-r border-neutral-200
          transform transition-transform duration-200 ease-in-out
          ${sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}
          pt-16 lg:pt-0
        `}>
          <nav className="p-4 space-y-1">
            {items.map((item) => {
              const isActive = location.pathname === item.path;
              const Icon = item.icon;
              return (
                <Link
                  key={item.path}
                  to={item.path}
                  onClick={() => setSidebarOpen(false)}
                  data-testid={`nav-${item.label.toLowerCase().replace(' ', '-')}`}
                  className={`
                    flex items-center gap-3 px-4 py-2.5 rounded-md text-sm font-medium
                    transition-colors duration-150
                    ${isActive 
                      ? 'bg-primary-900 text-white' 
                      : 'text-neutral-700 hover:bg-neutral-100'
                    }
                  `}
                >
                  <Icon size={18} />
                  {item.label}
                </Link>
              );
            })}
          </nav>
        </aside>

        {/* Overlay */}
        {sidebarOpen && (
          <div 
            className="fixed inset-0 bg-black/50 z-30 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          />
        )}

        {/* Main Content */}
        <main className="flex-1 min-h-[calc(100vh-4rem)] p-4 lg:p-8">
          <div className="max-w-7xl mx-auto">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
};

export default DashboardLayout;
