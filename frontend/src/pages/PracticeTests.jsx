import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  Award,
  BarChart3,
  BookOpen,
  Building2,
  CheckCircle2,
  Clock,
  Compass,
  History,
  Layers,
  Play,
  Plus,
  Sparkles,
  Target,
  TrendingUp,
} from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import {
  getAssessmentOverview,
  getAssessmentRecommendations,
} from '../services/assessmentService.js'

const QUICK_MODES = [
  { id: 'skill', title: 'Practice a skill', desc: 'Target specific technical or core skills.', icon: Target },
  { id: 'role', title: 'Prepare for a role', desc: 'Balanced test mapped to role requirements.', icon: Layers },
  { id: 'skill_gap', title: 'Practice weak skills', desc: 'Focus on gaps from your latest analysis.', icon: Compass },
  { id: 'roadmap', title: 'Test roadmap topics', desc: 'Verify understanding of your learning plan.', icon: BookOpen },
  { id: 'company', title: 'Company preparation', desc: 'Skill-aligned prep for a target company.', icon: Building2 },
  { id: 'mixed', title: 'Mixed assessment', desc: 'Combine multiple skills and difficulties.', icon: Sparkles },
]

export default function PracticeTests() {
  const navigate = useNavigate()
  const [overview, setOverview] = useState(null)
  const [recs, setRecs] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    async function load() {
      try {
        const [ov, rc] = await Promise.all([
          getAssessmentOverview(),
          getAssessmentRecommendations(),
        ])
        if (!active) return
        setOverview(ov)
        setRecs(rc.recommendations || [])
      } catch (err) {
        if (!active) return
        setError(err?.response?.data?.detail || 'Unable to load practice tests overview.')
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => { active = false }
  }, [])

  return (
    <AppLayout title="Practice Tests">
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="font-display text-2xl font-bold text-[var(--to-text)]">Practice Tests</h1>
            <p className="mt-1 text-sm text-[var(--to-text-muted)]">
              Test your knowledge, identify weak areas and track your improvement.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to={ROUTES.PRACTICE_TESTS_HISTORY}
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-sm font-medium text-[var(--to-text)] hover:bg-[var(--to-surface-elevated)]"
            >
              <History className="h-4 w-4" aria-hidden="true" />
              History
            </Link>
            <Link
              to={ROUTES.PRACTICE_TESTS_ANALYTICS}
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-sm font-medium text-[var(--to-text)] hover:bg-[var(--to-surface-elevated)]"
            >
              <BarChart3 className="h-4 w-4" aria-hidden="true" />
              Analytics
            </Link>
            <Link
              to={ROUTES.PRACTICE_TESTS_CREATE}
              className="inline-flex items-center gap-2 rounded-xl bg-[var(--to-primary)] px-4 py-2 text-sm font-semibold text-white hover:opacity-95"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              Create practice test
            </Link>
          </div>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">
            {error}
          </div>
        )}

        {/* Summary Metrics */}
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {[
            { label: 'Tests completed', value: overview ? overview.completed_count : '—', icon: CheckCircle2 },
            { label: 'Average score', value: overview?.average_score != null ? `${overview.average_score}%` : '—', icon: TrendingUp },
            { label: 'Best score', value: overview?.best_score != null ? `${overview.best_score}%` : '—', icon: Award },
            { label: 'Questions answered', value: overview ? overview.questions_answered : '—', icon: Target },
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

        {/* In-progress assessments */}
        {overview?.in_progress?.length > 0 && (
          <section className="rounded-2xl border border-[var(--to-primary)]/30 bg-[var(--to-primary)]/5 p-5">
            <h2 className="text-base font-semibold text-[var(--to-text)]">Resume unfinished assessments</h2>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              {overview.in_progress.map((t) => (
                <div key={t.id} className="flex items-center justify-between gap-3 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
                  <div className="min-w-0">
                    <p className="truncate font-semibold text-[var(--to-text)]">{t.title}</p>
                    <p className="mt-0.5 flex items-center gap-2 text-xs text-[var(--to-text-muted)]">
                      <span>{t.total_questions} questions</span>
                      <span className="capitalize">· {t.difficulty}</span>
                      {t.is_timed && <span className="inline-flex items-center gap-1"><Clock className="h-3 w-3" />Timed</span>}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => navigate(`/practice-tests/${t.id}`)}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-[var(--to-primary)] px-3 py-1.5 text-xs font-semibold text-white hover:opacity-95"
                  >
                    <Play className="h-3.5 w-3.5" aria-hidden="true" />
                    Resume
                  </button>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Quick Start Modes */}
        <section>
          <h2 className="mb-3 text-base font-semibold text-[var(--to-text)]">Quick start modes</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {QUICK_MODES.map((m) => {
              const Icon = m.icon
              return (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => navigate(`${ROUTES.PRACTICE_TESTS_CREATE}?mode=${m.id}`)}
                  className="group flex flex-col items-start rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 text-left transition hover:border-[var(--to-primary)]/50 hover:shadow-sm"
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

        {/* Recommendations */}
        {recs.length > 0 && (
          <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
            <h2 className="text-base font-semibold text-[var(--to-text)]">Recommended next practice</h2>
            <ul className="mt-3 space-y-2.5">
              {recs.map((r, i) => (
                <li key={i} className="flex flex-col justify-between gap-2 rounded-xl border border-[var(--to-border)] p-3 sm:flex-row sm:items-center">
                  <span className="text-sm text-[var(--to-text)]">{r.message}</span>
                  <button
                    type="button"
                    onClick={() => {
                      const params = new URLSearchParams({ mode: r.recommended_mode })
                      if (r.skill) params.set('skill', r.skill)
                      if (r.analysis_id) params.set('analysis_id', r.analysis_id)
                      navigate(`${ROUTES.PRACTICE_TESTS_CREATE}?${params.toString()}`)
                    }}
                    className="shrink-0 rounded-lg border border-[var(--to-primary)]/40 px-3 py-1 text-xs font-semibold text-[var(--to-primary)] hover:bg-[var(--to-primary)]/10"
                  >
                    Start practice
                  </button>
                </li>
              ))}
            </ul>
          </section>
        )}

        {/* Recent Results or Honest Empty State */}
        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-[var(--to-text)]">Recent results</h2>
            {overview?.recent_results?.length > 0 && (
              <Link to={ROUTES.PRACTICE_TESTS_HISTORY} className="text-xs font-medium text-[var(--to-primary)] hover:underline">
                View all
              </Link>
            )}
          </div>
          {!loading && (!overview?.recent_results || overview.recent_results.length === 0) ? (
            <div className="mt-4 rounded-xl border border-dashed border-[var(--to-border)] p-8 text-center">
              <Award className="mx-auto h-9 w-9 text-[var(--to-text-muted)]" aria-hidden="true" />
              <h3 className="mt-3 font-semibold text-[var(--to-text)]">No completed assessments yet</h3>
              <p className="mt-1 text-sm text-[var(--to-text-muted)]">
                Create your first curated practice test to measure your current skill readiness and unlock performance analytics.
              </p>
              <Link
                to={ROUTES.PRACTICE_TESTS_CREATE}
                className="mt-4 inline-flex items-center gap-2 rounded-xl bg-[var(--to-primary)] px-4 py-2 text-sm font-semibold text-white hover:opacity-95"
              >
                <Plus className="h-4 w-4" aria-hidden="true" />
                Create your first test
              </Link>
            </div>
          ) : (
            <div className="mt-3 divide-y divide-[var(--to-border)]">
              {(overview?.recent_results || []).map((r) => (
                <div key={r.id} className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <p className="font-medium text-[var(--to-text)]">{r.title}</p>
                    <p className="text-xs text-[var(--to-text-muted)]">
                      {r.total_questions} questions · <span className="capitalize">{r.difficulty}</span> ·{' '}
                      {new Date(r.submitted_at || r.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="rounded-full bg-[var(--to-primary)]/10 px-2.5 py-0.5 text-sm font-semibold text-[var(--to-primary)]">
                      {r.score != null ? `${r.score}%` : '—'}
                    </span>
                    <Link
                      to={`/practice-tests/${r.id}/results`}
                      className="text-xs font-semibold text-[var(--to-primary)] hover:underline"
                    >
                      Review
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
