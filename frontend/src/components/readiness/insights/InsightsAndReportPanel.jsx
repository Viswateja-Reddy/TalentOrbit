import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Download,
  FileText,
  Printer,
  Sparkles,
} from 'lucide-react'
import { ROUTES } from '../../../constants/routes.js'
import {
  downloadReadinessReport,
  generateReadinessInsights,
  getReadinessInsights,
} from '../../../services/readinessService.js'

const SUB_TABS = [
  { id: 'summary', label: 'Executive Summary' },
  { id: 'performance', label: 'Performance Intelligence' },
  { id: 'plan', label: 'Improvement Plan' },
  { id: 'recommendations', label: 'Career Recommendations' },
  { id: 'reports', label: 'Report Center' },
]

export default function InsightsAndReportPanel({ roleId, companyId, onError, onNotice }) {
  const [subTab, setSubTab] = useState('summary')
  const [data, setData] = useState(null)
  const [aiConsent, setAiConsent] = useState(false)
  const [loading, setLoading] = useState(false)
  const [exporting, setExporting] = useState('')

  useEffect(() => {
    if (!roleId) return
    setLoading(true)
    getReadinessInsights({ role_id: roleId, company_id: companyId || undefined })
      .then((res) => setData(res))
      .catch((err) => onError?.(err?.response?.data?.detail || 'Could not load readiness insights.'))
      .finally(() => setLoading(false))
  }, [roleId, companyId, onError])

  async function handleGenerateAI() {
    if (!roleId) return
    setLoading(true)
    try {
      const res = await generateReadinessInsights({
        role_id: roleId,
        company_id: companyId || null,
        ai_consent: aiConsent,
      })
      setData(res)
      onNotice?.(res.executive_summary?.source === 'ai_groq' ? 'AI executive summary generated.' : 'Deterministic executive summary refreshed.')
    } catch (err) {
      onError?.(err?.response?.data?.detail || 'Could not generate insights.')
    } finally {
      setLoading(false)
    }
  }

  async function handleExport(fmt) {
    setExporting(fmt)
    try {
      await downloadReadinessReport(fmt, { role_id: roleId, company_id: companyId || undefined })
      onNotice?.(`Downloaded ${fmt.toUpperCase()} readiness report.`)
    } catch (err) {
      onError?.(err?.response?.data?.detail || `Could not export ${fmt.toUpperCase()} report.`)
    } finally {
      setExporting('')
    }
  }

  if (loading && !data) {
    return <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-8 text-center text-xs text-[var(--to-text-muted)]">Loading personalized readiness insights…</div>
  }
  if (!data) return null

  const sc = data.scorecard || {}
  const es = data.executive_summary || {}
  const perf = data.performance_intelligence || {}

  return (
    <div className="space-y-5 text-xs">
      {/* Sub-tabs */}
      <div role="tablist" aria-label="Insights and report sections" className="flex flex-wrap gap-1.5 border-b border-[var(--to-border)] pb-2 print:hidden">
        {SUB_TABS.map((t) => (
          <button
            key={t.id}
            role="tab"
            type="button"
            aria-selected={subTab === t.id}
            onClick={() => setSubTab(t.id)}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              subTab === t.id ? 'bg-[var(--to-primary)] text-white' : 'text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)]'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* SUB-TAB 1: EXECUTIVE SUMMARY */}
      {subTab === 'summary' && (
        <div className="space-y-5">
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-[var(--to-text)]">{es.headline}</h2>
                <span className="mt-1 inline-block rounded-full bg-indigo-500/10 px-2.5 py-0.5 text-[10px] font-semibold text-indigo-700 dark:text-indigo-300">
                  Source: {es.source === 'ai_groq' ? 'Groq AI' : 'Deterministic Engine'}
                </span>
              </div>
              <div className="flex flex-wrap items-center gap-2 print:hidden">
                <label className="inline-flex items-center gap-1.5 text-[11px] text-[var(--to-text-muted)]">
                  <input type="checkbox" checked={aiConsent} onChange={(e) => setAiConsent(e.target.checked)} className="h-3.5 w-3.5 accent-[var(--to-primary)]" />
                  AI consent
                </label>
                <button type="button" disabled={loading} onClick={handleGenerateAI} className="inline-flex items-center gap-1 rounded-lg bg-[var(--to-primary)] px-3 py-1.5 font-semibold text-white">
                  <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                  Refresh Summary
                </button>
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-4">
              <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5">
                <p className="text-[10px] text-[var(--to-text-muted)]">Readiness</p>
                <p className="font-display text-2xl font-bold text-[var(--to-primary)]">{sc.readiness_score != null ? `${sc.readiness_score}%` : '—'}</p>
              </div>
              <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5">
                <p className="text-[10px] text-[var(--to-text-muted)]">Preparation</p>
                <p className="font-display text-2xl font-bold text-teal-600">{sc.preparation_progress}%</p>
              </div>
              <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5">
                <p className="text-[10px] text-[var(--to-text-muted)]">Confidence</p>
                <p className="font-display text-2xl font-bold text-[var(--to-text)]">{sc.confidence_score}%</p>
              </div>
              <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5">
                <p className="text-[10px] text-[var(--to-text-muted)]">Missing Skills</p>
                <p className="font-display text-2xl font-bold text-amber-600">{sc.missing_skills_count}</p>
              </div>
            </div>

            <p className="text-xs leading-relaxed text-[var(--to-text-muted)]">{es.summary}</p>
            <ul className="space-y-1.5">
              {(es.key_takeaways || []).map((tk, i) => (
                <li key={i} className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" aria-hidden="true" />
                  <span>{tk}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 space-y-2">
              <h3 className="font-semibold text-emerald-700 dark:text-emerald-300">Verified Strengths ({data.strengths.length})</h3>
              {data.strengths.length === 0 ? (
                <p className="text-[var(--to-text-muted)]">Complete assessments or interviews to verify strengths.</p>
              ) : (
                <ul className="space-y-1.5">
                  {data.strengths.map((s) => (
                    <li key={s.skill_id} className="flex justify-between rounded-lg bg-emerald-500/10 px-3 py-1.5">
                      <span className="font-medium">{s.skill_name}</span>
                      <span className="font-bold">{Math.round(s.current_proficiency)}%</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 space-y-2">
              <h3 className="flex items-center gap-1 font-semibold text-amber-700 dark:text-amber-300">
                <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
                Weaknesses & Root Cause ({data.weaknesses.length})
              </h3>
              <ul className="space-y-2">
                {data.weaknesses.slice(0, 4).map((w) => (
                  <li key={w.skill_id} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] p-2.5">
                    <div className="flex justify-between font-semibold">
                      <span>{w.skill_name}</span>
                      <span className="text-amber-600">Gap -{Math.round(w.gap)} pts</span>
                    </div>
                    <p className="mt-0.5 text-[10px] text-[var(--to-text-muted)]">{w.root_cause}</p>
                    <p className="mt-0.5 text-[10px] text-teal-700 dark:text-teal-300">{w.recommended_action}</p>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* SUB-TAB 2: PERFORMANCE INTELLIGENCE */}
      {subTab === 'performance' && (
        <div className="space-y-5">
          <div className="grid gap-4 md:grid-cols-3">
            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 space-y-2">
              <h3 className="font-semibold text-[var(--to-text)]">Practice Assessments</h3>
              <p className="font-display text-2xl font-bold text-indigo-600">{perf.assessments?.completed_count ?? 0}</p>
              <p className="text-[11px] text-[var(--to-text-muted)]">Average score: {perf.assessments?.average_score != null ? `${perf.assessments.average_score}%` : '—'}</p>
            </div>
            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 space-y-2">
              <h3 className="font-semibold text-[var(--to-text)]">Mock Interviews</h3>
              <p className="font-display text-2xl font-bold text-teal-600">{perf.interviews?.completed_count ?? 0}</p>
              <p className="text-[11px] text-[var(--to-text-muted)]">Average score: {perf.interviews?.average_score != null ? `${perf.interviews.average_score}%` : '—'}</p>
            </div>
            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 space-y-2">
              <h3 className="font-semibold text-[var(--to-text)]">Roadmap Tasks</h3>
              <p className="font-display text-2xl font-bold text-emerald-600">{perf.roadmap?.tasks_completed ?? 0}/{perf.roadmap?.tasks_total ?? 0}</p>
              <p className="text-[11px] text-[var(--to-text-muted)]">Across {perf.roadmap?.roadmaps_count ?? 0} roadmap(s)</p>
            </div>
          </div>

          {data.history_points?.length > 0 && (
            <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
              <h3 className="text-sm font-semibold text-[var(--to-text)]">Historical Readiness Trend</h3>
              <div className="mt-3 h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.history_points}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                    <XAxis dataKey="created_at" tickFormatter={(v) => String(v || '').slice(0, 10)} tick={{ fontSize: 10 }} />
                    <YAxis domain={[0, 100]} />
                    <Tooltip />
                    <Line type="monotone" dataKey="readiness_score" name="Readiness %" stroke="#4f46e5" strokeWidth={2.5} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5">
            <h3 className="text-sm font-semibold text-[var(--to-text)]">Alternative Career Paths Fit</h3>
            <div className="mt-3 h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.alternative_paths || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                  <XAxis dataKey="role_title" tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Bar dataKey="readiness_score" name="Readiness %" fill="#0d9488" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* SUB-TAB 3: IMPROVEMENT PLAN (PRIORITY MATRIX + 7/14/30 DAY) */}
      {subTab === 'plan' && (
        <div className="space-y-5">
          <div className="grid gap-3 md:grid-cols-2">
            {[
              { key: 'quick_wins', title: 'Quick Wins (High Impact · Small Gap)', cls: 'border-emerald-500/30 bg-emerald-500/5' },
              { key: 'critical_investments', title: 'Critical Investments (High Impact · Large Gap)', cls: 'border-amber-500/30 bg-amber-500/5' },
              { key: 'maintain', title: 'Maintain (Meeting Target)', cls: 'border-indigo-500/30 bg-indigo-500/5' },
              { key: 'later_low_impact', title: 'Later / Lower Impact', cls: 'border-[var(--to-border)] bg-[var(--to-bg)]' },
            ].map((q) => (
              <div key={q.key} className={`rounded-xl border p-4 space-y-2 ${q.cls}`}>
                <h3 className="font-semibold text-[var(--to-text)]">{q.title}</h3>
                <div className="flex flex-wrap gap-1.5">
                  {(data.priority_matrix?.[q.key] || []).map((sk) => (
                    <span key={sk.skill_id} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-surface)] px-2 py-0.5 text-[10px]">
                      {sk.skill_name} {sk.gap > 0 ? `(-${Math.round(sk.gap)})` : '✓'}
                    </span>
                  ))}
                  {!(data.priority_matrix?.[q.key] || []).length && <span className="text-[11px] text-[var(--to-text-muted)]">None</span>}
                </div>
              </div>
            ))}
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            {[
              { key: 'days_7', title: '7-Day Action Plan' },
              { key: 'days_14', title: '14-Day Action Plan' },
              { key: 'days_30', title: '30-Day Action Plan' },
            ].map((p) => (
              <div key={p.key} className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4 space-y-2">
                <h3 className="font-semibold text-[var(--to-primary)]">{p.title}</h3>
                <ul className="space-y-2 text-[11px]">
                  {(data.action_plans?.[p.key] || []).map((step, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-600" aria-hidden="true" />
                      <span>{step}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* SUB-TAB 4: CAREER RECOMMENDATIONS (PROJECTS & RESOURCES) */}
      {subTab === 'recommendations' && (
        <div className="space-y-5">
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-3">
            <h3 className="text-sm font-semibold text-[var(--to-text)]">Recommended Portfolio Projects</h3>
            <div className="grid gap-3 md:grid-cols-2">
              {(data.recommended_projects || []).map((pr) => (
                <div key={pr.project_id} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5 space-y-1.5">
                  <div className="flex justify-between gap-2 font-semibold">
                    <span>{pr.title}</span>
                    <span className="text-[10px] text-[var(--to-text-muted)]">~{pr.estimated_hours}h</span>
                  </div>
                  <p className="text-[11px] text-[var(--to-text-muted)]">{pr.description}</p>
                  <p className="text-[10px] text-teal-700 dark:text-teal-300">{(pr.skills || []).join(' · ')}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <Link to={ROUTES.ROADMAPS} className="inline-flex items-center gap-1 rounded-xl bg-[var(--to-primary)] px-3.5 py-2 font-semibold text-white">
              Open Roadmaps <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
            <Link to={ROUTES.ASSESSMENTS} className="inline-flex items-center gap-1 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 font-semibold">
              Practice Assessments <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
            <Link to={ROUTES.INTERVIEWS} className="inline-flex items-center gap-1 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] px-3.5 py-2 font-semibold">
              Mock Interviews <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>
      )}

      {/* SUB-TAB 5: REPORT CENTER (MULTI-PAGE PDF / CSV / JSON) */}
      {subTab === 'reports' && (
        <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6 space-y-4">
          <div className="flex items-start gap-3">
            <FileText className="mt-0.5 h-6 w-6 text-[var(--to-primary)]" aria-hidden="true" />
            <div>
              <h2 className="text-base font-semibold text-[var(--to-text)]">Career Readiness Report Center</h2>
              <p className="text-xs text-[var(--to-text-muted)]">
                Download a complete multi-page report containing your executive summary, scorecard, vector component breakdown charts, strengths, weaknesses & root cause analysis, 7/14/30-day action plan, recommended projects, and methodology.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap gap-2.5">
            <button
              type="button"
              disabled={exporting === 'pdf'}
              onClick={() => handleExport('pdf')}
              className="inline-flex items-center gap-2 rounded-xl bg-[var(--to-primary)] px-4 py-2 font-semibold text-white hover:opacity-90 disabled:opacity-50"
            >
              <Download className="h-4 w-4" aria-hidden="true" />
              {exporting === 'pdf' ? 'Generating PDF…' : 'Download Multi-Page PDF'}
            </button>
            <button
              type="button"
              disabled={exporting === 'csv'}
              onClick={() => handleExport('csv')}
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--to-border)] px-4 py-2 font-semibold hover:bg-[var(--to-surface-elevated)]"
            >
              <Download className="h-4 w-4" aria-hidden="true" />
              Download CSV
            </button>
            <button
              type="button"
              disabled={exporting === 'json'}
              onClick={() => handleExport('json')}
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--to-border)] px-4 py-2 font-semibold hover:bg-[var(--to-surface-elevated)]"
            >
              <Download className="h-4 w-4" aria-hidden="true" />
              Download JSON
            </button>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-2 rounded-xl border border-[var(--to-border)] px-4 py-2 font-semibold hover:bg-[var(--to-surface-elevated)] print:hidden"
            >
              <Printer className="h-4 w-4" aria-hidden="true" />
              Print View
            </button>
          </div>

          <p className="text-[11px] text-[var(--to-text-muted)]">
            Weights: 45% role-specific demonstrated skills, 20% assessments, 15% interviews, 10% roadmap progress, 5% evaluated projects, 5% learning consistency. Missing components are excluded and remaining weights normalized rather than treated as zeros.
          </p>
          <p className="text-[11px] text-[var(--to-text-muted)]">{data.disclaimer}</p>
        </div>
      )}
    </div>
  )
}
