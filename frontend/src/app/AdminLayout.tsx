import {
  BadgeCheck, Briefcase, ChartNoAxesColumn, Flag, LibraryBig, ScrollText, Settings, Users,
} from 'lucide-react'
import { useCurrentUser } from '@/lib/auth'
import { useGet } from '@/lib/query'
import type { Dashboard } from '@/lib/types'
import { Shell, type NavItem } from './Shell'

export function AdminLayout() {
  const isPlatformAdmin = useCurrentUser().role === 'PLATFORM_ADMIN'
  const totals = useGet<Dashboard>('/admin/dashboard/', undefined, { enabled: isPlatformAdmin }).data?.totals
  const verifications: NavItem = {
    to: '/admin/verifications', label: 'Verification', icon: BadgeCheck,
    count: totals && totals.pending_verifications + totals.pending_achievements,
  }
  if (!isPlatformAdmin) return <Shell items={[verifications]} bottom={[verifications]} />

  const overview: NavItem = { to: '/admin', label: 'Overview', icon: ChartNoAxesColumn, end: true }
  const users: NavItem = { to: '/admin/users', label: 'Users', icon: Users }
  const reports: NavItem = { to: '/admin/reports', label: 'Reports', icon: Flag, count: totals?.open_reports }
  return (
    <Shell
      items={[
        overview, users, reports, verifications,
        { to: '/admin/directory', label: 'Directory', icon: LibraryBig },
        { to: '/admin/opportunities', label: 'Opportunities', icon: Briefcase },
        { to: '/admin/activity', label: 'Activity', icon: ScrollText },
        { to: '/admin/settings', label: 'Settings', icon: Settings },
      ]}
      bottom={[overview, users, reports, verifications]}
    />
  )
}
