import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertCircle,
  FileText,
  Mic,
  ShieldCheck,
  Sparkles,
  Trash2,
  Upload,
} from 'lucide-react'
import Badge from '../components/common/Badge.jsx'
import Button from '../components/common/Button.jsx'
import Modal from '../components/common/Modal.jsx'
import Toast from '../components/common/Toast.jsx'
import AppLayout from '../components/layout/AppLayout.jsx'
import ProfileSyncModal from '../components/resume/ProfileSyncModal.jsx'
import ResumeResults from '../components/resume/ResumeResults.jsx'
import { ROUTES } from '../constants/routes.js'
import { useAuth } from '../hooks/useAuth.js'
import {
  analyzeResume,
  deleteResume,
  getResumeDetail,
  getResumeStatus,
  getResumeSyncPreview,
  getResumeText,
  listResumes,
  uploadResumeFile,
} from '../services/resumeService.js'
import { extractUserErrorMessage } from '../utils/errorHandler.js'

const MAX_BYTES = 5 * 1024 * 1024

function formatFileSize(bytes) {
  if (!bytes) return '0 KB'
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function ResumeAnalyzer() {
  const { refreshProfileAndSkills } = useAuth()
  const fileInputRef = useRef(null)

  const [status, setStatus] = useState(null)
  const [history, setHistory] = useState([])
  const [selectedFile, setSelectedFile] = useState(null)
  const [dragActive, setDragActive] = useState(false)
  const [uploadPct, setUploadPct] = useState(0)
  const [uploading, setUploading] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)
  const [analysisError, setAnalysisError] = useState('')
  const [error, setError] = useState('')
  const [toast, setToast] = useState({ message: '', type: 'success' })

  const [activeDetail, setActiveDetail] = useState(null)
  const [textPreview, setTextPreview] = useState(null)
  const [consentChecked, setConsentChecked] = useState(false)
  const [syncPreview, setSyncPreview] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [deleting, setDeleting] = useState(false)

  useEffect(() => {
    document.title = 'Resume Intelligence — TalentOrbit'
  }, [])

  const loadWorkspace = useCallback(async () => {
    try {
      const [statusData, listData] = await Promise.all([
        getResumeStatus().catch(() => null),
        listResumes().catch(() => ({ items: [] })),
      ])
      setStatus(statusData)
      setHistory(listData?.items || [])
    } catch {
      // Handled safely per section
    }
  }, [])

  useEffect(() => {
    loadWorkspace()
  }, [loadWorkspace])

  const acceptFile = (file) => {
    if (!file) return
    const ext = file.name.split('.').pop()?.toLowerCase()
    if (!ext || !['pdf', 'docx'].includes(ext)) {
      setError('Unsupported file format. Please select a PDF or DOCX resume.')
      return
    }
    if (file.size === 0) {
      setError('The selected file is empty.')
      return
    }
    if (file.size > MAX_BYTES) {
      setError('File exceeds the 5 MB limit.')
      return
    }
    setError('')
    setSelectedFile(file)
  }

  const handleUpload = async () => {
    if (!selectedFile || uploading) return
    setUploading(true)
    setUploadPct(0)
    setError('')
    try {
      const uploaded = await uploadResumeFile(selectedFile, (evt) => {
        if (evt.total) setUploadPct(Math.round((evt.loaded / evt.total) * 100))
      })
      setSelectedFile(null)
      setConsentChecked(false)
      const [detail, textData] = await Promise.all([
        getResumeDetail(uploaded.id),
        getResumeText(uploaded.id),
      ])
      setActiveDetail(detail)
      setTextPreview(textData)
      await loadWorkspace()
      setToast({ message: 'Resume uploaded and text extracted locally.', type: 'success' })
    } catch (err) {
      setError(extractUserErrorMessage(err, 'Could not upload resume.'))
    } finally {
      setUploading(false)
      setUploadPct(0)
    }
  }

  const handleViewResume = async (resumeId) => {
    setError('')
    setAnalysisError('')
    setConsentChecked(false)
    try {
      const detail = await getResumeDetail(resumeId)
      setActiveDetail(detail)
      if (!detail.analysis_result) {
        const textData = await getResumeText(resumeId)
        setTextPreview(textData)
      } else {
        setTextPreview(null)
      }
    } catch (err) {
      setError(extractUserErrorMessage(err, 'Unable to load resume details.'))
    }
  }

  const handleAnalyze = async () => {
    if (!activeDetail || !consentChecked || analyzing) return
    setAnalyzing(true)
    setError('')
    setAnalysisError('')
    try {
      const updated = await analyzeResume(activeDetail.id, true)
      setActiveDetail(updated)
      setTextPreview(null)
      await loadWorkspace()
      setToast({ message: 'Resume analysis complete.', type: 'success' })
    } catch (err) {
      const statusCode = err?.status ?? err?.response?.status
      let friendlyMsg = extractUserErrorMessage(
        err,
        'AI analysis failed. Please try again.',
      )
      if (statusCode === 503 && !err?.response?.data?.detail) {
        friendlyMsg = 'AI analysis service is temporarily unavailable. Please try again shortly.'
      } else if (statusCode === 429) {
        friendlyMsg = 'AI rate limit reached. Please wait a moment and retry analysis.'
      } else if (statusCode === 504) {
        friendlyMsg = 'AI analysis timed out. Please retry analysis.'
      } else if (statusCode === 502) {
        friendlyMsg = 'AI returned an invalid response. Please retry analysis.'
      }
      setAnalysisError(friendlyMsg)
      setError(friendlyMsg)
      setToast({ message: friendlyMsg, type: 'error' })
    } finally {
      setAnalyzing(false)
    }
  }

  const handleOpenSync = async () => {
    if (!activeDetail) return
    setError('')
    try {
      const preview = await getResumeSyncPreview(activeDetail.id)
      setSyncPreview(preview)
    } catch (err) {
      setError(extractUserErrorMessage(err, 'Could not load profile sync preview.'))
    }
  }

  const handleSynced = async () => {
    await Promise.all([
      refreshProfileAndSkills(),
      loadWorkspace(),
      activeDetail ? getResumeDetail(activeDetail.id).then(setActiveDetail) : Promise.resolve(),
    ])
    setToast({ message: 'Selected updates saved to your profile.', type: 'success' })
  }

  const handleDelete = async () => {
    if (!deleteTarget) return
    setDeleting(true)
    try {
      await deleteResume(deleteTarget.id)
      if (activeDetail?.id === deleteTarget.id) {
        setActiveDetail(null)
        setTextPreview(null)
      }
      setDeleteTarget(null)
      await loadWorkspace()
      setToast({ message: 'Resume deleted. Imported profile details were preserved.', type: 'success' })
    } catch (err) {
      setError(extractUserErrorMessage(err, 'Could not delete resume.'))
    } finally {
      setDeleting(false)
    }
  }

  return (
    <AppLayout title="Resume Intelligence">
      <div className="space-y-6">
        <section className="flex flex-col gap-3 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="font-heading text-2xl font-bold tracking-tight text-[var(--to-text)]">
              Resume Intelligence
            </h2>
            <p className="mt-1 text-sm text-[var(--to-text-secondary)]">
              Discover the skills, experience and achievements already present in your resume.
            </p>
          </div>
          {status && (
            <Badge variant={status.analysis_configured ? 'success' : 'warning'}>
              {status.analysis_configured ? 'AI ready' : 'Local upload ready · AI key pending'}
            </Badge>
          )}
        </section>

        {error && (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-500/30 dark:bg-red-950/40 dark:text-red-200"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[var(--to-error)]" aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        {/* Drag & drop upload */}
        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
          <div
            onDragOver={(e) => {
              e.preventDefault()
              setDragActive(true)
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(e) => {
              e.preventDefault()
              setDragActive(false)
              acceptFile(e.dataTransfer.files?.[0])
            }}
            className={`flex flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-10 text-center transition-colors ${
              dragActive
                ? 'border-[var(--to-primary)] bg-[var(--to-primary-soft)]'
                : 'border-[var(--to-border)] bg-[var(--to-bg)]'
            }`}
          >
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-[var(--to-primary-soft)] text-[var(--to-primary)]">
              <Upload className="h-6 w-6" aria-hidden="true" />
            </div>
            <p className="font-heading text-base font-semibold text-[var(--to-text)]">
              Drop your resume here
            </p>
            <p className="mt-1 text-sm text-[var(--to-text-muted)]">
              or browse files from your device · PDF or DOCX · Up to 5 MB
            </p>
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx"
              onChange={(e) => acceptFile(e.target.files?.[0])}
              className="sr-only"
              aria-label="Choose resume file"
            />
            <Button
              variant="secondary"
              className="mt-4"
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
            >
              Browse files
            </Button>
          </div>

          {selectedFile && (
            <div className="mt-4 flex flex-col gap-3 rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex min-w-0 items-center gap-3">
                <FileText className="h-5 w-5 shrink-0 text-[var(--to-primary)]" aria-hidden="true" />
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-[var(--to-text)]">
                    {selectedFile.name}
                  </p>
                  <p className="text-xs text-[var(--to-text-muted)]">
                    {formatFileSize(selectedFile.size)}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Button variant="ghost" size="sm" onClick={() => setSelectedFile(null)} disabled={uploading}>
                  Remove
                </Button>
                <Button size="sm" onClick={handleUpload} loading={uploading}>
                  {uploading ? `Uploading ${uploadPct}%` : 'Upload resume'}
                </Button>
              </div>
            </div>
          )}
        </section>

        {/* Consent & extracted text review */}
        {activeDetail && textPreview && !activeDetail.analysis_result && (
          <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-[var(--to-accent)]" aria-hidden="true" />
              <h3 className="font-heading text-lg font-semibold text-[var(--to-text)]">
                Review before AI analysis
              </h3>
            </div>
            <p className="mt-2 text-sm text-[var(--to-text-secondary)]">
              TalentOrbit uses Groq to analyze the extracted text from your resume. Your original
              file stays in private storage. Common contact details are redacted below.
            </p>

            {textPreview.redaction_notes?.length > 0 && (
              <p className="mt-2 text-xs text-[var(--to-accent)]">
                {textPreview.redaction_notes.join(' ')}
              </p>
            )}

            <pre className="mt-4 max-h-60 overflow-auto whitespace-pre-wrap rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4 font-sans text-xs leading-relaxed text-[var(--to-text-secondary)]">
              {textPreview.redacted_text}
            </pre>

            <label className="mt-4 flex cursor-pointer items-start gap-2.5 text-sm text-[var(--to-text)]">
              <input
                type="checkbox"
                checked={consentChecked}
                onChange={(e) => setConsentChecked(e.target.checked)}
                className="mt-0.5 h-4 w-4 accent-[var(--to-primary)]"
              />
              <span>I consent to sending the redacted text above to Groq for structured extraction.</span>
            </label>

            {analysisError && (
              <div
                role="alert"
                className="mt-4 flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-500/30 dark:bg-red-950/40 dark:text-red-200"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[var(--to-error)]" aria-hidden="true" />
                <span>{analysisError}</span>
              </div>
            )}

            <div className="mt-4 flex flex-wrap gap-3">
              <Button
                onClick={handleAnalyze}
                loading={analyzing}
                disabled={!consentChecked}
              >
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                {analyzing
                  ? 'Analyzing resume...'
                  : analysisError
                    ? 'Retry analysis'
                    : 'Analyze resume'}
              </Button>
              <Button
                variant="secondary"
                onClick={() => {
                  setActiveDetail(null)
                  setTextPreview(null)
                  setAnalysisError('')
                }}
                disabled={analyzing}
              >
                Cancel
              </Button>
            </div>
          </section>
        )}

        {/* Analysis results */}
        {activeDetail?.analysis_result && (
          <>
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-teal-500/30 bg-teal-500/5 px-5 py-3.5">
              <div>
                <p className="text-sm font-semibold text-[var(--to-text)]">
                  Practice an interview grounded in this resume
                </p>
                <p className="text-xs text-[var(--to-text-muted)]">
                  Launch a personalized mock interview using your extracted skills, experience, or projects.
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Link
                  to={`${ROUTES.MOCK_INTERVIEWS_CREATE}?mode=resume&resume_id=${encodeURIComponent(activeDetail.id)}`}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[var(--to-primary)] px-3.5 py-2 text-xs font-semibold text-white hover:opacity-90"
                >
                  <Mic className="h-3.5 w-3.5" aria-hidden="true" />
                  Start Resume Interview
                </Link>
                {Array.isArray(activeDetail.analysis_result?.projects) &&
                  activeDetail.analysis_result.projects.length > 0 && (
                    <Link
                      to={`${ROUTES.MOCK_INTERVIEWS_CREATE}?mode=project&resume_id=${encodeURIComponent(activeDetail.id)}`}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 text-xs font-semibold text-[var(--to-text)] hover:border-[var(--to-primary)]"
                    >
                      Interview a Project
                    </Link>
                  )}
              </div>
            </div>
            <ResumeResults detail={activeDetail} onOpenSync={handleOpenSync} />
          </>
        )}

        {/* History */}
        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
          <h3 className="font-heading text-lg font-semibold text-[var(--to-text)]">
            Resume history
          </h3>
          {history.length === 0 ? (
            <p className="mt-3 text-sm text-[var(--to-text-muted)]">
              No resumes uploaded yet. Upload a PDF or DOCX above to get started.
            </p>
          ) : (
            <ul className="mt-4 divide-y divide-[var(--to-border)] rounded-xl border border-[var(--to-border)]">
              {history.map((item) => (
                <li
                  key={item.id}
                  className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-[var(--to-text)]">
                      {item.original_filename}
                    </p>
                    <p className="text-xs text-[var(--to-text-muted)]">
                      {item.file_type.toUpperCase()} · {formatFileSize(item.file_size)} ·{' '}
                      {new Date(item.uploaded_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge
                      variant={
                        item.processing_status === 'synchronized' || item.processing_status === 'analyzed'
                          ? 'success'
                          : item.processing_status === 'failed'
                            ? 'error'
                            : 'neutral'
                      }
                    >
                      {item.processing_status.replace('_', ' ')}
                    </Badge>
                    <Button variant="secondary" size="sm" onClick={() => handleViewResume(item.id)}>
                      Open
                    </Button>
                    <button
                      type="button"
                      onClick={() => setDeleteTarget(item)}
                      aria-label={`Delete ${item.original_filename}`}
                      className="flex h-9 w-9 items-center justify-center rounded-lg text-[var(--to-text-muted)] hover:bg-red-50 hover:text-[var(--to-error)] dark:hover:bg-red-500/10"
                    >
                      <Trash2 className="h-4 w-4" aria-hidden="true" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <ProfileSyncModal
        isOpen={Boolean(syncPreview)}
        onClose={() => setSyncPreview(null)}
        preview={syncPreview}
        onSynced={handleSynced}
      />

      <Modal
        isOpen={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="Delete resume?"
        description={`This removes "${deleteTarget?.original_filename}" and its analysis. Any profile details or skills you already imported stay in your profile.`}
      >
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={() => setDeleteTarget(null)}>
            Cancel
          </Button>
          <Button variant="danger" loading={deleting} onClick={handleDelete}>
            Delete resume
          </Button>
        </div>
      </Modal>

      <Toast
        message={toast.message}
        type={toast.type}
        duration={toast.type === 'error' ? 7500 : 4500}
        onClose={() => setToast({ message: '', type: 'success' })}
      />
    </AppLayout>
  )
}
