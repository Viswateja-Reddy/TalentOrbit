import { useEffect, useRef, useState } from 'react'
import { ChevronDown, LogOut, Menu, Settings, User } from 'lucide-react'
import { Link } from 'react-router-dom'
import { ROUTES } from '../../constants/routes.js'
import Avatar from '../common/Avatar.jsx'
import ThemeToggle from '../common/ThemeToggle.jsx'

export default function Topbar({ title, user, onOpenMobileMenu, onLogout }) {
  const [dropdownOpen, setDropdownOpen] = useState(false)
  const menuRef = useRef(null)

  useEffect(() => {
    if (!dropdownOpen) return undefined
    const handleOutside = (event) => {
      if (menuRef.current && !menuRef.current.contains(event.target)) {
        setDropdownOpen(false)
      }
    }
    const handleEsc = (event) => {
      if (event.key === 'Escape') setDropdownOpen(false)
    }
    document.addEventListener('mousedown', handleOutside)
    document.addEventListener('keydown', handleEsc)
    return () => {
      document.removeEventListener('mousedown', handleOutside)
      document.removeEventListener('keydown', handleEsc)
    }
  }, [dropdownOpen])

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-[var(--to-border)] bg-[var(--to-surface)]/90 px-4 backdrop-blur-md sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-[10px] border border-[var(--to-border)] bg-[var(--to-surface)] text-[var(--to-text)] lg:hidden"
        >
          <Menu className="h-5 w-5" aria-hidden="true" />
        </button>
        <h1 className="truncate font-heading text-lg font-semibold text-[var(--to-text)] sm:text-xl">
          {title}
        </h1>
      </div>

      <div className="flex items-center gap-2.5">
        <ThemeToggle />

        <div className="relative" ref={menuRef}>
          <button
            type="button"
            onClick={() => setDropdownOpen((o) => !o)}
            aria-expanded={dropdownOpen}
            aria-haspopup="menu"
            className="flex min-h-10 items-center gap-2 rounded-full border border-[var(--to-border)] bg-[var(--to-surface)] py-1 pl-1 pr-2.5 text-sm transition-colors hover:bg-[var(--to-surface-elevated)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--to-primary)]"
          >
            <Avatar name={user?.full_name} size="sm" />
            <span className="hidden max-w-[140px] truncate font-medium text-[var(--to-text)] sm:inline">
              {user?.full_name}
            </span>
            <ChevronDown className="h-3.5 w-3.5 text-[var(--to-text-muted)]" aria-hidden="true" />
          </button>

          {dropdownOpen && (
            <div
              role="menu"
              className="absolute right-0 mt-2 w-52 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface)] p-1.5 shadow-lg"
            >
              <Link
                role="menuitem"
                to={ROUTES.PROFILE}
                onClick={() => setDropdownOpen(false)}
                className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-[var(--to-text)] hover:bg-[var(--to-surface-elevated)]"
              >
                <User className="h-4 w-4 text-[var(--to-text-muted)]" aria-hidden="true" />
                My Profile
              </Link>
              <Link
                role="menuitem"
                to={ROUTES.SETTINGS}
                onClick={() => setDropdownOpen(false)}
                className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-[var(--to-text)] hover:bg-[var(--to-surface-elevated)]"
              >
                <Settings className="h-4 w-4 text-[var(--to-text-muted)]" aria-hidden="true" />
                Settings
              </Link>
              <div className="my-1 border-t border-[var(--to-border)]" />
              <button
                type="button"
                role="menuitem"
                onClick={() => {
                  setDropdownOpen(false)
                  onLogout()
                }}
                className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-[var(--to-error)] hover:bg-red-50 dark:hover:bg-red-500/10"
              >
                <LogOut className="h-4 w-4" aria-hidden="true" />
                Log out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  )
}
