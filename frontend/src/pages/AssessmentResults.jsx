import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  ArrowLeft,
  CheckCircle2,
  Flag,
  HelpCircle,
  Loader2,
  RotateCcw,
  XCircle,
} from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import {
  getAssessmentResults,
  getAssessmentReview,
  reportAssessmentQuestion,
  retryIncorrectQuestions,
} from '../services/assessmentService.js'

const FILTERS = ['all', 'correct', 'incorrect', 'unanswered', 'marked']

export default function AssessmentResults() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [results, setResults] = useState(null)
  const [review, setReview] = useState(null)
  const [filter, setFilter] = useState('all')
  const [loading, setLoading] = useState(true)
  const [retrying, setRetrying] = useState(false)
  const [reportedIds, setReportedIds] = useState(new Set())
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    async function load() {
      try {
        const [res, rev] = await Promise.all([
          getAssessmentResults(id),
          getAssessmentReview(id),
        ])
        if (!active) return
        setResults(res)
        setReview(rev)
      } catch (err) {
        if (!active) return
        setError(err?.response?.data?.detail || 'Unable to load assessment results.')
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => { active = false }
  }, [id])

  async function handleRetryIncorrect() {
    setRetrying(true)
    try {
      const next = await retryIncorrectQuestions(id)
      navigate(`/practice-tests/${next.id}`)
    } catch (err) {
      setError(err?.response?.data?.detail || 'No missed questions to retry.')
      setRetrying(false)
    }
  }

  async function handleReport(qid) {
    try {
      await reportAssessmentQuestion(id, qid, { reason: 'ambiguous_wording' })
      setReportedIds((prev) => new Set(prev).add(qid))
    } catch {
      setError('Could not submit report.')
    }
  }

  if (loading) {
    return (
      <AppLayout title="Assessment Results">
        <div className="flex items-center justify-center py-20 text-sm text-[var(--to-text-muted)]">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
          Loading results...
        </div>
      </AppLayout>
    )
  }

  if (!results) {
    return (
      <AppLayout title="Assessment Results">
        <div role="alert" className="mx-auto max-w-xl rounded-xl border border-red-300 bg-red-50 p-6 text-sm text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">
          {error || 'Results unavailable.'}
        </div>
      </AppLayout>
    )
  }

  const donutData = [
    { name: 'Correct', value: results.correct_answers || 0, color: '#10b981' },
    { name: 'Incorrect', value: results.incorrect_answers || 0, color: '#ef4444' },
    { name: 'Unanswered', value: results.unanswered_questions || 0, color: '#94a3b8' },
  ].filter((d) => d.value > 0)

  const filteredQuestions = (review?.questions || []).filter((q) => {
    if (filter === 'correct') return q.is_correct === true
    if (filter === 'incorrect') return q.is_correct === false
    if (filter === 'unanswered') return q.is_correct == null
    if (filter === 'marked') return q.marked_for_review
    return true
  })

  return (
    <AppLayout title="Assessment Results">
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <Link to={ROUTES.PRACTICE_TESTS} className="inline-flex items-center gap-1.5 text-xs text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Practice Tests
            </Link>
            <h1 className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">{results.title}</h1>
            <p className="text-xs text-[var(--to-text-muted)] capitalize">
              Status: {results.status} · Difficulty: {results.difficulty} · Policy: {results.scoring_policy}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {(results.incorrect_answers > 0 || results.unanswered_questions > 0) && (
              <button
                type="button"
                disabled={retrying}
                onClick={handleRetryIncorrect}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--to-primary)] px-4 py-2 text-sm font-semibold text-white hover:opacity-95 disabled:opacity-60"
              >
                <RotateCcw className="h-4 w-4" aria-hidden="true" />
                {retrying ? 'Creating...' : 'Retry incorrect questions'}
              </button>
            )}
            <Link
              to={`${ROUTES.MOCK_INTERVIEWS_CREATE}?mode=assessment&assessment_id=${encodeURIComponent(id)}`}
              className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-sm font-medium text-[var(--to-text)] hover:bg-[var(--to-surface-elevated)]"
            >
              Explain weak concepts in interview
            </Link>
            <Link
              to={ROUTES.SKILL_GAP}
              className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-sm font-medium text-[var(--to-text)] hover:bg-[var(--to-surface-elevated)]"
            >
              Review skill gaps
            </Link>
          </div>
        </div>

        {/* Summary KPI Grid */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
            <p className="text-xs font-medium text-[var(--to-text-muted)]">Overall score</p>
            <p className="mt-1 font-display text-3xl font-bold text-[var(--to-primary)]">{results.score}%</p>
            <p className="mt-1 text-xs text-[var(--to-text-muted)]">
              {results.earned_marks} / {results.max_marks} marks
            </p>
          </div>
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
            <p className="text-xs font-medium text-[var(--to-text-muted)]">Attempt rate</p>
            <p className="mt-1 font-display text-3xl font-bold text-[var(--to-text)]">{results.attempt_rate}%</p>
            <p className="mt-1 text-xs text-[var(--to-text-muted)]">
              {results.attempted_questions} / {results.total_questions} attempted
            </p>
          </div>
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
            <p className="text-xs font-medium text-[var(--to-text-muted)]">Attempted accuracy</p>
            <p className="mt-1 font-display text-3xl font-bold text-[var(--to-text)]">
              {results.attempt_accuracy != null ? `${results.attempt_accuracy}%` : 'N/A'}
            </p>
            <p className="mt-1 text-xs text-[var(--to-text-muted)]">
              {results.correct_answers} correct · {results.incorrect_answers} incorrect
            </p>
          </div>
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
            <p className="text-xs font-medium text-[var(--to-text-muted)]">Time taken</p>
            <p className="mt-1 font-display text-3xl font-bold text-[var(--to-text)]">
              {results.time_spent_seconds != null ? `${Math.max(1, Math.round(results.time_spent_seconds / 60))}m` : '—'}
            </p>
            <p className="mt-1 text-xs text-[var(--to-text-muted)]">
              {results.counts_for_evidence ? 'Eligible for evidence review' : 'Revision practice only'}
            </p>
          </div>
        </div>

        {/* Charts */}
        <div className="grid gap-5 lg:grid-cols-2">
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
            <h2 className="text-sm font-semibold text-[var(--to-text)]">Outcome breakdown</h2>
            <div className="mt-3 h-56">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={donutData} dataKey="value" nameKey="name" innerRadius={55} outerRadius={80} paddingAngle={3}>
                    {donutData.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
            <h2 className="text-sm font-semibold text-[var(--to-text)]">Per-skill score (%)</h2>
            <div className="mt-3 h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={results.per_skill_performance || []}>
                  <XAxis dataKey="skill_name" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="score_percentage" fill="#6366f1" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Review Answers */}
        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-base font-semibold text-[var(--to-text)]">Answer review & explanations</h2>
            <div className="flex flex-wrap gap-1.5">
              {FILTERS.map((f) => (
                <button
                  key={f}
                  type="button"
                  onClick={() => setFilter(f)}
                  className={`rounded-full border px-3 py-1 text-xs font-medium capitalize ${
                    filter === f
                      ? 'border-[var(--to-primary)] bg-[var(--to-primary)] text-white'
                      : 'border-[var(--to-border)] text-[var(--to-text-muted)]'
                  }`}
                >
                  {f}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-4">
            {filteredQuestions.map((q) => (
              <div key={q.id} className="rounded-xl border border-[var(--to-border)] p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <span className="inline-flex items-center gap-1.5 font-semibold">
                    {q.is_correct === true && <span className="inline-flex items-center gap-1 text-emerald-600"><CheckCircle2 className="h-4 w-4" />Correct</span>}
                    {q.is_correct === false && <span className="inline-flex items-center gap-1 text-red-600"><XCircle className="h-4 w-4" />Incorrect</span>}
                    {q.is_correct == null && <span className="inline-flex items-center gap-1 text-[var(--to-text-muted)]"><HelpCircle className="h-4 w-4" />Unanswered</span>}
                  </span>
                  <div className="flex items-center gap-2 text-[var(--to-text-muted)]">
                    <span>{q.skill_name}</span>
                    <span>·</span>
                    <span className="capitalize">{q.difficulty}</span>
                    <button
                      type="button"
                      disabled={reportedIds.has(q.id)}
                      onClick={() => handleReport(q.id)}
                      className="inline-flex items-center gap-1 rounded border border-[var(--to-border)] px-2 py-0.5 text-[11px] hover:text-[var(--to-text)] disabled:opacity-50"
                    >
                      <Flag className="h-3 w-3" aria-hidden="true" />
                      {reportedIds.has(q.id) ? 'Reported' : 'Report'}
                    </button>
                  </div>
                </div>

                <p className="text-sm font-semibold text-[var(--to-text)]">
                  {q.question_number}. {q.question_text}
                </p>

                <div className="grid gap-1.5 sm:grid-cols-2">
                  {q.options.map((opt) => {
                    const isCorrectOpt = opt.id === q.correct_option_id
                    const isSelectedOpt = opt.id === q.selected_option_id
                    let cls = 'border-[var(--to-border)] text-[var(--to-text-muted)]'
                    if (isCorrectOpt) cls = 'border-emerald-400 bg-emerald-50 text-emerald-800 dark:bg-emerald-500/15 dark:text-emerald-200'
                    else if (isSelectedOpt && !isCorrectOpt) cls = 'border-red-400 bg-red-50 text-red-800 dark:bg-red-500/15 dark:text-red-200'
                    return (
                      <div key={opt.id} className={`rounded-lg border px-3 py-2 text-xs ${cls}`}>
                        <strong className="uppercase mr-1.5">{opt.id}.</strong>
                        {opt.text}
                      </div>
                    )
                  })}
                </div>

                {q.explanation && (
                  <p className="rounded-lg bg-[var(--to-surface-elevated)]/70 p-3 text-xs text-[var(--to-text)]">
                    <strong>Explanation:</strong> {q.explanation}
                  </p>
                )}
              </div>
            ))}
          </div>
        </section>
      </div>
    </AppLayout>
  )
}
