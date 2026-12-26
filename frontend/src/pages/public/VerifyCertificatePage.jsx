import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Award, CheckCircle2, Search, XCircle } from 'lucide-react';
import BrandLogo from '../../components/BrandLogo';
import { Button, Card, Input } from '../../components/ui';
import api from '../../services/api';

export const VerifyCertificatePage = () => {
  const [code, setCode] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleVerify = async (e) => {
    e.preventDefault();
    setResult(null);
    setError('');
    setLoading(true);
    try {
      const { data } = await api.get(`/certificates/verify/${encodeURIComponent(code.trim())}`);
      setResult(data);
    } catch {
      setError('No matching EduSpark certificate found for that Certificate ID.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-brand-bg py-12 px-4 flex flex-col items-center">
      <BrandLogo size="lg" showTagline className="mb-8" />
      <Card className="w-full max-w-xl p-8">
        <div className="flex items-center gap-3 mb-2">
          <div className="w-10 h-10 rounded-xl bg-brand-orange/15 text-brand-orange flex items-center justify-center">
            <Award className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-extrabold text-brand-text">Certificate Verification</h1>
            <p className="text-xs text-brand-muted">Verify the authenticity of any EduSpark certificate.</p>
          </div>
        </div>

        <form onSubmit={handleVerify} className="mt-6 flex gap-2.5">
          <div className="flex-1">
            <Input
              value={code}
              onChange={(e) => setCode(e.target.value)}
              placeholder="e.g., ES-CERT-2026-A1B2C3D4"
              required
            />
          </div>
          <Button type="submit" loading={loading}>
            <Search className="w-4 h-4" /> Verify
          </Button>
        </form>

        {error && (
          <div className="mt-5 rounded-xl bg-rose-50 border border-rose-200 p-4 flex items-start gap-3 text-rose-800 text-sm">
            <XCircle className="w-5 h-5 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        {result && (
          <div className="mt-5 rounded-2xl bg-emerald-50 border border-emerald-200 p-5 space-y-2">
            <div className="flex items-center gap-2 text-emerald-700 font-bold text-sm">
              <CheckCircle2 className="w-5 h-5" /> Verified Authentic Certificate
            </div>
            <div className="grid grid-cols-2 gap-2 text-sm pt-2">
              <div><p className="text-xs text-emerald-700/75">Certificate ID</p><p className="font-bold text-brand-text">{result.certificate_code}</p></div>
              <div><p className="text-xs text-emerald-700/75">Learner Name</p><p className="font-bold text-brand-text">{result.student_name}</p></div>
              <div><p className="text-xs text-emerald-700/75">Program</p><p className="font-bold text-brand-text">{result.course_title}</p></div>
              <div><p className="text-xs text-emerald-700/75">Grade</p><p className="font-bold text-brand-text">{result.grade}</p></div>
              <div><p className="text-xs text-emerald-700/75">Student ID</p><p className="font-semibold">{result.student_code || '—'}</p></div>
              <div><p className="text-xs text-emerald-700/75">Issued On</p><p className="font-semibold">{result.issued_at ? new Date(result.issued_at).toLocaleDateString() : '—'}</p></div>
            </div>
          </div>
        )}

        <div className="mt-6 text-center">
          <Link to="/login" className="text-xs font-semibold text-brand-navy hover:underline">
            ← Back to EduSpark Login
          </Link>
        </div>
      </Card>
    </div>
  );
};
