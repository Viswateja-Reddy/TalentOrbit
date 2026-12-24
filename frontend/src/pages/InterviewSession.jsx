import { useCallback, useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  Clock,
  Loader2,
  Mic,
  MicOff,
  Pause,
  Play,
  Send,
  SkipForward,
  Volume2,
  VolumeX,
} from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { useSpeechRecognition } from '../hooks/useSpeechRecognition.js'
import { useSpeechSynthesis } from '../hooks/useSpeechSynthesis.js'
import {
  finishInterview,
  getInterviewSession,
  pauseInterview,
  resumeInterview,
  saveInterviewDraft,
  skipInterviewTurn,
  submitInterviewAnswer,
} from '../services/interviewService.js'

function fmtTime(s) {
  if (s == null) return null
  const t = Math.max(0, s)
  return `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}`
}

export default function InterviewSession() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [session, setSession] = useState(null)
  const [draft, setDraft] = useState('')
  const [inputMode, setInputMode] = useState('text')
  const [remaining, setRemaining] = useState(null)
  const [busy, setBusy] = useState(false)
  const [practiceFb, setPracticeFb] = useState(null)
  const [saveNote, setSaveNote] = useState('')
  const [error, setError] = useState('')

  const tts = useSpeechSynthesis()
  const stt = useSpeechRecognition({
    lang: 'en-IN',
    onFinalTranscript: (chunk) => {
      setDraft((prev) => `${prev ? `${prev} ` : ''}${chunk}`)
      setInputMode('voice')
    },
  })

  const loadSession = useCallback(async () => {
    try {
      const data = await getInterviewSession(id)
      if (data.status === 'completed' || data.status === 'expired') {
        navigate(`/mock-interviews/${id}/report`, { replace: true })
        return
      }
      setSession(data)
      if (data.is_timed && data.remaining_seconds != null) {
        setRemaining(data.remaining_seconds)
      }
      const nextTurn = (data.turns || []).find((t) => !t.user_answer && !t.is_skipped)
      if (nextTurn?.draft_answer) setDraft(nextTurn.draft_answer)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Unable to load interview session.')
    }
  }, [id, navigate])

  useEffect(() => {
    loadSession()
  }, [loadSession])

  const handleFinish = useCallback(async () => {
    tts.cancel()
    stt.stopListening()
    setBusy(true)
    try {
      await finishInterview(id)
      navigate(`/mock-interviews/${id}/report`, { replace: true })
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not finish interview.')
      setBusy(false)
    }
  }, [id, navigate, stt, tts])

  useEffect(() => {
    if (!session?.is_timed || session.status === 'paused' || remaining == null) return
    if (remaining <= 0) {
      handleFinish()
      return
    }
    const timer = setInterval(() => setRemaining((p) => (p != null ? Math.max(0, p - 1) : null)), 1000)
    return () => clearInterval(timer)
  }, [session?.is_timed, session?.status, remaining, handleFinish])

  if (error && !session) {
    return (
      <AppLayout title="Mock Interview">
        <div role="alert" className="mx-auto max-w-xl rounded-xl border border-red-300 bg-red-50 p-5 text-sm text-red-700">{error}</div>
      </AppLayout>
    )
  }

  if (!session) {
    return (
      <AppLayout title="Mock Interview">
        <div className="flex items-center justify-center py-20 text-sm text-[var(--to-text-muted)]">
          <Loader2 className="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
          Loading interview...
        </div>
      </AppLayout>
    )
  }

  const turns = session.turns || []
  const activeTurn = turns.find((t) => !t.user_answer && !t.is_skipped)

  async function handleSaveDraft() {
    if (!activeTurn) return
    setSaveNote('Saving...')
    try {
      await saveInterviewDraft(id, activeTurn.id, draft, inputMode)
      setSaveNote('Draft saved')
    } catch {
      setSaveNote('Save failed')
    }
  }

  async function handleSubmitAnswer() {
    if (!activeTurn || !draft.trim() || busy) return
    tts.cancel()
    stt.stopListening()
    setBusy(true)
    setError('')
    try {
      const res = await submitInterviewAnswer(id, activeTurn.id, draft.trim(), inputMode)
      setPracticeFb(res.practice_feedback || null)
      setDraft('')
      setInputMode('text')
      await loadSession()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to submit answer.')
    } finally {
      setBusy(false)
    }
  }

  async function handleSkip() {
    if (!activeTurn || busy) return
    setBusy(true)
    try {
      await skipInterviewTurn(id, activeTurn.id)
      setDraft('')
      setPracticeFb(null)
      await loadSession()
    } finally {
      setBusy(false)
    }
  }

  async function handlePauseToggle() {
    try {
      const updated = session.status === 'paused' ? await resumeInterview(id) : await pauseInterview(id)
      setSession(updated)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Pause action unavailable in this mode.')
    }
  }

  function handleMicToggle() {
    if (stt.isListening) {
      stt.stopListening()
    } else {
      tts.cancel()
      stt.startListening()
    }
  }

  return (
    <AppLayout title={session.title}>
      <div className="mx-auto max-w-5xl space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] px-5 py-3.5">
          <div>
            <h1 className="font-display text-lg font-bold text-[var(--to-text)]">{session.title}</h1>
            <p className="text-xs text-[var(--to-text-muted)] capitalize">
              {session.interview_type} · {session.primary_completed_count}/{session.primary_question_count} primary · {session.follow_up_count} follow-up(s)
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {session.is_timed && (
              <span className="inline-flex items-center gap-1 rounded-full bg-[var(--to-primary)]/10 px-3 py-1 text-xs font-semibold text-[var(--to-primary)]">
                <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                {fmtTime(remaining)}
              </span>
            )}
            {session.feedback_mode === 'practice' && (
              <button type="button" onClick={handlePauseToggle} className="inline-flex items-center gap-1 rounded-lg border border-[var(--to-border)] px-3 py-1.5 text-xs font-medium text-[var(--to-text)]">
                {session.status === 'paused' ? <><Play className="h-3.5 w-3.5" /> Resume</> : <><Pause className="h-3.5 w-3.5" /> Pause</>}
              </button>
            )}
            <button type="button" onClick={handleFinish} disabled={busy} className="rounded-xl bg-[var(--to-primary)] px-4 py-1.5 text-xs font-semibold text-white">
              Finish & view report
            </button>
          </div>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-red-300 bg-red-50 p-3 text-xs text-red-700 dark:border-red-500/40 dark:bg-red-500/10 dark:text-red-300">
            {error}
          </div>
        )}

        {activeTurn ? (
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex items-center gap-2">
                <span className="rounded-full bg-[var(--to-primary)]/10 px-2.5 py-0.5 font-semibold text-[var(--to-primary)]">
                  {activeTurn.is_follow_up ? 'Follow-up' : `Question ${activeTurn.question_number}`}
                </span>
                <span className="rounded-full border border-[var(--to-border)] px-2.5 py-0.5 capitalize text-[var(--to-text-muted)]">
                  {activeTurn.difficulty}
                </span>
              </div>
              {tts.isSupported && (
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => tts.speak(activeTurn.question_text)}
                    className="inline-flex items-center gap-1 rounded-lg border border-[var(--to-border)] px-2.5 py-1 text-xs text-[var(--to-text)]"
                  >
                    <Volume2 className="h-3.5 w-3.5" aria-hidden="true" />
                    Read aloud
                  </button>
                  <button
                    type="button"
                    onClick={() => { tts.setMuted((m) => !m); tts.cancel() }}
                    aria-label={tts.muted ? 'Unmute interviewer' : 'Mute interviewer'}
                    className="rounded-lg border border-[var(--to-border)] p-1.5 text-[var(--to-text-muted)]"
                  >
                    {tts.muted ? <VolumeX className="h-3.5 w-3.5" /> : <Volume2 className="h-3.5 w-3.5" />}
                  </button>
                </div>
              )}
            </div>

            <p className="text-base font-semibold leading-relaxed text-[var(--to-text)]">
              {activeTurn.question_text}
            </p>

            <textarea
              rows={6}
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onBlur={handleSaveDraft}
              placeholder="Type your response here, or use the microphone button to dictate and review before submitting..."
              className="w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5 text-sm text-[var(--to-text)]"
            />
            {stt.interimText && (
              <p className="text-xs italic text-[var(--to-text-muted)]">Listening: {stt.interimText}</p>
            )}
            {stt.error && (
              <p role="alert" className="text-xs text-amber-700 dark:text-amber-300">{stt.error}</p>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2">
                {session.interaction_mode !== 'text' && (
                  <button
                    type="button"
                    onClick={handleMicToggle}
                    className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium ${stt.isListening ? 'border-red-400 bg-red-50 text-red-700 dark:bg-red-500/20 dark:text-red-300' : 'border-[var(--to-border)] text-[var(--to-text)]'}`}
                  >
                    {stt.isListening ? <><MicOff className="h-3.5 w-3.5" /> Stop mic</> : <><Mic className="h-3.5 w-3.5" /> Voice input</>}
                  </button>
                )}
                <span className="text-xs text-[var(--to-text-muted)]">
                  {draft.length} chars {saveNote && `· ${saveNote}`}
                </span>
              </div>

              <div className="flex gap-2">
                <button type="button" onClick={handleSkip} disabled={busy} className="inline-flex items-center gap-1 rounded-lg border border-[var(--to-border)] px-3 py-2 text-xs font-medium text-[var(--to-text-muted)]">
                  <SkipForward className="h-3.5 w-3.5" aria-hidden="true" />
                  Skip
                </button>
                <button type="button" onClick={handleSubmitAnswer} disabled={busy || !draft.trim()} className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--to-primary)] px-4 py-2 text-xs font-semibold text-white disabled:opacity-50">
                  <Send className="h-3.5 w-3.5" aria-hidden="true" />
                  {busy ? 'Processing...' : 'Submit answer'}
                </button>
              </div>
            </div>
            <p className="text-[11px] text-[var(--to-text-muted)]">
              Privacy: Microphone audio is never permanently stored. Browser speech recognition only starts when you click Voice input and lets you review transcripts before submitting.
            </p>
          </div>
        ) : (
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-8 text-center space-y-3">
            <h2 className="text-lg font-bold text-[var(--to-text)]">All questions completed!</h2>
            <p className="text-sm text-[var(--to-text-muted)]">Click below to finalize and view your detailed interview report.</p>
            <button type="button" onClick={handleFinish} disabled={busy} className="rounded-xl bg-[var(--to-primary)] px-5 py-2.5 text-sm font-semibold text-white">
              {busy ? 'Generating report...' : 'View final report'}
            </button>
          </div>
        )}

        {practiceFb && session.feedback_mode === 'practice' && (
          <div className="rounded-2xl border border-[var(--to-primary)]/30 bg-[var(--to-surface)] p-5 text-xs space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm font-semibold text-[var(--to-text)]">AI Evaluation Feedback</p>
              <span className="rounded-full bg-[var(--to-primary)]/10 px-2.5 py-0.5 font-semibold text-[var(--to-primary)]">
                {practiceFb.evaluation_status === 'evaluated'
                  ? `Evaluated (${practiceFb.model_used || 'AI'})`
                  : (practiceFb.evaluation_status || 'self_review').replace('_', ' ')}
              </span>
            </div>
            {practiceFb.note && <p className="text-[var(--to-text-muted)]">{practiceFb.note}</p>}
            {practiceFb.dimensions?.length > 0 && (
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {practiceFb.dimensions.map((d) => (
                  <div key={d.name} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-2.5">
                    <div className="flex items-center justify-between font-semibold text-[var(--to-text)]">
                      <span className="capitalize">{d.name.replaceAll('_', ' ')}</span>
                      <span className="text-[var(--to-primary)]">{d.score}/10</span>
                    </div>
                    <p className="mt-1 text-[11px] text-[var(--to-text-muted)]">{d.justification}</p>
                  </div>
                ))}
              </div>
            )}
            {practiceFb.strengths?.length > 0 && (
              <p className="text-emerald-700 dark:text-emerald-300">
                <strong>Strengths:</strong> {practiceFb.strengths.join(' · ')}
              </p>
            )}
            {practiceFb.missing_concepts?.length > 0 && (
              <p className="text-amber-700 dark:text-amber-300">
                <strong>Missing concepts:</strong> {practiceFb.missing_concepts.join(' · ')}
              </p>
            )}
            {practiceFb.misconceptions?.length > 0 && (
              <p className="text-red-700 dark:text-red-300">
                <strong>Misconceptions:</strong> {practiceFb.misconceptions.join(' · ')}
              </p>
            )}
            {practiceFb.improvements?.length > 0 && (
              <p className="text-[var(--to-text)]">
                <strong>How to improve:</strong> {practiceFb.improvements.join(' · ')}
              </p>
            )}
            {practiceFb.suggested_improved_answer && (
              <div className="rounded-xl bg-[var(--to-primary)]/5 p-3 text-[var(--to-text)]">
                <strong>Suggested improved answer:</strong> {practiceFb.suggested_improved_answer}
              </div>
            )}
          </div>
        )}
      </div>
    </AppLayout>
  )
}
