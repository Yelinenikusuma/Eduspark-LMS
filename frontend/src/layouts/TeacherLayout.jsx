import React from 'react';
import {
  LayoutDashboard,
  BookOpen,
  PlusSquare,
  FolderOpen,
  Video,
  CalendarClock,
  Layers,
  Users,
  CalendarCheck,
  ClipboardList,
  Inbox,
  FileQuestion,
  TrendingUp,
  Megaphone,
  Bell,
  UserCircle2,
} from 'lucide-react';
import { PortalShell } from './PortalShell';

const teacherNav = [
  { to: '/teacher', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/teacher/courses', label: 'My Courses', icon: BookOpen },
  { to: '/teacher/create-course', label: 'Create Course', icon: PlusSquare },
  { to: '/teacher/materials', label: 'Course Materials', icon: FolderOpen },
  { to: '/teacher/classes', label: 'Video Classes', icon: Video },
  { to: '/teacher/schedule', label: 'Class Schedule', icon: CalendarClock },
  { to: '/teacher/batches', label: 'My Batches', icon: Layers },
  { to: '/teacher/students', label: 'My Students', icon: Users },
  { to: '/teacher/attendance', label: 'Attendance', icon: CalendarCheck },
  { to: '/teacher/assignments', label: 'Assignments', icon: ClipboardList },
  { to: '/teacher/submissions', label: 'Submissions', icon: Inbox },
  { to: '/teacher/quizzes', label: 'Quizzes & Exams', icon: FileQuestion },
  { to: '/teacher/performance', label: 'Student Performance', icon: TrendingUp },
  { to: '/teacher/announcements', label: 'Announcements', icon: Megaphone },
  { to: '/teacher/notifications', label: 'Notifications', icon: Bell },
  { to: '/teacher/profile', label: 'My Profile', icon: UserCircle2 },
];

export const TeacherLayout = () => (
  <PortalShell
    navItems={teacherNav}
    roleLabel="Teacher Portal"
    theme="teacher"
    notificationsPath="/teacher/notifications"
    profilePath="/teacher/profile"
  />
);
