import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Award,
  BookOpen,
  CalendarCheck,
  ClipboardList,
  Clock,
  GraduationCap,
  Video,
} from 'lucide-react';
import { Card, PageHeader, SkeletonGrid, StatCard, StatusBadge } from '../../components/ui';
import api, { extractError } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';

export const StudentDashboard = () => {
  const { user } = useAuth();
  const toast = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get('/student/dashboard')
      .then((response) => setData(response.data))
      .catch((error) => toast.error(extractError(error)))
      .finally(() => setLoading(false));
  }, []);

  if (loading || !data) {
    return (
      <div className="space-y-6">
        <PageHeader title={`Welcome, ${user?.full_name || 'Student'}`} subtitle="Loading your learning workspace..." />
        <SkeletonGrid count={8} />
      </div>
    );
  }

  const s = data.stats;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome, ${data.student.full_name}`}
        subtitle={
          data.student.course
            ? `${data.student.course.title} • ${data.student.batch?.name || 'Current batch'}`
            : 'Your EduSpark learning workspace'
        }
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard title="Course Progress" value={`${s.progress_percent}%`} subtitle={`${s.completed_lessons} of ${s.total_lessons} lessons`} icon={BookOpen} tone="navy" />
        <StatCard title="Attendance" value={`${s.attendance_percent}%`} icon={CalendarCheck} tone="green" />
        <StatCard title="Pending Assignments" value={s.pending_assignments} icon={ClipboardList} tone="orange" />
        <StatCard title="Upcoming Exams" value={s.upcoming_exams} icon={Clock} tone="purple" />
        <StatCard title="Certificates" value={s.certificates_count} icon={Award} tone="sky" />
        <StatCard title="Student Code" value={data.student.student_code || 'Pending'} icon={GraduationCap} tone="rose" />
        <StatCard title="Total Points" value={data.student.total_points || 0} icon={Award} tone="orange" />
        <StatCard title="Batch" value={data.student.batch?.batch_number || 'Unassigned'} icon={Video} tone="navy" />
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-bold text-brand-text">Classes</h3>
            <Link to="/student/classes" className="text-xs font-semibold text-brand-navy hover:underline">
              View classes
            </Link>
          </div>
          {data.today_classes.length === 0 ? (
            <p className="text-sm text-brand-muted py-6 text-center">No classes scheduled.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {data.today_classes.map((classItem) => (
                <div key={classItem.id} className="py-3 flex items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-bold text-brand-text">{classItem.title}</p>
                    <p className="text-xs text-brand-muted capitalize">{classItem.class_type}</p>
                  </div>
                  <StatusBadge status={classItem.status} />
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-bold text-brand-text">Upcoming Exams</h3>
            <Link to="/student/assignments" className="text-xs font-semibold text-brand-navy hover:underline">
              View assignments
            </Link>
          </div>
          {data.upcoming_exams.length === 0 ? (
            <p className="text-sm text-brand-muted py-6 text-center">No upcoming exams.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {data.upcoming_exams.map((exam) => (
                <div key={exam.id} className="py-3 flex items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-bold text-brand-text">{exam.title}</p>
                    <p className="text-xs text-brand-muted">{exam.duration_minutes} minutes</p>
                  </div>
                  <StatusBadge status={exam.quiz_type} />
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
};
