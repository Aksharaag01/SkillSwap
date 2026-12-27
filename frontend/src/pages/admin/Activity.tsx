import { Empty, QueryView } from '@/components/feedback'
import { PageHeader, Pagination } from '@/components/layout'
import { formatDay, formatTime, sentence } from '@/lib/format'
import { useFilters } from '@/lib/hooks'
import { useGet } from '@/lib/query'
import type { Page } from '@/lib/types'

interface Entry { id: string; actor: string; action: string; target_type: string; target_label: string; details: Record<string, unknown>; created_at: string }

export default function Activity() {
  const [filters, setFilters] = useFilters(['page'])
  const query = useGet<Page<Entry>>('/admin/audit-log/', filters)
  return (
    <>
      <PageHeader title="Activity">Every action by an administrator. Entries cannot be changed here.</PageHeader>
      <QueryView query={query} empty={<Empty title="No activity yet" />}>
        {(page) => (
          <>
            <ul className="divide-line border-line bg-surface divide-y rounded-xl border">
              {page.results.map((entry) => {
                const note = entry.details.note ?? entry.details.reason
                return (
                  <li key={entry.id} className="flex flex-wrap justify-between gap-x-6 gap-y-1 px-5 py-3.5">
                    <div className="min-w-0"><p><span className="font-medium">{sentence(entry.action)}</span>{entry.target_label && `: ${entry.target_label}`}</p>{!!note && <p className="text-ink-2 text-sm break-words">{String(note)}</p>}</div>
                    <p className="text-ink-3 text-sm">{entry.actor}, {formatDay(entry.created_at)}, {formatTime(entry.created_at)}</p>
                  </li>
                )
              })}
            </ul>
            <Pagination page={page} onChange={(number) => setFilters({ page: number })} />
          </>
        )}
      </QueryView>
    </>
  )
}
