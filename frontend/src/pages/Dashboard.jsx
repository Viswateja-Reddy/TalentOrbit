import { useEffect, useState } from 'react'
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  Circle,
  Compass,
  GraduationCap,
  Mic,
} from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import Badge from '../components/common/Badge.jsx'
import Button from '../components/common/Button.jsx'
import ErrorState from '../components/common/ErrorState.jsx'
import Skeleton from '../components/common/Skeleton.jsx'
import Toast from '../components/common/Toast.jsx'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import { useAuth } from '../hooks/useAuth.js'
import { extractUserErrorMessage } from '../utils/errorHandler.js'
import {
  calculateProfileCompletion,
  formatDisplayFirstName,
  getGreetingByLocalTime,
  hasEducationDetails,
} from '../utils/profileCompletion.js'
import { proficiencyToPercent } from '../utils/validation.js'

const COMING_NEXT = []

function ProfileCompletionRing({ percentage }) {
  const radius = 44
  const circumference = 2 * Math.PI * radius
  const offset = circumference - (Math.max(0, Math.min(100, percentage)) / 100) * circumference

  return (
    <div className="relative flex h-28 w-28 shrink-0 items-center justify-center">
      <svg className="h-full w-full -rotate-90" viewBox="0 0 104 104" aria-hidden="true">
        <circle
          cx="52"
          cy="52"
          r={radius}
          fill="none"
          stroke="var(--to-surface-elevated)"
          strokeWidth="10"
        />
        <circle
          cx="52"
          cy="52"
          r={radius}
          fill="none"
          stroke="var(--to-primary)"
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          className="transition-[stroke-dashoffset] duration-500 ease-out"
        />
      </svg>
      <span className="absolute font-heading text-2xl font-bold text-[var(--to-text)]">
        {percentage}%
      </span>
    </div>
  )
}

function EmptySkillsIllustration() {
  return (
    <svg
      width="88"
      height="64"
      viewBox="0 0 88 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
      className="mb-3"
    >
      <rect x="6" y="10" width="76" height="12" rx="6" fill="var(--to-surface-elevated)" />
      <rect x="6" y="10" width="38" height="12" rx="6" fill="var(--to-primary)" fillOpacity="0.35" />
      <rect x="6" y="28" width="76" height="12" rx="6" fill="var(--to-surface-elevated)" />
      <rect x="6" y="28" width="54" height="12" rx="6" fill="var(--to-accent)" fillOpacity="0.4" />
      <rect x="6" y="46" width="58" height="12" rx="6" fill="var(--to-surface-elevated)" />
      <circle cx="75" cy="52" r="7" fill="var(--to-primary)" />
      <path d="M72 52h6M75 49v6" stroke="#FFFFFF" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  )
}

export default function Dashboard() {
  const { user, skills, refreshProfileAndSkills } = useAuth()
  const location = useLocation()
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [showAllSkills, setShowAllSkills] = useState(false)
  const [toastMessage, setToastMessage] = useState(location.state?.welcomeToast || '')

  useEffect(() => {
    document.title = 'Dashboard — TalentOrbit'
  }, [])

  const loadData = async () => {
    setLoading(true)
    setError('')
    try {
      await refreshProfileAndSkills()
    } catch (err) {
      setError(extractUserErrorMessage(err, 'Unable to refresh your dashboard data.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const firstName = formatDisplayFirstName(user?.full_name)
  const greeting = getGreetingByLocalTime()
  const todayLabel = new Date().toLocaleDateString(undefined, {
    weekday: 'long',
    month: 'short',
    day: 'numeric',
  })
  const completion = calculateProfileCompletion(user, skills)
  const missingItems = completion.checks.filter((c) => !c.done).slice(0, 2)
  const hasEdu = hasEducationDetails(user)
  const hasInterests = Array.isArray(user?.career_interests) && user.career_interests.length > 0
  const visibleSkills = showAllSkills ? skills : skills.slice(0, 5)

  const nextSteps = [
    {
      id: 'education',
      label: 'Complete education details',
      done: hasEdu,
      to: `${ROUTES.PROFILE}#education`,
    },
    {
      id: 'interests',
      label: 'Add career interests',
      done: hasInterests,
      to: `${ROUTES.PROFILE}#interests`,
    },
    {
      id: 'skills',
      label: 'Record your first skill',
      done: skills.length > 0,
      to: `${ROUTES.PROFILE}#skills`,
    },
    {
      id: 'review',
      label: 'Review your profile',
      done: completion.percentage === 100,
      to: ROUTES.PROFILE,
    },
  ]

  const allStepsDone = nextSteps.every((s) => s.done)

  return (
    <AppLayout title="Dashboard">
      <div className="space-y-6">
        {/* Welcome Banner */}
        <section className="relative overflow-hidden rounded-2xl border border-[var(--to-primary)]/20 bg-gradient-to-br from-[#4F46E5]/[0.09] via-[var(--to-surface)] to-[#0D9488]/[0.06] p-6 sm:p-7">
          {/* Subtle decorative orbital arcs */}
          <svg
            aria-hidden="true"
            viewBox="0 0 260 180"
            fill="none"
            className="pointer-events-none absolute -right-6 -top-6 hidden h-48 w-64 opacity-50 sm:block"
          >
            <circle cx="200" cy="70" r="110" stroke="var(--to-primary)" strokeWidth="1.25" strokeOpacity="0.25" strokeDasharray="4 6" />
            <circle cx="200" cy="70" r="72" stroke="var(--to-accent)" strokeWidth="1.25" strokeOpacity="0.3" />
            <circle cx="132" cy="96" r="5" fill="var(--to-primary)" fillOpacity="0.55" />
            <circle cx="218" cy="140" r="4" fill="var(--to-accent)" fillOpacity="0.65" />
          </svg>

          <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-[var(--to-primary)]">
                {todayLabel}
              </p>
              <h2 className="mt-1 font-heading text-[1.75rem] font-bold tracking-tight text-[var(--to-text)] sm:text-[2rem]">
                {greeting}, {firstName}
              </h2>
              <p className="mt-1.5 max-w-xl text-sm text-[var(--to-text-secondary)] sm:text-[15px]">
                {completion.percentage < 80
                  ? 'Your profile is taking shape. Add your details to complete the next step.'
                  : 'Your profile looks great. Keep your skills updated as you grow.'}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link to={ROUTES.RESUME} className="shrink-0">
                <Button variant="secondary">Analyze resume</Button>
              </Link>
              <Link to={ROUTES.PROFILE} className="shrink-0">
                <Button>
                  {completion.percentage < 100 ? 'Complete profile' : 'Edit profile'}
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Button>
              </Link>
            </div>
          </div>
        </section>

        {error && (
          <ErrorState
            title="Could not refresh your workspace"
            message={error}
            onRetry={loadData}
          />
        )}

        {/* Primary Grid: Profile Completion (single ring) + Next Steps */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <section className="flex flex-col gap-5 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6 sm:flex-row sm:items-center lg:col-span-7">
            <ProfileCompletionRing percentage={completion.percentage} />
            <div className="min-w-0 flex-1">
              <p className="text-xs font-semibold uppercase tracking-wider text-[var(--to-text-muted)]">
                Profile completion
              </p>
              <h3 className="mt-1 font-heading text-lg font-semibold text-[var(--to-text)]">
                {completion.completed} of {completion.total} details completed
              </h3>
              {missingItems.length > 0 ? (
                <div className="mt-2.5 text-sm text-[var(--to-text-secondary)]">
                  <span className="font-medium text-[var(--to-text)]">Next: </span>
                  {missingItems.map((m) => m.label).join(' · ')}
                </div>
              ) : (
                <p className="mt-2 text-sm font-medium text-[var(--to-success)]">
                  Every profile detail is filled in.
                </p>
              )}
              <p className="mt-1.5 text-xs text-[var(--to-text-muted)]">
                Based on the details in your profile.
              </p>
            </div>
          </section>

          <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6 lg:col-span-5">
            <div className="flex items-center justify-between gap-2">
              <h3 className="font-heading text-base font-semibold text-[var(--to-text)]">
                Next steps
              </h3>
              {allStepsDone && <Badge variant="success">All set</Badge>}
            </div>
            <ul className="mt-3.5 space-y-2">
              {nextSteps.map((step) => (
                <li key={step.id}>
                  <Link
                    to={step.to}
                    className="flex items-center justify-between gap-3 rounded-xl px-3 py-2 text-sm transition-colors hover:bg-[var(--to-surface-elevated)]"
                  >
                    <span className="flex items-center gap-2.5">
                      {step.done ? (
                        <CheckCircle2 className="h-4 w-4 shrink-0 text-[var(--to-success)]" aria-hidden="true" />
                      ) : (
                        <Circle className="h-4 w-4 shrink-0 text-[var(--to-text-muted)]" aria-hidden="true" />
                      )}
                      <span
                        className={
                          step.done
                            ? 'text-[var(--to-text-muted)] line-through'
                            : 'font-medium text-[var(--to-text)]'
                        }
                      >
                        {step.label}
                      </span>
                    </span>
                    <ArrowRight className="h-3.5 w-3.5 shrink-0 text-[var(--to-text-muted)]" aria-hidden="true" />
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        </div>

        {/* Secondary Grid: Skills + Education */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6 lg:col-span-7">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="font-heading text-base font-semibold text-[var(--to-text)]">
                  My Skills
                </h3>
                <p className="mt-0.5 text-xs text-[var(--to-text-muted)]">
                  {skills.length} recorded · Manual entries are self-reported
                </p>
              </div>
              <Link to={`${ROUTES.PROFILE}#skills`}>
                <Button variant="secondary" size="sm">
                  Manage skills
                </Button>
              </Link>
            </div>

            <div className="mt-5">
              {loading ? (
                <div className="space-y-3">
                  <Skeleton className="h-9 w-full" />
                  <Skeleton className="h-9 w-full" />
                </div>
              ) : skills.length === 0 ? (
                <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-[var(--to-border)] bg-[var(--to-bg)] px-6 py-8 text-center">
                  <EmptySkillsIllustration />
                  <h4 className="font-heading text-base font-semibold text-[var(--to-text)]">
                    Your skill profile starts here.
                  </h4>
                  <p className="mt-1 max-w-xs text-sm text-[var(--to-text-muted)]">
                    Add the tools and technologies you already know.
                  </p>
                  <Link to={`${ROUTES.PROFILE}#skills`} className="mt-4">
                    <Button size="sm">Add your first skill</Button>
                  </Link>
                </div>
              ) : (
                <>
                  <ul className="space-y-3.5">
                    {visibleSkills.map((skill, idx) => {
                      const pct = proficiencyToPercent(skill.proficiency_level)
                      const barColor =
                        idx % 2 === 0 ? 'bg-[var(--to-primary)]' : 'bg-[var(--to-accent)]'
                      return (
                        <li key={skill.id} className="space-y-1.5">
                          <div className="flex items-center justify-between gap-2 text-sm">
                            <span className="truncate font-medium text-[var(--to-text)]">
                              {skill.name}
                            </span>
                            <div className="flex shrink-0 items-center gap-2">
                              <Badge variant={skill.source === 'manual' ? 'neutral' : 'teal'}>
                                {skill.source === 'manual'
                                  ? 'Self-reported'
                                  : skill.source === 'resume'
                                    ? 'From resume · Self-rated'
                                    : skill.source}
                              </Badge>
                              <span className="w-10 text-right font-semibold text-[var(--to-text)]">
                                {pct}%
                              </span>
                            </div>
                          </div>
                          <div className="h-2 w-full overflow-hidden rounded-full bg-[var(--to-surface-elevated)]">
                            <div
                              className={`h-full rounded-full transition-[width] duration-300 ${barColor}`}
                              style={{ width: `${pct}%` }}
                            />
                          </div>
                        </li>
                      )
                    })}
                  </ul>
                  {skills.length > 5 && (
                    <button
                      type="button"
                      onClick={() => setShowAllSkills((v) => !v)}
                      className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-[var(--to-primary)] hover:underline"
                    >
                      {showAllSkills ? 'Show fewer' : `View all ${skills.length} skills`}
                      <ChevronDown
                        className={`h-4 w-4 transition-transform ${showAllSkills ? 'rotate-180' : ''}`}
                        aria-hidden="true"
                      />
                    </button>
                  )}
                </>
              )}
            </div>
          </section>

          <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6 lg:col-span-5">
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <GraduationCap className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
                <h3 className="font-heading text-base font-semibold text-[var(--to-text)]">
                  Education &amp; Career
                </h3>
              </div>
              <Link to={ROUTES.PROFILE}>
                <Button variant="ghost" size="sm">
                  Edit
                </Button>
              </Link>
            </div>

            {!hasEdu && !hasInterests && typeof user?.cgpa !== 'number' ? (
              <div className="mt-5 rounded-xl border border-dashed border-[var(--to-border)] bg-[var(--to-bg)] px-5 py-7 text-center">
                <p className="text-sm font-medium text-[var(--to-text)]">
                  Add your education details to personalize your profile.
                </p>
                <p className="mt-1 text-xs text-[var(--to-text-muted)]">
                  College, degree, graduation year and career interests appear here.
                </p>
                <Link to={`${ROUTES.PROFILE}#education`} className="mt-4 inline-block">
                  <Button variant="secondary" size="sm">
                    Add education
                  </Button>
                </Link>
              </div>
            ) : (
              <>
                <dl className="mt-4 space-y-2.5 text-sm">
                  {[
                    { label: 'College', value: user?.college },
                    { label: 'Degree', value: user?.degree },
                    { label: 'Branch', value: user?.branch },
                    { label: 'CGPA', value: typeof user?.cgpa === 'number' ? user.cgpa : null },
                    { label: 'Graduation year', value: user?.graduation_year },
                    {
                      label: 'Experience',
                      value:
                        typeof user?.experience_years === 'number'
                          ? `${user.experience_years} yr${user.experience_years === 1 ? '' : 's'}`
                          : null,
                    },
                  ]
                    .filter((row) => row.value !== null && row.value !== undefined && row.value !== '')
                    .map((row) => (
                      <div key={row.label} className="flex items-start justify-between gap-4 border-b border-[var(--to-border)]/60 pb-2 last:border-0">
                        <dt className="shrink-0 text-[var(--to-text-muted)]">{row.label}</dt>
                        <dd className="text-right font-medium text-[var(--to-text)] break-words">
                          {String(row.value)}
                        </dd>
                      </div>
                    ))}
                </dl>

                {hasInterests && (
                  <div className="mt-4">
                    <p className="text-xs font-medium text-[var(--to-text-muted)]">Career interests</p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {user.career_interests.map((interest) => (
                        <Badge key={interest} variant="primary">
                          {interest}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}
              </>
            )}
          </section>
        </div>

        {/* Skill Gap Analysis CTA */}
        <section className="flex flex-col gap-4 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-5 shadow-sm sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[var(--to-primary)]/10 text-[var(--to-primary)]">
              <Compass className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h3 className="font-heading text-sm font-semibold text-[var(--to-text)]">
                Discover your skill gaps
              </h3>
              <p className="mt-0.5 text-xs text-[var(--to-text-muted)]">
                Compare your recorded skills against target career roles and get prioritized next steps.
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link to={ROUTES.MOCK_INTERVIEWS}>
              <Button type="button" variant="outline">
                <Mic className="h-4 w-4" aria-hidden="true" />
                Mock Interviews
              </Button>
            </Link>
            <Link to={ROUTES.PRACTICE_TESTS}>
              <Button type="button" variant="outline">
                Practice Tests
              </Button>
            </Link>
            <Link to={ROUTES.ROADMAP}>
              <Button type="button" variant="outline">
                <BookOpen className="h-4 w-4" aria-hidden="true" />
                Learning Roadmap
              </Button>
            </Link>
            <Link to={ROUTES.SKILL_GAP}>
              <Button type="button">
                Analyze skills
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Button>
            </Link>
          </div>
        </section>

        {/* Compact What's Coming Next */}
        <section className="flex flex-col gap-4 rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)]/70 p-5 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h3 className="font-heading text-sm font-semibold text-[var(--to-text)]">
              What&apos;s coming next
            </h3>
            <p className="mt-0.5 text-xs text-[var(--to-text-muted)]">
              More career tools are on the way.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {COMING_NEXT.map((item) => {
              const Icon = item.icon
              return (
                <span
                  key={item.id}
                  className="inline-flex items-center gap-1.5 rounded-full border border-[var(--to-border)] bg-[var(--to-bg)] px-3 py-1.5 text-xs font-medium text-[var(--to-text-secondary)]"
                >
                  <Icon className="h-3.5 w-3.5 text-[var(--to-primary)]" aria-hidden="true" />
                  {item.title}
                </span>
              )
            })}
          </div>
        </section>
      </div>

      <Toast message={toastMessage} type="success" onClose={() => setToastMessage('')} />
    </AppLayout>
  )
}
