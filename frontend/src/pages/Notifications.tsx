import { useNavigate } from 'react-router'
import { Button } from '@/components/button'
import { Empty, QueryView } from '@/components/feedback'
import { PageHeader, Pagination, Tabs } from '@/components/layout'
import { post } from '@/lib/api'
import { timeAgo } from '@/lib/format'
import { useFilters } from '@/lib/hooks'
import { useAction, useGet } from '@/lib/query'
import type { Notification, Page } from '@/lib/types'

export default function Notifications() {
  const navigate = useNavigate()
  const [filters, setFilters] = useFilters(['unread', 'page'])
  const query = useGet<Page<Notification>>('/notifications/', filters)
  const refresh = ['/notifications/']
  const readAll = useAction(() => post('/notifications/read-all/'), { refresh })
  const read = useAction((id: string) => post(`/notifications/${id}/read/`), { refresh, quiet: true })
  const open = (item: Notification) => {
    if (!item.read_at) read.mutate(item.id)
    if (item.link) void navigate(item.link)
  }
  return (
    <>
      <PageHeader title="Notifications" actions={<Button look="secondary" busy={readAll.isPending} disabled={!query.data?.results.some((n) => !n.read_at)} onClick={() => readAll.mutate()}>Mark all as read</Button>} />
      <Tabs label="Notifications" value={filters.unread === 'true' ? 'true' : ''} onChange={(unread) => setFilters({ unread })} tabs={[{ value: '', label: 'All' }, { value: 'true', label: 'Unread' }]} />
      <QueryView query={query} empty={<Empty title={filters.unread ? 'You have read everything' : 'No notifications yet'}>Requests, messages, sessions and project updates appear here.</Empty>}>
        {(page) => (
          <>
            <ul className="divide-line border-line bg-surface max-w-3xl divide-y overflow-hidden rounded-xl border">
              {page.results.map((item) => (
                <li key={item.id}>
                  <button type="button" onClick={() => open(item)} className="hover:bg-raised flex w-full items-start gap-3 px-5 py-4 text-left">
                    <span className={`mt-2 size-2 shrink-0 rounded-full ${item.read_at ? '' : 'bg-brand-ink'}`}>{!item.read_at && <span className="sr-only">Unread</span>}</span>
                    <span className="min-w-0 flex-1">
                      <span className={`block ${item.read_at ? '' : 'font-semibold'}`}>{item.title}</span>
                      {item.body && <span className="text-ink-2 block break-words">{item.body}</span>}
                    </span>
                    <span className="text-ink-3 shrink-0 text-sm">{timeAgo(item.created_at)}</span>
                  </button>
                </li>
              ))}
            </ul>
            <Pagination page={page} onChange={(number) => setFilters({ page: number })} />
          </>
        )}
      </QueryView>
    </>
  )
}
