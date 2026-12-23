import { useEffect, useState } from 'react'
import {
  ArrowRight,
  Award,
  BookOpen,
  ChevronDown,
  Compass,
  FileText,
  Mic,
  Sparkles,
  UserCheck,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import Badge from '../components/common/Badge.jsx'
import Button from '../components/common/Button.jsx'
import CareerTwinVisual from '../components/landing/CareerTwinVisual.jsx'
import OrbitVisual from '../components/landing/OrbitVisual.jsx'
import Footer from '../components/layout/Footer.jsx'
import PublicNavbar from '../components/layout/PublicNavbar.jsx'
import { ROUTES } from '../constants/routes.js'

const WORKFLOW_STEPS = [
  {
    step: '01',
    title: 'Build your profile',
    description: 'Add your education, interests and current skills.',
    icon: UserCheck,
    available: true,
  },
  {
    step: '02',
    title: 'Discover your skill gaps',
    description: 'Understand what your target role requires.',
    icon: Compass,
    available: false,
  },
  {
    step: '03',
    title: 'Follow your roadmap',
    description: 'Work through a personalized learning plan.',
    icon: BookOpen,
    available: false,
  },
  {
    step: '04',
    title: 'Practice and improve',
    description: 'Build confidence through assessments and interviews.',
    icon: Award,
    available: false,
  },
]

const FAQS = [
  {
    q: 'What is TalentOrbit?',
    a: 'TalentOrbit helps students and professionals organize their skills, explore career goals and plan their preparation.',
  },
  {
    q: 'Who can use TalentOrbit?',
    a: 'Students preparing for internships or placements as well as early-career professionals looking to structure their next career move.',
  },
  {
    q: 'Which features are available today?',
    a: 'You can create an account, manage your education profile, add career interests and track your self-reported skills right now. Additional AI tools are coming soon.',
  },
  {
    q: 'How can I update my skills?',
    a: 'After signing in, open My Profile to add new skills, adjust proficiency sliders or remove manual entries. Your dashboard updates immediately.',
  },
  {
    q: 'How will personalized preparation work?',
    a: 'Upcoming tools will connect your profile and skills to resume insights, role benchmarks, learning roadmaps, practice quizzes and mock interviews.',
  },
  {
    q: 'Does TalentOrbit guarantee a job?',
    a: 'No. TalentOrbit is a preparation and self-assessment workspace built to support your growth, not a hiring agency or placement guarantee.',
  },
]

export default function Landing() {
  const [openFaq, setOpenFaq] = useState(0)

  useEffect(() => {
    document.title = 'TalentOrbit — Personalized Growth & Career Intelligence'
  }, [])

  return (
    <div className="min-h-screen bg-[var(--to-bg)] text-[var(--to-text)]">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <PublicNavbar />

      <main id="main-content">
        {/* Hero */}
        <section className="mx-auto grid max-w-7xl grid-cols-1 items-center gap-10 px-4 pb-14 pt-10 sm:px-6 lg:grid-cols-12 lg:gap-12 lg:pb-20 lg:pt-16">
          <div className="lg:col-span-6">
            <Badge variant="primary" className="mb-5">
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              AI-powered career intelligence
            </Badge>
            <h1 className="font-heading text-4xl font-bold leading-[1.08] tracking-tight text-[var(--to-text)] sm:text-5xl lg:text-[3.75rem]">
              Know your skills.
              <br />
              <span className="text-[var(--to-primary)]">Plan your next move.</span>
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-[var(--to-text-secondary)] sm:text-lg">
              Bring your skills, career goals and preparation together in one place. Start with your
              profile and build a clearer picture of what to learn next.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link to={ROUTES.REGISTER}>
                <Button size="lg">
                  Get started
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Button>
              </Link>
              <a href="#how-it-works">
                <Button variant="secondary" size="lg">
                  See how it works
                </Button>
              </a>
            </div>
            <p className="mt-5 text-sm text-[var(--to-text-muted)]">
              Start with your profile and skills today. AI-powered insights are coming soon.
            </p>
          </div>

          <div className="lg:col-span-6">
            <OrbitVisual />
          </div>
        </section>

        {/* Asymmetric Features Bento */}
        <section
          id="features"
          className="border-t border-[var(--to-border)] bg-[var(--to-surface)] py-16 lg:py-20"
        >
          <div className="mx-auto max-w-7xl px-4 sm:px-6">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
              <div className="max-w-2xl">
                <h2 className="font-heading text-3xl font-bold tracking-tight text-[var(--to-text)] sm:text-4xl">
                  Everything you need to prepare with purpose.
                </h2>
                <p className="mt-3 text-base text-[var(--to-text-secondary)]">
                  Build your profile today and explore the career tools planned for TalentOrbit.
                </p>
              </div>
              <Badge variant="teal" className="w-fit shrink-0">
                More tools coming soon
              </Badge>
            </div>

            <div className="mt-10 grid grid-cols-1 gap-5 lg:grid-cols-12">
              {/* Wide panel: AI Resume Intelligence */}
              <article className="flex flex-col justify-between gap-6 rounded-2xl border border-[var(--to-border)] bg-[var(--to-bg)] p-6 sm:flex-row sm:items-center lg:col-span-7">
                <div className="max-w-sm">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--to-primary-soft)] text-[var(--to-primary)]">
                    <FileText className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <h3 className="mt-4 font-heading text-lg font-semibold text-[var(--to-text)]">
                    AI Resume Intelligence
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--to-text-secondary)]">
                    Turn your resume into structured experience, highlighted skills and focused
                    suggestions aligned with your target role.
                  </p>
                </div>
                <div
                  aria-hidden="true"
                  className="w-full max-w-[210px] shrink-0 space-y-2.5 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] p-4"
                >
                  <div className="h-2.5 w-24 rounded bg-[var(--to-primary)]/30" />
                  <div className="h-2 w-full rounded bg-[var(--to-surface-elevated)]" />
                  <div className="h-2 w-4/5 rounded bg-[var(--to-surface-elevated)]" />
                  <div className="flex flex-wrap gap-1.5 pt-2">
                    <span className="h-5 w-12 rounded-full bg-[var(--to-primary-soft)]" />
                    <span className="h-5 w-14 rounded-full bg-[var(--to-accent-soft)]" />
                    <span className="h-5 w-10 rounded-full bg-[var(--to-surface-elevated)]" />
                  </div>
                </div>
              </article>

              {/* Medium panel: Skill Gap Analysis */}
              <article className="flex flex-col justify-between gap-5 rounded-2xl border border-[var(--to-border)] bg-[var(--to-bg)] p-6 lg:col-span-5">
                <div>
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--to-accent-soft)] text-[var(--to-accent)]">
                    <Compass className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <h3 className="mt-4 font-heading text-lg font-semibold text-[var(--to-text)]">
                    Skill Gap Analysis
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--to-text-secondary)]">
                    Compare your current strengths against role expectations to focus where it counts.
                  </p>
                </div>
                <div aria-hidden="true" className="space-y-2">
                  <div className="h-2 w-full overflow-hidden rounded-full bg-[var(--to-surface-elevated)]">
                    <div className="h-full w-4/5 rounded-full bg-[var(--to-primary)]" />
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-[var(--to-surface-elevated)]">
                    <div className="h-full w-1/2 rounded-full bg-[var(--to-accent)]" />
                  </div>
                </div>
              </article>

              {/* Roadmap */}
              <article className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-bg)] p-6 lg:col-span-4">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--to-primary-soft)] text-[var(--to-primary)]">
                  <BookOpen className="h-5 w-5" aria-hidden="true" />
                </div>
                <h3 className="mt-4 font-heading text-lg font-semibold text-[var(--to-text)]">
                  Personalized Roadmaps
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-[var(--to-text-secondary)]">
                  Weekly learning milestones shaped around your existing skills and schedule.
                </p>
              </article>

              {/* Practice Assessments */}
              <article className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-bg)] p-6 lg:col-span-4">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--to-accent-soft)] text-[var(--to-accent)]">
                  <Award className="h-5 w-5" aria-hidden="true" />
                </div>
                <h3 className="mt-4 font-heading text-lg font-semibold text-[var(--to-text)]">
                  Practice Assessments
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-[var(--to-text-secondary)]">
                  Targeted practice questions to reinforce fundamentals and track real growth.
                </p>
              </article>

              {/* AI Mock Interviews */}
              <article className="flex flex-col justify-between gap-4 rounded-2xl border border-[var(--to-border)] bg-[var(--to-bg)] p-6 lg:col-span-4">
                <div>
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--to-primary-soft)] text-[var(--to-secondary)]">
                    <Mic className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <h3 className="mt-4 font-heading text-lg font-semibold text-[var(--to-text)]">
                    AI Mock Interviews
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--to-text-secondary)]">
                    Rehearse technical and behavioral conversations with clear, structured feedback.
                  </p>
                </div>
                <div aria-hidden="true" className="flex h-7 items-center gap-1">
                  {[10, 18, 26, 14, 22, 12, 24, 16, 10, 18, 12].map((h, i) => (
                    <span
                      key={i}
                      className="w-1.5 rounded-full bg-[var(--to-primary)]/40"
                      style={{ height: `${h}px` }}
                    />
                  ))}
                </div>
              </article>
            </div>
          </div>
        </section>

        {/* Connected Career Journey Timeline */}
        <section id="how-it-works" className="border-t border-[var(--to-border)] py-16 lg:py-20">
          <div className="mx-auto max-w-7xl px-4 sm:px-6">
            <div className="max-w-2xl">
              <h2 className="font-heading text-3xl font-bold tracking-tight text-[var(--to-text)] sm:text-4xl">
                How it works
              </h2>
              <p className="mt-3 text-base text-[var(--to-text-secondary)]">
                A clear, connected journey from your current profile to confident preparation.
              </p>
            </div>

            <div className="relative mt-12">
              {/* Horizontal connector on desktop */}
              <div
                aria-hidden="true"
                className="absolute left-0 right-0 top-6 hidden h-0.5 bg-[var(--to-border)] lg:block"
              />
              <ol className="grid grid-cols-1 gap-8 lg:grid-cols-4 lg:gap-6">
                {WORKFLOW_STEPS.map((item) => {
                  const Icon = item.icon
                  return (
                    <li key={item.step} className="relative flex gap-4 lg:flex-col lg:gap-4">
                      <div
                        className={`relative z-10 flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border-2 ${
                          item.available
                            ? 'border-[var(--to-primary)] bg-[var(--to-primary)] text-white shadow-sm'
                            : 'border-[var(--to-border)] bg-[var(--to-surface)] text-[var(--to-text-muted)]'
                        }`}
                      >
                        <Icon className="h-5 w-5" aria-hidden="true" />
                      </div>
                      <div className="pt-0.5">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-heading text-xs font-bold tracking-wider text-[var(--to-primary)]">
                            STEP {item.step}
                          </span>
                          <Badge variant={item.available ? 'success' : 'neutral'}>
                            {item.available ? 'Available now' : 'Coming soon'}
                          </Badge>
                        </div>
                        <h3 className="mt-2 font-heading text-base font-semibold text-[var(--to-text)]">
                          {item.title}
                        </h3>
                        <p className="mt-1 text-sm leading-relaxed text-[var(--to-text-secondary)]">
                          {item.description}
                        </p>
                      </div>
                    </li>
                  )
                })}
              </ol>
            </div>
          </div>
        </section>

        {/* Career Twin Conceptual Section */}
        <section
          id="career-intelligence"
          className="border-t border-[var(--to-border)] bg-[var(--to-surface)] py-16 lg:py-20"
        >
          <div className="mx-auto grid max-w-7xl grid-cols-1 items-center gap-10 px-4 sm:px-6 lg:grid-cols-12">
            <div className="lg:col-span-5">
              <Badge variant="primary">Coming soon</Badge>
              <h2 className="mt-3 font-heading text-3xl font-bold tracking-tight text-[var(--to-text)] sm:text-4xl">
                Meet your Career Twin.
              </h2>
              <p className="mt-4 text-base leading-relaxed text-[var(--to-text-secondary)]">
                A living picture of your skills, learning progress and career goals. As you learn
                and practice, your Career Twin will help you understand how your preparation is
                evolving.
              </p>
            </div>
            <div className="lg:col-span-7">
              <CareerTwinVisual />
            </div>
          </div>
        </section>

        {/* FAQ */}
        <section id="faq" className="border-t border-[var(--to-border)] py-16 lg:py-20">
          <div className="mx-auto max-w-3xl px-4 sm:px-6">
            <h2 className="text-center font-heading text-3xl font-bold tracking-tight text-[var(--to-text)]">
              Frequently asked questions
            </h2>
            <div className="mt-8 divide-y divide-[var(--to-border)] rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)]">
              {FAQS.map((item, idx) => {
                const isOpen = openFaq === idx
                return (
                  <div key={item.q}>
                    <button
                      type="button"
                      onClick={() => setOpenFaq(isOpen ? -1 : idx)}
                      aria-expanded={isOpen}
                      className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left text-base font-semibold text-[var(--to-text)] transition-colors hover:bg-[var(--to-surface-elevated)]/60"
                    >
                      <span>{item.q}</span>
                      <ChevronDown
                        className={`h-4 w-4 shrink-0 text-[var(--to-text-muted)] transition-transform duration-150 ${
                          isOpen ? 'rotate-180' : ''
                        }`}
                        aria-hidden="true"
                      />
                    </button>
                    {isOpen && (
                      <div className="px-5 pb-5 text-sm leading-relaxed text-[var(--to-text-secondary)]">
                        {item.a}
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          </div>
        </section>

        {/* Final CTA */}
        <section className="border-t border-[var(--to-border)] bg-gradient-to-br from-[#4F46E5]/[0.06] via-[var(--to-surface)] to-[#0D9488]/[0.06] py-16">
          <div className="mx-auto max-w-3xl px-4 text-center sm:px-6">
            <h2 className="font-heading text-3xl font-bold tracking-tight text-[var(--to-text)] sm:text-4xl">
              Take the first step toward your next role.
            </h2>
            <p className="mt-3 text-base text-[var(--to-text-secondary)]">
              Set up your profile and organize your skills in minutes.
            </p>
            <div className="mt-7">
              <Link to={ROUTES.REGISTER}>
                <Button size="lg">
                  Create your account
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Button>
              </Link>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  )
}
