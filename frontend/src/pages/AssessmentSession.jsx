import { useCallback, useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Check, Clock, Flag, Loader2, Send, Trash2 } from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import {
  abandonAssessment,
  getAssessmentSession,
  saveAssessmentResponse,
  submitAssessment,
  toggleQuestionReview,
} from '../services/assessmentService.js'

function formatTime(totalSeconds) {
  if (totalSeconds == null) return null
  const s = Math.max(0, totalSeconds)
  const mins = Math.floor(s / 60)
  const secs = s % 60
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
}

export default function AssessmentSession() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [session, setSession] = useState(null)
  const [currentIndex, setCurrentIndex] = useState(0)
  const [remaining, setRemaining] = useState(null)
  const [saveState, setSaveState] = useState('idle') // idle | saving | saved | error
  const [showSubmitModal, setShowSubmitModal] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const loadSession = useCallback(async () => {
    try {
      const data = await getAssessmentSession(id)
      if (data.status === 'submitted' || data.status === 'expired') {
        navigate(`/practice-tests/${id}/results`, { replace: true })
        return
      }
      setSession(data)
      if (data.is_timed && data.remaining_seconds != null) {
        setRemaining(data.remaining_seconds)
      }
    } catch (err) {
      setError(err?.response?.data?.detail || 'Unable to load assessment session.')
    }
  }, [id, navigate])

  useEffect(() => {
    loadSession()
  }, [loadSession])

  const handleSubmitFinal = useCallback(async () => {
    if (submitting) return
    setSubmitting(true)
    try {
      await submitAssessment(id)
      navigate(`/practice-tests/${id}/results`, { replace: true })
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to submit assessment.')
      setSubmitting(false)
    }
  }, [id, navigate, submitting])

  useEffect(() => {
    if (!session?.is_timed || remaining == null) return
    if (remaining <= 0) {
      handleSubmitFinal()
      return
    }
    const timer = setInterval(() => {
      setRemaining((prev) => (prev != null ? Math.max(0, prev - 1) : null))
    }, 1000)
    return () => clearInterval(timer)
  }, [session?.is_timed, remaining, handleSubmitFinal])

  if (error && !session) {
    return (
      <AppLayout title="Assessment Session">
        <div role="alert" className="mx-auto max-w-xl rounded-xl border border-red-300 bg-red-50 p-6 text-sm text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">
          {error}
        </div>
      </AppLayout>
    )
  }

  if (!session) {
    return (
      <AppLayout title="Assessment Session">
        <div className="flex items-center justify-center py-20 text-sm text-[var(--to-text-muted)]">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
          Loading assessment...
        </div>
      </AppLayout>
    )
  }

  const questions = session.questions || []
  const currentQ = questions[currentIndex]
  const answeredCount = questions.filter((q) => q.selected_option_id && q.answer_status !== 'cleared').length
  const markedCount = questions.filter((q) => q.marked_for_review).length
  const unansweredCount = questions.length - answeredCount
  const urgent = remaining != null && remaining <= 60

  async function selectOption(optId) {
    setSaveState('saving')
    setError('')
    try {
      const res = await saveAssessmentResponse(id, currentQ.id, { selected_option_id: optId })
      setSession((prev) => ({
        ...prev,
        questions: prev.questions.map((q) =>
          q.id === currentQ.id
            ? { ...q, selected_option_id: res.selected_option_id, answer_status: res.answer_status, last_saved_at: res.last_saved_at }
            : q
        ),
      }))
      setSaveState('saved')
    } catch (err) {
      setSaveState('error')
      setError(err?.response?.data?.detail || 'Unable to save answer. Please retry.')
    }
  }

  async function clearResponse() {
    setSaveState('saving')
    try {
      const res = await saveAssessmentResponse(id, currentQ.id, { clear: true })
      setSession((prev) => ({
        ...prev,
        questions: prev.questions.map((q) =>
          q.id === currentQ.id
            ? { ...q, selected_option_id: null, answer_status: res.answer_status }
            : q
        ),
      }))
      setSaveState('saved')
    } catch {
      setSaveState('error')
    }
  }

  async function toggleMark() {
    const nextVal = !currentQ.marked_for_review
    try {
      await toggleQuestionReview(id, currentQ.id, nextVal)
      setSession((prev) => ({
        ...prev,
        questions: prev.questions.map((q) =>
          q.id === currentQ.id ? { ...q, marked_for_review: nextVal } : q
        ),
      }))
    } catch {
      setError('Could not update review flag.')
    }
  }

  async function handleAbandon() {
    if (!window.confirm('Abandon this assessment? Abandoned attempts are not scored or recorded as skill evidence.')) return
    await abandonAssessment(id)
    navigate('/practice-tests', { replace: true })
  }

  return (
    <AppLayout title={session.title}>
      <div className="mx-auto max-w-6xl space-y-5">
        {/* Session header */}
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] px-5 py-3.5">
          <div>
            <h1 className="font-display text-lg font-bold text-[var(--to-text)]">{session.title}</h1>
            <p className="text-xs text-[var(--to-text-muted)]">
              Question {currentIndex + 1} of {questions.length} ·{' '}
              {saveState === 'saving' && 'Saving...'}
              {saveState === 'saved' && 'Saved'}
              {saveState === 'error' && 'Unable to save — retry'}
              {saveState === 'idle' && 'Autosave active'}
            </p>
          </div>
          <div className="flex items-center gap-3">
            {session.is_timed && (
              <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-semibold ${urgent ? 'bg-red-100 text-red-700 dark:bg-red-500/20 dark:text-red-300' : 'bg-[var(--to-primary)]/10 text-[var(--to-primary)]'}`}>
                <Clock className="h-4 w-4" aria-hidden="true" />
                {formatTime(remaining)}
              </span>
            )}
            <button
              type="button"
              onClick={() => setShowSubmitModal(true)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--to-primary)] px-4 py-2 text-sm font-semibold text-white hover:opacity-95"
            >
              <Send className="h-4 w-4" aria-hidden="true" />
              Submit test
            </button>
          </div>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-red-300 bg-red-50 p-3 text-xs text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">
            {error}
          </div>
        )}

        <div className="grid gap-5 lg:grid-cols-[1fr_280px]">
          {/* Question Workspace */}
          {currentQ && (
            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6 space-y-5">
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="rounded-full bg-[var(--to-primary)]/10 px-2.5 py-0.5 font-semibold text-[var(--to-primary)]">
                  {currentQ.skill_name}
                </span>
                {currentQ.topic && (
                  <span className="rounded-full border border-[var(--to-border)] px-2.5 py-0.5 text-[var(--to-text-muted)]">
                    {currentQ.topic}
                  </span>
                )}
                <span className="rounded-full border border-[var(--to-border)] px-2.5 py-0.5 capitalize text-[var(--to-text-muted)]">
                  {currentQ.difficulty}
                </span>
              </div>

              <h2 className="text-base font-semibold leading-relaxed text-[var(--to-text)]">
                {currentQ.question_number}. {currentQ.question_text}
              </h2>

              <div role="radiogroup" aria-label={`Question ${currentQ.question_number} options`} className="space-y-2.5">
                {currentQ.options.map((opt) => {
                  const selected = currentQ.selected_option_id === opt.id
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      role="radio"
                      aria-checked={selected}
                      onClick={() => selectOption(opt.id)}
                      className={`flex w-full items-start gap-3 rounded-xl border p-3.5 text-left text-sm transition ${
                        selected
                          ? 'border-[var(--to-primary)] bg-[var(--to-primary)]/10 text-[var(--to-text)]'
                          : 'border-[var(--to-border)] bg-[var(--to-bg)] text-[var(--to-text)] hover:border-[var(--to-primary)]/40'
                      }`}
                    >
                      <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-xs font-semibold uppercase ${selected ? 'border-[var(--to-primary)] bg-[var(--to-primary)] text-white' : 'border-[var(--to-border)] text-[var(--to-text-muted)]'}`}>
                        {selected ? <Check className="h-3.5 w-3.5" aria-hidden="true" /> : opt.id}
                      </span>
                      <span className="pt-0.5">{opt.text}</span>
                    </button>
                  )
                })}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--to-border)] pt-4">
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={toggleMark}
                    className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium ${currentQ.marked_for_review ? 'border-amber-400 bg-amber-50 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300' : 'border-[var(--to-border)] text-[var(--to-text-muted)]'}`}
                  >
                    <Flag className="h-3.5 w-3.5" aria-hidden="true" />
                    {currentQ.marked_for_review ? 'Marked for review' : 'Mark for review'}
                  </button>
                  <button
                    type="button"
                    onClick={clearResponse}
                    disabled={!currentQ.selected_option_id}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--to-border)] px-3 py-1.5 text-xs font-medium text-[var(--to-text-muted)] disabled:opacity-40"
                  >
                    <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                    Clear
                  </button>
                </div>

                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={currentIndex === 0}
                    onClick={() => setCurrentIndex((i) => Math.max(0, i - 1))}
                    className="rounded-lg border border-[var(--to-border)] px-3.5 py-1.5 text-xs font-semibold text-[var(--to-text)] disabled:opacity-40"
                  >
                    Previous
                  </button>
                  <button
                    type="button"
                    disabled={currentIndex === questions.length - 1}
                    onClick={() => setCurrentIndex((i) => Math.min(questions.length - 1, i + 1))}
                    className="rounded-lg bg-[var(--to-primary)] px-4 py-1.5 text-xs font-semibold text-white disabled:opacity-40"
                  >
                    Next
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Question Navigator */}
          <aside className="h-fit space-y-4 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4">
            <h2 className="text-sm font-semibold text-[var(--to-text)]">Question Navigator</h2>
            <div className="grid grid-cols-5 gap-2">
              {questions.map((q, idx) => {
                const isAns = Boolean(q.selected_option_id && q.answer_status !== 'cleared')
                const isCurr = idx === currentIndex
                let cls = 'border-[var(--to-border)] text-[var(--to-text-muted)]'
                if (isAns && q.marked_for_review) cls = 'border-amber-500 bg-amber-500 text-white'
                else if (q.marked_for_review) cls = 'border-amber-400 bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-300'
                else if (isAns) cls = 'border-emerald-500 bg-emerald-500 text-white'
                if (isCurr) cls += ' ring-2 ring-[var(--to-primary)] ring-offset-1'
                return (
                  <button
                    key={q.id}
                    type="button"
                    onClick={() => setCurrentIndex(idx)}
                    aria-label={`Go to question ${q.question_number}`}
                    className={`flex h-9 w-full items-center justify-center rounded-lg border text-xs font-semibold transition ${cls}`}
                  >
                    {q.question_number}
                  </button>
                )
              })}
            </div>
            <div className="space-y-1 border-t border-[var(--to-border)] pt-3 text-xs text-[var(--to-text-muted)]">
              <p>Answered: <strong className="text-[var(--to-text)]">{answeredCount}</strong></p>
              <p>Unanswered: <strong className="text-[var(--to-text)]">{unansweredCount}</strong></p>
              <p>Marked for review: <strong className="text-[var(--to-text)]">{markedCount}</strong></p>
            </div>
            <button
              type="button"
              onClick={handleAbandon}
              className="w-full rounded-lg border border-red-300 py-1.5 text-xs font-medium text-red-600 hover:bg-red-50 dark:border-red-500/40 dark:text-red-400 dark:hover:bg-red-500/10"
            >
              Abandon attempt
            </button>
          </aside>
        </div>

        {/* Submit Confirmation Modal */}
        {showSubmitModal && (
          <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
            <div className="w-full max-w-md rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6 space-y-4">
              <h2 className="font-display text-lg font-bold text-[var(--to-text)]">Submit assessment?</h2>
              <div className="grid grid-cols-3 gap-2 text-center text-xs">
                <div className="rounded-lg bg-emerald-50 p-2.5 dark:bg-emerald-500/10">
                  <p className="font-bold text-emerald-700 dark:text-emerald-300">{answeredCount}</p>
                  <p className="text-[var(--to-text-muted)]">Answered</p>
                </div>
                <div className="rounded-lg bg-gray-100 p-2.5 dark:bg-white/5">
                  <p className="font-bold text-[var(--to-text)]">{unansweredCount}</p>
                  <p className="text-[var(--to-text-muted)]">Unanswered</p>
                </div>
                <div className="rounded-lg bg-amber-50 p-2.5 dark:bg-amber-500/10">
                  <p className="font-bold text-amber-700 dark:text-amber-300">{markedCount}</p>
                  <p className="text-[var(--to-text-muted)]">Marked</p>
                </div>
              </div>
              <p className="text-xs text-[var(--to-text-muted)]">
                Once submitted, answers cannot be changed and full explanations will be revealed.
              </p>
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowSubmitModal(false)}
                  className="rounded-xl border border-[var(--to-border)] px-4 py-2 text-sm font-medium text-[var(--to-text)]"
                >
                  Continue test
                </button>
                <button
                  type="button"
                  disabled={submitting}
                  onClick={handleSubmitFinal}
                  className="rounded-xl bg-[var(--to-primary)] px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
                >
                  {submitting ? 'Submitting...' : 'Submit assessment'}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  )
}
