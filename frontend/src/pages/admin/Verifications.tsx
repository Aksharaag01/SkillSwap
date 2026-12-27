import { FileText } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { Button, buttonClass } from '@/components/button'
import { Badge, ExternalLink, PersonLine } from '@/components/data'
import { DecisionDialog } from '@/components/decision-dialog'
import { Empty, QueryView } from '@/components/feedback'
import { PageHeader, Pagination, Tabs } from '@/components/layout'
import { post } from '@/lib/api'
import { useCurrentUser } from '@/lib/auth'
import { formatDate, safeUrl } from '@/lib/format'
import { useFilters } from '@/lib/hooks'
import { useAction, useGet } from '@/lib/query'
import type { Achievement, AdminPerson, Page, Verification } from '@/lib/types'

type AdminAchievement = Achievement & { person: AdminPerson }

export default function Verifications() {
  const isPlatformAdmin = useCurrentUser().role === 'PLATFORM_ADMIN'
  const [filters, setFilters] = useFilters(['tab', 'page'])
  const tab = isPlatformAdmin && filters.tab === 'achievements' ? 'achievements' : filters.tab === 'history' ? 'history' : ''
  const onPage = (page: string) => setFilters({ page })
  return (
    <>
      <PageHeader title="Verification">Approve only what the document or link proves.</PageHeader>
      <Tabs
        label="Kind" value={tab} onChange={(value) => setFilters({ tab: value })}
        tabs={[{ value: '', label: 'College documents' }, ...(isPlatformAdmin ? [{ value: 'achievements', label: 'Achievements' } as const] : []), { value: 'history', label: 'Approved documents' }]}
      />
      {tab === 'achievements' ? <Achievements page={filters.page} onPage={onPage} /> : <Documents key={tab} status={tab ? 'APPROVED' : 'PENDING'} page={filters.page} onPage={onPage} />}
    </>
  )
}

/** Approve at once, or decline with a reason that the student sees. */
function Decide({ path, name }: { path: string; name: string }) {
  const [isDeclining, setDeclining] = useState(false)
  const decide = useAction((body: { approve: boolean; note: string }) => post(path, body), { refresh: ['/admin/'], success: (_, body) => (body.approve ? 'Approved' : 'Declined'), onDone: () => setDeclining(false) })
  return (
    <>
      <Button size="sm" disabled={decide.isPending} onClick={() => decide.mutate({ approve: true, note: '' })}>Approve</Button>
      <Button size="sm" look="secondary" disabled={decide.isPending} onClick={() => setDeclining(true)}>Decline</Button>
      {isDeclining && <DecisionDialog title={`Decline ${name}?`} label="Reason. The student will see it." confirmLabel="Decline" busy={decide.isPending} onConfirm={(note) => decide.mutate({ approve: false, note })} onClose={() => setDeclining(false)} />}
    </>
  )
}

function Row({ children, actions }: { children: ReactNode; actions: ReactNode }) {
  return <li className="flex flex-wrap items-start justify-between gap-x-6 gap-y-4 p-5"><div className="min-w-0 flex-1 basis-72">{children}</div><div className="flex flex-wrap items-center gap-2">{actions}</div></li>
}
const listClass = 'divide-line border-line bg-surface divide-y rounded-xl border'

function Documents({ status, page, onPage }: { status: string; page: string; onPage: (page: string) => void }) {
  const query = useGet<Page<Verification>>('/admin/verifications/', { status, page })
  return (
    <QueryView query={query} empty={<Empty title={status === 'PENDING' ? 'No document is waiting' : 'Nothing approved yet'} />}>
      {(data) => (
        <>
          <ul className={listClass}>
            {data.results.map((item) => (
              <Row
                key={item.id}
                actions={
                  item.has_document ? (
                    <>
                      <a href={`/api/v1/admin/verifications/${item.id}/document/`} target="_blank" rel="noreferrer noopener" className={buttonClass('secondary', 'sm')}><FileText className="size-4" aria-hidden />Open document</a>
                      <Decide path={`/admin/verifications/${item.id}/decide/`} name={`the document of ${item.person!.full_name}`} />
                    </>
                  ) : <Badge tone="good">Approved</Badge>
                }
              >
                <PersonLine person={{ ...item.person!, handle: null }} detail={item.person!.email} />
                <p className="mt-3">Says they study at <strong>{item.institution}</strong></p>
                {item.note && <p className="text-ink-2 mt-1">{item.note}</p>}
                <p className="text-ink-3 mt-1 text-sm">Sent {formatDate(item.created_at)}</p>
              </Row>
            ))}
          </ul>
          <Pagination page={data} onChange={onPage} />
        </>
      )}
    </QueryView>
  )
}

function Achievements({ page, onPage }: { page: string; onPage: (page: string) => void }) {
  const query = useGet<Page<AdminAchievement>>('/admin/achievements/', { page })
  return (
    <QueryView query={query} empty={<Empty title="No achievement is waiting" />}>
      {(data) => (
        <>
          <ul className={listClass}>
            {data.results.map((item) => (
              <Row key={item.id} actions={<Decide path={`/admin/achievements/${item.id}/decide/`} name={item.title} />}>
                <PersonLine person={{ ...item.person, handle: null }} detail={item.person.email} />
                <p className="mt-3 font-medium">{item.title}</p>
                <p className="text-ink-2">{item.issuer}, {formatDate(item.achieved_on)}</p>
                {safeUrl(item.proof_url) && <ExternalLink href={item.proof_url} className="mt-1 break-all">{item.proof_url}</ExternalLink>}
              </Row>
            ))}
          </ul>
          <Pagination page={data} onChange={onPage} />
        </>
      )}
    </QueryView>
  )
}
