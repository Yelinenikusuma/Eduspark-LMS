import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BookOpen,
  Layers,
  Users,
  Video,
  ClipboardList,
  Inbox,
  Clock,
  CheckCircle2,
} from 'lucide-react';
import { Card, PageHeader, SkeletonGrid, StatCard, StatusBadge } from '../../components/ui';
import api, { extractError } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';

export const TeacherDashboard = () => {
  const { user } = useAuth();
  const toast = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get('/teacher/dashboard')
      .then((r) => setData(r.data))
      .catch((e) => toast.error(extractError(e)))
      .finally(() => setLoading(false));
  }, []);

  if (loading || !data) {
    return (
      <div className="space-y-6">
        <PageHeader title={`Welcome, ${user?.full_name}`} subtitle="Loading your faculty workspace..." />
        <SkeletonGrid count={8} />
      </div>
    );
  }

  const s = data.stats;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome, ${user?.full_name}`}
        subtitle="Faculty Teaching Studio — Manage your courses, batches, attendance, and evaluations"
        actions={
          <>
            <Link to="/teacher/create-course" className="px-4 py-2 rounded-xl bg-brand-navy text-white text-sm font-semibold hover:bg-brand-dark transition">
              + Create Course
            </Link>
            <Link to="/teacher/attendance" className="px-4 py-2 rounded-xl bg-brand-orange text-white text-sm font-semibold hover:bg-brand-amber transition">
              Mark Attendance
            </Link>
          </>
        }
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard title="Assigned Batches" value={s.assigned_batches} icon={Layers} tone="navy" />
        <StatCard title="Total Students" value={s.total_students} icon={Users} tone="sky" />
        <StatCard title="My Courses" value={s.total_courses} icon={BookOpen} tone="purple" />
        <StatCard title="Published Courses" value={s.published_courses} icon={CheckCircle2} tone="green" />
        <StatCard title="Pending Approvals" value={s.pending_course_approvals} icon={Clock} tone="orange" />
        <StatCard title="Total Classes" value={s.total_classes} icon={Video} tone="navy" />
        <StatCard title="Active Assignments" value={s.pending_assignments} icon={ClipboardList} tone="sky" />
        <StatCard title="Submissions to Grade" value={s.pending_submissions} icon={Inbox} tone="rose" />
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-bold text-brand-text">Recent Student Submissions</h3>
            <Link to="/teacher/submissions" className="text-xs font-semibold text-brand-navy hover:underline">Grade All →</Link>
          </div>
          {data.recent_submissions.length === 0 ? (
            <p className="text-sm text-brand-muted py-6 text-center">No submissions yet.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {data.recent_submissions.map((sub) => (
                <div key={sub.id} className="py-3 flex items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-bold text-brand-text">{sub.student_name}</p>
                    <p className="text-xs text-brand-muted">{sub.assignment_title}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    {sub.marks !== null && <span className="text-xs font-bold text-brand-navy">{sub.marks} pts</span>}
                    <StatusBadge status={sub.status} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-bold text-brand-text">Recent & Upcoming Classes</h3>
            <Link to="/teacher/classes" className="text-xs font-semibold text-brand-navy hover:underline">Manage →</Link>
          </div>
          {data.upcoming_classes.length === 0 ? (
            <p className="text-sm text-brand-muted py-6 text-center">No classes scheduled yet.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {data.upcoming_classes.map((cl) => (
                <div key={cl.id} className="py-3 flex items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-bold text-brand-text">{cl.title}</p>
                    <p className="text-xs text-brand-muted capitalize">{cl.class_type} class</p>
                  </div>
                  <StatusBadge status={cl.status} />
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
};
