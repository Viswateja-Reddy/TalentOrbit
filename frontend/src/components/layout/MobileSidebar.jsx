import { useEffect } from 'react'
import { X } from 'lucide-react'
import Logo from '../common/Logo.jsx'
import { SidebarNavContent } from './Sidebar.jsx'

export default function MobileSidebar({ isOpen, onClose, user, onLogout }) {
  useEffect(() => {
    if (!isOpen) return undefined
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') onClose()
    }
    const prevOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    document.addEventListener('keydown', handleKeyDown)
    return () => {
      document.body.style.overflow = prevOverflow
      document.removeEventListener('keydown', handleKeyDown)
    }
  }, [isOpen, onClose])

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation menu">
      <div className="fixed inset-0 bg-slate-950/50 backdrop-blur-[1px]" onClick={onClose} />
      <div className="fixed inset-y-0 left-0 flex w-[272px] max-w-[85vw] flex-col border-r border-[var(--to-border)] bg-[var(--to-surface)] shadow-xl">
        <div className="flex h-16 items-center justify-between border-b border-[var(--to-border)] px-4">
          <Logo />
          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation menu"
            className="flex h-9 w-9 items-center justify-center rounded-lg text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)] hover:text-[var(--to-text)]"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>
        <SidebarNavContent
          collapsed={false}
          user={user}
          onNavigate={onClose}
          onLogout={() => {
            onClose()
            onLogout()
          }}
        />
      </div>
    </div>
  )
}
