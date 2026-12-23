import { useEffect, useState } from 'react'
import { AlertCircle } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import PasswordChecklist from '../components/auth/PasswordChecklist.jsx'
import Button from '../components/common/Button.jsx'
import Input from '../components/common/Input.jsx'
import PasswordInput from '../components/common/PasswordInput.jsx'
import AuthLayout from '../components/layout/AuthLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import { useAuth } from '../hooks/useAuth.js'
import { extractUserErrorMessage } from '../utils/errorHandler.js'
import {
  validateEmail,
  validateFullName,
  validatePasswordPolicy,
} from '../utils/validation.js'

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()

  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    document.title = 'Create Account — TalentOrbit'
  }, [])

  const handleSubmit = async (event) => {
    event.preventDefault()
    if (submitting) return

    const errors = {
      fullName: validateFullName(fullName),
      email: validateEmail(email),
      password: validatePasswordPolicy(password),
      confirmPassword:
        password !== confirmPassword ? 'Passwords do not match.' : '',
    }

    const cleanedErrors = Object.fromEntries(
      Object.entries(errors).filter(([, msg]) => Boolean(msg)),
    )
    setFieldErrors(cleanedErrors)
    setFormError('')

    if (Object.keys(cleanedErrors).length > 0) return

    setSubmitting(true)
    try {
      await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
      })
      navigate(ROUTES.DASHBOARD, {
        replace: true,
        state: { welcomeToast: 'Welcome to TalentOrbit! Complete your profile to get started.' },
      })
    } catch (error) {
      setFormError(
        extractUserErrorMessage(
          error,
          'Unable to create your account. Please check your details and try again.',
        ),
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      asideTitle="Build a clearer picture of your potential."
      asideDescription="Create your TalentOrbit profile once and grow it as your skills and career goals evolve."
      asidePoints={[
        'Organize your education and career goals.',
        'Keep track of your skills in one place.',
        'Build a profile that grows with you.',
      ]}
    >
      <div className="mb-6">
        <h1 className="font-heading text-2xl font-bold tracking-tight text-[var(--to-text)] sm:text-3xl">
          Create your account
        </h1>
        <p className="mt-1.5 text-sm text-[var(--to-text-secondary)]">
          Start organizing your career profile in under a minute.
        </p>
      </div>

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
          label="Full name"
          name="full_name"
          autoComplete="name"
          placeholder="e.g., Asha Verma"
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
          error={fieldErrors.fullName}
          required
        />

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
          autoComplete="new-password"
          placeholder="Create a memorable passphrase"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={fieldErrors.password}
          helperText="Use at least 15 characters. A memorable passphrase works well."
          required
        />

        <PasswordInput
          label="Confirm password"
          name="confirm_password"
          autoComplete="new-password"
          placeholder="Re-enter your password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          error={fieldErrors.confirmPassword}
          required
        />

        <PasswordChecklist password={password} confirmPassword={confirmPassword} showMatch />

        <Button type="submit" loading={submitting} className="mt-2 w-full">
          Create account
        </Button>
      </form>

      <p className="mt-6 text-center text-sm text-[var(--to-text-muted)]">
        Already have an account?{' '}
        <Link
          to={ROUTES.LOGIN}
          className="font-semibold text-[var(--to-primary)] hover:underline"
        >
          Sign in
        </Link>
      </p>
    </AuthLayout>
  )
}
