import React from 'react';
import {
  Home,
  BookOpen,
  PlaySquare,
  FileText,
  ClipboardList,
  CalendarCheck,
  FileBadge2,
  BookMarked,
  Briefcase,
  Mic,
  Code2,
  Trophy,
  Award,
  Bell,
  UserCircle2,
} from 'lucide-react';
import { PortalShell } from './PortalShell';

const studentNav = [
  { to: '/student', label: 'Home', icon: Home, end: true },
  { to: '/student/my-course', label: 'My Course', icon: BookOpen },
  { to: '/student/classes', label: 'Classes', icon: PlaySquare },
  { to: '/student/notes', label: 'Notes', icon: FileText },
  { to: '/student/assignments', label: 'Assignments', icon: ClipboardList },
  { to: '/student/attendance', label: 'Attendance', icon: CalendarCheck },
  { to: '/student/resume', label: 'Resume Builder', icon: FileBadge2 },
  { to: '/student/interview-kit', label: 'Interview Kit', icon: BookMarked },
  { to: '/student/jobs', label: 'Job Drives', icon: Briefcase },
  { to: '/student/mock-interview', label: 'Mock Interview', icon: Mic },
  { to: '/student/coding', label: 'Coding Problems', icon: Code2 },
  { to: '/student/challenges', label: 'Challenges', icon: Trophy },
  { to: '/student/certificates', label: 'Certificates', icon: Award },
  { to: '/student/notifications', label: 'Notifications', icon: Bell },
  { to: '/student/profile', label: 'My Profile', icon: UserCircle2 },
];

export const StudentLayout = () => (
  <PortalShell
    navItems={studentNav}
    roleLabel="Student Portal"
    theme="student"
    notificationsPath="/student/notifications"
    profilePath="/student/profile"
  />
);
