import { ChevronLeft, ChevronRight, LogOut } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import { SIDEBAR_FOOTER_ITEMS, SIDEBAR_SECTIONS } from '../../constants/navigation.js'
import Avatar from '../common/Avatar.jsx'
import Logo from '../common/Logo.jsx'

export function SidebarNavContent({
  collapsed = false,
  user,
  onNavigate,
  onLogout,
}) {
  return (
    <div className="flex h-full flex-col">
      <nav aria-label="Workspace navigation" className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
        {SIDEBAR_SECTIONS.map((section) => (
          <div key={section.id}>
            {!collapsed && (
              <p className="mb-1.5 px-3 text-[11px] font-semibold uppercase tracking-wider text-[var(--to-text-muted)]">
                {section.label}
              </p>
            )}
            <ul className="space-y-1">
              {section.items.map((item) => {
                const Icon = item.icon
                if (!item.available) {
                  return (
                    <li key={item.id}>
                      <span
                        title={collapsed ? `${item.label} (${item.comingSoonLabel})` : item.comingSoonLabel}
                        aria-disabled="true"
                        className={`flex cursor-not-allowed items-center gap-3 rounded-[10px] px-3 py-2 text-sm text-[var(--to-text-muted)]/75 ${
                          collapsed ? 'justify-center' : 'justify-between'
                        }`}
                      >
                        <span className="flex min-w-0 items-center gap-3">
                          <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                          {!collapsed && <span className="truncate">{item.label}</span>}
                        </span>
                        {!collapsed && (
                          <span className="shrink-0 rounded-full border border-[var(--to-border)] px-1.5 py-0.5 text-[10px] font-medium">
                            Soon
                          </span>
                        )}
                      </span>
                    </li>
                  )
                }

                return (
                  <li key={item.id}>
                    <NavLink
                      to={item.to}
                      onClick={onNavigate}
                      title={collapsed ? item.label : undefined}
                      className={({ isActive }) =>
                        `flex min-h-10 items-center gap-3 rounded-[10px] px-3 py-2 text-sm font-medium transition-colors ${
                          collapsed ? 'justify-center' : ''
                        } ${
                          isActive
                            ? 'bg-[var(--to-primary)]/10 text-[var(--to-primary)]'
                            : 'text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)] hover:text-[var(--to-text)]'
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                      {!collapsed && <span className="truncate">{item.label}</span>}
                    </NavLink>
                  </li>
                )
              })}
            </ul>
          </div>
        ))}
      </nav>

      <div className="border-t border-[var(--to-border)] p-3">
        <ul className="space-y-1">
          {SIDEBAR_FOOTER_ITEMS.map((item) => {
            const Icon = item.icon
            return (
              <li key={item.id}>
                <NavLink
                  to={item.to}
                  onClick={onNavigate}
                  title={collapsed ? item.label : undefined}
                  className={({ isActive }) =>
                    `flex min-h-10 items-center gap-3 rounded-[10px] px-3 py-2 text-sm font-medium transition-colors ${
                      collapsed ? 'justify-center' : ''
                    } ${
                      isActive
                        ? 'bg-[var(--to-primary)]/10 text-[var(--to-primary)]'
                        : 'text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)] hover:text-[var(--to-text)]'
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  {!collapsed && <span className="truncate">{item.label}</span>}
                </NavLink>
              </li>
            )
          })}
          <li>
            <button
              type="button"
              onClick={onLogout}
              title={collapsed ? 'Log out' : undefined}
              className={`flex min-h-10 w-full items-center gap-3 rounded-[10px] px-3 py-2 text-sm font-medium text-[var(--to-text-muted)] transition-colors hover:bg-red-50 hover:text-[var(--to-error)] dark:hover:bg-red-500/10 ${
                collapsed ? 'justify-center' : ''
              }`}
            >
              <LogOut className="h-4 w-4 shrink-0" aria-hidden="true" />
              {!collapsed && <span>Log out</span>}
            </button>
          </li>
        </ul>

        {user && (
          <div
            className={`mt-3 flex items-center gap-2.5 rounded-xl border border-[var(--to-border)] bg-[var(--to-surface-elevated)]/60 p-2 ${
              collapsed ? 'justify-center' : ''
            }`}
          >
            <Avatar name={user.full_name} size="sm" />
            {!collapsed && (
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-semibold text-[var(--to-text)]">
                  {user.full_name}
                </p>
                <p className="truncate text-[11px] text-[var(--to-text-muted)]">
                  {user.email}
                </p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export default function Sidebar({ collapsed, onToggleCollapse, user, onLogout }) {
  return (
    <aside
      className={`sticky top-0 hidden h-screen shrink-0 flex-col border-r border-[var(--to-border)] bg-[var(--to-surface)] transition-[width] duration-200 lg:flex ${
        collapsed ? 'w-[72px]' : 'w-[252px]'
      }`}
    >
      <div className={`flex h-16 items-center border-b border-[var(--to-border)] px-3 ${collapsed ? 'justify-center' : 'justify-between'}`}>
        <Logo compact={collapsed} />
        {!collapsed && (
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label="Collapse sidebar"
            className="flex h-8 w-8 items-center justify-center rounded-lg text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)] hover:text-[var(--to-text)]"
          >
            <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          </button>
        )}
      </div>
      {collapsed && (
        <button
          type="button"
          onClick={onToggleCollapse}
          aria-label="Expand sidebar"
          className="mx-auto mt-2 flex h-8 w-8 items-center justify-center rounded-lg text-[var(--to-text-muted)] hover:bg-[var(--to-surface-elevated)] hover:text-[var(--to-text)]"
        >
          <ChevronRight className="h-4 w-4" aria-hidden="true" />
        </button>
      )}
      <SidebarNavContent collapsed={collapsed} user={user} onLogout={onLogout} />
    </aside>
  )
}
