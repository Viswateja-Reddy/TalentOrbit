import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { ArrowRight, Brain, CheckCircle2, Clock, Compass, Sparkles } from 'lucide-react'
import { ROUTES } from '../../../constants/routes.js'
import {
  analyzeCareerTransition,
  getTransitionAdvisor,
} from '../../../services/readinessService.js'

const SUB_TABS = [
  { id: 'overview', label: 'Transition Overview' },
  { id: 'skills', label: 'Skill Comparison' },
  { id: 'path', label: 'Transition Path' },
  { id: 'effort', label: 'Effort & Timeline' },
  { id: 'advisor', label: 'AI Advisor' },
]

function statusBadge(status) {
  const map = {
    meeting_target: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300',
    below_target: 'bg-amber-500/15 text-amber-700 dark:text-amber-300',
    unverified: 'bg-indigo-500/15 text-indigo-700 dark:text-indigo-300',
    missing: 'bg-red-500/15 text-red-700 dark:text-red-300',
  }
  return (
    <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold capitalize ${map[status] || map.missing}`}>
      {String(status || 'missing').replaceAll('_', ' ')}
    </span>
  )
}

function InteractiveVenn({ currentTitle, targetTitle, uniqueCount, sharedCount, newCount, activeFilter, onSelect }) {
  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 420 200" className="w-full max-w-md" role="img" aria-label="Skill overlap Venn diagram">
        <g
          onClick={() => onSelect(activeFilter === 'transferable_unique' ? 'all' : 'transferable_unique')}
          className="cursor-pointer"
        >
          <circle
            cx="150"
            cy="105"
            r="74"
            fill={activeFilter === 'transferable_unique' ? '#4f46e5' : '#6366f1'}
            fillOpacity={activeFilter === 'transferable_unique' ? '0.45' : '0.24'}
            stroke="#4f46e5"
            strokeWidth={activeFilter === 'transferable_unique' ? '3' : '1.5'}
          />
          <text x="108" y="96" textAnchor="middle" className="fill-[var(--to-text)] font-heading text-xl font-bold">
            {uniqueCount}
          </text>
          <text x="108" y="114" textAnchor="middle" className="fill-[var(--to-text-muted)] text-[10px]">
            Unique
          </text>
        </g>
        <g
          onClick={() => onSelect(activeFilter === 'new_required' ? 'all' : 'new_required')}
          className="cursor-pointer"
        >
          <circle
            cx="270"
            cy="105"
            r="74"
            fill={activeFilter === 'new_required' ? '#0d9488' : '#14b8a6'}
            fillOpacity={activeFilter === 'new_required' ? '0.45' : '0.24'}
            stroke="#0d9488"
            strokeWidth={activeFilter === 'new_required' ? '3' : '1.5'}
          />
          <text x="312" y="96" textAnchor="middle" className="fill-[var(--to-text)] font-heading text-xl font-bold">
            {newCount}
          </text>
          <text x="312" y="114" textAnchor="middle" className="fill-[var(--to-text-muted)] text-[10px]">
            New Needed
          </text>
        </g>
        <g
          onClick={() => onSelect(activeFilter === 'shared' ? 'all' : 'shared')}
          className="cursor-pointer"
        >
          <rect
            x="178"
            y="78"
            width="64"
            height="54"
            rx="16"
            fill={activeFilter === 'shared' ? '#10b981' : '#0f172a'}
            fillOpacity={activeFilter === 'shared' ? '0.35' : '0.06'}
            stroke="#10b981"
            strokeWidth={activeFilter === 'shared' ? '2.5' : '1.2'}
          />
          <text x="210" y="102" textAnchor="middle" className="fill-[var(--to-text)] font-heading text-xl font-bold">
            {sharedCount}
          </text>
          <text x="210" y="118" textAnchor="middle" className="fill-[var(--to-text-muted)] text-[10px]">
            Shared
          </text>
        </g>
        <text x="118" y="20" textAnchor="middle" className="fill-[var(--to-text)] text-[10px] font-semibold">
          {currentTitle.slice(0, 26)}
        </text>
        <text x="302" y="20" textAnchor="middle" className="fill-[var(--to-text)] text-[10px] font-semibold">
          {targetTitle.slice(0, 26)}
        </text>
      </svg>
      <p className="text-[11px] text-[var(--to-text-muted)]">
        Click a region to filter skills ({activeFilter === 'all' ? 'showing all' : `filtered: ${activeFilter.replaceAll('_', ' ')}`}).
      </p>
    </div>
  )
}

export default function TransitionAnalyzer({ roles, transitionFrom, setTransitionFrom, transitionTo, setTransitionTo, onError }) {
  const [subTab, setSubTab] = useState('overview')
  const [weeklyHours, setWeeklyHours] = useState(10)
  const [result, setResult] = useState(null)
  const [vennFilter, setVennFilter] = useState('all')
  const [aiConsent, setAiConsent] = useState(false)
  const [advisor, setAdvisor] = useState(null)
  const [busy, setBusy] = useState(false)
  const [advisorBusy, setAdvisorBusy] = useState(false)

  async function runAnalysis(hrs = weeklyHours) {
    if (!transitionFrom || !transitionTo) return
    setBusy(true)
    onError?.('')
    try {
      const res = await analyzeCareerTransition(transitionFrom, transitionTo, hrs)
      setResult(res)
      setVennFilter('all')
      setAdvisor(null)
    } catch (err) {
      onError?.(err?.response?.data?.detail || 'Could not analyze role transition.')
    } finally {
      setBusy(false)
    }
  }

  async function runAdvisor() {
    if (!transitionFrom || !transitionTo) return
    setAdvisorBusy(true)
    onError?.('')
    try {
      const res = await getTransitionAdvisor(transitionFrom, transitionTo, weeklyHours, aiConsent)
      setAdvisor(res)
    } catch (err) {
      onError?.(err?.response?.data?.detail || 'Could not generate transition advice.')
    } finally {
      setAdvisorBusy(false)
    }
  }

  const combinedSkills = result
    ? [
        ...(result.shared_skills || []),
        ...(result.new_required_skills || []),
        ...(result.transferable_unique_skills || []),
      ].filter((s) => vennFilter === 'all' || s.group === vennFilter)
    : []

  return (
    <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4 text-xs">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-semibold text-[var(--to-text)] flex items-center gap-2">
            <Compass className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
            Career Transition Analyzer
          </h2>
          <p className="text-[11px] text-[var(--to-text-muted)]">
            Compare exact skill overlap, Career Twin readiness, prerequisites, effort timeline, and AI guidance.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={transitionFrom}
            onChange={(e) => setTransitionFrom(e.target.value)}
            aria-label="Current role"
            className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5"
          >
            {roles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
          </select>
          <span className="text-[var(--to-text-muted)]">→</span>
          <select
            value={transitionTo}
            onChange={(e) => setTransitionTo(e.target.value)}
            aria-label="Transition target role"
            className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5"
          >
            {roles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
          </select>
          <button
            type="button"
            disabled={busy}
            onClick={() => runAnalysis()}
            className="rounded-lg bg-[var(--to-primary)] px-3.5 py-1.5 font-semibold text-white hover:opacity-90 disabled:opacity-50"
          >
            {busy ? 'Analyzing…' : 'Analyze Transition'}
          </button>
        </div>
      </div>

      {!result ? (
        <div className="rounded-xl border border-dashed border-[var(--to-border)] p-6 text-center text-[var(--to-text-muted)]">
          Select a source and target role above, then click <strong>Analyze Transition</strong> to inspect skill overlap, Venn diagram, learning sequence, and effort estimate.
        </div>
      ) : (
        <div className="space-y-4">
          {/* Sub-tabs */}
          <div role="tablist" aria-label="Transition analyzer sections" className="flex flex-wrap gap-1.5 border-b border-[var(--to-border)] pb-2">
            {SUB_TABS.map((t) => (
              <button
                key={t.id}
                role="tab"
                type="button"
                aria-selected={subTab === t.id}
                onClick={() => setSubTab(t.id)}
                className={`rounded-lg px-3 py-1.5 text-[11px] font-semibold transition ${
                  subTab === t.id
                    ? 'bg-[var(--to-primary)] text-white'
                    : 'text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)]'
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          {/* SUB-TAB 1: OVERVIEW */}
          {subTab === 'overview' && (
            <div className="space-y-5">
              <div className="grid gap-4 lg:grid-cols-4">
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5">
                  <p className="text-[11px] text-[var(--to-text-muted)]">Weighted Skill Overlap</p>
                  <p className="mt-1 font-display text-2xl font-bold text-[var(--to-primary)]">{result.weighted_overlap_pct}%</p>
                  <p className="text-[10px] text-[var(--to-text-muted)]">{result.shared_count} shared · {result.additional_count} new</p>
                </div>
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5">
                  <p className="text-[11px] text-[var(--to-text-muted)]">Complexity Index</p>
                  <p className="mt-1 font-display text-2xl font-bold text-amber-600">{result.complexity.score}/100</p>
                  <p className="text-[10px] capitalize text-[var(--to-text-muted)]">{result.complexity.band.replaceAll('_', ' ')}</p>
                </div>
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5">
                  <p className="text-[11px] text-[var(--to-text-muted)]">Estimated Effort</p>
                  <p className="mt-1 font-display text-2xl font-bold text-teal-600">~{result.effort.total_estimated_hours}h</p>
                  <p className="text-[10px] text-[var(--to-text-muted)]">~{result.effort.estimated_weeks} wks @ {result.effort.weekly_hours}h/wk</p>
                </div>
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3.5">
                  <p className="text-[11px] text-[var(--to-text-muted)]">Meeting Target</p>
                  <p className="mt-1 font-display text-2xl font-bold text-emerald-600">
                    {result.summary_metrics.meeting_target}/{result.summary_metrics.total_target_skills}
                  </p>
                  <p className="text-[10px] text-[var(--to-text-muted)]">{result.summary_metrics.unverified} unverified</p>
                </div>
              </div>

              <div className="grid gap-5 lg:grid-cols-2">
                <InteractiveVenn
                  currentTitle={result.current_role.title}
                  targetTitle={result.target_role.title}
                  uniqueCount={result.transferable_unique_count}
                  sharedCount={result.shared_count}
                  newCount={result.additional_count}
                  activeFilter={vennFilter}
                  onSelect={setVennFilter}
                />
                {result.category_flow?.length > 0 && (
                  <div className="h-56">
                    <p className="mb-1 font-semibold text-[var(--to-text)]">Category Skill Flow</p>
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={result.category_flow} layout="vertical">
                        <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                        <XAxis type="number" allowDecimals={false} />
                        <YAxis type="category" dataKey="category" width={110} tick={{ fontSize: 10 }} />
                        <Tooltip />
                        <Legend wrapperStyle={{ fontSize: 10 }} />
                        <Bar dataKey="shared" stackId="a" name="Shared" fill="#10b981" />
                        <Bar dataKey="new_required" stackId="a" name="New Required" fill="#0d9488" />
                        <Bar dataKey="transferable_unique" stackId="a" name="Current Unique" fill="#6366f1" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>

              {/* 3-Column FULL Skill Lists */}
              <div className="grid gap-3 md:grid-cols-3">
                <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-3.5">
                  <h3 className="font-semibold text-emerald-700 dark:text-emerald-300">
                    Shared Skills ({result.shared_count})
                  </h3>
                  <ul className="mt-2 space-y-1">
                    {result.shared_skills.map((s) => (
                      <li key={s.skill_id} className="flex items-center justify-between gap-1 text-[11px]">
                        <span>{s.skill_name}</span>
                        <span className="text-[var(--to-text-muted)]">{s.user_demonstrated != null ? `${Math.round(s.user_demonstrated)}%` : '—'} / {Math.round(s.target_proficiency)}%</span>
                      </li>
                    ))}
                    {result.shared_skills.length === 0 && <li className="text-[var(--to-text-muted)]">None</li>}
                  </ul>
                </div>

                <div className="rounded-xl border border-teal-500/30 bg-teal-500/5 p-3.5">
                  <h3 className="font-semibold text-teal-700 dark:text-teal-300">
                    New Required Skills ({result.additional_count})
                  </h3>
                  <ul className="mt-2 space-y-1">
                    {result.new_required_skills.map((s) => (
                      <li key={s.skill_id} className="flex items-center justify-between gap-1 text-[11px]">
                        <span>{s.skill_name}</span>
                        <span className="text-[var(--to-text-muted)]">~{s.estimated_hours}h</span>
                      </li>
                    ))}
                    {result.new_required_skills.length === 0 && <li className="text-[var(--to-text-muted)]">None</li>}
                  </ul>
                </div>

                <div className="rounded-xl border border-indigo-500/30 bg-indigo-500/5 p-3.5">
                  <h3 className="font-semibold text-indigo-700 dark:text-indigo-300">
                    Transferable Unique ({result.transferable_unique_count})
                  </h3>
                  <ul className="mt-2 space-y-1">
                    {result.transferable_unique_skills.map((s) => (
                      <li key={s.skill_id} className="flex items-center justify-between gap-1 text-[11px]">
                        <span>{s.skill_name}</span>
                        <span className="text-[var(--to-text-muted)]">{s.category}</span>
                      </li>
                    ))}
                    {result.transferable_unique_skills.length === 0 && <li className="text-[var(--to-text-muted)]">None</li>}
                  </ul>
                </div>
              </div>

              {/* Cross-module actions */}
              <div className="flex flex-wrap gap-2 pt-1">
                <Link to={ROUTES.CAREER_TWIN} className="inline-flex items-center gap-1 rounded-lg border border-[var(--to-border)] px-3 py-1.5 font-semibold hover:bg-[var(--to-surface-elevated)]">
                  Career Twin <ArrowRight className="h-3 w-3" aria-hidden="true" />
                </Link>
                <Link to={ROUTES.ROADMAPS} className="inline-flex items-center gap-1 rounded-lg border border-[var(--to-border)] px-3 py-1.5 font-semibold hover:bg-[var(--to-surface-elevated)]">
                  Learning Roadmap <ArrowRight className="h-3 w-3" aria-hidden="true" />
                </Link>
                <Link to={ROUTES.ASSESSMENTS} className="inline-flex items-center gap-1 rounded-lg border border-[var(--to-border)] px-3 py-1.5 font-semibold hover:bg-[var(--to-surface-elevated)]">
                  Practice Tests <ArrowRight className="h-3 w-3" aria-hidden="true" />
                </Link>
                <Link to={ROUTES.INTERVIEWS} className="inline-flex items-center gap-1 rounded-lg border border-[var(--to-border)] px-3 py-1.5 font-semibold hover:bg-[var(--to-surface-elevated)]">
                  Mock Interviews <ArrowRight className="h-3 w-3" aria-hidden="true" />
                </Link>
              </div>
            </div>
          )}

          {/* SUB-TAB 2: PERSONALIZED SKILL COMPARISON TABLE */}
          {subTab === 'skills' && (
            <div className="space-y-3">
              <div className="flex flex-wrap gap-1.5">
                {['all', 'shared', 'new_required', 'transferable_unique'].map((f) => (
                  <button
                    key={f}
                    type="button"
                    onClick={() => setVennFilter(f)}
                    className={`rounded-full px-2.5 py-1 text-[10px] font-semibold capitalize ${
                      vennFilter === f ? 'bg-[var(--to-primary)] text-white' : 'border border-[var(--to-border)] text-[var(--to-text-muted)]'
                    }`}
                  >
                    {f.replaceAll('_', ' ')}
                  </button>
                ))}
              </div>
              <div className="overflow-x-auto rounded-xl border border-[var(--to-border)]">
                <table className="w-full text-left text-[11px]">
                  <thead className="border-b border-[var(--to-border)] bg-[var(--to-bg)] text-[var(--to-text-muted)]">
                    <tr>
                      <th className="p-2.5">Skill</th>
                      <th className="p-2.5">Group</th>
                      <th className="p-2.5">Self</th>
                      <th className="p-2.5">Demonstrated</th>
                      <th className="p-2.5">Target</th>
                      <th className="p-2.5">Gap</th>
                      <th className="p-2.5">Status</th>
                      <th className="p-2.5">Missing Prereqs</th>
                      <th className="p-2.5">Est. Hrs</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--to-border)]">
                    {combinedSkills.map((s) => (
                      <tr key={`${s.group}-${s.skill_id}`}>
                        <td className="p-2.5 font-semibold text-[var(--to-text)]">{s.skill_name}</td>
                        <td className="p-2.5 capitalize text-[var(--to-text-muted)]">{s.group.replaceAll('_', ' ')}</td>
                        <td className="p-2.5">{s.user_self_reported != null ? `${Math.round(s.user_self_reported)}%` : '—'}</td>
                        <td className="p-2.5 font-semibold">{s.user_demonstrated != null ? `${Math.round(s.user_demonstrated)}%` : '—'}</td>
                        <td className="p-2.5">{Math.round(s.target_proficiency)}%</td>
                        <td className="p-2.5 text-amber-700 dark:text-amber-300">{s.proficiency_gap > 0 ? `-${Math.round(s.proficiency_gap)}` : '0'}</td>
                        <td className="p-2.5">{statusBadge(s.status)}</td>
                        <td className="p-2.5 text-[var(--to-text-muted)]">{s.missing_prerequisites?.length ? s.missing_prerequisites.join(', ') : '—'}</td>
                        <td className="p-2.5">{s.estimated_hours}h</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* SUB-TAB 3: PREREQUISITE-AWARE TRANSITION PATH */}
          {subTab === 'path' && (
            <div className="space-y-3">
              {result.learning_sequence.map((st) => (
                <div key={st.stage_number} className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="font-semibold text-[var(--to-text)]">{st.title}</h3>
                      <p className="text-[11px] text-[var(--to-text-muted)]">{st.description}</p>
                    </div>
                    <span className="inline-flex items-center gap-1 rounded-full bg-indigo-500/10 px-2.5 py-0.5 text-[10px] font-semibold text-indigo-700 dark:text-indigo-300">
                      <Clock className="h-3 w-3" aria-hidden="true" /> ~{st.estimated_hours}h
                    </span>
                  </div>
                  {st.skills?.length > 0 && (
                    <div className="mt-2.5 flex flex-wrap gap-1.5">
                      {st.skills.map((sk) => (
                        <span key={sk.skill_id} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-surface)] px-2 py-1 text-[10px]">
                          <strong>{sk.skill_name}</strong> ({sk.estimated_hours}h)
                          {sk.missing_prerequisites?.length ? ` · prereq: ${sk.missing_prerequisites.join(', ')}` : ''}
                        </span>
                      ))}
                    </div>
                  )}
                  {st.projects?.length > 0 && (
                    <ul className="mt-2.5 space-y-1.5">
                      {st.projects.map((p) => (
                        <li key={p.project_id} className="flex items-center justify-between rounded-lg border border-[var(--to-border)] bg-[var(--to-surface)] px-3 py-1.5 text-[11px]">
                          <span className="font-medium">{p.title}</span>
                          <span className="text-[var(--to-text-muted)]">{p.difficulty} · ~{p.estimated_hours}h</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* SUB-TAB 4: EFFORT & TIMELINE CALCULATOR */}
          {subTab === 'effort' && (
            <div className="space-y-4">
              <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-[var(--to-text)]">Weekly Study Commitment: {weeklyHours} hrs/week</span>
                  <button type="button" onClick={() => runAnalysis(weeklyHours)} className="rounded-lg bg-[var(--to-primary)] px-3 py-1 text-[11px] font-semibold text-white">
                    Recalculate
                  </button>
                </div>
                <input
                  type="range"
                  min={2}
                  max={40}
                  value={weeklyHours}
                  onChange={(e) => setWeeklyHours(Number(e.target.value))}
                  aria-label="Weekly study hours"
                  className="w-full accent-[var(--to-primary)]"
                />
                <div className="grid gap-2.5 sm:grid-cols-4">
                  {result.effort.schedule_options.map((opt) => (
                    <div key={opt.weekly_hours} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-surface)] p-3 text-center">
                      <p className="text-[10px] text-[var(--to-text-muted)]">{opt.weekly_hours} hrs/week</p>
                      <p className="font-display text-lg font-bold text-[var(--to-primary)]">{opt.estimated_weeks} wks</p>
                    </div>
                  ))}
                </div>
              </div>
              <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4 space-y-2">
                <h3 className="font-semibold text-[var(--to-text)]">Complexity Index Factor Breakdown (35/25/20/10/10)</h3>
                <p className="text-[11px] text-[var(--to-text-muted)]">{result.complexity.explanation}</p>
                <div className="grid gap-2 sm:grid-cols-5 text-[10px]">
                  {Object.entries(result.complexity.factors || {}).map(([k, v]) => (
                    <div key={k} className="rounded-lg border border-[var(--to-border)] bg-[var(--to-surface)] p-2">
                      <p className="capitalize text-[var(--to-text-muted)]">{k.replaceAll('_pts', '').replaceAll('_', ' ')}</p>
                      <p className="font-bold text-[var(--to-text)]">{v} pts</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* SUB-TAB 5: CONSENT-GATED AI TRANSITION ADVISOR */}
          {subTab === 'advisor' && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4">
                <label className="inline-flex items-center gap-2 text-[11px] text-[var(--to-text)]">
                  <input
                    type="checkbox"
                    checked={aiConsent}
                    onChange={(e) => setAiConsent(e.target.checked)}
                    className="h-3.5 w-3.5 accent-[var(--to-primary)]"
                  />
                  Allow sending summarized role & skill gap metrics to Groq AI for personalized advice
                </label>
                <button
                  type="button"
                  disabled={advisorBusy}
                  onClick={runAdvisor}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--to-primary)] px-3.5 py-1.5 font-semibold text-white disabled:opacity-50"
                >
                  <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                  {advisorBusy ? 'Generating…' : 'Generate Advice'}
                </button>
              </div>
              {advisor && (
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="flex items-center gap-1.5 font-semibold text-[var(--to-text)]">
                      <Brain className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
                      {advisor.headline}
                    </h3>
                    <span className="rounded-full bg-indigo-500/10 px-2.5 py-0.5 text-[10px] font-semibold text-indigo-700 dark:text-indigo-300">
                      Source: {advisor.source === 'ai_groq' ? 'Groq AI' : 'Deterministic Engine'}
                    </span>
                  </div>
                  <p className="text-[var(--to-text-muted)]">{advisor.summary}</p>
                  {advisor.recommendations?.length > 0 && (
                    <ul className="space-y-1.5">
                      {advisor.recommendations.map((rec, i) => (
                        <li key={i} className="flex items-start gap-2 text-[11px]">
                          <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" aria-hidden="true" />
                          <span>{rec}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                  <p className="text-[10px] text-[var(--to-text-muted)]">{advisor.disclaimer}</p>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
