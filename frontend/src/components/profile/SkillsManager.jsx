import { useEffect, useState } from 'react'
import { Lock, Plus, Trash2, Wrench } from 'lucide-react'
import Badge from '../common/Badge.jsx'
import Button from '../common/Button.jsx'
import EmptyState from '../common/EmptyState.jsx'
import Input from '../common/Input.jsx'
import Modal from '../common/Modal.jsx'
import {
  getMySkills,
  replaceMySkills,
  updateSkillProficiency,
} from '../../services/skillService.js'
import { extractUserErrorMessage } from '../../utils/errorHandler.js'
import {
  normalizeSkillName,
  percentToProficiency,
  proficiencyToPercent,
  validateSkillEntry,
} from '../../utils/validation.js'

function toDraftItems(serverSkills) {
  return (Array.isArray(serverSkills) ? serverSkills : []).map((s) => {
    const source = s.source || 'manual'
    const isManual = source === 'manual'
    const isResume = source === 'resume'
    const pct = proficiencyToPercent(s.proficiency_level)
    return {
      id: s.id,
      name: s.name,
      normalized_name: s.normalized_name || normalizeSkillName(s.name),
      percent: pct,
      originalPercent: pct,
      source,
      isManual,
      isResume,
      isEditable: isManual || isResume,
    }
  })
}

export default function SkillsManager({ skills, onSkillsSaved, onToast }) {
  const [draft, setDraft] = useState(() => toDraftItems(skills))
  const [newName, setNewName] = useState('')
  const [newPercent, setNewPercent] = useState(70)
  const [entryError, setEntryError] = useState('')
  const [saveError, setSaveError] = useState('')
  const [saving, setSaving] = useState(false)
  const [dirty, setDirty] = useState(false)
  const [pendingDelete, setPendingDelete] = useState(null)

  useEffect(() => {
    if (!dirty) {
      setDraft(toDraftItems(skills))
    }
  }, [skills, dirty])

  const handleAddSkill = () => {
    const validationErr = validateSkillEntry(newName, newPercent)
    if (validationErr) {
      setEntryError(validationErr)
      return
    }
    const cleanedName = newName.trim().replace(/\s+/g, ' ')
    const norm = normalizeSkillName(cleanedName)
    if (draft.some((item) => item.normalized_name === norm)) {
      setEntryError(`"${cleanedName}" is already in your skill list.`)
      return
    }

    setEntryError('')
    setSaveError('')
    setDraft((prev) => [
      ...prev,
      {
        id: `temp-${Date.now()}-${norm}`,
        name: cleanedName,
        normalized_name: norm,
        percent: Math.round(Number(newPercent)),
        originalPercent: Math.round(Number(newPercent)),
        source: 'manual',
        isManual: true,
        isResume: false,
        isEditable: true,
      },
    ])
    setNewName('')
    setNewPercent(70)
    setDirty(true)
  }

  const handlePercentChange = (normalizedName, rawValue) => {
    const clamped = Math.max(0, Math.min(100, Number(rawValue) || 0))
    setDraft((prev) =>
      prev.map((item) =>
        item.normalized_name === normalizedName ? { ...item, percent: clamped } : item,
      ),
    )
    setDirty(true)
  }

  const confirmRemove = () => {
    if (!pendingDelete) return
    setDraft((prev) => prev.filter((item) => item.normalized_name !== pendingDelete.normalized_name))
    setPendingDelete(null)
    setDirty(true)
  }

  const handleCancel = () => {
    setDraft(toDraftItems(skills))
    setNewName('')
    setNewPercent(70)
    setEntryError('')
    setSaveError('')
    setDirty(false)
  }

  const handleSave = async () => {
    setSaving(true)
    setSaveError('')
    try {
      const serverManual = (Array.isArray(skills) ? skills : []).filter(
        (s) => (s.source || 'manual') === 'manual',
      )
      const draftManual = draft.filter((item) => item.isManual)

      const manualChanged =
        draftManual.length !== serverManual.length ||
        draftManual.some((d) => {
          const match = serverManual.find(
            (s) => (s.normalized_name || normalizeSkillName(s.name)) === d.normalized_name,
          )
          return !match || proficiencyToPercent(match.proficiency_level) !== d.percent
        })

      // Only touch PUT /users/me/skills when manual entries actually changed
      if (manualChanged) {
        const manualPayload = draftManual.map((item) => ({
          name: item.name,
          proficiency_level: percentToProficiency(item.percent),
        }))
        await replaceMySkills(manualPayload)
      }

      // Update edited resume-imported skills individually while preserving source='resume'
      const modifiedResumeSkills = draft.filter(
        (item) => item.isResume && item.percent !== item.originalPercent,
      )
      for (const item of modifiedResumeSkills) {
        await updateSkillProficiency(item.id, percentToProficiency(item.percent))
      }

      const updated = await getMySkills()
      setDraft(toDraftItems(updated))
      setDirty(false)
      onSkillsSaved?.(updated)
      onToast?.('Skills updated successfully.', 'success')
    } catch (error) {
      setSaveError(extractUserErrorMessage(error, 'Failed to save your skills. Please try again.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <section
      id="skills"
      className="scroll-mt-24 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-heading text-lg font-semibold text-[var(--to-text)]">Skills</h2>
          <p className="mt-1 text-sm text-[var(--to-text-secondary)]">
            Add and rate the tools and technologies you know from 0% to 100%.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {dirty && <Badge variant="warning">Unsaved changes</Badge>}
          <Badge variant="neutral">{draft.length} total</Badge>
        </div>
      </div>

      {/* Add new skill row */}
      <div className="mt-5 grid grid-cols-1 gap-3 rounded-xl border border-[var(--to-border)] bg-[var(--to-bg)] p-4 sm:grid-cols-12 sm:items-end">
        <div className="sm:col-span-5">
          <Input
            label="Skill name"
            placeholder="e.g., Python, SQL, React"
            value={newName}
            onChange={(e) => {
              setNewName(e.target.value)
              if (entryError) setEntryError('')
            }}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                e.preventDefault()
                handleAddSkill()
              }
            }}
            error={entryError}
          />
        </div>
        <div className="sm:col-span-4">
          <label
            htmlFor="new-skill-slider"
            className="mb-1.5 flex items-center justify-between text-sm font-medium text-[var(--to-text)]"
          >
            <span>Proficiency</span>
            <span className="font-semibold text-[var(--to-primary)]">{newPercent}%</span>
          </label>
          <input
            id="new-skill-slider"
            type="range"
            min="0"
            max="100"
            value={newPercent}
            onChange={(e) => setNewPercent(Number(e.target.value))}
            className="h-11 w-full cursor-pointer accent-[var(--to-primary)]"
          />
        </div>
        <div className="sm:col-span-3">
          <Button type="button" onClick={handleAddSkill} className="w-full">
            <Plus className="h-4 w-4" aria-hidden="true" />
            Add skill
          </Button>
        </div>
      </div>

      {saveError && (
        <p role="alert" className="mt-4 text-sm font-medium text-[var(--to-error)]">
          {saveError}
        </p>
      )}

      {/* Existing skill list */}
      <div className="mt-5">
        {draft.length === 0 ? (
          <EmptyState
            icon={Wrench}
            title="No skills in your profile"
            description="Add a skill above and click Save skills to persist it."
          />
        ) : (
          <ul className="divide-y divide-[var(--to-border)] rounded-xl border border-[var(--to-border)]">
            {draft.map((item) => (
              <li
                key={item.normalized_name}
                className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="flex min-w-0 items-center gap-2.5">
                  <span className="truncate text-sm font-semibold text-[var(--to-text)]">
                    {item.name}
                  </span>
                  <Badge variant={item.isManual ? 'neutral' : 'teal'}>
                    {!item.isEditable && <Lock className="h-3 w-3" aria-hidden="true" />}
                    {item.isManual
                      ? 'Self-reported'
                      : item.isResume
                        ? 'From resume · Self-rated'
                        : item.source}
                  </Badge>
                </div>

                <div className="flex items-center gap-3 sm:w-80">
                  <input
                    type="range"
                    min="0"
                    max="100"
                    aria-label={`${item.name} proficiency slider`}
                    disabled={!item.isEditable}
                    value={item.percent}
                    onChange={(e) => handlePercentChange(item.normalized_name, e.target.value)}
                    className="flex-1 cursor-pointer accent-[var(--to-primary)] disabled:cursor-not-allowed disabled:opacity-50"
                  />
                  <div className="relative flex w-[70px] shrink-0 items-center">
                    <input
                      type="number"
                      min="0"
                      max="100"
                      aria-label={`${item.name} proficiency percentage`}
                      disabled={!item.isEditable}
                      value={item.percent}
                      onChange={(e) => handlePercentChange(item.normalized_name, e.target.value)}
                      className="h-9 w-full rounded-lg border border-[var(--to-border)] bg-[var(--to-bg)] pl-2 pr-5 text-right text-sm font-semibold text-[var(--to-text)] focus:border-[var(--to-primary)] focus:outline-none disabled:cursor-not-allowed disabled:opacity-50"
                    />
                    <span className="pointer-events-none absolute right-2 text-xs text-[var(--to-text-muted)]">
                      %
                    </span>
                  </div>
                  {item.isManual && (
                    <button
                      type="button"
                      onClick={() => setPendingDelete(item)}
                      aria-label={`Remove ${item.name}`}
                      className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-[var(--to-text-muted)] transition-colors hover:bg-red-50 hover:text-[var(--to-error)] dark:hover:bg-red-500/10"
                    >
                      <Trash2 className="h-4 w-4" aria-hidden="true" />
                    </button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Save/Cancel bar */}
      <div className="mt-5 flex flex-wrap items-center justify-end gap-3 border-t border-[var(--to-border)] pt-4">
        <Button variant="secondary" onClick={handleCancel} disabled={!dirty || saving}>
          Cancel
        </Button>
        <Button onClick={handleSave} loading={saving} disabled={!dirty}>
          Save skills
        </Button>
      </div>

      <Modal
        isOpen={Boolean(pendingDelete)}
        onClose={() => setPendingDelete(null)}
        title="Remove skill?"
        description={`Remove "${pendingDelete?.name}" from your manual skill list? Click Save skills afterward to persist this change.`}
      >
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={() => setPendingDelete(null)}>
            Keep skill
          </Button>
          <Button variant="danger" onClick={confirmRemove}>
            Remove
          </Button>
        </div>
      </Modal>
    </section>
  )
}
