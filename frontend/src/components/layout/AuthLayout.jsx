import { CheckCircle2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { ROUTES } from '../../constants/routes.js'
import Logo from '../common/Logo.jsx'
import ThemeToggle from '../common/ThemeToggle.jsx'
import OrbitVisual from '../landing/OrbitVisual.jsx'

export default function AuthLayout({
  children,
  asideTitle,
  asideDescription,
  asidePoints = [],
}) {
  return (
    <div className="min-h-screen bg-[var(--to-bg)] lg:grid lg:grid-cols-12">
      <aside className="hidden flex-col justify-between border-r border-[var(--to-border)] bg-gradient-to-br from-[#4F46E5]/[0.06] via-[var(--to-surface)] to-[#0D9488]/[0.05] p-8 xl:p-12 lg:col-span-5 lg:flex">
        <div className="flex items-center justify-between">
          <Link to={ROUTES.LANDING} aria-label="Back to TalentOrbit home">
            <Logo />
          </Link>
        </div>

        <div className="my-auto flex flex-col justify-center py-6">
          <OrbitVisual compact />
          <div className="mt-6 max-w-md">
            <h2 className="font-heading text-2xl font-bold tracking-tight text-[var(--to-text)] xl:text-[1.75rem]">
              {asideTitle}
            </h2>
            <p className="mt-2.5 text-sm leading-relaxed text-[var(--to-text-secondary)]">
              {asideDescription}
            </p>
            {asidePoints.length > 0 && (
              <ul className="mt-5 space-y-2.5">
                {asidePoints.map((point) => (
                  <li key={point} className="flex items-start gap-2.5 text-sm text-[var(--to-text-secondary)]">
                    <CheckCircle2
                      className="mt-0.5 h-4 w-4 shrink-0 text-[var(--to-accent)]"
                      aria-hidden="true"
                    />
                    <span>{point}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        <p className="text-xs text-[var(--to-text-muted)]">
          Personalized Growth &amp; Career Intelligence
        </p>
      </aside>

      <main id="main-content" className="flex min-h-screen flex-col px-4 py-6 sm:px-8 lg:col-span-7">
        <div className="flex items-center justify-between">
          <Link to={ROUTES.LANDING} className="lg:hidden" aria-label="Back to TalentOrbit home">
            <Logo />
          </Link>
          <div className="ml-auto">
            <ThemeToggle />
          </div>
        </div>

        <div className="mx-auto my-auto w-full max-w-[440px] py-6">{children}</div>
      </main>
    </div>
  )
}
