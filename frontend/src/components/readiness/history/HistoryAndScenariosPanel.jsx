import { useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  Copy,
  Download,
  Edit3,
  GitCompare,
  History,
  RefreshCw,
  Trash2,
  X,
} from 'lucide-react'
import {
  compareSavedScenarios,
  deleteScenario,
  downloadScenarioExport,
  duplicateScenario,
  getProjectionVsActual,
  getReadinessHistoryDetail,
  getScenarioDetail,
  rebaseScenarioConfirm,
  rebaseScenarioPreview,
  updateScenario,
} from '../../../services/readinessService.js'

const SUB_TABS = [
  { id: 'history', label: 'Readiness History' },
  { id: 'scenarios', label: 'Saved Scenarios' },
  { id: 'compare', label: 'Compare Scenarios' },
  { id: 'pva', label: 'Projection vs Actual' },
]

export default function HistoryAndScenariosPanel({
  history,
  historyRoleScope,
  setHistoryRoleScope,
  historyCompanyScope,
  setHistoryCompanyScope,
  savedScenarios,
  strategies,
  onReloadScenarios,
  onNotice,
  onError,
}) {
  const [subTab, setSubTab] = useState('history')
  const [selectedSnapshot, setSelectedSnapshot] = useState(null)
  const [activeScenario, setActiveScenario] = useState(null)
  const [editForm, setEditForm] = useState(null)
  const [rebaseInfo, setRebaseInfo] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [compareIds, setCompareIds] = useState([])
  const [compareResult, setCompareResult] = useState(null)
  const [pvaScenarioId, setPvaScenarioId] = useState('')
  const [pvaResult, setPvaResult] = useState(null)
  const [busy, setBusy] = useState(false)

  async function openSnapshot(id) {
    try {
      const detail = await getReadinessHistoryDetail(id)
      setSelectedSnapshot(detail)
    } catch (err) {
      onError?.(err?.response?.data?.detail || 'Could not load snapshot details.')
    }
  }

  async function openScenario(sc) {
    setRebaseInfo(null)
    try {
      const detail = await getScenarioDetail(sc.id)
      setActiveScenario(detail)
      setEditForm({
        scenario_name: detail.scenario_name,
        strategy_description: detail.strategy_description || '',
        strategy_id: detail.strategy_id || 'balanced',
        duration_weeks: detail.estimated_duration_weeks || 12,
        study_days_per_week: detail.study_days_per_week || 5,
        daily_minutes: detail.daily_minutes || 90,
      })
    } catch (err) {
      onError?.(err?.response?.data?.detail || 'Could not load scenario details.')
    }
  }

  async function saveEdits() {
    if (!activeScenario || !editForm) return
    setBusy(true)
    try {
      const updated = await updateScenario(activeScenario.id, {
        scenario_name: editForm.scenario_name,
        strategy_description: editForm.strategy_description,
        strategy_id: editForm.strategy_id,
        duration_weeks: Number(editForm.duration_weeks),
        study_days_per_week: Number(editForm.study_days_per_week),
        daily_minutes: Number(editForm.daily_minutes),
      })
      setActiveScenario(updated)
      await onReloadScenarios()
      onNotice?.(`Updated "${updated.scenario_name}".`)
    } catch (err) {
      onError?.(err?.response?.data?.detail || 'Could not update scenario.')
    } finally {
      setBusy(false)
    }
  }

  async function handleRebasePreview() {
    if (!activeScenario) return
    try {
      const info = await rebaseScenarioPreview(activeScenario.id)
      setRebaseInfo(info)
    } catch (err) {
      onError?.(err?.response?.data?.detail || 'Could not preview rebase.')
    }
  }

  async function handleRebaseConfirm() {
    if (!activeScenario) return
    setBusy(true)
    try {
      const updated = await rebaseScenarioConfirm(activeScenario.id)
      setActiveScenario(updated)
      setRebaseInfo(null)
      await onReloadScenarios()
      onNotice?.(`Rebased "${updated.scenario_name}" to your current Career Twin baseline.`)
    } catch (err) {
      onError?.(err?.response?.data?.detail || 'Could not rebase scenario.')
    } finally {
      setBusy(false)
    }
  }

  async function confirmDelete() {
    if (!deleteTarget) return
    try {
      await deleteScenario(deleteTarget.id)
      if (activeScenario?.id === deleteTarget.id) setActiveScenario(null)
      setCompareIds((prev) => prev.filter((id) => id !== deleteTarget.id))
      await onReloadScenarios()
      onNotice?.(`Deleted scenario "${deleteTarget.scenario_name}".`)
    } catch (err) {
      onError?.(err?.response?.data?.detail || 'Could not delete scenario.')
    } finally {
      setDeleteTarget(null)
    }
  }

  async function runCompare() {
    if (compareIds.length < 2) {
      onError?.('Select at least 2 saved scenarios to compare.')
      return
    }
    try {
      const res = await compareSavedScenarios(compareIds)
      setCompareResult(res)
    } catch (err) {
      onError?.(err?.response?.data?.detail || 'Could not compare scenarios.')
    }
  }

  async function loadPva(id) {
    setPvaScenarioId(id)
    if (!id) {
      setPvaResult(null)
      return
    }
    try {
      const res = await getProjectionVsActual(id)
      setPvaResult(res)
    } catch (err) {
      onError?.(err?.response?.data?.detail || 'Could not load Projection vs Actual.')
    }
  }

  return (
    <div className="space-y-5 text-xs">
      {/* Sub-tabs */}
      <div role="tablist" aria-label="History and saved scenarios sections" className="flex flex-wrap gap-1.5 border-b border-[var(--to-border)] pb-2">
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

      {/* SUB-TAB 1: READINESS HISTORY */}
      {subTab === 'history' && (
        <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-[var(--to-text)]">Actual Readiness History ({history.length})</h2>
            <div className="flex flex-wrap gap-2">
              <select value={historyRoleScope} onChange={(e) => setHistoryRoleScope(e.target.value)} aria-label="History role filter" className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-[11px]">
                <option value="all">All Roles</option>
                <option value="selected">Selected Role</option>
              </select>
              <select value={historyCompanyScope} onChange={(e) => setHistoryCompanyScope(e.target.value)} aria-label="History company filter" className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-[11px]">
                <option value="all">All Companies</option>
                <option value="general">General Only</option>
                <option value="specific">Selected Company</option>
              </select>
            </div>
          </div>

          {history.length === 0 ? (
            <p className="text-[var(--to-text-muted)]">No snapshots match the selected filters. Switch to <strong>All Roles</strong> or click <strong>Calculate</strong> to record one.</p>
          ) : (
            <>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={[...history].reverse()}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                    <XAxis dataKey="created_at" tickFormatter={(v) => String(v || '').slice(0, 10)} tick={{ fontSize: 10 }} />
                    <YAxis domain={[0, 100]} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 10 }} />
                    <Line type="monotone" dataKey="readiness_score" name="Readiness %" stroke="#4f46e5" strokeWidth={2.5} dot={{ r: 3 }} />
                    <Line type="monotone" dataKey="preparation_progress" name="Preparation %" stroke="#0d9488" strokeWidth={2} dot={{ r: 2.5 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <ul className="divide-y divide-[var(--to-border)]">
                {history.map((rh) => (
                  <li key={rh.id}>
                    <button
                      type="button"
                      onClick={() => openSnapshot(rh.id)}
                      className="flex w-full flex-wrap items-center justify-between gap-2 py-2.5 text-left hover:bg-[var(--to-bg)] px-2 rounded-lg transition"
                    >
                      <div>
                        <p className="font-semibold text-[var(--to-text)]">{rh.role_title || 'General Role'} {rh.company_name ? `· ${rh.company_name}` : '· General'}</p>
                        <p className="text-[10px] text-[var(--to-text-muted)]">{String(rh.created_at || '').slice(0, 19).replace('T', ' ')}</p>
                      </div>
                      <div className="text-right">
                        <p className="font-bold text-[var(--to-primary)]">{rh.readiness_score}%</p>
                        <p className="text-[10px] text-[var(--to-text-muted)]">Prep {rh.preparation_progress}%</p>
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
            </>
          )}

          {selectedSnapshot && (
            <div className="rounded-xl border border-indigo-500/30 bg-indigo-500/5 p-4 space-y-2">
              <div className="flex items-center justify-between">
                <p className="font-semibold text-[var(--to-text)]">Snapshot Detail: {selectedSnapshot.role_title} ({selectedSnapshot.readiness_score}%)</p>
                <button type="button" onClick={() => setSelectedSnapshot(null)} aria-label="Close snapshot detail"><X className="h-4 w-4" /></button>
              </div>
              <p className="text-[11px] text-[var(--to-text-muted)]">Confidence: {selectedSnapshot.confidence_score ?? '—'}% · Coverage: {selectedSnapshot.evidence_coverage_pct ?? '—'}% · Version: {selectedSnapshot.calculation_version}</p>
              <div className="flex flex-wrap gap-1.5">
                {Object.entries(selectedSnapshot.skill_snapshot || {}).map(([sk, val]) => (
                  <span key={sk} className="rounded border border-[var(--to-border)] bg-[var(--to-surface)] px-2 py-0.5 text-[10px]">
                    {sk}: {val != null ? `${Math.round(val)}%` : '—'}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* SUB-TAB 2: SAVED SCENARIOS (CLICKABLE CRUD + VERSIONING + REBASE) */}
      {subTab === 'scenarios' && (
        <div className="grid gap-5 lg:grid-cols-2">
          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-3">
            <h2 className="text-sm font-semibold text-[var(--to-text)]">Saved Hypothetical Scenarios ({savedScenarios.length})</h2>
            {savedScenarios.length === 0 ? (
              <p className="text-[var(--to-text-muted)]">No saved scenarios yet. Use the What-If Simulator to save one.</p>
            ) : (
              <ul className="divide-y divide-[var(--to-border)]">
                {savedScenarios.map((sc) => (
                  <li key={sc.id} className={`flex flex-wrap items-center justify-between gap-2 py-2.5 px-2 rounded-lg transition ${activeScenario?.id === sc.id ? 'bg-indigo-500/10' : 'hover:bg-[var(--to-bg)]'}`}>
                    <button type="button" onClick={() => openScenario(sc)} className="flex-1 text-left">
                      <p className="font-semibold text-[var(--to-text)]">{sc.scenario_name}</p>
                      <p className="text-[11px] text-[var(--to-text-muted)]">
                        {sc.role_title} · {sc.estimated_duration_weeks}w · Baseline {sc.baseline_readiness}% → Projected {sc.predicted_readiness}% ({sc.improvement_pts >= 0 ? '+' : ''}{sc.improvement_pts} pts)
                      </p>
                    </button>
                    <div className="flex gap-1.5">
                      <button
                        type="button"
                        onClick={async () => {
                          await duplicateScenario(sc.id)
                          await onReloadScenarios()
                          onNotice?.(`Duplicated "${sc.scenario_name}".`)
                        }}
                        className="rounded-lg border border-[var(--to-border)] p-1.5"
                        aria-label={`Duplicate ${sc.scenario_name}`}
                      >
                        <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                      </button>
                      <button
                        type="button"
                        onClick={() => setDeleteTarget(sc)}
                        className="rounded-lg border border-[var(--to-border)] p-1.5 text-red-500"
                        aria-label={`Delete ${sc.scenario_name}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
            {!activeScenario || !editForm ? (
              <div className="flex h-full min-h-[180px] flex-col items-center justify-center text-center text-[var(--to-text-muted)]">
                <Edit3 className="mb-2 h-6 w-6 opacity-50" aria-hidden="true" />
                <p>Click any saved scenario on the left to inspect, rename, edit, rebase, export, or view its revision history.</p>
              </div>
            ) : (
              <>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-semibold text-[var(--to-text)]">{activeScenario.scenario_name}</h3>
                    <p className="text-[11px] text-[var(--to-text-muted)]">
                      {activeScenario.role_title} · v{activeScenario.version_count} · Baseline {activeScenario.baseline_readiness}% → Projected {activeScenario.predicted_readiness}%
                    </p>
                  </div>
                  <div className="flex gap-1.5">
                    <button type="button" onClick={() => downloadScenarioExport(activeScenario.id, 'json')} className="inline-flex items-center gap-1 rounded-lg border border-[var(--to-border)] px-2 py-1 text-[10px]">
                      <Download className="h-3 w-3" /> JSON
                    </button>
                    <button type="button" onClick={() => downloadScenarioExport(activeScenario.id, 'csv')} className="inline-flex items-center gap-1 rounded-lg border border-[var(--to-border)] px-2 py-1 text-[10px]">
                      <Download className="h-3 w-3" /> CSV
                    </button>
                  </div>
                </div>

                <div className="space-y-2.5">
                  <label className="block space-y-1">
                    <span className="text-[var(--to-text-muted)]">Scenario Name</span>
                    <input value={editForm.scenario_name} onChange={(e) => setEditForm((f) => ({ ...f, scenario_name: e.target.value }))} className="w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5" />
                  </label>
                  <div className="grid grid-cols-3 gap-2">
                    <label className="space-y-1">
                      <span className="text-[var(--to-text-muted)]">Weeks</span>
                      <input type="number" min={1} max={52} value={editForm.duration_weeks} onChange={(e) => setEditForm((f) => ({ ...f, duration_weeks: e.target.value }))} className="w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2 py-1.5" />
                    </label>
                    <label className="space-y-1">
                      <span className="text-[var(--to-text-muted)]">Days/wk</span>
                      <input type="number" min={1} max={7} value={editForm.study_days_per_week} onChange={(e) => setEditForm((f) => ({ ...f, study_days_per_week: e.target.value }))} className="w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2 py-1.5" />
                    </label>
                    <label className="space-y-1">
                      <span className="text-[var(--to-text-muted)]">Min/day</span>
                      <input type="number" min={15} max={480} value={editForm.daily_minutes} onChange={(e) => setEditForm((f) => ({ ...f, daily_minutes: e.target.value }))} className="w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2 py-1.5" />
                    </label>
                  </div>
                  <label className="block space-y-1">
                    <span className="text-[var(--to-text-muted)]">Strategy</span>
                    <select value={editForm.strategy_id} onChange={(e) => setEditForm((f) => ({ ...f, strategy_id: e.target.value }))} className="w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5">
                      {(strategies || []).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                    </select>
                  </label>
                  <div className="flex flex-wrap gap-2">
                    <button type="button" disabled={busy} onClick={saveEdits} className="rounded-lg bg-[var(--to-primary)] px-3.5 py-1.5 font-semibold text-white">Save Changes</button>
                    <button type="button" onClick={handleRebasePreview} className="inline-flex items-center gap-1 rounded-lg border border-[var(--to-border)] px-3 py-1.5 font-semibold">
                      <RefreshCw className="h-3 w-3" /> Preview Rebase
                    </button>
                  </div>
                </div>

                {rebaseInfo && (
                  <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 space-y-2 text-[11px]">
                    <p className="font-semibold">Rebase Preview (vs Current Career Twin)</p>
                    <p>Baseline: {rebaseInfo.old_baseline}% → <strong>{rebaseInfo.new_baseline}%</strong> ({rebaseInfo.baseline_change_pts >= 0 ? '+' : ''}{rebaseInfo.baseline_change_pts} pts)</p>
                    <p>Projected: {rebaseInfo.old_predicted}% → <strong>{rebaseInfo.new_predicted}%</strong> ({rebaseInfo.predicted_change_pts >= 0 ? '+' : ''}{rebaseInfo.predicted_change_pts} pts)</p>
                    <button type="button" disabled={busy} onClick={handleRebaseConfirm} className="rounded-lg bg-amber-600 px-3 py-1 font-semibold text-white">Confirm Rebase</button>
                  </div>
                )}

                {activeScenario.version_history?.length > 0 && (
                  <div className="space-y-1.5 border-t border-[var(--to-border)] pt-3">
                    <p className="flex items-center gap-1 font-semibold text-[var(--to-text)]"><History className="h-3.5 w-3.5" /> Revision History</p>
                    <ul className="space-y-1 text-[10px] text-[var(--to-text-muted)]">
                      {activeScenario.version_history.slice().reverse().map((v) => (
                        <li key={`${v.version}-${v.timestamp}`}>
                          v{v.version} ({v.action}) · {String(v.timestamp || '').slice(0, 16).replace('T', ' ')} · {v.baseline_readiness}% → {v.predicted_readiness}%
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      )}

      {/* SUB-TAB 3: COMPARE UP TO 4 SAVED SCENARIOS */}
      {subTab === 'compare' && (
        <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-[var(--to-text)]">Compare Saved Scenarios (2–4)</h2>
            <button type="button" onClick={runCompare} className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--to-primary)] px-3.5 py-1.5 font-semibold text-white">
              <GitCompare className="h-3.5 w-3.5" /> Compare Selected ({compareIds.length})
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            {savedScenarios.map((sc) => {
              const checked = compareIds.includes(sc.id)
              return (
                <label key={sc.id} className={`inline-flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-1.5 text-[11px] ${checked ? 'border-[var(--to-primary)] bg-indigo-500/10' : 'border-[var(--to-border)]'}`}>
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={(e) => {
                      if (e.target.checked && compareIds.length < 4) setCompareIds((prev) => [...prev, sc.id])
                      if (!e.target.checked) setCompareIds((prev) => prev.filter((id) => id !== sc.id))
                    }}
                  />
                  {sc.scenario_name}
                </label>
              )
            })}
          </div>
          {compareResult && (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={compareResult.scenarios}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                  <XAxis dataKey="scenario_name" tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 100]} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 10 }} />
                  <Bar dataKey="baseline_readiness" name="Baseline %" fill="#94a3b8" />
                  <Bar dataKey="predicted_readiness" name="Projected %" fill="#4f46e5" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      )}

      {/* SUB-TAB 4: PROJECTION VS ACTUAL */}
      {subTab === 'pva' && (
        <div className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-[var(--to-text)]">Projection vs Actual Readiness</h2>
            <select value={pvaScenarioId} onChange={(e) => loadPva(e.target.value)} aria-label="Select scenario for projection comparison" className="rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] px-2.5 py-1.5 text-[11px]">
              <option value="">Choose a saved scenario…</option>
              {savedScenarios.map((sc) => <option key={sc.id} value={sc.id}>{sc.scenario_name}</option>)}
            </select>
          </div>
          {pvaResult && (
            <div className="space-y-3">
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3">
                  <p className="text-[10px] text-[var(--to-text-muted)]">Scenario Baseline</p>
                  <p className="font-display text-xl font-bold">{pvaResult.baseline_readiness}%</p>
                </div>
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3">
                  <p className="text-[10px] text-[var(--to-text-muted)]">Projected Target</p>
                  <p className="font-display text-xl font-bold text-indigo-600">{pvaResult.projected_readiness}%</p>
                </div>
                <div className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3">
                  <p className="text-[10px] text-[var(--to-text-muted)]">Latest Actual Snapshot</p>
                  <p className="font-display text-xl font-bold text-teal-600">{pvaResult.latest_actual_readiness != null ? `${pvaResult.latest_actual_readiness}%` : '—'}</p>
                </div>
              </div>
              {pvaResult.actual_history.length > 0 && (
                <div className="h-52">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={pvaResult.actual_history}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--to-border)" />
                      <XAxis dataKey="created_at" tickFormatter={(v) => String(v || '').slice(0, 10)} tick={{ fontSize: 10 }} />
                      <YAxis domain={[0, 100]} />
                      <Tooltip />
                      <Line type="monotone" dataKey="actual_readiness" name="Actual Readiness %" stroke="#0d9488" strokeWidth={2.5} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {deleteTarget && (
        <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="w-full max-w-sm rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 space-y-4">
            <h3 className="text-sm font-semibold text-[var(--to-text)]">Delete Scenario?</h3>
            <p className="text-xs text-[var(--to-text-muted)]">
              Are you sure you want to permanently delete <strong>{deleteTarget.scenario_name}</strong>? This does not affect your actual Career Twin or readiness history.
            </p>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setDeleteTarget(null)} className="rounded-lg border border-[var(--to-border)] px-3 py-1.5 text-xs">Cancel</button>
              <button type="button" onClick={confirmDelete} className="rounded-lg bg-red-600 px-3 py-1.5 text-xs font-semibold text-white">Delete</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
