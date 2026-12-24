import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  Bar,
  BarChart,
  Cell,
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Loader2,
  Printer,
  RefreshCw,
} from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import {
  getInterviewReport,
  retryInterviewEvaluation,
} from '../services/interviewService.js'

function performanceBand(scoreOutOf10) {
  if (scoreOutOf10 == null) return { label: 'Self-Review', cls: 'bg-gray-200 text-gray-700 dark:bg-white/10 dark:text-gray-300' }
  const pct = scoreOutOf10 * 10
  if (pct >= 85) return { label: 'Strong performance', cls: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300' }
  if (pct >= 70) return { label: 'Good performance', cls: 'bg-teal-100 text-teal-700 dark:bg-teal-500/20 dark:text-teal-300' }
  if (pct >= 50) return { label: 'Developing', cls: 'bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-300' }
  return { label: 'Needs practice', cls: 'bg-red-100 text-red-700 dark:bg-red-500/20 dark:text-red-300' }
}

export default function InterviewReport() {
  const { id } = useParams()
  const [report, setReport] = useState(null)
  const [retrying, setRetrying] = useState(false)
  const [retryNote, setRetryNote] = useState('')
  const [error, setError] = useState('')

  const loadReport = useCallback(() => {
    getInterviewReport(id)
      .then((d) => setReport(d))
      .catch((err) => setError(err?.response?.data?.detail || 'Could not load report.'))
  }, [id])

  useEffect(() => {
    loadReport()
  }, [loadReport])

  async function handleRetryEval() {
    setRetrying(true)
    setRetryNote('')
    try {
      const res = await retryInterviewEvaluation(id)
      setRetryNote(`Retried ${res.retried} answer(s); ${res.updated} evaluated successfully.`)
      loadReport()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not retry evaluation.')
    } finally {
      setRetrying(false)
    }
  }

  if (error && !report) {
    return (
      <AppLayout title="Interview Report">
        <div role="alert" className="mx-auto max-w-xl rounded-xl border border-red-300 bg-red-50 p-6 text-sm text-red-700">{error}</div>
      </AppLayout>
    )
  }

  if (!report) {
    return (
      <AppLayout title="Interview Report">
        <div className="flex items-center justify-center py-20 text-sm text-[var(--to-text-muted)]">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
          Loading report...
        </div>
      </AppLayout>
    )
  }

  const band = performanceBand(report.overall_score)
  const radarData = Object.entries(report.dimension_scores || {}).map(([name, value]) => ({
    dimension: name.replaceAll('_', ' '),
    score: Math.round(value * 10),
  }))
  const questionChartData = (report.turns || [])
    .filter((t) => !t.is_follow_up && t.answer_score != null)
    .map((t) => ({
      label: `Q${t.question_number}`,
      score: Math.round(t.answer_score * 10),
      color: t.answer_score >= 7 ? '#10b981' : (t.answer_score >= 5 ? '#f59e0b' : '#ef4444'),
    }))
  const skillChartData = (report.skill_scores || []).map((s) => ({
    skill: s.skill_name,
    score: Math.round(s.score * 10),
  }))
  const hasRetryable = (report.turns || []).some(
    (t) => !t.is_skipped && t.user_answer && (t.evaluation_status === 'unavailable' || t.evaluation_status === 'pending' || t.evaluation_status === 'failed')
  )

  return (
    <AppLayout title="Interview Report">
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3 print:hidden">
          <div>
            <Link to={ROUTES.MOCK_INTERVIEWS} className="inline-flex items-center gap-1.5 text-xs text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Mock Interviews
            </Link>
            <div className="mt-1 flex flex-wrap items-center gap-2.5">
              <h1 className="font-display text-2xl font-bold text-[var(--to-text)]">{report.title}</h1>
              <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${band.cls}`}>{band.label}</span>
            </div>
            <p className="text-xs text-[var(--to-text-muted)] capitalize">
              {report.interview_type} · {report.difficulty} · {report.interaction_mode} · Rubric: {report.rubric_version}
              {report.is_partial_report && ' · Partial evaluation'}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {hasRetryable && (
              <button
                type="button"
                disabled={retrying}
                onClick={handleRetryEval}
                className="inline-flex items-center gap-1.5 rounded-xl bg-amber-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-amber-700 disabled:opacity-60"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${retrying ? 'animate-spin' : ''}`} aria-hidden="true" />
                {retrying ? 'Evaluating...' : 'Retry failed evaluations'}
              </button>
            )}
            <button type="button" onClick={() => window.print()} className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-xs font-semibold text-[var(--to-text)]">
              <Printer className="h-4 w-4" aria-hidden="true" />
              Print / Export PDF
            </button>
            <Link to={ROUTES.PRACTICE_TESTS} className="rounded-xl bg-[var(--to-primary)] px-4 py-2 text-xs font-semibold text-white">
              Practice MCQs
            </Link>
          </div>
        </div>

        {retryNote && (
          <div className="rounded-xl border border-emerald-300 bg-emerald-50 p-3 text-xs text-emerald-800 dark:border-emerald-500/40 dark:bg-emerald-500/10 dark:text-emerald-300">
            {retryNote}
          </div>
        )}

        {/* KPI Cards */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
            <p className="text-xs text-[var(--to-text-muted)]">Overall evaluated score</p>
            <p className="mt-1 font-display text-3xl font-bold text-[var(--to-primary)]">
              {report.overall_score != null ? `${Math.round(report.overall_score * 10)}%` : 'Self-review'}
            </p>
            <p className="mt-0.5 text-[11px] text-[var(--to-text-muted)]">
              {report.overall_score != null ? `${report.overall_score} / 10` : 'No AI score generated'}
            </p>
          </div>
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
            <p className="text-xs text-[var(--to-text-muted)]">Evaluation coverage</p>
            <p className="mt-1 font-display text-3xl font-bold text-[var(--to-text)]">
              {report.evaluation_coverage_pct != null ? `${report.evaluation_coverage_pct}%` : '0%'}
            </p>
            <p className="mt-0.5 text-[11px] text-[var(--to-text-muted)]">
              {report.evaluated_count} evaluated · {report.unevaluated_count} unevaluated
            </p>
          </div>
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
            <p className="text-xs text-[var(--to-text-muted)]">Primary questions</p>
            <p className="mt-1 font-display text-3xl font-bold text-[var(--to-text)]">{report.actual_question_count}</p>
            <p className="mt-0.5 text-[11px] text-[var(--to-text-muted)]">{report.follow_up_count} follow-up(s)</p>
          </div>
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
            <p className="text-xs text-[var(--to-text-muted)]">Practice duration</p>
            <p className="mt-1 font-display text-3xl font-bold text-[var(--to-text)]">
              {report.time_spent_seconds != null ? `${Math.max(1, Math.round(report.time_spent_seconds / 60))}m` : '—'}
            </p>
          </div>
        </div>

        {/* Interactive Charts */}
        {(radarData.length >= 3 || questionChartData.length > 0 || skillChartData.length > 0) && (
          <div className="grid gap-5 lg:grid-cols-2">
            {radarData.length >= 3 && (
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Performance dimensions (%)</h2>
                <div className="mt-2 h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <RadarChart data={radarData}>
                      <PolarGrid />
                      <PolarAngleAxis dataKey="dimension" tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Radar name="Score %" dataKey="score" stroke="#6366f1" fill="#6366f1" fillOpacity={0.35} />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
            {questionChartData.length > 0 && (
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Question-wise score (%)</h2>
                <div className="mt-2 h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={questionChartData}>
                      <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="score" radius={[6, 6, 0, 0]}>
                        {questionChartData.map((entry) => (
                          <Cell key={entry.label} fill={entry.color} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
            {skillChartData.length > 0 && (
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 lg:col-span-2">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Skill-level interview performance (%)</h2>
                <div className="mt-2 h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={skillChartData} layout="vertical">
                      <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <YAxis type="category" dataKey="skill" width={140} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="score" fill="#14b8a6" radius={[0, 6, 6, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Strengths & Improvements */}
        {(report.feedback?.strengths?.length > 0 || report.feedback?.improvements?.length > 0) && (
          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-2xl border border-emerald-200 bg-emerald-50/50 p-5 dark:border-emerald-500/30 dark:bg-emerald-500/10">
              <h2 className="inline-flex items-center gap-1.5 text-sm font-semibold text-emerald-800 dark:text-emerald-200">
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                Top strengths
              </h2>
              <ul className="mt-2 space-y-1 text-xs text-[var(--to-text)] list-disc pl-4">
                {(report.feedback?.strengths || []).map((s, i) => <li key={i}>{s}</li>)}
              </ul>
            </div>
            <div className="rounded-2xl border border-amber-200 bg-amber-50/50 p-5 dark:border-amber-500/30 dark:bg-amber-500/10">
              <h2 className="inline-flex items-center gap-1.5 text-sm font-semibold text-amber-800 dark:text-amber-200">
                <AlertTriangle className="h-4 w-4" aria-hidden="true" />
                Areas for improvement
              </h2>
              <ul className="mt-2 space-y-1 text-xs text-[var(--to-text)] list-disc pl-4">
                {(report.feedback?.improvements || []).map((s, i) => <li key={i}>{s}</li>)}
              </ul>
            </div>
          </div>
        )}

        {/* Detailed Question-wise Review */}
        <section className="space-y-3 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
          <h2 className="text-base font-semibold text-[var(--to-text)]">Question-wise transcript & detailed evaluation</h2>
          {(report.turns || []).map((t) => {
            const ev = t.evaluation || {}
            return (
              <div key={t.id} className="rounded-xl border border-[var(--to-border)] p-4 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="font-semibold text-[var(--to-primary)]">
                    {t.is_follow_up ? 'Follow-up' : `Question ${t.question_number}`} · <span className="capitalize">{t.difficulty}</span>
                  </span>
                  <span className="rounded-full bg-[var(--to-surface-elevated)] px-2.5 py-0.5 font-semibold text-[var(--to-text)]">
                    {t.answer_score != null ? `${Math.round(t.answer_score * 10)}% (${t.answer_score}/10)` : t.evaluation_status.replace('_', ' ')}
                  </span>
                </div>
                <p className="text-sm font-semibold text-[var(--to-text)]">{t.question_text}</p>
                <p className="rounded-lg bg-[var(--to-bg)] p-3 text-xs text-[var(--to-text)]">
                  <strong>Your answer:</strong> {t.is_skipped ? 'Skipped' : (t.user_answer || 'No answer submitted.')}
                </p>
                {ev.dimensions?.length > 0 && (
                  <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3 text-xs">
                    {ev.dimensions.map((d) => (
                      <div key={d.name} className="rounded-lg border border-[var(--to-border)] p-2">
                        <div className="flex justify-between font-semibold text-[var(--to-text)]">
                          <span className="capitalize">{d.name.replaceAll('_', ' ')}</span>
                          <span className="text-[var(--to-primary)]">{d.score}/10</span>
                        </div>
                        <p className="mt-0.5 text-[11px] text-[var(--to-text-muted)]">{d.justification}</p>
                      </div>
                    ))}
                  </div>
                )}
                {ev.correct_concepts?.length > 0 && (
                  <p className="text-xs text-emerald-700 dark:text-emerald-300">
                    <strong>Correct concepts:</strong> {ev.correct_concepts.join(' · ')}
                  </p>
                )}
                {ev.missing_concepts?.length > 0 && (
                  <p className="text-xs text-amber-700 dark:text-amber-300">
                    <strong>Missing concepts:</strong> {ev.missing_concepts.join(' · ')}
                  </p>
                )}
                {ev.misconceptions?.length > 0 && (
                  <p className="text-xs text-red-700 dark:text-red-300">
                    <strong>Misconceptions:</strong> {ev.misconceptions.join(' · ')}
                  </p>
                )}
                {ev.suggested_improved_answer && (
                  <p className="rounded-lg bg-[var(--to-primary)]/5 p-3 text-xs text-[var(--to-text)]">
                    <strong>Suggested improved answer:</strong> {ev.suggested_improved_answer}
                  </p>
                )}
                {t.reference_answer && (
                  <p className="rounded-lg border border-[var(--to-border)] p-3 text-xs text-[var(--to-text-muted)]">
                    <strong>Reference guidance:</strong> {t.reference_answer}
                  </p>
                )}
              </div>
            )
          })}
        </section>
      </div>
    </AppLayout>
  )
}
