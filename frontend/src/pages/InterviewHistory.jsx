import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, Search } from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import { getInterviewHistory } from '../services/interviewService.js'

export default function InterviewHistory() {
  const [items, setItems] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    setLoading(true)
    getInterviewHistory({ page, page_size: 10, search: search || undefined })
      .then((res) => {
        if (!active) return
        setItems(res.items || [])
        setTotal(res.total || 0)
      })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [page, search])

  return (
    <AppLayout title="Interview History">
      <div className="mx-auto max-w-6xl space-y-5">
        <div>
          <Link to={ROUTES.MOCK_INTERVIEWS} className="inline-flex items-center gap-1.5 text-xs text-[var(--to-text-muted)]">
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Back to Mock Interviews
          </Link>
          <h1 className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">Interview History</h1>
        </div>
        <div className="relative max-w-md">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-[var(--to-text-muted)]" aria-hidden="true" />
          <input
            type="text"
            placeholder="Search interviews..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
            className="w-full rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] py-2 pl-9 pr-3 text-sm text-[var(--to-text)]"
          />
        </div>
        <div className="overflow-x-auto rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)]">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-[var(--to-border)] text-xs text-[var(--to-text-muted)]">
              <tr>
                <th className="px-4 py-3 font-semibold">Interview</th>
                <th className="px-4 py-3 font-semibold">Mode</th>
                <th className="px-4 py-3 font-semibold">Difficulty</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold">Score</th>
                <th className="px-4 py-3 font-semibold">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--to-border)]">
              {!loading && items.length === 0 && (
                <tr><td colSpan={6} className="px-4 py-8 text-center text-sm text-[var(--to-text-muted)]">No mock interviews found.</td></tr>
              )}
              {items.map((item) => (
                <tr key={item.id}>
                  <td className="px-4 py-3 font-medium text-[var(--to-text)]">{item.title}</td>
                  <td className="px-4 py-3 capitalize text-[var(--to-text-muted)]">{item.interview_type}</td>
                  <td className="px-4 py-3 capitalize text-[var(--to-text-muted)]">{item.difficulty}</td>
                  <td className="px-4 py-3 capitalize text-[var(--to-text-muted)]">{item.status.replace('_', ' ')}</td>
                  <td className="px-4 py-3 font-semibold text-[var(--to-text)]">{item.overall_score != null ? `${item.overall_score}/10` : '—'}</td>
                  <td className="px-4 py-3">
                    {item.status === 'completed' || item.status === 'expired' ? (
                      <Link to={`/mock-interviews/${item.id}/report`} className="text-xs font-semibold text-[var(--to-primary)] hover:underline">Report</Link>
                    ) : (
                      <Link to={`/mock-interviews/${item.id}`} className="text-xs font-semibold text-[var(--to-primary)] hover:underline">Resume</Link>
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
            <button type="button" disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="rounded-lg border border-[var(--to-border)] px-3 py-1 disabled:opacity-40">Previous</button>
            <button type="button" disabled={page * 10 >= total} onClick={() => setPage((p) => p + 1)} className="rounded-lg border border-[var(--to-border)] px-3 py-1 disabled:opacity-40">Next</button>
          </div>
        </div>
      </div>
    </AppLayout>
  )
}
