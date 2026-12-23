import { useEffect, useState } from 'react'
import Badge from '../common/Badge.jsx'
import Button from '../common/Button.jsx'
import Modal from '../common/Modal.jsx'
import { applyResumeSync } from '../../services/resumeService.js'
import { extractUserErrorMessage } from '../../utils/errorHandler.js'
import { percentToProficiency } from '../../utils/validation.js'

function isValidExplicitPercent(entry) {
  if (!entry?.confirmed) return false
  if (entry.percent === '' || entry.percent === null || entry.percent === undefined) return false
  const num = Number(entry.percent)
  return !Number.isNaN(num) && num >= 0 && num <= 100
}

export default function ProfileSyncModal({ isOpen, onClose, preview, onSynced }) {
  const [selectedFields, setSelectedFields] = useState({})
  const [skillSelections, setSkillSelections] = useState({})
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!preview) return
    const fieldInit = {}
    for (const f of preview.field_proposals || []) {
      fieldInit[f.field] = Boolean(f.default_selected)
    }
    const skillInit = {}
    for (const s of preview.skill_proposals || []) {
      // Do NOT prefill or assume a default proficiency like 50%.
      skillInit[s.normalized_name] = {
        selected: false,
        name: s.name,
        percent: '',
        confirmed: false,
      }
    }
    setSelectedFields(fieldInit)
    setSkillSelections(skillInit)
    setError('')
  }, [preview])

  if (!isOpen || !preview) return null

  const toggleField = (field) => {
    setSelectedFields((prev) => ({ ...prev, [field]: !prev[field] }))
  }

  const toggleSkill = (norm) => {
    setSkillSelections((prev) => ({
      ...prev,
      [norm]: { ...prev[norm], selected: !prev[norm]?.selected },
    }))
  }

  const changeSkillPercent = (norm, rawValue) => {
    if (rawValue === '') {
      setSkillSelections((prev) => ({
        ...prev,
        [norm]: { ...prev[norm], percent: '', confirmed: false },
      }))
      return
    }
    const numeric = Number(rawValue)
    if (Number.isNaN(numeric)) return
    const clamped = Math.max(0, Math.min(100, numeric))
    setSkillSelections((prev) => ({
      ...prev,
      [norm]: { ...prev[norm], percent: String(clamped), confirmed: true },
    }))
  }

  const approvedFields = Object.entries(selectedFields)
    .filter(([, checked]) => checked)
    .map(([field]) => field)
  const selectedSkillEntries = Object.values(skillSelections).filter((s) => s.selected)
  const unratedSelectedSkills = selectedSkillEntries.filter((s) => !isValidExplicitPercent(s))
  const skillsToImport = selectedSkillEntries
    .filter((s) => isValidExplicitPercent(s))
    .map((s) => ({
      name: s.name,
      proficiency_level: percentToProficiency(s.percent),
    }))
  const totalChanges = approvedFields.length + selectedSkillEntries.length
  const hasUnratedSkills = unratedSelectedSkills.length > 0

  const handleApply = async () => {
    if (totalChanges === 0) {
      onClose()
      return
    }
    if (hasUnratedSkills) {
      setError('Please rate your proficiency (0–100%) for every selected skill before applying.')
      return
    }
    setSaving(true)
    setError('')
    try {
      const result = await applyResumeSync(preview.resume_id, {
        expected_profile_updated_at: preview.profile_updated_at,
        approved_fields: approvedFields,
        skills_to_import: skillsToImport,
      })
      onSynced?.(result)
      onClose()
    } catch (err) {
      setError(extractUserErrorMessage(err, 'Could not apply profile updates.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Review profile updates"
      description="Only selected changes will be applied. Existing values stay untouched unless you choose otherwise."
    >
      <div className="max-h-[60vh] space-y-5 overflow-y-auto pr-1">
        {error && (
          <p role="alert" className="text-sm font-medium text-[var(--to-error)]">
            {error}
          </p>
        )}

        {/* Education field proposals */}
        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--to-text-muted)]">
            Education fields
          </h3>
          {(preview.field_proposals || []).length === 0 ? (
            <p className="mt-2 text-sm text-[var(--to-text-muted)]">
              No education field updates proposed from this resume.
            </p>
          ) : (
            <ul className="mt-2 space-y-2">
              {preview.field_proposals.map((fp) => {
                const status = fp.status || (fp.has_conflict ? 'different' : 'new')
                const isRedundant = status === 'up_to_date' || status === 'equivalent'
                const badgeConfig = {
                  up_to_date: { variant: 'success', label: 'Already up to date' },
                  equivalent: { variant: 'teal', label: 'Equivalent value' },
                  new: { variant: 'primary', label: 'New information' },
                  different: { variant: 'warning', label: 'Different value' },
                  needs_review: { variant: 'neutral', label: 'Needs review' },
                }[status] || { variant: 'neutral', label: 'Needs review' }
                return (
                  <li
                    key={fp.field}
                    className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3 text-sm"
                  >
                    <label className={`flex items-start gap-2.5 ${isRedundant ? 'cursor-default' : 'cursor-pointer'}`}>
                      <input
                        type="checkbox"
                        disabled={isRedundant}
                        checked={isRedundant ? false : Boolean(selectedFields[fp.field])}
                        onChange={() => toggleField(fp.field)}
                        className="mt-1 h-4 w-4 accent-[var(--to-primary)] disabled:cursor-not-allowed"
                      />
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-semibold text-[var(--to-text)]">{fp.label}</span>
                          <Badge variant={badgeConfig.variant}>{badgeConfig.label}</Badge>
                        </div>
                        <p className="mt-1 text-xs text-[var(--to-text-muted)]">
                          Current: <span className="text-[var(--to-text)]">{fp.current_value ?? 'Not set'}</span>
                          {' → '}
                          Resume: <span className="font-medium text-[var(--to-primary)]">{String(fp.resume_value)}</span>
                        </p>
                      </div>
                    </label>
                  </li>
                )
              })}
            </ul>
          )}
        </div>

        {/* Skill proposals */}
        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-[var(--to-text-muted)]">
            Extracted skills
          </h3>
          <p className="mt-1 text-xs text-[var(--to-text-muted)]">
            Your resume mentions these skills. Rate your current proficiency before adding them to your profile.
          </p>
          {(preview.skill_proposals || []).length === 0 ? (
            <p className="mt-2 text-sm text-[var(--to-text-muted)]">
              No technical skills available to import.
            </p>
          ) : (
            <ul className="mt-2 space-y-2">
              {preview.skill_proposals.map((sp) => {
                const state = skillSelections[sp.normalized_name] || {
                  selected: false,
                  percent: '',
                  confirmed: false,
                }
                const disabled = sp.status !== 'new'
                const needsRating = state.selected && !disabled && !isValidExplicitPercent(state)
                return (
                  <li
                    key={sp.normalized_name}
                    className="rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-3 text-sm"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <label className="flex flex-1 cursor-pointer items-center gap-2.5">
                        <input
                          type="checkbox"
                          disabled={disabled}
                          checked={state.selected}
                          onChange={() => toggleSkill(sp.normalized_name)}
                          className="h-4 w-4 accent-[var(--to-primary)] disabled:cursor-not-allowed"
                        />
                        <span className="font-medium text-[var(--to-text)]">{sp.name}</span>
                      </label>
                      <Badge
                        variant={
                          sp.status === 'existing'
                            ? 'success'
                            : sp.status === 'needs_review'
                              ? 'warning'
                              : 'primary'
                        }
                      >
                        {sp.status === 'existing'
                          ? 'In profile'
                          : sp.status === 'needs_review'
                            ? 'Needs review'
                            : 'New'}
                      </Badge>
                    </div>
                    {state.selected && !disabled && (
                      <div className="mt-2.5 space-y-1.5 pl-6">
                        <div className="flex items-center gap-3">
                          <span className="shrink-0 text-xs text-[var(--to-text-muted)]">
                            Your proficiency:
                          </span>
                          <input
                            type="range"
                            min="0"
                            max="100"
                            aria-label={`${sp.name} self-assessed proficiency slider`}
                            value={state.percent === '' ? 0 : Number(state.percent)}
                            onChange={(e) => changeSkillPercent(sp.normalized_name, e.target.value)}
                            className="flex-1 cursor-pointer accent-[var(--to-primary)]"
                          />
                          <div className="relative flex w-[72px] shrink-0 items-center">
                            <input
                              type="number"
                              min="0"
                              max="100"
                              placeholder="—"
                              aria-label={`${sp.name} self-assessed proficiency percentage`}
                              value={state.percent}
                              onChange={(e) => changeSkillPercent(sp.normalized_name, e.target.value)}
                              className="h-8 w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-surface)] pl-2 pr-5 text-right text-xs font-semibold text-[var(--to-text)] focus:border-[var(--to-primary)] focus:outline-none"
                            />
                            <span className="pointer-events-none absolute right-2 text-[11px] text-[var(--to-text-muted)]">
                              %
                            </span>
                          </div>
                        </div>
                        {needsRating && (
                          <p role="alert" className="text-xs font-medium text-[var(--to-warning)]">
                            Select or enter a proficiency value (0–100%) to continue.
                          </p>
                        )}
                      </div>
                    )}
                  </li>
                )
              })}
            </ul>
          )}
        </div>
      </div>

      <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-[var(--to-border)] pt-4">
        <span className="text-xs text-[var(--to-text-muted)]">
          {totalChanges} change{totalChanges === 1 ? '' : 's'} selected
          {hasUnratedSkills ? ` · ${unratedSelectedSkills.length} unrated` : ''}
        </span>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button
            onClick={handleApply}
            loading={saving}
            disabled={totalChanges === 0 || hasUnratedSkills}
          >
            Apply selected changes
          </Button>
        </div>
      </div>
    </Modal>
  )
}
