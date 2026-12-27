import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { Button, ButtonLink } from '@/components/button'
import { MessageButton } from '@/components/connect'
import { Badge, PersonLine } from '@/components/data'
import { Empty, QueryView } from '@/components/feedback'
import { PageHeader, Pagination, Tabs } from '@/components/layout'
import { useInvitationAction, useRequestAction } from '@/lib/actions'
import { useCurrentUser } from '@/lib/auth'
import { sentence, timeAgo } from '@/lib/format'
import { useFilters } from '@/lib/hooks'
import { useGet } from '@/lib/query'
import type { CollaborationRequest, Invitation, Page, RequestStatus } from '@/lib/types'

const tones = { PENDING: 'warn', ACCEPTED: 'good', REJECTED: 'plain', CANCELLED: 'plain' } as const
const names: Record<RequestStatus, string> = { PENDING: 'Waiting', ACCEPTED: 'Accepted', REJECTED: 'Declined', CANCELLED: 'Cancelled' }

export default function Requests() {
  const [filters, setFilters] = useFilters(['tab', 'page'])
  const tab = (['sent', 'history', 'projects'] as const).find((t) => t === filters.tab) ?? 'received'
  const received = useGet<Page<unknown>>('/requests/', { status: 'PENDING', page_size: 1 }).data?.count
  const invitations = useGet<Page<unknown>>('/project-invitations/', { page_size: 1 }).data?.count
  const onPage = (page: string) => setFilters({ page })
  return (
    <>
      <PageHeader title="Requests">When a request is accepted, you can chat and plan sessions together.</PageHeader>
      <Tabs
        label="Requests" value={tab} onChange={(value) => setFilters({ tab: value === 'received' ? '' : value })}
        tabs={[
          { value: 'received', label: 'Received', count: received }, { value: 'sent', label: 'Sent' },
          { value: 'projects', label: 'Projects', count: invitations }, { value: 'history', label: 'History' },
        ]}
      />
      {tab === 'received' && <RequestList box="received" status="PENDING" page={filters.page} onPage={onPage} />}
      {tab === 'sent' && <RequestList box="sent" status="PENDING" page={filters.page} onPage={onPage} />}
      {tab === 'projects' && <InvitationList />}
      {tab === 'history' && (
        <div className="space-y-10">
          <section><h2 className="mb-4 text-lg">You received</h2><RequestList box="received" status="HISTORY" /></section>
          <section><h2 className="mb-4 text-lg">You sent</h2><RequestList box="sent" status="HISTORY" /></section>
          <section><h2 className="mb-4 text-lg">Projects</h2><InvitationList history /></section>
        </div>
      )}
    </>
  )
}

function Row({ children, actions }: { children: ReactNode; actions: ReactNode }) {
  return (
    <li className="flex flex-wrap items-start gap-x-6 gap-y-4 p-5">
      <div className="min-w-0 flex-1 basis-72">{children}</div>
      <div className="flex flex-wrap items-center gap-2">{actions}</div>
    </li>
  )
}
const listClass = 'divide-line border-line bg-surface divide-y rounded-xl border'

function describe(item: CollaborationRequest, sent: boolean) {
  if (item.kind === 'TEAM_UP') return 'Wants to team up'
  if (item.kind === 'LEARN') return sent ? `You want to learn ${item.skill?.name}` : `Wants to learn ${item.skill?.name} from you`
  return sent
    ? `You offer ${item.offered_skill?.name} for ${item.skill?.name}`
    : `Offers ${item.offered_skill?.name} for your ${item.skill?.name}`
}

function RequestList({ box, status, page, onPage }: { box: 'received' | 'sent'; status: 'PENDING' | 'HISTORY'; page?: string; onPage?: (page: string) => void }) {
  const query = useGet<Page<CollaborationRequest>>('/requests/', { box, status, page, page_size: onPage ? 12 : 30 })
  const accept = useRequestAction('accept')
  const reject = useRequestAction('reject')
  const cancel = useRequestAction('cancel')
  const isBusy = accept.isPending || reject.isPending || cancel.isPending
  const empty =
    status === 'HISTORY' ? (
      <p className="text-ink-3">Nothing here yet.</p>
    ) : (
      <Empty
        title={box === 'received' ? 'No one is waiting for your reply' : 'You have no requests waiting'}
        action={<ButtonLink to="/matches">See your matches</ButtonLink>}
      >
        {box === 'received' ? 'Students find you by the skills you can teach.' : 'Send a request to someone who fits.'}
      </Empty>
    )
  return (
    <QueryView query={query} empty={empty}>
      {(data) => (
        <>
          <ul className={listClass}>
            {data.results.map((item) => {
              const other = box === 'sent' ? item.recipient : item.sender
              return (
                <Row
                  key={item.id}
                  actions={
                    item.status !== 'PENDING' ? (
                      <>
                        <Badge tone={tones[item.status]}>{names[item.status]}</Badge>
                        {item.status === 'ACCEPTED' && other.handle && <MessageButton userId={other.id} size="sm" look="secondary" />}
                      </>
                    ) : box === 'received' ? (
                      <>
                        <Button size="sm" disabled={isBusy} onClick={() => accept.mutate(item.id)}>Accept</Button>
                        <Button size="sm" look="secondary" disabled={isBusy} onClick={() => reject.mutate(item.id)}>Decline</Button>
                      </>
                    ) : (
                      <Button size="sm" look="secondary" disabled={isBusy} onClick={() => cancel.mutate(item.id)}>Cancel request</Button>
                    )
                  }
                >
                  <PersonLine person={other} />
                  <p className="mt-3 font-medium">{describe(item, box === 'sent')}</p>
                  {item.message && <p className="text-ink-2 mt-1 break-words">{item.message}</p>}
                  <p className="text-ink-3 mt-1.5 text-sm">{timeAgo(item.created_at)}</p>
                </Row>
              )
            })}
          </ul>
          {onPage && <Pagination page={data} onChange={onPage} />}
        </>
      )}
    </QueryView>
  )
}

function InvitationList({ history }: { history?: boolean }) {
  const me = useCurrentUser()
  const query = useGet<Page<Invitation>>('/project-invitations/', { status: history ? 'HISTORY' : 'PENDING', page_size: 50 })
  const accept = useInvitationAction('accept')
  const reject = useInvitationAction('reject')
  const cancel = useInvitationAction('cancel')
  const isBusy = accept.isPending || reject.isPending || cancel.isPending
  return (
    <QueryView
      query={query}
      empty={history ? <p className="text-ink-3">Nothing here yet.</p> : <Empty title="No project invitations" action={<ButtonLink to="/projects">Browse projects</ButtonLink>}>Invitations and requests to join your projects appear here.</Empty>}
    >
      {(data) => (
        <ul className={listClass}>
          {data.results.map((item) => {
            const isMine = item.user.id === me.id
            const canCancel = isMine && item.kind === 'JOIN_REQUEST'
            const text = item.kind === 'INVITE' ? 'You are invited to' : isMine ? 'You asked to join' : `${item.user.full_name} wants to join`
            return (
              <Row
                key={item.id}
                actions={
                  history ? (
                    <Badge tone={tones[item.status]}>{names[item.status]}</Badge>
                  ) : canCancel ? (
                    <Button size="sm" look="secondary" disabled={isBusy} onClick={() => cancel.mutate(item.id)}>Cancel request</Button>
                  ) : (
                    <>
                      <Button size="sm" disabled={isBusy} onClick={() => accept.mutate(item.id)}>Accept</Button>
                      <Button size="sm" look="secondary" disabled={isBusy} onClick={() => reject.mutate(item.id)}>Decline</Button>
                    </>
                  )
                }
              >
                <p className="font-medium">
                  {text} <Link to={`/projects/${item.project.id}`} className="text-brand-ink hover:underline">{item.project.title}</Link>
                </p>
                {!isMine && <div className="mt-3"><PersonLine person={item.user} size="sm" /></div>}
                {item.role && <p className="text-ink-2 mt-1 text-sm">Role: {item.role}</p>}
                {item.message && <p className="text-ink-2 mt-1 break-words">{item.message}</p>}
                <p className="text-ink-3 mt-1.5 text-sm">{sentence(timeAgo(item.created_at))}</p>
              </Row>
            )
          })}
        </ul>
      )}
    </QueryView>
  )
}
