import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { ArrowLeft, BarChart3 } from 'lucide-react'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import { getAssessmentAnalytics } from '../services/assessmentService.js'

export default function AssessmentAnalytics() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getAssessmentAnalytics()
      .then((res) => setData(res))
      .finally(() => setLoading(false))
  }, [])

  return (
    <AppLayout title="Assessment Analytics">
      <div className="mx-auto max-w-6xl space-y-6">
        <div>
          <Link to={ROUTES.PRACTICE_TESTS} className="inline-flex items-center gap-1.5 text-xs text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Back to Practice Tests
          </Link>
          <h1 className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">Performance Analytics</h1>
          <p className="text-sm text-[var(--to-text-muted)]">
            Derived strictly from your completed assessment attempts.
          </p>
        </div>

        {!loading && !data?.has_data ? (
          <div className="rounded-2xl border border-dashed border-[var(--to-border)] bg-[var(--to-surface)] p-12 text-center">
            <BarChart3 className="mx-auto h-10 w-10 text-[var(--to-text-muted)]" aria-hidden="true" />
            <h2 className="mt-3 font-semibold text-[var(--to-text)]">No analytics data yet</h2>
            <p className="mt-1 text-sm text-[var(--to-text-muted)]">
              Complete at least one practice test to view score trends, weighted accuracy, and skill breakdowns.
            </p>
            <Link to={ROUTES.PRACTICE_TESTS_CREATE} className="mt-4 inline-flex rounded-xl bg-[var(--to-primary)] px-4 py-2 text-sm font-semibold text-white">
              Create practice test
            </Link>
          </div>
        ) : data && (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <p className="text-xs text-[var(--to-text-muted)]">Completed tests</p>
                <p className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">{data.completed_count}</p>
              </div>
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <p className="text-xs text-[var(--to-text-muted)]">Average test score</p>
                <p className="mt-1 font-display text-2xl font-bold text-[var(--to-primary)]">{data.average_score}%</p>
              </div>
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <p className="text-xs text-[var(--to-text-muted)]">Question-weighted accuracy</p>
                <p className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">{data.weighted_overall_accuracy}%</p>
              </div>
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <p className="text-xs text-[var(--to-text-muted)]">Best score</p>
                <p className="mt-1 font-display text-2xl font-bold text-[var(--to-text)]">{data.best_score}%</p>
              </div>
            </div>

            <div className="grid gap-5 lg:grid-cols-2">
              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Score trend over time</h2>
                <div className="mt-3 h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={data.trend}>
                      <XAxis dataKey="title" hide />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Line type="monotone" dataKey="score" stroke="#6366f1" strokeWidth={2.5} dot={{ r: 4 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
                <h2 className="text-sm font-semibold text-[var(--to-text)]">Skill performance (%)</h2>
                <div className="mt-3 h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.skill_breakdown.slice(0, 8)}>
                      <XAxis dataKey="skill_name" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="score_percentage" fill="#14b8a6" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </>
        )}
      </div>
    </AppLayout>
  )
}
