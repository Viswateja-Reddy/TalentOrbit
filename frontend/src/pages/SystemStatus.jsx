import { useCallback, useEffect, useRef, useState } from 'react'
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  ExternalLink,
  Globe,
  Loader2,
  RefreshCw,
  Server,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { API_BASE_URL } from '../services/api.js'
import { checkBackendHealth, getDocsUrl } from '../services/healthService.js'

const APP_NAME = import.meta.env.VITE_APP_NAME || 'TalentOrbit'

function formatTimestamp(isoString) {
  if (!isoString) return 'Not yet checked'
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return 'Not yet checked'
  return date.toLocaleString()
}

export default function SystemStatus() {
  const [connectionState, setConnectionState] = useState('loading')
  const [healthData, setHealthData] = useState(null)
  const [lastSuccessAt, setLastSuccessAt] = useState(null)
  const [errorMessage, setErrorMessage] = useState('')
  const isMountedRef = useRef(true)
  const activeControllerRef = useRef(null)

  const verifyConnection = useCallback(async () => {
    if (activeControllerRef.current) {
      activeControllerRef.current.abort()
    }

    const controller = new AbortController()
    activeControllerRef.current = controller

    setConnectionState('loading')
    setErrorMessage('')

    try {
      const result = await checkBackendHealth(controller.signal)
      if (!isMountedRef.current || controller.signal.aborted) return

      setHealthData(result)
      setLastSuccessAt(result.checkedAt)
      setConnectionState('connected')
    } catch (error) {
      if (!isMountedRef.current || controller.signal.aborted) return
      if (error?.cause?.code === 'ERR_CANCELED') return

      setHealthData(null)
      setErrorMessage(
        error?.message || 'Unable to connect to the TalentOrbit backend.',
      )
      setConnectionState('disconnected')
    }
  }, [])

  useEffect(() => {
    isMountedRef.current = true
    verifyConnection()

    return () => {
      isMountedRef.current = false
      if (activeControllerRef.current) {
        activeControllerRef.current.abort()
      }
    }
  }, [verifyConnection])

  const isLoading = connectionState === 'loading'
  const isConnected = connectionState === 'connected'
  const isDisconnected = connectionState === 'disconnected'
  const docsUrl = getDocsUrl()

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50/40 to-purple-50/40 text-slate-900">
      <div className="mx-auto flex min-h-screen max-w-5xl flex-col px-4 py-10 sm:px-6 lg:px-8">
        <header className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-600 to-purple-600 text-white shadow-md shadow-blue-600/20">
              <Sparkles className="h-6 w-6" aria-hidden="true" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
                {APP_NAME}
              </h1>
              <p className="text-sm text-slate-600 sm:text-base">
                Personalized Growth &amp; Career Intelligence
              </p>
            </div>
          </div>

          <span className="inline-flex w-fit items-center gap-2 rounded-full border border-blue-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-blue-700 shadow-sm">
            <ShieldCheck className="h-4 w-4 text-purple-600" aria-hidden="true" />
            Phase 1 — System Initialization
          </span>
        </header>

        <main className="flex-1 space-y-6">
          <section
            aria-live="polite"
            className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8"
          >
            <div className="flex flex-col gap-4 border-b border-slate-100 pb-6 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h2 className="text-lg font-semibold text-slate-900">
                  System Status
                </h2>
                <p className="mt-1 text-sm text-slate-500">
                  Live connectivity check between the React frontend and FastAPI
                  backend.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-3">
                <button
                  type="button"
                  onClick={verifyConnection}
                  disabled={isLoading}
                  className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-4 py-2 text-sm font-medium text-white shadow-sm transition hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {isLoading ? (
                    <Loader2
                      className="h-4 w-4 animate-spin"
                      aria-hidden="true"
                    />
                  ) : (
                    <RefreshCw className="h-4 w-4" aria-hidden="true" />
                  )}
                  Retry Connection
                </button>

                <a
                  href={docsUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:border-purple-300 hover:text-purple-700 focus:outline-none focus:ring-2 focus:ring-purple-500 focus:ring-offset-2"
                >
                  Swagger API Docs
                  <ExternalLink className="h-4 w-4" aria-hidden="true" />
                </a>
              </div>
            </div>

            {isLoading && (
              <div className="mt-6 flex items-center gap-3 rounded-xl border border-blue-100 bg-blue-50 px-4 py-3 text-sm text-blue-800">
                <Loader2
                  className="h-5 w-5 shrink-0 animate-spin text-blue-600"
                  aria-hidden="true"
                />
                <span>Checking backend health endpoint...</span>
              </div>
            )}

            {isConnected && (
              <div className="mt-6 flex items-start gap-3 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
                <CheckCircle2
                  className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600"
                  aria-hidden="true"
                />
                <div>
                  <p className="font-semibold">
                    Connected to {healthData?.service}
                  </p>
                  <p className="mt-0.5 text-emerald-700">
                    The frontend successfully received a healthy response from{' '}
                    <code className="rounded bg-emerald-100 px-1.5 py-0.5 font-mono text-xs">
                      {API_BASE_URL}/health
                    </code>
                    .
                  </p>
                </div>
              </div>
            )}

            {isDisconnected && (
              <div
                role="alert"
                className="mt-6 flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
              >
                <AlertCircle
                  className="mt-0.5 h-5 w-5 shrink-0 text-red-600"
                  aria-hidden="true"
                />
                <div>
                  <p className="font-semibold">Backend Disconnected</p>
                  <p className="mt-0.5 text-red-700">{errorMessage}</p>
                </div>
              </div>
            )}

            <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <article className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Frontend Status
                  </span>
                  <Globe
                    className="h-4 w-4 text-blue-600"
                    aria-hidden="true"
                  />
                </div>
                <p className="mt-2 flex items-center gap-2 text-base font-semibold text-slate-900">
                  <span
                    className="inline-block h-2.5 w-2.5 rounded-full bg-emerald-500"
                    aria-hidden="true"
                  />
                  Running
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  React + Vite + Tailwind CSS
                </p>
              </article>

              <article className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Backend Status
                  </span>
                  <Server
                    className="h-4 w-4 text-purple-600"
                    aria-hidden="true"
                  />
                </div>
                <p className="mt-2 flex items-center gap-2 text-base font-semibold text-slate-900">
                  <span
                    className={`inline-block h-2.5 w-2.5 rounded-full ${
                      isConnected
                        ? 'bg-emerald-500'
                        : isDisconnected
                          ? 'bg-red-500'
                          : 'bg-blue-500 animate-pulse'
                    }`}
                    aria-hidden="true"
                  />
                  {isConnected
                    ? 'Healthy'
                    : isDisconnected
                      ? 'Disconnected'
                      : 'Checking...'}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  {healthData?.service || 'FastAPI Backend Service'}
                </p>
              </article>

              <article className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 sm:col-span-2 lg:col-span-1">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    API Connectivity
                  </span>
                  <Activity
                    className="h-4 w-4 text-blue-600"
                    aria-hidden="true"
                  />
                </div>
                <p className="mt-2 text-base font-semibold text-slate-900">
                  {isConnected
                    ? 'Connected'
                    : isDisconnected
                      ? 'Unavailable'
                      : 'Verifying...'}
                </p>
                <p className="mt-1 break-all font-mono text-xs text-slate-500">
                  {API_BASE_URL || 'Not configured'}
                </p>
              </article>
            </div>

            <dl className="mt-6 grid grid-cols-1 gap-4 rounded-xl border border-slate-100 bg-slate-50/50 p-4 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Application Version
                </dt>
                <dd className="mt-1 font-mono font-medium text-slate-900">
                  {healthData?.version ? `v${healthData.version}` : '—'}
                </dd>
              </div>
              <div>
                <dt className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Last Successful Health Check
                </dt>
                <dd className="mt-1 font-medium text-slate-900">
                  {formatTimestamp(lastSuccessAt)}
                </dd>
              </div>
            </dl>
          </section>
        </main>

        <footer className="mt-8 border-t border-slate-200 pt-4 text-center text-xs text-slate-500 sm:text-left">
          <p>
            {APP_NAME} — Phase 1 connectivity verification view. Application
            pages and features will be built in subsequent phases.
          </p>
        </footer>
      </div>
    </div>
  )
}
