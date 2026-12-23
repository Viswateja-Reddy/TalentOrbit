import { useEffect, useState } from 'react'
import { LogOut, Shield } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import PasswordChecklist from '../components/auth/PasswordChecklist.jsx'
import Button from '../components/common/Button.jsx'
import Modal from '../components/common/Modal.jsx'
import PasswordInput from '../components/common/PasswordInput.jsx'
import Toast from '../components/common/Toast.jsx'
import AppLayout from '../components/layout/AppLayout.jsx'
import { ROUTES } from '../constants/routes.js'
import { useAuth } from '../hooks/useAuth.js'
import { useTheme } from '../hooks/useTheme.js'
import { changePasswordRequest } from '../services/authService.js'
import { extractUserErrorMessage } from '../utils/errorHandler.js'
import { validatePasswordPolicy } from '../utils/validation.js'

const THEME_OPTIONS = [
  {
    id: 'light',
    label: 'Light',
    description: 'Bright and crisp workspace',
    preview: (
      <div aria-hidden="true" className="h-14 w-full overflow-hidden rounded-lg border border-slate-200 bg-[#F6F8FC] p-2">
        <div className="flex gap-1.5">
          <div className="h-10 w-5 rounded bg-white ring-1 ring-slate-200" />
          <div className="flex-1 space-y-1.5">
            <div className="h-3 w-2/3 rounded bg-[#4F46E5]/80" />
            <div className="h-5 rounded bg-white ring-1 ring-slate-200" />
          </div>
        </div>
      </div>
    ),
  },
  {
    id: 'dark',
    label: 'Dark',
    description: 'Easy on the eyes in low light',
    preview: (
      <div aria-hidden="true" className="h-14 w-full overflow-hidden rounded-lg border border-slate-700 bg-[#080E1A] p-2">
        <div className="flex gap-1.5">
          <div className="h-10 w-5 rounded bg-[#101827] ring-1 ring-slate-700" />
          <div className="flex-1 space-y-1.5">
            <div className="h-3 w-2/3 rounded bg-[#818CF8]/90" />
            <div className="h-5 rounded bg-[#101827] ring-1 ring-slate-700" />
          </div>
        </div>
      </div>
    ),
  },
  {
    id: 'system',
    label: 'System',
    description: 'Matches your device setting',
    preview: (
      <div aria-hidden="true" className="grid h-14 w-full grid-cols-2 overflow-hidden rounded-lg border border-[var(--to-border)]">
        <div className="bg-[#F6F8FC] p-2">
          <div className="h-3 w-3/4 rounded bg-[#4F46E5]/80" />
          <div className="mt-1.5 h-5 rounded bg-white ring-1 ring-slate-200" />
        </div>
        <div className="bg-[#080E1A] p-2">
          <div className="h-3 w-3/4 rounded bg-[#818CF8]/90" />
          <div className="mt-1.5 h-5 rounded bg-[#101827] ring-1 ring-slate-700" />
        </div>
      </div>
    ),
  },
]

export default function Settings() {
  const { theme, setTheme } = useTheme()
  const { logout, logoutAll, clearAuthState } = useAuth()
  const navigate = useNavigate()

  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [pwErrors, setPwErrors] = useState({})
  const [pwFormError, setPwFormError] = useState('')
  const [changingPw, setChangingPw] = useState(false)

  const [logoutAllOpen, setLogoutAllOpen] = useState(false)
  const [loggingOut, setLoggingOut] = useState(false)
  const [toast, setToast] = useState({ message: '', type: 'info' })

  useEffect(() => {
    document.title = 'Settings — TalentOrbit'
  }, [])

  const handlePasswordChange = async (event) => {
    event.preventDefault()
    if (changingPw) return

    const errs = {
      currentPassword: !currentPassword ? 'Current password is required.' : '',
      newPassword: validatePasswordPolicy(newPassword),
      confirmPassword: newPassword !== confirmPassword ? 'New passwords do not match.' : '',
    }
    const cleaned = Object.fromEntries(Object.entries(errs).filter(([, m]) => Boolean(m)))
    setPwErrors(cleaned)
    setPwFormError('')
    if (Object.keys(cleaned).length > 0) return

    setChangingPw(true)
    try {
      await changePasswordRequest({
        current_password: currentPassword,
        new_password: newPassword,
      })
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
      clearAuthState('Password changed successfully. Please sign in again.')
      navigate(ROUTES.LOGIN, { replace: true })
    } catch (error) {
      setPwFormError(extractUserErrorMessage(error, 'Unable to change password.'))
    } finally {
      setChangingPw(false)
    }
  }

  const handleLogout = async () => {
    setLoggingOut(true)
    const { serverConfirmed } = await logout()
    setLoggingOut(false)
    if (!serverConfirmed) {
      setToast({
        message: 'Signed out locally. Server-side revocation could not be confirmed.',
        type: 'info',
      })
    }
    navigate(ROUTES.LOGIN, { replace: true })
  }

  const handleLogoutAll = async () => {
    setLoggingOut(true)
    const { serverConfirmed } = await logoutAll()
    setLoggingOut(false)
    setLogoutAllOpen(false)
    if (!serverConfirmed) {
      setToast({
        message: 'Signed out locally. Server-side revocation could not be confirmed.',
        type: 'info',
      })
    }
    navigate(ROUTES.LOGIN, { replace: true })
  }

  return (
    <AppLayout title="Settings">
      <div className="max-w-3xl space-y-6">
        {/* Appearance */}
        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
          <h2 className="font-heading text-lg font-semibold text-[var(--to-text)]">Appearance</h2>
          <p className="mt-1 text-sm text-[var(--to-text-secondary)]">
            Choose how TalentOrbit looks on this device.
          </p>

          <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-3">
            {THEME_OPTIONS.map((opt) => {
              const selected = theme === opt.id
              return (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => setTheme(opt.id)}
                  aria-pressed={selected}
                  className={`flex flex-col items-start gap-2.5 rounded-xl border p-3 text-left transition-all ${
                    selected
                      ? 'border-[var(--to-primary)] bg-[var(--to-primary-soft)] ring-1 ring-[var(--to-primary)]/40'
                      : 'border-[var(--to-border)] bg-[var(--to-bg)] hover:border-[var(--to-primary)]/40'
                  }`}
                >
                  {opt.preview}
                  <div>
                    <p className="text-sm font-semibold text-[var(--to-text)]">{opt.label}</p>
                    <p className="text-xs text-[var(--to-text-muted)]">{opt.description}</p>
                  </div>
                </button>
              )
            })}
          </div>
        </section>

        {/* Change Password */}
        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
          <div className="flex items-center gap-2">
            <Shield className="h-4 w-4 text-[var(--to-primary)]" aria-hidden="true" />
            <h2 className="font-heading text-lg font-semibold text-[var(--to-text)]">
              Account security
            </h2>
          </div>
          <p className="mt-1 text-sm text-[var(--to-text-secondary)]">
            Changing your password signs you out of all active sessions.
          </p>

          {pwFormError && (
            <p role="alert" className="mt-4 text-sm font-medium text-[var(--to-error)]">
              {pwFormError}
            </p>
          )}

          <form onSubmit={handlePasswordChange} noValidate className="mt-5 space-y-4">
            <PasswordInput
              label="Current password"
              autoComplete="current-password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              error={pwErrors.currentPassword}
              required
            />
            <PasswordInput
              label="New password"
              autoComplete="new-password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              error={pwErrors.newPassword}
              helperText="Use at least 15 characters. A memorable passphrase works well."
              required
            />
            <PasswordInput
              label="Confirm new password"
              autoComplete="new-password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              error={pwErrors.confirmPassword}
              required
            />

            <PasswordChecklist password={newPassword} confirmPassword={confirmPassword} showMatch />

            <div className="flex justify-end pt-1">
              <Button type="submit" loading={changingPw}>
                Update password
              </Button>
            </div>
          </form>
        </section>

        {/* Sessions */}
        <section className="rounded-2xl border border-[var(--to-border)] bg-[var(--to-surface)] p-6">
          <h2 className="font-heading text-lg font-semibold text-[var(--to-text)]">Sessions</h2>
          <p className="mt-1 text-sm text-[var(--to-text-secondary)]">
            Sign out of this browser session or sign out across all devices at once.
          </p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Button variant="secondary" onClick={handleLogout} loading={loggingOut}>
              <LogOut className="h-4 w-4" aria-hidden="true" />
              Log out of this session
            </Button>
            <Button
              variant="danger"
              onClick={() => setLogoutAllOpen(true)}
              disabled={loggingOut}
            >
              Log out of all devices
            </Button>
          </div>
        </section>
      </div>

      <Modal
        isOpen={logoutAllOpen}
        onClose={() => setLogoutAllOpen(false)}
        title="Log out of all devices?"
        description="This signs you out of every active TalentOrbit session on all your devices."
      >
        <div className="flex justify-end gap-3">
          <Button variant="secondary" onClick={() => setLogoutAllOpen(false)}>
            Cancel
          </Button>
          <Button variant="danger" loading={loggingOut} onClick={handleLogoutAll}>
            Log out everywhere
          </Button>
        </div>
      </Modal>

      <Toast
        message={toast.message}
        type={toast.type}
        onClose={() => setToast({ message: '', type: 'info' })}
      />
    </AppLayout>
  )
}
