import React, { useState } from 'react';
import { Lock, Save } from 'lucide-react';
import { Badge, Button, Card, Input, PageHeader, Textarea } from '../../components/ui';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import api, { extractError } from '../../services/api';

export const ProfilePage = () => {
  const { user, refreshUser } = useAuth();
  const toast = useToast();
  const isStudent = user?.role === 'student';
  const isTeacher = user?.role === 'teacher';
  const sp = user?.student_profile;
  const tp = user?.teacher_profile;

  const [form, setForm] = useState({
    full_name: user?.full_name || '',
    phone: user?.phone || '',
    city: sp?.city || '',
    college_name: sp?.college_name || '',
    qualification: sp?.qualification || tp?.qualification || '',
    technical_background: sp?.technical_background || '',
    specialization: tp?.specialization || '',
    years_of_experience: tp?.years_of_experience || 0,
    bio: sp?.bio || tp?.bio || '',
    github_url: sp?.github_url || '',
    linkedin_url: sp?.linkedin_url || tp?.linkedin_url || '',
  });
  const [saving, setSaving] = useState(false);

  const [pwd, setPwd] = useState({ current_password: '', new_password: '', confirm_password: '' });
  const [pwdSaving, setPwdSaving] = useState(false);

  const saveProfile = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.put('/auth/me', form);
      await refreshUser();
      toast.success('Profile updated successfully.');
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setSaving(false);
    }
  };

  const changePwd = async (e) => {
    e.preventDefault();
    setPwdSaving(true);
    try {
      const { data } = await api.post('/auth/change-password', pwd);
      localStorage.setItem('eduspark_token', data.access_token);
      setPwd({ current_password: '', new_password: '', confirm_password: '' });
      toast.success('Password updated successfully.');
    } catch (err) {
      toast.error(extractError(err));
    } finally {
      setPwdSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="My Profile" subtitle="Manage your personal information and security settings" />

      <div className="grid lg:grid-cols-3 gap-6">
        <Card className="space-y-4">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 rounded-2xl bg-brand-navy text-white text-2xl font-extrabold flex items-center justify-center">
              {(user?.full_name || 'U').charAt(0).toUpperCase()}
            </div>
            <div>
              <h3 className="font-bold text-lg text-brand-text">{user?.full_name}</h3>
              <p className="text-xs text-brand-muted">{user?.email}</p>
              <Badge color="navy" className="mt-1">{(user?.role || '').replace('_', ' ')}</Badge>
            </div>
          </div>

          {isStudent && (
            <div className="pt-4 border-t border-slate-100 space-y-2 text-sm">
              <div className="flex justify-between"><span className="text-brand-muted">Student ID</span><span className="font-bold">{sp?.student_code || 'Pending'}</span></div>
              <div className="flex justify-between"><span className="text-brand-muted">Batch</span><span className="font-bold">{sp?.batch?.batch_number || 'Unassigned'}</span></div>
              <div className="flex justify-between"><span className="text-brand-muted">Course</span><span className="font-bold text-right">{sp?.course?.title || 'Unassigned'}</span></div>
              <div className="flex justify-between"><span className="text-brand-muted">Mentor</span><span className="font-semibold">{sp?.teacher?.full_name || '—'}</span></div>
              <div className="flex justify-between"><span className="text-brand-muted">Enrolled</span><span className="font-semibold">{sp?.enrollment_date || '—'}</span></div>
              <p className="text-[11px] text-brand-muted bg-amber-50 border border-amber-200 rounded-lg p-2 mt-2">
                Batch, course, and approval status can only be changed by Kusuma (Super Admin).
              </p>
            </div>
          )}

          {isTeacher && (
            <div className="pt-4 border-t border-slate-100 space-y-2 text-sm">
              <div className="flex justify-between"><span className="text-brand-muted">Employee ID</span><span className="font-bold">{tp?.employee_code || '—'}</span></div>
              <div className="flex justify-between"><span className="text-brand-muted">Specialization</span><span className="font-semibold text-right">{tp?.specialization}</span></div>
              <div className="flex justify-between"><span className="text-brand-muted">Experience</span><span className="font-semibold">{tp?.years_of_experience} yrs</span></div>
            </div>
          )}
        </Card>

        <div className="lg:col-span-2 space-y-6">
          <Card>
            <h3 className="text-base font-bold text-brand-text mb-4">Personal Details</h3>
            <form onSubmit={saveProfile} className="grid sm:grid-cols-2 gap-4">
              <Input label="Full Name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
              <Input label="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
              {isStudent && (
                <>
                  <Input label="College" value={form.college_name} onChange={(e) => setForm({ ...form, college_name: e.target.value })} />
                  <Input label="Qualification" value={form.qualification} onChange={(e) => setForm({ ...form, qualification: e.target.value })} />
                  <Input label="City" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
                  <Input label="Technical Background" value={form.technical_background} onChange={(e) => setForm({ ...form, technical_background: e.target.value })} />
                  <Input label="GitHub URL" value={form.github_url} onChange={(e) => setForm({ ...form, github_url: e.target.value })} />
                </>
              )}
              {isTeacher && (
                <>
                  <Input label="Qualification" value={form.qualification} onChange={(e) => setForm({ ...form, qualification: e.target.value })} />
                  <Input label="Specialization" value={form.specialization} onChange={(e) => setForm({ ...form, specialization: e.target.value })} />
                </>
              )}
              <Input label="LinkedIn URL" value={form.linkedin_url} onChange={(e) => setForm({ ...form, linkedin_url: e.target.value })} />
              <div className="sm:col-span-2">
                <Textarea label="Bio" rows={3} value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} />
              </div>
              <div className="sm:col-span-2 flex justify-end">
                <Button type="submit" loading={saving}><Save className="w-4 h-4" /> Save Changes</Button>
              </div>
            </form>
          </Card>

          <Card>
            <h3 className="text-base font-bold text-brand-text mb-4 flex items-center gap-2"><Lock className="w-4 h-4 text-brand-navy" /> Change Password</h3>
            <form onSubmit={changePwd} className="grid sm:grid-cols-3 gap-4">
              <Input label="Current Password" type="password" required value={pwd.current_password} onChange={(e) => setPwd({ ...pwd, current_password: e.target.value })} />
              <Input label="New Password" type="password" required minLength={6} value={pwd.new_password} onChange={(e) => setPwd({ ...pwd, new_password: e.target.value })} />
              <Input label="Confirm New" type="password" required minLength={6} value={pwd.confirm_password} onChange={(e) => setPwd({ ...pwd, confirm_password: e.target.value })} />
              <div className="sm:col-span-3 flex justify-end">
                <Button variant="outline" type="submit" loading={pwdSaving}>Update Password</Button>
              </div>
            </form>
          </Card>
        </div>
      </div>
    </div>
  );
};
