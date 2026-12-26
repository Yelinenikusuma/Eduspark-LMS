import React from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { NotificationProvider } from './context/NotificationContext';
import { ToastProvider } from './context/ToastContext';
import { ProtectedRoute } from './components/ProtectedRoute';

import { LoginPage } from './pages/auth/LoginPage';
import { StudentRegisterPage } from './pages/auth/StudentRegisterPage';
import { TeacherRegisterPage } from './pages/auth/TeacherRegisterPage';
import { VerifyCertificatePage } from './pages/public/VerifyCertificatePage';
import { ProfilePage } from './pages/shared/ProfilePage';
import { NotificationsPage } from './pages/shared/NotificationsPage';
import { AnnouncementsPage } from './pages/shared/AnnouncementsPage';

import { AdminLayout } from './layouts/AdminLayout';
import { AdminDashboard } from './pages/admin/AdminDashboard';
import { AdminUsersPage, TeacherApprovalsPage, StudentApprovalsPage } from './pages/admin/AdminPeoplePages';
import { AdminBatchesPage, AdminCoursesPage, AdminCategoriesPage } from './pages/admin/AdminAcademicsPages';
import {
  AdminClassesPage,
  AdminAttendancePage,
  AdminAssignmentsPage,
  AdminExaminationsPage,
  AdminActivityLogsPage,
  AdminJobDrivesPage,
  AdminReportsPage,
  AdminCertificatesPage,
  AdminSettingsPage,
} from './pages/admin/AdminOpsPages';

import { TeacherLayout } from './layouts/TeacherLayout';
import { TeacherDashboard } from './pages/teacher/TeacherDashboard';
import { TeacherCoursesPage, TeacherCreateCoursePage, TeacherMaterialsPage } from './pages/teacher/TeacherCoursePages';
import {
  TeacherClassesPage,
  TeacherSchedulePage,
  TeacherBatchesPage,
  TeacherStudentsPage,
  TeacherAttendancePage,
  TeacherAssignmentsPage,
  TeacherSubmissionsPage,
  TeacherQuizzesPage,
  TeacherPerformancePage,
} from './pages/teacher/TeacherOpsPages';

import { StudentLayout } from './layouts/StudentLayout';
import { StudentDashboard } from './pages/student/StudentDashboard';
import { StudentCoursePage } from './pages/student/StudentCoursePage';
import {
  StudentClassesPage,
  StudentNotesPage,
  StudentAssignmentsPage,
  StudentAttendancePage,
} from './pages/student/StudentLearningPages';
import {
  StudentResumePage,
  StudentInterviewKitPage,
  StudentJobDrivesPage,
  StudentMockInterviewPage,
} from './pages/student/StudentCareerPages';
import {
  StudentCodingProblemsPage,
  StudentChallengesPage,
  StudentCertificatesPage,
} from './pages/student/StudentSkillPages';

const roleGuard = (allowedRoles, element) => (
  <ProtectedRoute allowedRoles={allowedRoles}>{element}</ProtectedRoute>
);

const AppRoutes = () => (
  <Routes>
    <Route path="/login" element={<LoginPage />} />
    <Route path="/register/student" element={<StudentRegisterPage />} />
    <Route path="/register/teacher" element={<TeacherRegisterPage />} />
    <Route path="/verify" element={<VerifyCertificatePage />} />
    <Route path="/verify-certificate" element={<VerifyCertificatePage />} />

    <Route
      path="/admin"
      element={roleGuard(['super_admin'], <AdminLayout />)}
    >
      <Route index element={<AdminDashboard />} />
      <Route path="users" element={<AdminUsersPage />} />
      <Route path="teacher-approvals" element={<TeacherApprovalsPage />} />
      <Route path="student-approvals" element={<StudentApprovalsPage />} />
      <Route path="batches" element={<AdminBatchesPage />} />
      <Route path="courses" element={<AdminCoursesPage />} />
      <Route path="categories" element={<AdminCategoriesPage />} />
      <Route path="classes" element={<AdminClassesPage />} />
      <Route path="attendance" element={<AdminAttendancePage />} />
      <Route path="assignments" element={<AdminAssignmentsPage />} />
      <Route path="examinations" element={<AdminExaminationsPage />} />
      <Route path="job-drives" element={<AdminJobDrivesPage />} />
      <Route path="announcements" element={<AnnouncementsPage />} />
      <Route path="notifications" element={<NotificationsPage />} />
      <Route path="reports" element={<AdminReportsPage />} />
      <Route path="certificates" element={<AdminCertificatesPage />} />
      <Route path="activity-logs" element={<AdminActivityLogsPage />} />
      <Route path="settings" element={<AdminSettingsPage />} />
    </Route>

    <Route
      path="/teacher"
      element={roleGuard(['teacher'], <TeacherLayout />)}
    >
      <Route index element={<TeacherDashboard />} />
      <Route path="courses" element={<TeacherCoursesPage />} />
      <Route path="create-course" element={<TeacherCreateCoursePage />} />
      <Route path="materials" element={<TeacherMaterialsPage />} />
      <Route path="classes" element={<TeacherClassesPage />} />
      <Route path="schedule" element={<TeacherSchedulePage />} />
      <Route path="batches" element={<TeacherBatchesPage />} />
      <Route path="students" element={<TeacherStudentsPage />} />
      <Route path="attendance" element={<TeacherAttendancePage />} />
      <Route path="assignments" element={<TeacherAssignmentsPage />} />
      <Route path="submissions" element={<TeacherSubmissionsPage />} />
      <Route path="quizzes" element={<TeacherQuizzesPage />} />
      <Route path="performance" element={<TeacherPerformancePage />} />
      <Route path="announcements" element={<AnnouncementsPage />} />
      <Route path="notifications" element={<NotificationsPage />} />
      <Route path="profile" element={<ProfilePage />} />
    </Route>

    <Route
      path="/student"
      element={roleGuard(['student'], <StudentLayout />)}
    >
      <Route index element={<StudentDashboard />} />
      <Route path="my-course" element={<StudentCoursePage />} />
      <Route path="classes" element={<StudentClassesPage />} />
      <Route path="notes" element={<StudentNotesPage />} />
      <Route path="assignments" element={<StudentAssignmentsPage />} />
      <Route path="attendance" element={<StudentAttendancePage />} />
      <Route path="resume" element={<StudentResumePage />} />
      <Route path="interview-kit" element={<StudentInterviewKitPage />} />
      <Route path="jobs" element={<StudentJobDrivesPage />} />
      <Route path="mock-interview" element={<StudentMockInterviewPage />} />
      <Route path="coding" element={<StudentCodingProblemsPage />} />
      <Route path="challenges" element={<StudentChallengesPage />} />
      <Route path="certificates" element={<StudentCertificatesPage />} />
      <Route path="notifications" element={<NotificationsPage />} />
      <Route path="profile" element={<ProfilePage />} />
    </Route>

    <Route path="/" element={<Navigate to="/login" replace />} />
    <Route path="*" element={<Navigate to="/login" replace />} />
  </Routes>
);

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <NotificationProvider>
          <AppRoutes />
        </NotificationProvider>
      </AuthProvider>
    </ToastProvider>
  );
}
