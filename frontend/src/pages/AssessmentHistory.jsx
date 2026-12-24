import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, Search } from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import { getAssessmentHistory } from '../services/assessmentService.js'

export default function AssessmentHistory() {
  const [items, setItems] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    async function load() {
      setLoading(true)
      try {
        const res = await getAssessmentHistory({
          page,
          page_size: 10,
          search: search || undefined,
          difficulty: difficulty || undefined,
        })
        if (!active) return
        setItems(res.items || [])
        setTotal(res.total || 0)
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => { active = false }
  }, [page, search, difficulty])

  return (
    <AppLayout title="Assessment History">
      <div className="mx-auto max-w-6xl space-y-5">
        <div>
          <Link to={ROUTES.PRACTICE_TESTS} className="inline-flex items-center gap-1.5 text-xs text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Back to Practice Tests
          </Link>
          <h1 className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">Assessment History</h1>
        </div>

        <div className="flex flex-wrap gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-[var(--to-text-muted)]" aria-hidden="true" />
            <input
              type="text"
              placeholder="Search assessments..."
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1) }}
              className="w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] py-2 pl-9 pr-3 text-sm text-[var(--to-text)]"
            />
          </div>
          <select
            value={difficulty}
            onChange={(e) => { setDifficulty(e.target.value); setPage(1) }}
            aria-label="Filter by difficulty"
            className="rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-2 text-sm text-[var(--to-text)]"
          >
            <option value="">All difficulties</option>
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard</option>
            <option value="mixed">Mixed</option>
            <option value="adaptive">Adaptive</option>
          </select>
        </div>

        <div className="overflow-x-auto rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)]">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[var(--to-border)] text-xs text-[var(--to-text-muted)]">
              <tr>
                <th className="px-4 py-3 font-semibold">Assessment</th>
                <th className="px-4 py-3 font-semibold">Mode</th>
                <th className="px-4 py-3 font-semibold">Difficulty</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold">Score</th>
                <th className="px-4 py-3 font-semibold">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--to-border)]">
              {!loading && items.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-sm text-[var(--to-text-muted)]">
                    No assessment attempts match your filters.
                  </td>
                </tr>
              )}
              {items.map((item) => (
                <tr key={item.id}>
                  <td className="px-4 py-3 font-medium text-[var(--to-text)]">{item.title}</td>
                  <td className="px-4 py-3 capitalize text-[var(--to-text-muted)]">{item.assessment_mode.replace('_', ' ')}</td>
                  <td className="px-4 py-3 capitalize text-[var(--to-text-muted)]">{item.difficulty}</td>
                  <td className="px-4 py-3 capitalize text-[var(--to-text-muted)]">{item.status.replace('_', ' ')}</td>
                  <td className="px-4 py-3 font-semibold text-[var(--to-text)]">{item.score != null ? `${item.score}%` : '—'}</td>
                  <td className="px-4 py-3">
                    {item.status === 'submitted' || item.status === 'expired' ? (
                      <Link to={`/practice-tests/${item.id}/results`} className="text-xs font-semibold text-[var(--to-primary)] hover:underline">
                        Review
                      </Link>
                    ) : item.status === 'in_progress' || item.status === 'ready' ? (
                      <Link to={`/practice-tests/${item.id}`} className="text-xs font-semibold text-[var(--to-primary)] hover:underline">
                        Resume
                      </Link>
                    ) : (
                      <span className="text-xs text-[var(--to-text-muted)]">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="flex items-center justify-between text-xs text-[var(--to-text-muted)]">
          <span>Showing {items.length} of {total}</span>
          <div className="flex gap-2">
            <button type="button" disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="rounded-lg border border-[var(--to-border)] px-3 py-1 disabled:opacity-40">
              Previous
            </button>
            <button type="button" disabled={page * 10 >= total} onClick={() => setPage((p) => p + 1)} className="rounded-lg border border-[var(--to-border)] px-3 py-1 disabled:opacity-40">
              Next
            </button>
          </div>
        </div>
      </div>
    </AppLayout>
  )
}
