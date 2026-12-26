import React from 'react';
import {
  LayoutDashboard,
  Users,
  UserCheck,
  GraduationCap,
  Layers,
  BookOpen,
  Tags,
  Video,
  CalendarCheck,
  ClipboardList,
  FileQuestion,
  Briefcase,
  Megaphone,
  Bell,
  BarChart3,
  Award,
  Activity,
  Settings,
} from 'lucide-react';
import { PortalShell } from './PortalShell';

const adminNav = [
  { to: '/admin', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/admin/users', label: 'User Management', icon: Users },
  { to: '/admin/teacher-approvals', label: 'Teacher Approvals', icon: UserCheck },
  { to: '/admin/student-approvals', label: 'Student Approvals', icon: GraduationCap },
  { to: '/admin/batches', label: 'Batch Management', icon: Layers },
  { to: '/admin/courses', label: 'Course Management', icon: BookOpen },
  { to: '/admin/categories', label: 'Categories', icon: Tags },
  { to: '/admin/classes', label: 'Class Management', icon: Video },
  { to: '/admin/attendance', label: 'Attendance', icon: CalendarCheck },
  { to: '/admin/assignments', label: 'Assignments', icon: ClipboardList },
  { to: '/admin/examinations', label: 'Examinations', icon: FileQuestion },
  { to: '/admin/job-drives', label: 'Job Drives', icon: Briefcase },
  { to: '/admin/announcements', label: 'Announcements', icon: Megaphone },
  { to: '/admin/notifications', label: 'Notifications', icon: Bell },
  { to: '/admin/reports', label: 'Reports & Analytics', icon: BarChart3 },
  { to: '/admin/certificates', label: 'Certificates', icon: Award },
  { to: '/admin/activity-logs', label: 'Activity Logs', icon: Activity },
  { to: '/admin/settings', label: 'Settings', icon: Settings },
];

export const AdminLayout = () => (
  <PortalShell
    navItems={adminNav}
    roleLabel="Super Admin – Kusuma"
    theme="admin"
    notificationsPath="/admin/notifications"
    profilePath="/admin/settings"
  />
);
