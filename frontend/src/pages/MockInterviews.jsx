import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  Award,
  BarChart3,
  Bookmark,
  BookOpen,
  Briefcase,
  Building2,
  CheckCircle2,
  Clock,
  Compass,
  FileText,
  History,
  Layers,
  Mic,
  Play,
  Plus,
  Sparkles,
  TrendingUp,
  Users,
} from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import { getInterviewOverview } from '../services/interviewService.js'

const MODES = [
  { id: 'technical', title: 'Technical', desc: 'Open-ended conceptual, debugging, and design questions.', icon: Layers },
  { id: 'behavioral', title: 'HR & Behavioral', desc: 'Practice STAR storytelling and workplace scenarios.', icon: Users },
  { id: 'resume', title: 'Resume-Based', desc: 'Discuss approved skills, education, and experience.', icon: FileText },
  { id: 'project', title: 'Project Discussion', desc: 'Walk through architecture, trade-offs, and challenges.', icon: Briefcase },
  { id: 'role', title: 'Role-Specific', desc: 'Tailored to any of the 15 TalentOrbit career roles.', icon: Award },
  { id: 'company', title: 'Company Prep', desc: 'Skill-aligned preparation for a target company.', icon: Building2 },
  { id: 'skill_gap', title: 'Skill Gap Focused', desc: 'Target missing skills from your gap analysis.', icon: Compass },
  { id: 'roadmap', title: 'Roadmap Practice', desc: 'Explain topics from your active learning plan.', icon: BookOpen },
  { id: 'assessment', title: 'Assessment Follow-up', desc: 'Deepen weak concepts from practice tests.', icon: CheckCircle2 },
  { id: 'mixed', title: 'Mixed Interview', desc: 'Balanced technical, behavioral, and project session.', icon: Sparkles },
]

export default function MockInterviews() {
  const navigate = useNavigate()
  const [overview, setOverview] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    getInterviewOverview()
      .then((d) => setOverview(d))
      .catch((err) => setError(err?.response?.data?.detail || 'Unable to load mock interviews overview.'))
      .finally(() => setLoading(false))
  }, [])

  return (
    <AppLayout title="Mock Interviews">
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="font-display text-2xl font-bold text-[var(--to-text)]">Mock Interviews</h1>
            <p className="mt-1 text-sm text-[var(--to-text-muted)]">
              Practice real interview conversations and receive personalized feedback.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to={ROUTES.MOCK_INTERVIEWS_HISTORY}
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-sm font-medium text-[var(--to-text)]"
            >
              <History className="h-4 w-4" aria-hidden="true" />
              History
            </Link>
            <Link
              to={ROUTES.MOCK_INTERVIEWS_ANALYTICS}
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-sm font-medium text-[var(--to-text)]"
            >
              <BarChart3 className="h-4 w-4" aria-hidden="true" />
              Analytics
            </Link>
            <Link
              to={ROUTES.MOCK_INTERVIEWS_SAVED}
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-sm font-medium text-[var(--to-text)]"
            >
              <Bookmark className="h-4 w-4" aria-hidden="true" />
              Saved
            </Link>
            <Link
              to={ROUTES.MOCK_INTERVIEWS_SIMULATIONS}
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-sm font-medium text-[var(--to-text)]"
            >
              <Layers className="h-4 w-4" aria-hidden="true" />
              Full Simulation
            </Link>
            <Link
              to={ROUTES.MOCK_INTERVIEWS_CREATE}
              className="inline-flex items-center gap-2 rounded-xl bg-[var(--to-primary)] px-4 py-2 text-sm font-semibold text-white hover:opacity-95"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              Start mock interview
            </Link>
          </div>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">
            {error}
          </div>
        )}

        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {[
            { label: 'Interviews completed', value: overview ? overview.completed_count : '—', icon: CheckCircle2 },
            { label: 'Average score', value: overview?.average_score != null ? `${overview.average_score}/10` : '—', icon: TrendingUp },
            { label: 'Best score', value: overview?.best_score != null ? `${overview.best_score}/10` : '—', icon: Award },
            { label: 'Practice time', value: overview ? `${Math.round((overview.total_practice_seconds || 0) / 60)}m` : '—', icon: Clock },
          ].map((stat) => {
            const Icon = stat.icon
            return (
              <div key={stat.label} className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                <div className="flex items-center justify-between text-xs font-medium text-[var(--to-text-muted)]">
                  <span>{stat.label}</span>
                  <Icon className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
                </div>
                <p className="mt-2 font-display text-2xl font-bold text-[var(--to-text)]">{loading ? '...' : stat.value}</p>
              </div>
            )
          })}
        </div>

        {overview?.active?.length > 0 && (
          <section className="rounded-2xl border border-[var(--to-primary)]/30 bg-[var(--to-primary)]/5 p-5">
            <h2 className="text-base font-semibold text-[var(--to-text)]">Continue active interviews</h2>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              {overview.active.map((iv) => (
                <div key={iv.id} className="flex items-center justify-between gap-3 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                  <div className="min-w-0">
                    <p className="truncate font-semibold text-[var(--to-text)]">{iv.title}</p>
                    <p className="text-xs text-[var(--to-text-muted)] capitalize">
                      {iv.interview_type} · {iv.actual_question_count} Qs · {iv.status.replace('_', ' ')}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => navigate(`/mock-interviews/${iv.id}`)}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-[var(--to-primary)] px-3 py-1.5 text-xs font-semibold text-white"
                  >
                    <Play className="h-3.5 w-3.5" aria-hidden="true" />
                    Resume
                  </button>
                </div>
              ))}
            </div>
          </section>
        )}

        <section>
          <h2 className="mb-3 text-base font-semibold text-[var(--to-text)]">Interview modes</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {MODES.map((m) => {
              const Icon = m.icon
              return (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => navigate(`${ROUTES.MOCK_INTERVIEWS_CREATE}?mode=${m.id}`)}
                  className="group flex flex-col items-start rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 text-left transition hover:border-[var(--to-primary)]/50"
                >
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--to-primary)]/10 text-[var(--to-primary)]">
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <h3 className="mt-3 font-semibold text-[var(--to-text)] group-hover:text-[var(--to-primary)]">{m.title}</h3>
                  <p className="mt-1 text-xs text-[var(--to-text-muted)]">{m.desc}</p>
                </button>
              )
            })}
          </div>
        </section>

        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
          <h2 className="text-base font-semibold text-[var(--to-text)]">Recent interviews</h2>
          {!loading && (!overview?.recent || overview.recent.length === 0) ? (
            <div className="mt-4 rounded-xl border border-dashed border-[var(--to-border)] p-8 text-center">
              <Mic className="mx-auto h-9 w-9 text-[var(--to-text-muted)]" aria-hidden="true" />
              <h3 className="mt-3 font-semibold text-[var(--to-text)]">No completed mock interviews yet</h3>
              <p className="mt-1 text-sm text-[var(--to-text-muted)]">
                Start your first text or voice-assisted interview to practice real conversations and build feedback history.
              </p>
              <Link
                to={ROUTES.MOCK_INTERVIEWS_CREATE}
                className="mt-4 inline-flex items-center gap-2 rounded-xl bg-[var(--to-primary)] px-4 py-2 text-sm font-semibold text-white"
              >
                <Plus className="h-4 w-4" aria-hidden="true" />
                Start your first interview
              </Link>
            </div>
          ) : (
            <div className="mt-3 divide-y divide-[var(--to-border)]">
              {(overview?.recent || []).map((r) => (
                <div key={r.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                  <div>
                    <p className="font-medium text-[var(--to-text)]">{r.title}</p>
                    <p className="text-xs text-[var(--to-text-muted)] capitalize">
                      {r.interview_type} · {r.actual_question_count} questions · {new Date(r.completed_at || r.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="rounded-full bg-[var(--to-primary)]/10 px-2.5 py-0.5 text-xs font-semibold text-[var(--to-primary)]">
                      {r.overall_score != null ? `${r.overall_score}/10` : 'Self-review'}
                    </span>
                    <Link to={`/mock-interviews/${r.id}/report`} className="text-xs font-semibold text-[var(--to-primary)] hover:underline">
                      View report
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </AppLayout>
  )
}
