import { LogOut, Menu, X, type LucideIcon } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router'
import { Announcement } from '@/components/announcement'
import { IconButton } from '@/components/button'
import { Avatar } from '@/components/data'
import { CountBadge } from '@/components/layout'
import { Logo } from '@/components/logo'
import { ThemeButton } from '@/components/theme-button'
import { homeFor, logOut, useCurrentUser } from '@/lib/auth'
import { useAction } from '@/lib/query'

export interface NavItem {
  to: string
  label: string
  icon: LucideIcon
  count?: number
  end?: boolean
}

const linkClass = ({ isActive }: { isActive: boolean }) =>
  `flex items-center gap-3 rounded-lg px-3 py-2 text-[15px] font-medium transition-colors ${
    isActive ? 'bg-brand-soft text-brand-ink' : 'text-ink-2 hover:bg-raised hover:text-ink'
  }`

function NavLinks({ items }: { items: NavItem[] }) {
  return (
    <ul className="space-y-0.5">
      {items.map(({ to, label, icon: Icon, count, end }) => (
        <li key={to}>
          <NavLink to={to} end={end} className={linkClass}>
            <Icon className="size-[18px] shrink-0" aria-hidden />
            <span className="flex-1">{label}</span>
            {!!count && <CountBadge>{count > 99 ? '99+' : count}</CountBadge>}
          </NavLink>
        </li>
      ))}
    </ul>
  )
}

/** The frame around every logged-in page: sidebar on wide screens, bottom bar and menu on phones. */
export function Shell({
  items, bottom, accountLink, actions,
}: {
  items: NavItem[]
  /** Up to four items for the phone bar. */
  bottom: NavItem[]
  accountLink?: string
  actions?: ReactNode
}) {
  const me = useCurrentUser()
  const { pathname } = useLocation()
  // The menu belongs to the page it was opened on, so going to another page closes it.
  const [menuPath, setMenuPath] = useState('')
  const isMenuOpen = menuPath === pathname
  const leave = useAction(logOut)

  const account = (
    <div className="flex items-center gap-2.5">
      <Avatar person={me} size="sm" />
      <div className="min-w-0 flex-1 text-sm leading-snug">
        {accountLink ? (
          <NavLink to={accountLink} className="block truncate font-medium hover:underline">
            {me.full_name}
          </NavLink>
        ) : (
          <p className="truncate font-medium">{me.full_name}</p>
        )}
        <p className="text-ink-3 truncate">{me.college || 'Administrator'}</p>
      </div>
      <IconButton label="Log out" onClick={() => leave.mutate()} disabled={leave.isPending}>
        <LogOut className="size-[18px]" aria-hidden />
      </IconButton>
    </div>
  )

  return (
    <div className="lg:grid lg:min-h-dvh lg:grid-cols-[15.5rem_minmax(0,1fr)]">
      <a href="#content" className="bg-brand sr-only z-50 rounded-lg px-4 py-2 text-white focus:not-sr-only focus:fixed focus:top-3 focus:left-3">
        Skip to content
      </a>
      <aside className="border-line bg-surface sticky top-0 hidden h-dvh flex-col border-r lg:flex">
        <div className="px-5 pt-5 pb-4">
          <Logo to={homeFor(me)} />
        </div>
        <nav aria-label="Main" className="flex-1 overflow-y-auto px-3">
          <NavLinks items={items} />
        </nav>
        <div className="border-line border-t p-3">{account}</div>
      </aside>

      <div className="min-w-0 pb-16 lg:pb-0">
        <Announcement />
        <header className="border-line bg-bg/95 sticky top-0 z-30 flex h-14 items-center justify-between border-b px-4 backdrop-blur-sm sm:px-6 lg:static lg:h-auto lg:justify-end lg:border-0 lg:px-8 lg:pt-4">
          <span className="lg:hidden">
            <Logo to={homeFor(me)} />
          </span>
          <div className="flex items-center gap-1">
            {actions}
            <ThemeButton />
          </div>
        </header>
        <main id="content" tabIndex={-1} className="mx-auto w-full max-w-6xl px-4 py-7 outline-none sm:px-6 lg:px-8 lg:pt-3 lg:pb-14">
          <Outlet />
        </main>
      </div>

      <nav aria-label="Quick links" className="border-line bg-surface fixed inset-x-0 bottom-0 z-40 grid h-16 grid-cols-5 border-t lg:hidden">
        {bottom.map(({ to, label, icon: Icon, count }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `relative flex flex-col items-center justify-center gap-0.5 text-xs font-medium ${isActive && !isMenuOpen ? 'text-brand-ink' : 'text-ink-2'}`
            }
          >
            <Icon className="size-5" aria-hidden />
            {label}
            {!!count && (
              <span className="absolute top-1.5 left-1/2 ml-2">
                <CountBadge>{count > 9 ? '9+' : count}</CountBadge>
              </span>
            )}
          </NavLink>
        ))}
        <button
          type="button"
          aria-expanded={isMenuOpen}
          onClick={() => setMenuPath(isMenuOpen ? '' : pathname)}
          className={`flex flex-col items-center justify-center gap-0.5 text-xs font-medium ${isMenuOpen ? 'text-brand-ink' : 'text-ink-2'}`}
        >
          {isMenuOpen ? <X className="size-5" aria-hidden /> : <Menu className="size-5" aria-hidden />}
          Menu
        </button>
      </nav>
      {isMenuOpen && (
        <div className="bg-surface fixed inset-x-0 top-14 bottom-16 z-40 flex flex-col overflow-y-auto p-4 lg:hidden">
          <nav aria-label="All pages" className="flex-1">
            <NavLinks items={items} />
          </nav>
          <div className="border-line mt-4 border-t pt-4">{account}</div>
        </div>
      )}
    </div>
  )
}
