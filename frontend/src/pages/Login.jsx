import { useEffect, useState } from 'react'
import { AlertCircle, Info } from 'lucide-react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import Button from '../components/common/Button.jsx'
import Input from '../components/common/Input.jsx'
import PasswordInput from '../components/common/PasswordInput.jsx'
import AuthLayout from '../components/layout/AuthLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import { useAuth } from '../hooks/useAuth.js'
import { extractUserErrorMessage } from '../utils/errorHandler.js'
import { getSafeRedirectPath, validateEmail } from '../utils/validation.js'

export default function Login() {
  const { login, sessionNotice, setSessionNotice } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    document.title = 'Sign In — TalentOrbit'
  }, [])

  const destination = getSafeRedirectPath(location.state?.from, ROUTES.DASHBOARD)

  const handleSubmit = async (event) => {
    event.preventDefault()
    if (submitting) return

    const errors = {
      email: validateEmail(email),
      password: !password ? 'Password is required.' : '',
    }
    const cleanedErrors = Object.fromEntries(
      Object.entries(errors).filter(([, msg]) => Boolean(msg)),
    )
    setFieldErrors(cleanedErrors)
    setFormError('')

    if (Object.keys(cleanedErrors).length > 0) return

    setSubmitting(true)
    try {
      await login({ email: email.trim(), password })
      setSessionNotice('')
      navigate(destination, { replace: true })
    } catch (error) {
      setFormError(
        extractUserErrorMessage(
          error,
          'Unable to sign in. Please verify your credentials and try again.',
        ),
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      asideTitle="Welcome back to your workspace."
      asideDescription="Continue building your profile and tracking your progress."
      asidePoints={[
        'Review your education details and career interests.',
        'Keep your self-reported skills up to date.',
        'Keep your account secure.',
      ]}
    >
      <div className="mb-6">
        <h1 className="font-heading text-2xl font-bold tracking-tight text-[var(--to-text)] sm:text-3xl">
          Welcome back
        </h1>
        <p className="mt-1.5 text-sm text-[var(--to-text-secondary)]">
          Sign in to access your TalentOrbit workspace.
        </p>
      </div>

      {sessionNotice && !formError && (
        <div
          role="status"
          className="mb-5 flex items-start gap-2.5 rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-3 text-sm text-indigo-900 dark:border-indigo-500/30 dark:bg-indigo-950/50 dark:text-indigo-200"
        >
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-[var(--to-primary)]" aria-hidden="true" />
          <span>{sessionNotice}</span>
        </div>
      )}

      {formError && (
        <div
          role="alert"
          className="mb-5 flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-500/30 dark:bg-red-950/50 dark:text-red-200"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[var(--to-error)]" aria-hidden="true" />
          <span>{formError}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <Input
          label="Email address"
          name="email"
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          error={fieldErrors.email}
          required
        />

        <PasswordInput
          label="Password"
          name="password"
          autoComplete="current-password"
          placeholder="Enter your password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={fieldErrors.password}
          required
        />

        <Button type="submit" loading={submitting} className="mt-2 w-full">
          Sign in
        </Button>
      </form>

      <p className="mt-6 text-center text-sm text-[var(--to-text-muted)]">
        New to TalentOrbit?{' '}
        <Link
          to={ROUTES.REGISTER}
          className="font-semibold text-[var(--to-primary)] hover:underline"
        >
          Create an account
        </Link>
      </p>
    </AuthLayout>
  )
}
