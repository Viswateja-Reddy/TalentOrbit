import { useEffect, useState } from 'react'
import { Plus, X } from 'lucide-react'
import Avatar from '../components/common/Avatar.jsx'
import Badge from '../components/common/Badge.jsx'
import Button from '../components/common/Button.jsx'
import Input from '../components/common/Input.jsx'
import Toast from '../components/common/Toast.jsx'
import AppLayout from '../components/layout/AppLayout.jsx'
import SkillsManager from '../components/profile/SkillsManager.jsx'
import { useAuth } from '../hooks/useAuth.js'
import { updateMyProfile } from '../services/userService.js'
import { extractUserErrorMessage } from '../utils/errorHandler.js'
import { calculateProfileCompletion } from '../utils/profileCompletion.js'
import { validateFullName } from '../utils/validation.js'

function toFormState(user) {
  return {
    full_name: user?.full_name || '',
    education: user?.education || '',
    college: user?.college || '',
    degree: user?.degree || '',
    branch: user?.branch || '',
    cgpa: user?.cgpa !== null && user?.cgpa !== undefined ? String(user.cgpa) : '',
    graduation_year:
      user?.graduation_year !== null && user?.graduation_year !== undefined
        ? String(user.graduation_year)
        : '',
    experience_years:
      user?.experience_years !== null && user?.experience_years !== undefined
        ? String(user.experience_years)
        : '',
    career_interests: Array.isArray(user?.career_interests) ? user.career_interests : [],
  }
}

export default function Profile() {
  const { user, skills, setUser, setSkills } = useAuth()
  const [form, setForm] = useState(() => toFormState(user))
  const [interestInput, setInterestInput] = useState('')
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [saving, setSaving] = useState(false)
  const [toast, setToast] = useState({ message: '', type: 'success' })

  useEffect(() => {
    document.title = 'My Profile — TalentOrbit'
  }, [])

  useEffect(() => {
    setForm(toFormState(user))
  }, [user])

  const saved = toFormState(user)
  const isDirty = JSON.stringify(form) !== JSON.stringify(saved)
  const completion = calculateProfileCompletion(user, skills)

  const handleChange = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }))
    if (errors[field]) setErrors((prev) => ({ ...prev, [field]: '' }))
    if (formError) setFormError('')
  }

  const handleAddInterest = () => {
    const cleaned = interestInput.trim()
    if (!cleaned) return
    if (form.career_interests.some((i) => i.toLowerCase() === cleaned.toLowerCase())) {
      setInterestInput('')
      return
    }
    setForm((prev) => ({
      ...prev,
      career_interests: [...prev.career_interests, cleaned],
    }))
    setInterestInput('')
  }

  const handleRemoveInterest = (target) => {
    setForm((prev) => ({
      ...prev,
      career_interests: prev.career_interests.filter((item) => item !== target),
    }))
  }

  const handleCancel = () => {
    setForm(toFormState(user))
    setErrors({})
    setFormError('')
  }

  const handleSaveProfile = async (event) => {
    event.preventDefault()
    if (saving) return

    const nextErrors = {}
    const nameErr = validateFullName(form.full_name)
    if (nameErr) nextErrors.full_name = nameErr

    if (form.cgpa !== '') {
      const val = Number(form.cgpa)
      if (Number.isNaN(val) || val < 0 || val > 10) {
        nextErrors.cgpa = 'CGPA must be between 0 and 10.'
      }
    }
    if (form.graduation_year !== '') {
      const val = Number(form.graduation_year)
      if (!Number.isInteger(val) || val < 1950 || val > 2100) {
        nextErrors.graduation_year = 'Enter a valid year between 1950 and 2100.'
      }
    }
    if (form.experience_years !== '') {
      const val = Number(form.experience_years)
      if (Number.isNaN(val) || val < 0 || val > 80) {
        nextErrors.experience_years = 'Experience must be between 0 and 80 years.'
      }
    }

    setErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) return

    // Build minimal partial update payload with explicit null clearing
    const payload = {}
    const textFields = ['full_name', 'education', 'college', 'degree', 'branch']
    for (const field of textFields) {
      if (form[field] !== saved[field]) {
        const trimmed = form[field].trim()
        payload[field] = field === 'full_name' ? trimmed : trimmed || null
      }
    }
    if (form.cgpa !== saved.cgpa) {
      payload.cgpa = form.cgpa === '' ? null : Number(form.cgpa)
    }
    if (form.graduation_year !== saved.graduation_year) {
      payload.graduation_year = form.graduation_year === '' ? null : Number(form.graduation_year)
    }
    if (form.experience_years !== saved.experience_years) {
      payload.experience_years = form.experience_years === '' ? null : Number(form.experience_years)
    }
    if (JSON.stringify(form.career_interests) !== JSON.stringify(saved.career_interests)) {
      payload.career_interests = form.career_interests
    }

    if (Object.keys(payload).length === 0) return

    setSaving(true)
    setFormError('')
    try {
      const updatedUser = await updateMyProfile(payload)
      setUser(updatedUser)
      setToast({ message: 'Profile saved successfully.', type: 'success' })
    } catch (error) {
      setFormError(extractUserErrorMessage(error, 'Failed to save your profile.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <AppLayout title="My Profile">
      <div className="space-y-6">
        <form onSubmit={handleSaveProfile} noValidate className="space-y-6">
          {/* Personal Information */}
          <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
            <div className="flex flex-wrap items-center gap-4 border-b border-[var(--to-border)] pb-5">
              <Avatar name={user?.full_name} size="lg" />
              <div className="min-w-0 flex-1">
                <h2 className="truncate font-heading text-xl font-bold text-[var(--to-text)]">
                  {user?.full_name}
                </h2>
                <p className="truncate text-sm text-[var(--to-text-muted)]">{user?.email}</p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {isDirty && <Badge variant="warning">Unsaved changes</Badge>}
                <Badge variant="primary">{completion.percentage}% complete</Badge>
              </div>
            </div>

            <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Input
                label="Full name"
                name="full_name"
                value={form.full_name}
                onChange={handleChange('full_name')}
                error={errors.full_name}
                required
              />
              <Input
                label="Email address"
                name="email"
                value={user?.email || ''}
                disabled
                helperText="Email address cannot be changed."
              />
            </div>
          </section>

          {/* Education */}
          <section
            id="education"
            className="scroll-mt-24 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6"
          >
            <h2 className="font-heading text-lg font-semibold text-[var(--to-text)]">Education</h2>
            <p className="mt-1 text-sm text-[var(--to-text-muted)]">
              Optional details help keep your profile complete and ready for future role matching.
            </p>

            <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Input
                label="Education level"
                placeholder="e.g., Undergraduate"
                value={form.education}
                onChange={handleChange('education')}
              />
              <Input
                label="College / University"
                placeholder="e.g., National Institute of Technology"
                value={form.college}
                onChange={handleChange('college')}
              />
              <Input
                label="Degree"
                placeholder="e.g., B.Tech"
                value={form.degree}
                onChange={handleChange('degree')}
              />
              <Input
                label="Branch / Major"
                placeholder="e.g., Computer Science"
                value={form.branch}
                onChange={handleChange('branch')}
              />
              <Input
                label="CGPA (0 – 10)"
                type="number"
                step="0.01"
                min="0"
                max="10"
                placeholder="e.g., 8.4"
                value={form.cgpa}
                onChange={handleChange('cgpa')}
                error={errors.cgpa}
              />
              <Input
                label="Graduation year"
                type="number"
                min="1950"
                max="2100"
                placeholder="e.g., 2027"
                value={form.graduation_year}
                onChange={handleChange('graduation_year')}
                error={errors.graduation_year}
              />
              <Input
                label="Experience (years)"
                type="number"
                step="0.5"
                min="0"
                max="80"
                placeholder="e.g., 0"
                value={form.experience_years}
                onChange={handleChange('experience_years')}
                error={errors.experience_years}
              />
            </div>
          </section>

          {/* Career Interests */}
          <section
            id="interests"
            className="scroll-mt-24 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6"
          >
            <h2 className="font-heading text-lg font-semibold text-[var(--to-text)]">
              Career interests
            </h2>
            <p className="mt-1 text-sm text-[var(--to-text-muted)]">
              Add areas you want to grow toward (e.g., Backend Engineering, Machine Learning).
            </p>

            <div className="mt-4 flex flex-col gap-2 sm:flex-row">
              <div className="flex-1">
                <Input
                  placeholder="Type an interest and press Add"
                  value={interestInput}
                  onChange={(e) => setInterestInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault()
                      handleAddInterest()
                    }
                  }}
                />
              </div>
              <Button type="button" variant="secondary" onClick={handleAddInterest}>
                <Plus className="h-4 w-4" aria-hidden="true" />
                Add
              </Button>
            </div>

            {form.career_interests.length > 0 && (
              <div className="mt-4 flex flex-wrap gap-2">
                {form.career_interests.map((interest) => (
                  <span
                    key={interest}
                    className="inline-flex items-center gap-1.5 rounded-full border border-[var(--to-border)] bg-[var(--to-surface-elevated)] px-3 py-1 text-xs font-medium text-[var(--to-text)]"
                  >
                    {interest}
                    <button
                      type="button"
                      onClick={() => handleRemoveInterest(interest)}
                      aria-label={`Remove ${interest}`}
                      className="rounded-full p-0.5 text-[var(--to-text-muted)] hover:text-[var(--to-error)]"
                    >
                      <X className="h-3 w-3" aria-hidden="true" />
                    </button>
                  </span>
                ))}
              </div>
            )}

            {formError && (
              <p role="alert" className="mt-4 text-sm font-medium text-[var(--to-error)]">
                {formError}
              </p>
            )}

            <div className="mt-6 flex flex-wrap items-center justify-end gap-3 border-t border-[var(--to-border)] pt-4">
              <Button variant="secondary" onClick={handleCancel} disabled={!isDirty || saving}>
                Cancel
              </Button>
              <Button type="submit" loading={saving} disabled={!isDirty}>
                Save profile
              </Button>
            </div>
          </section>
        </form>

        {/* Skills Management */}
        <SkillsManager
          skills={skills}
          onSkillsSaved={(updated) => setSkills(updated)}
          onToast={(message, type) => setToast({ message, type })}
        />
      </div>

      <Toast
        message={toast.message}
        type={toast.type}
        onClose={() => setToast({ message: '', type: 'success' })}
      />
    </AppLayout>
  )
}
