import { useEffect } from 'react'
import { ArrowLeft } from 'lucide-react'
import { Link } from 'react-router-dom'
import Button from '../components/common/Button.jsx'
import Logo from '../components/common/Logo.jsx'
import { ROUTES } from '../constants/routes.js'

export default function NotFound() {
  useEffect(() => {
    document.title = 'Page Not Found — TalentOrbit'
  }, [])

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[var(--to-bg)] px-4 text-center">
      <div className="max-w-md rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-8 shadow-sm">
        <div className="mb-6 flex justify-center">
          <Logo />
        </div>
        <p className="font-heading text-5xl font-bold text-[var(--to-primary)]">404</p>
        <h1 className="mt-3 font-heading text-xl font-semibold text-[var(--to-text)]">
          Page not found
        </h1>
        <p className="mt-2 text-sm text-[var(--to-text-muted)]">
          The page you are looking for does not exist or may have been moved.
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <Link to={ROUTES.LANDING}>
            <Button variant="secondary">
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              Back to home
            </Button>
          </Link>
          <Link to={ROUTES.DASHBOARD}>
            <Button>Go to dashboard</Button>
          </Link>
        </div>
      </div>
    </div>
  )
}
