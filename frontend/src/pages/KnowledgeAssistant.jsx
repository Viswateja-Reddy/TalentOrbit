import { useEffect, useRef, useState } from 'react'
import {
  AlertCircle,
  BookOpen,
  ChevronDown,
  ChevronUp,
  Database,
  ExternalLink,
  RotateCcw,
  Search,
  Sparkles,
  X,
} from 'lucide-react'
import Badge from '../components/common/Badge.jsx'
import Button from '../components/common/Button.jsx'
import Spinner from '../components/common/Spinner.jsx'
import {
  askKnowledgeAssistant,
  getRagStatus,
  retrieveKnowledge,
} from '../services/ragService.js'

const SOURCE_FILTERS = [
  { id: 'all', label: 'All' },
  { id: 'company', label: 'Companies' },
  { id: 'role', label: 'Career roles' },
  { id: 'skill_guide', label: 'Skill guides' },
  { id: 'learning_resource', label: 'Learning resources' },
  { id: 'interview_question', label: 'Interview questions' },
  { id: 'career_faq', label: 'FAQs' },
]

const SAMPLE_QUESTIONS = [
  'What skills are needed for an AI Engineer?',
  'Where can I learn SQL as a beginner?',
  'How is MQTT used in IoT?',
  'What is retrieval-augmented generation?',
]

const GROUNDING_META = {
  grounded: { label: 'Grounded answer', variant: 'success' },
  insufficient_context: { label: 'Insufficient context', variant: 'neutral' },
  retrieval_only: { label: 'Search results only', variant: 'warning' },
}

const SOURCE_TYPE_LABELS = {
  company: 'Company',
  company_eligibility: 'Company',
  role: 'Career role',
  career_role: 'Career role',
  skill_guide: 'Skill guide',
  learning_resource: 'Learning resource',
  interview_question: 'Interview question',
  career_faq: 'Career FAQ',
}

function getFriendlyError(err) {
  const status = err?.response?.status
  const detail = err?.response?.data?.detail
  if (status === 429) {
    return detail || 'Rate limit reached. Please wait a moment and retry.'
  }
  if (status === 503) {
    return detail || 'The knowledge index or AI service is temporarily unavailable.'
  }
  if (status === 504) {
    return detail || 'The request timed out. Please retry.'
  }
  if (status === 401) {
    return 'Your session has expired. Please sign in again.'
  }
  return detail || 'Could not complete the request right now. Please retry.'
}

export default function KnowledgeAssistant() {
  const [status, setStatus] = useState(null)
  const [query, setQuery] = useState('')
  const [sourceFilter, setSourceFilter] = useState('all')
  const [freeOnly, setFreeOnly] = useState(false)
  const [activeAction, setActiveAction] = useState(null) // 'search' | 'ask' | null
  const [searchResults, setSearchResults] = useState(null)
  const [aiResult, setAiResult] = useState(null)
  const [error, setError] = useState('')
  const [expandedSources, setExpandedSources] = useState({})
  const requestSeqRef = useRef(0)

  useEffect(() => {
    let active = true
    getRagStatus()
      .then((data) => {
        if (active) setStatus(data)
      })
      .catch(() => {
        if (active) setStatus(null)
      })
    return () => {
      active = false
    }
  }, [])

  function buildFilters() {
    const filters = {}
    if (sourceFilter !== 'all') {
      filters.source_type = sourceFilter
    }
    if (freeOnly && sourceFilter === 'learning_resource') {
      filters.access_type = 'free'
    }
    return Object.keys(filters).length > 0 ? filters : undefined
  }

  async function handleSearch(questionText) {
    const trimmed = (questionText ?? query).trim()
    if (trimmed.length < 2 || activeAction) return

    const reqId = ++requestSeqRef.current
    setActiveAction('search')
    setError('')
    try {
      const payload = {
        query: trimmed,
        top_k: 6,
        mode: 'hybrid',
      }
      const filters = buildFilters()
      if (filters) payload.filters = filters

      const data = await retrieveKnowledge(payload)
      if (reqId !== requestSeqRef.current) return
      setSearchResults(data)
      setAiResult(null)
    } catch (err) {
      if (reqId !== requestSeqRef.current) return
      setError(getFriendlyError(err))
    } finally {
      if (reqId === requestSeqRef.current) setActiveAction(null)
    }
  }

  async function handleAskAI(questionText) {
    const trimmed = (questionText ?? query).trim()
    if (trimmed.length < 3 || activeAction) return

    const reqId = ++requestSeqRef.current
    setActiveAction('ask')
    setError('')
    try {
      const payload = {
        query: trimmed,
        top_k: 5,
      }
      const filters = buildFilters()
      if (filters) payload.filters = filters

      const data = await askKnowledgeAssistant(payload)
      if (reqId !== requestSeqRef.current) return
      setAiResult(data)
      setExpandedSources({})
      if (data.retrieved_results?.length) {
        setSearchResults({
          query: data.query,
          mode: 'hybrid',
          count: data.retrieved_results.length,
          results: data.retrieved_results,
        })
      }
    } catch (err) {
      if (reqId !== requestSeqRef.current) return
      setError(getFriendlyError(err))
    } finally {
      if (reqId === requestSeqRef.current) setActiveAction(null)
    }
  }

  function handleFormSubmit(e) {
    e.preventDefault()
    handleSearch(query)
  }

  function clearFilters() {
    setSourceFilter('all')
    setFreeOnly(false)
  }

  function toggleSource(chunkId) {
    setExpandedSources((prev) => ({ ...prev, [chunkId]: !prev[chunkId] }))
  }

  const groundingMeta = aiResult
    ? GROUNDING_META[aiResult.grounding_state] || GROUNDING_META.insufficient_context
    : null
  const hasFilters = sourceFilter !== 'all' || freeOnly

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-[var(--to-primary)]">
            Career Knowledge Workspace
          </p>
          <h1 className="mt-1 font-display text-2xl font-bold tracking-tight text-[var(--to-text)] sm:text-3xl">
            Knowledge Assistant
          </h1>
          <p className="mt-1.5 max-w-2xl text-sm text-[var(--to-text-muted)]">
            Search the local hybrid knowledge base without using AI tokens, or ask for a grounded answer with verified citations.
          </p>
        </div>

        {status && (
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant={status.retrieval_available ? 'success' : 'warning'}>
              <Database className="mr-1.5 h-3.5 w-3.5" aria-hidden="true" />
              {status.indexed_chunks} indexed chunks
            </Badge>
            <Badge variant={status.llm_configured ? 'primary' : 'neutral'}>
              {status.llm_configured ? 'AI answers ready' : 'Search only'}
            </Badge>
          </div>
        )}
      </header>

      <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:p-6">
        <div
          className="mb-4 flex flex-wrap items-center gap-2"
          role="group"
          aria-label="Filter knowledge sources"
        >
          {SOURCE_FILTERS.map((item) => {
            const active = sourceFilter === item.id
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  setSourceFilter(item.id)
                  if (item.id !== 'learning_resource') setFreeOnly(false)
                }}
                className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition-colors ${
                  active
                    ? 'bg-[var(--to-primary)] text-white'
                    : 'border border-[var(--to-border)] bg-[var(--to-surface-elevated)] text-[var(--to-text-muted)] hover:text-[var(--to-text)]'
                }`}
              >
                {item.label}
              </button>
            )
          })}

          {sourceFilter === 'learning_resource' && (
            <label className="ml-1 inline-flex cursor-pointer items-center gap-1.5 text-xs text-[var(--to-text-muted)]">
              <input
                type="checkbox"
                checked={freeOnly}
                onChange={(e) => setFreeOnly(e.target.checked)}
                className="rounded border-[var(--to-border)]"
              />
              Free only
            </label>
          )}

          {hasFilters && (
            <button
              type="button"
              onClick={clearFilters}
              className="ml-auto inline-flex items-center gap-1 text-xs font-medium text-[var(--to-primary)] hover:underline"
            >
              <X className="h-3.5 w-3.5" aria-hidden="true" />
              Clear filters
            </button>
          )}
        </div>

        <form onSubmit={handleFormSubmit} className="space-y-3">
          <label htmlFor="rag-query-input" className="sr-only">
            Search or ask a career question
          </label>
          <div className="flex flex-col gap-3 sm:flex-row">
            <div className="relative flex-1">
              <Search
                className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--to-text-muted)]"
                aria-hidden="true"
              />
              <input
                id="rag-query-input"
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search companies, roles, skills, resources, or ask a question..."
                className="min-h-11 w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] pl-10 pr-9 text-sm text-[var(--to-text)] placeholder:text-[var(--to-text-muted)] focus:border-[var(--to-primary)] focus:outline-none focus:ring-2 focus:ring-[var(--to-primary)]/20"
              />
              {query && (
                <button
                  type="button"
                  aria-label="Clear search"
                  onClick={() => setQuery('')}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-1 text-[var(--to-text-muted)] hover:text-[var(--to-text)]"
                >
                  <X className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
              )}
            </div>

            <div className="flex shrink-0 gap-2">
              <Button
                type="submit"
                variant="outline"
                disabled={Boolean(activeAction) || query.trim().length < 2}
                className="min-h-11"
              >
                {activeAction === 'search' ? (
                  <>
                    <Spinner className="h-4 w-4" />
                    Searching...
                  </>
                ) : (
                  <>
                    <Search className="h-4 w-4" aria-hidden="true" />
                    Search Knowledge
                  </>
                )}
              </Button>
              <Button
                type="button"
                onClick={() => handleAskAI(query)}
                disabled={Boolean(activeAction) || query.trim().length < 3}
                className="min-h-11"
              >
                {activeAction === 'ask' ? (
                  <>
                    <Spinner className="h-4 w-4" />
                    Thinking...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" aria-hidden="true" />
                    Ask AI
                  </>
                )}
              </Button>
            </div>
          </div>
        </form>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-[var(--to-text-muted)]">Try:</span>
          {SAMPLE_QUESTIONS.map((sample) => (
            <button
              key={sample}
              type="button"
              disabled={Boolean(activeAction)}
              onClick={() => {
                setQuery(sample)
                handleSearch(sample)
              }}
              className="rounded-lg border border-[var(--to-border)] px-2.5 py-1 text-left text-xs text-[var(--to-text-muted)] transition-colors hover:border-[var(--to-primary)]/40 hover:bg-[var(--to-primary)]/5 hover:text-[var(--to-text)]"
            >
              {sample}
            </button>
          ))}
        </div>
      </section>

      {error && (
        <div
          role="alert"
          className="flex flex-col gap-3 rounded-2xl border border-[var(--to-error)]/30 bg-red-50/70 p-4 text-sm text-[var(--to-error)] dark:bg-red-500/10 sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="flex items-start gap-2.5">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{error}</span>
          </div>
          <Button
            type="button"
            variant="outline"
            onClick={() => handleSearch(query)}
            disabled={Boolean(activeAction) || query.trim().length < 2}
            className="shrink-0"
          >
            <RotateCcw className="h-4 w-4" aria-hidden="true" />
            Retry
          </Button>
        </div>
      )}

      {aiResult && (
        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--to-border)] pb-3">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
              <h2 className="font-display text-base font-semibold text-[var(--to-text)]">
                AI Answer
              </h2>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {groundingMeta && (
                <Badge variant={groundingMeta.variant}>{groundingMeta.label}</Badge>
              )}
              <span className="text-xs text-[var(--to-text-muted)]">
                {aiResult.retrieved_count} sources · {aiResult.latency_ms} ms
              </span>
            </div>
          </div>

          <p className="mt-4 whitespace-pre-line text-sm leading-relaxed text-[var(--to-text)]">
            {aiResult.answer}
          </p>

          {aiResult.follow_up_suggestions?.length > 0 && (
            <div className="mt-5 border-t border-[var(--to-border)] pt-4">
              <p className="mb-2 text-xs font-medium text-[var(--to-text-muted)]">
                Suggested follow-ups
              </p>
              <div className="flex flex-wrap gap-2">
                {aiResult.follow_up_suggestions.map((suggestion) => (
                  <button
                    key={suggestion}
                    type="button"
                    disabled={Boolean(activeAction)}
                    onClick={() => {
                      setQuery(suggestion)
                      handleAskAI(suggestion)
                    }}
                    className="rounded-lg border border-[var(--to-border)] bg-[var(--to-surface-elevated)] px-3 py-1.5 text-xs text-[var(--to-text)] transition-colors hover:border-[var(--to-primary)]/40 hover:text-[var(--to-primary)]"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          )}

          {aiResult.sources?.length > 0 && (
            <div className="mt-5 border-t border-[var(--to-border)] pt-4">
              <h3 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-[var(--to-text-muted)]">
                Cited sources ({aiResult.sources.length})
              </h3>
              <ul className="space-y-2.5">
                {aiResult.sources.map((src) => {
                  const isOpen = Boolean(expandedSources[src.chunk_id])
                  return (
                    <li
                      key={src.chunk_id}
                      className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3"
                    >
                      <button
                        type="button"
                        onClick={() => toggleSource(src.chunk_id)}
                        className="flex w-full items-center justify-between gap-3 text-left"
                        aria-expanded={isOpen}
                      >
                        <div className="flex min-w-0 flex-wrap items-center gap-2">
                          <span className="rounded bg-[var(--to-primary)]/10 px-1.5 py-0.5 font-mono text-xs font-semibold text-[var(--to-primary)]">
                            {src.source_ref}
                          </span>
                          <span className="truncate text-sm font-medium text-[var(--to-text)]">
                            {src.title}
                          </span>
                          <Badge variant="neutral">
                            {SOURCE_TYPE_LABELS[src.source_type] || src.source_type}
                          </Badge>
                        </div>
                        {isOpen ? (
                          <ChevronUp className="h-4 w-4 shrink-0 text-[var(--to-text-muted)]" aria-hidden="true" />
                        ) : (
                          <ChevronDown className="h-4 w-4 shrink-0 text-[var(--to-text-muted)]" aria-hidden="true" />
                        )}
                      </button>

                      {isOpen && (
                        <div className="mt-2.5 border-t border-[var(--to-border)] pt-2.5 text-xs leading-relaxed text-[var(--to-text-muted)]">
                          <p>{src.snippet}</p>
                          {src.source_url && (
                            <a
                              href={src.source_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="mt-2 inline-flex items-center gap-1 font-medium text-[var(--to-primary)] hover:underline"
                            >
                              Open external reference
                              <ExternalLink className="h-3 w-3" aria-hidden="true" />
                            </a>
                          )}
                        </div>
                      )}
                    </li>
                  )
                })}
              </ul>
            </div>
          )}
        </section>
      )}

      {searchResults && (
        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:p-6">
          <div className="mb-3 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-[var(--to-accent)]" aria-hidden="true" />
              <h2 className="font-display text-base font-semibold text-[var(--to-text)]">
                Knowledge Results ({searchResults.results.length})
              </h2>
            </div>
            <span className="text-xs text-[var(--to-text-muted)]">
              Hybrid search
            </span>
          </div>

          {searchResults.results.length === 0 ? (
            <p className="text-sm text-[var(--to-text-muted)]">
              No matching knowledge items found. Try broader keywords or clear your active filters.
            </p>
          ) : (
            <ul className="grid gap-3 sm:grid-cols-2">
              {searchResults.results.map((item) => (
                <li
                  key={item.chunk_id}
                  className="flex flex-col justify-between rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4"
                >
                  <div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge variant="neutral">
                        {SOURCE_TYPE_LABELS[item.source_type] || item.source_type}
                      </Badge>
                      {item.difficulty && <Badge variant="primary">{item.difficulty}</Badge>}
                      {item.access_type && (
                        <Badge variant="success">{item.access_type}</Badge>
                      )}
                    </div>
                    <h3 className="mt-2 text-sm font-semibold text-[var(--to-text)]">
                      {item.title}
                    </h3>
                    <p className="mt-1 line-clamp-3 text-xs leading-relaxed text-[var(--to-text-muted)]">
                      {item.text}
                    </p>
                  </div>

                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--to-border)] pt-2.5 text-xs text-[var(--to-text-muted)]">
                    <span className="truncate">
                      {item.provider || item.company || item.role || item.category || 'TalentOrbit'}
                    </span>
                    {item.source_url && (
                      <a
                        href={item.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 font-medium text-[var(--to-primary)] hover:underline"
                      >
                        Source
                        <ExternalLink className="h-3 w-3" aria-hidden="true" />
                      </a>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </div>
  )
}
