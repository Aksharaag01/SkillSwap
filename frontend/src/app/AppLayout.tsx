import {
  Bell, Briefcase, CalendarDays, Compass, FolderKanban, GraduationCap, House, Inbox, MailWarning, MessageCircle,
  Settings, Sparkles, SquareUser,
} from 'lucide-react'
import { NavLink } from 'react-router'
import { Button } from '@/components/button'
import { useCurrentUser } from '@/lib/auth'
import { post } from '@/lib/api'
import { useAction, useGet } from '@/lib/query'
import type { CollaborationRequest, Page } from '@/lib/types'
import { Shell, type NavItem } from './Shell'

export function AppLayout() {
  const me = useCurrentUser()
  const enabled = me.email_verified
  const unread = useGet<{ unread_count: number }>('/notifications/unread-count/').data?.unread_count ?? 0
  const messages = useGet<{ unread: number }>('/conversations/unread-count/', undefined, { enabled }).data?.unread
  const requests = useGet<Page<CollaborationRequest>>(
    '/requests/', { status: 'PENDING', page_size: 1 }, { enabled },
  ).data?.count

  const home: NavItem = { to: '/dashboard', label: 'Home', icon: House }
  const discover: NavItem = { to: '/discover', label: 'Discover', icon: Compass }
  const projects: NavItem = { to: '/projects', label: 'Projects', icon: FolderKanban }
  const chat: NavItem = { to: '/messages', label: 'Messages', icon: MessageCircle, count: messages }
  return (
    <Shell
      items={[
        home,
        discover,
        { to: '/matches', label: 'Matches', icon: Sparkles },
        { to: '/requests', label: 'Requests', icon: Inbox, count: requests },
        chat,
        { to: '/sessions', label: 'Sessions', icon: CalendarDays },
        projects,
        { to: '/opportunities', label: 'Opportunities', icon: Briefcase },
        { to: '/skills', label: 'My skills', icon: GraduationCap },
        { to: '/portfolio', label: 'Portfolio', icon: SquareUser },
        { to: '/settings', label: 'Settings', icon: Settings },
      ]}
      bottom={[home, discover, projects, chat]}
      accountLink="/profile"
      actions={
        <>
          {!me.email_verified && <ConfirmEmail />}
          <NavLink
            to="/notifications"
            aria-label={unread ? `Notifications, ${unread} unread` : 'Notifications'}
            className={({ isActive }) =>
              `hover:bg-raised relative inline-flex size-9 items-center justify-center rounded-lg ${isActive ? 'text-brand-ink' : 'text-ink-2'}`
            }
          >
            <Bell className="size-5" aria-hidden />
            {unread > 0 && (
              <span className="bg-brand absolute top-0.5 right-0.5 min-w-4 rounded-full px-1 text-center text-[10px] leading-4 font-bold text-white">
                {unread > 9 ? '9+' : unread}
              </span>
            )}
          </NavLink>
        </>
      }
    />
  )
}

function ConfirmEmail() {
  const resend = useAction(() => post('/auth/verify-email/resend/'), {
    success: 'We sent a new link. Check your inbox and spam folder.',
  })
  return (
    <Button look="secondary" size="sm" icon={<MailWarning className="text-warn size-4" />} busy={resend.isPending} onClick={() => resend.mutate()}>
      <span className="max-sm:hidden">Email not confirmed.</span> Send link again
    </Button>
  )
}
