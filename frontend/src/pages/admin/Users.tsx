import { useCallback, useState } from 'react'
import { Button } from '@/components/button'
import { Badge, PersonLine } from '@/components/data'
import { DecisionDialog } from '@/components/decision-dialog'
import { Empty, QueryView } from '@/components/feedback'
import { PageHeader, Pagination } from '@/components/layout'
import { FilterSelect, SearchBox } from '@/components/student-filters'
import { patch } from '@/lib/api'
import { useCurrentUser } from '@/lib/auth'
import { formatDate, plural, timeAgo } from '@/lib/format'
import { useFilters } from '@/lib/hooks'
import { useAction, useGet } from '@/lib/query'
import type { AdminUser, Page, Role } from '@/lib/types'

const ROLES: Record<Role, string> = { STUDENT: 'Student', COLLEGE_ADMIN: 'College admin', COMPANY: 'Company', PLATFORM_ADMIN: 'Platform admin' }

export default function Users() {
  const me = useCurrentUser()
  const [filters, setFilters] = useFilters(['q', 'role', 'status', 'page'])
  const query = useGet<Page<AdminUser>>('/admin/users/', filters)
  const search = useCallback((q: string) => setFilters({ q }), [setFilters])
  const [suspending, setSuspending] = useState<AdminUser | null>(null)
  const refresh = ['/admin/']
  const suspend = useAction(({ id, reason }: { id: string; reason: string }) => patch(`/admin/users/${id}/`, { is_active: false, reason }), { refresh, quiet: true, success: 'Account suspended', onDone: () => setSuspending(null) })
  const restore = useAction((id: string) => patch(`/admin/users/${id}/`, { is_active: true }), { refresh, success: 'Account restored' })
  return (
    <>
      <PageHeader title="Users" />
      <div className="mb-6 grid gap-3 sm:grid-cols-[1.5fr_1fr_1fr]">
        <SearchBox label="Search by name or email" value={filters.q} onChange={search} />
        <FilterSelect label="Any role" value={filters.role} onChange={(role) => setFilters({ role })} options={Object.entries(ROLES)} />
        <FilterSelect label="Any status" value={filters.status} onChange={(status) => setFilters({ status })} options={[['active', 'Active'], ['suspended', 'Suspended'], ['unverified', 'Email not confirmed']]} />
      </div>
      <QueryView query={query} empty={<Empty title="Nobody fits these filters" />}>
        {(page) => (
          <>
            <p className="text-ink-2 mb-3">{plural(page.count, 'account')}</p>
            <ul className="divide-line border-line bg-surface divide-y rounded-xl border">
              {page.results.map((user) => (
                <li key={user.id} className="flex flex-wrap items-center gap-x-6 gap-y-3 p-4">
                  <div className="min-w-0 flex-1 basis-64">
                    <PersonLine person={{ ...user, handle: null }} verified={user.college_verified} detail={user.email} />
                  </div>
                  <div className="text-ink-2 basis-72 text-sm">
                    <p>{[ROLES[user.role], user.college].filter(Boolean).join(', ')}</p>
                    <p className="text-ink-3">Joined {formatDate(user.created_at)}{user.last_seen_at && `, seen ${timeAgo(user.last_seen_at).toLowerCase()}`}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    {user.open_reports > 0 && <Badge tone="warn">{plural(user.open_reports, 'open report')}</Badge>}
                    {!user.email_verified_at && <Badge>Email not confirmed</Badge>}
                    {user.is_active ? (
                      user.role !== 'PLATFORM_ADMIN' && user.id !== me.id && <Button look="secondary" size="sm" onClick={() => { suspend.reset(); setSuspending(user) }}>Suspend</Button>
                    ) : (
                      <><Badge tone="bad">Suspended</Badge><Button look="secondary" size="sm" disabled={restore.isPending} onClick={() => restore.mutate(user.id)}>Restore</Button></>
                    )}
                  </div>
                  {!user.is_active && user.suspended_reason && <p className="text-ink-2 w-full text-sm">Reason: {user.suspended_reason}</p>}
                </li>
              ))}
            </ul>
            <Pagination page={page} onChange={(number) => setFilters({ page: number })} />
          </>
        )}
      </QueryView>
      {suspending && (
        <DecisionDialog
          title={`Suspend ${suspending.full_name}?`} label="Reason. The person will see it." confirmLabel="Suspend account" danger busy={suspend.isPending} error={suspend.error}
          onConfirm={(reason) => suspend.mutate({ id: suspending.id, reason })} onClose={() => setSuspending(null)}
        />
      )}
    </>
  )
}
