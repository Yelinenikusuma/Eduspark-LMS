import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Users,
  UserCheck,
  GraduationCap,
  Layers,
  BookOpen,
  Award,
  Briefcase,
  Clock,
  ArrowRight,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';
import { Badge, Card, PageHeader, SkeletonGrid, StatCard, StatusBadge } from '../../components/ui';
import api, { extractError } from '../../services/api';
import { useToast } from '../../context/ToastContext';

export const AdminDashboard = () => {
  const toast = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get('/admin/dashboard')
      .then((res) => setData(res.data))
      .catch((err) => toast.error(extractError(err)))
      .finally(() => setLoading(false));
  }, []);

  if (loading || !data) {
    return (
      <div className="space-y-6">
        <PageHeader title="Welcome, Kusuma" subtitle="Loading live EduSpark metrics..." />
        <SkeletonGrid count={8} />
      </div>
    );
  }

  const s = data.stats;
  const c = data.charts;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Command Center — Kusuma"
        subtitle="Real-time institute metrics, approvals, batches, courses, and career outcomes"
        actions={
          <>
            <Link
              to="/admin/teacher-approvals"
              className="px-4 py-2 rounded-xl bg-brand-orange text-white text-sm font-semibold hover:bg-brand-amber transition"
            >
              {s.pending_teachers} Pending Teachers
            </Link>
            <Link
              to="/admin/student-approvals"
              className="px-4 py-2 rounded-xl bg-brand-navy text-white text-sm font-semibold hover:bg-brand-dark transition"
            >
              {s.pending_students} Pending Students
            </Link>
          </>
        }
      />

      {/* Primary KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard title="Total Students" value={s.total_students} subtitle={`${s.approved_students} approved`} icon={GraduationCap} tone="navy" />
        <StatCard title="Pending Students" value={s.pending_students} subtitle="Awaiting approval & batch" icon={Clock} tone="orange" />
        <StatCard title="Total Teachers" value={s.total_teachers} subtitle={`${s.approved_teachers} approved • ${s.pending_teachers} pending`} icon={UserCheck} tone="green" />
        <StatCard title="Active Batches" value={s.active_batches} subtitle={`${s.total_batches} total batches`} icon={Layers} tone="purple" />
        <StatCard title="Published Courses" value={s.published_courses} subtitle={`${s.total_courses} total • ${s.pending_courses} pending`} icon={BookOpen} tone="sky" />
        <StatCard title="Active Enrollments" value={s.total_enrollments} subtitle="1 active course/student" icon={Users} tone="navy" />
        <StatCard title="Certificates Issued" value={s.total_certificates} subtitle="Verified credentials" icon={Award} tone="orange" />
        <StatCard title="Open Job Drives" value={s.open_job_drives} subtitle="Active placements" icon={Briefcase} tone="green" />
      </div>

      {/* Charts */}
      <div className="grid lg:grid-cols-2 gap-6">
        <Card>
          <h3 className="text-base font-bold text-brand-text mb-4">Batch-wise Student Distribution</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={c.batch_students}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="batch" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="students" fill="#123B78" radius={[8, 8, 0, 0]} name="Students" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h3 className="text-base font-bold text-brand-text mb-4">Student Registration Trend</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={c.student_registrations}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Line type="monotone" dataKey="students" stroke="#F59A00" strokeWidth={3} dot={{ r: 5 }} name="Registrations" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h3 className="text-base font-bold text-brand-text mb-4">Course Enrollments</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={c.course_enrollments} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12 }} />
                <YAxis type="category" dataKey="course" width={140} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="enrollments" fill="#F59A00" radius={[0, 8, 8, 0]} name="Enrollments" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h3 className="text-base font-bold text-brand-text mb-4">Teacher Activity</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={c.teacher_activity}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="teacher" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="courses" fill="#123B78" radius={[4, 4, 0, 0]} />
                <Bar dataKey="classes" fill="#F59A00" radius={[4, 4, 0, 0]} />
                <Bar dataKey="assignments" fill="#0EA5E9" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Action Queues */}
      <div className="grid lg:grid-cols-2 gap-6">
        <Card>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-bold text-brand-text">Pending Approvals</h3>
            <Link to="/admin/student-approvals" className="text-xs font-semibold text-brand-navy hover:underline inline-flex items-center gap-1">
              Manage <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          {data.pending_approvals.length === 0 ? (
            <p className="text-sm text-brand-muted py-6 text-center">No pending registration requests.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {data.pending_approvals.map((u) => (
                <div key={u.id} className="py-3 flex items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-bold text-brand-text">{u.full_name}</p>
                    <p className="text-xs text-brand-muted">{u.email}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge color={u.role === 'teacher' ? 'purple' : 'navy'}>{u.role}</Badge>
                    <StatusBadge status={u.status} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-bold text-brand-text">Recent Activity Logs</h3>
            <Link to="/admin/activity-logs" className="text-xs font-semibold text-brand-navy hover:underline inline-flex items-center gap-1">
              View All <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <div className="divide-y divide-slate-100">
            {data.recent_activities.map((lg) => (
              <div key={lg.id} className="py-2.5 flex items-start justify-between gap-3">
                <div>
                  <p className="text-xs font-bold text-brand-text capitalize">{lg.action.replace(/_/g, ' ')}</p>
                  <p className="text-xs text-brand-muted">{lg.details}</p>
                </div>
                <span className="text-[11px] text-slate-400 shrink-0">
                  {lg.created_at ? new Date(lg.created_at).toLocaleDateString() : ''}
                </span>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
};
