import { Link } from 'react-router-dom'
import { ROUTES } from '../../constants/routes.js'
import Logo from '../common/Logo.jsx'

export default function Footer() {
  const year = new Date().getFullYear()

  return (
    <footer className="border-t border-[var(--to-border)] bg-[var(--to-surface)]">
      <div className="mx-auto flex max-w-6xl flex-col gap-8 px-4 py-10 sm:px-6 md:flex-row md:items-center md:justify-between">
        <div className="max-w-sm space-y-2">
          <Logo />
          <p className="text-sm text-[var(--to-text-muted)]">
            Structured skill tracking and personalized career preparation built for students and
            early-career professionals.
          </p>
        </div>

        <nav aria-label="Footer navigation" className="flex flex-wrap gap-x-6 gap-y-2 text-sm">
          <a href="/#features" className="text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            Features
          </a>
          <a href="/#how-it-works" className="text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            How it works
          </a>
          <Link to={ROUTES.LOGIN} className="text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            Sign in
          </Link>
          <Link to={ROUTES.REGISTER} className="text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            Create account
          </Link>
          <Link to={ROUTES.STATUS} className="text-[var(--to-text-muted)] hover:text-[var(--to-text)]">
            System status
          </Link>
        </nav>
      </div>
      <div className="border-t border-[var(--to-border)]">
        <div className="mx-auto max-w-6xl px-4 py-4 text-xs text-[var(--to-text-muted)] sm:px-6">
          &copy; {year} TalentOrbit. All rights reserved.
        </div>
      </div>
    </footer>
  )
}
