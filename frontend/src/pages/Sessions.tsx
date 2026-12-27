import { ChevronLeft, ChevronRight, Plus } from 'lucide-react'
import { useState } from 'react'
import { Button, ButtonLink, IconButton } from '@/components/button'
import { Empty, QueryView } from '@/components/feedback'
import { PageHeader, Pagination, Tabs } from '@/components/layout'
import { PendingReviews } from '@/components/reviews'
import { SessionDialog } from '@/components/session-dialog'
import { SessionItem } from '@/components/session-item'
import { monthGrid } from '@/lib/calendar'
import { dayKey, slotTime, timeInputValue, toIso, WEEKDAYS } from '@/lib/format'
import { useFilters } from '@/lib/hooks'
import { useGet } from '@/lib/query'
import type { LearningSession, Page, Person } from '@/lib/types'

const TABS = [['', 'Calendar'], ['upcoming', 'Upcoming'], ['proposals', 'Proposals'], ['to_confirm', 'To confirm'], ['completed', 'Completed']] as const
const nothing: Record<string, string> = {
  upcoming: 'No session is planned', proposals: 'No proposal is waiting', to_confirm: 'Nothing to confirm', completed: 'No completed session yet',
}

export default function Sessions() {
  const [filters, setFilters] = useFilters(['tab', 'page', 'with'])
  const connections = useGet<Person[]>('/connections/')
  const proposals = useGet<Page<unknown>>('/sessions/', { tab: 'proposals', page_size: 1 }).data?.count
  const toConfirm = useGet<Page<unknown>>('/sessions/', { tab: 'to_confirm', page_size: 1 }).data?.count
  const [isPlanning, setPlanning] = useState(false)
  const people = connections.data ?? []
  // A chat links here with ?with=<id> to plan a session with that person.
  const partner = people.find((person) => person.id === filters.with)
  const tab = TABS.find(([value]) => value === filters.tab)?.[0] ?? ''
  const close = () => {
    setPlanning(false)
    if (filters.with) setFilters({ with: '' })
  }
  return (
    <>
      <PageHeader
        title="Sessions"
        actions={people.length > 0 && <Button icon={<Plus className="size-4" aria-hidden />} onClick={() => setPlanning(true)}>Plan a session</Button>}
      >
        Times are in India Standard Time.
      </PageHeader>
      <PendingReviews />
      <Tabs
        label="Sessions" value={tab} onChange={(value) => setFilters({ tab: value })}
        tabs={TABS.map(([value, label]) => ({ value, label, count: value === 'proposals' ? proposals : value === 'to_confirm' ? toConfirm : undefined }))}
      />
      {connections.data && !people.length && (
        <div className="mb-8"><Empty title="Connect with someone first" action={<ButtonLink to="/matches">See your matches</ButtonLink>}>You can plan sessions with people who accepted your request, and with your project teammates.</Empty></div>
      )}
      {tab === '' ? <Calendar /> : <List tab={tab} page={filters.page} onPage={(page) => setFilters({ page })} />}
      {(isPlanning || partner) && <SessionDialog people={people} partner={partner} onClose={close} />}
    </>
  )
}

function List({ tab, page, onPage }: { tab: string; page: string; onPage: (page: string) => void }) {
  const query = useGet<Page<LearningSession>>('/sessions/', { tab, page })
  return (
    <QueryView query={query} empty={<Empty title={nothing[tab]} />}>
      {(data) => (
        <>
          <div className="space-y-4">{data.results.map((session) => <SessionItem key={session.id} session={session} />)}</div>
          <Pagination page={data} onChange={onPage} />
        </>
      )}
    </QueryView>
  )
}

const MONTH = new Intl.DateTimeFormat('en-IN', { month: 'long', year: 'numeric', timeZone: 'UTC' })

function Calendar() {
  const today = dayKey(new Date())
  const [month, setMonth] = useState(today.slice(0, 7))
  const [selected, setSelected] = useState(today)
  const days = monthGrid(month)
  const query = useGet<Page<LearningSession>>('/sessions/', { tab: 'all', from: toIso(days[0], '00:00'), to: toIso(days.at(-1)!, '23:59'), page_size: 100 })
  const visible = (query.data?.results ?? []).filter((s) => s.status !== 'REJECTED' && s.status !== 'CANCELLED')
  const on = (day: string) => visible.filter((s) => dayKey(s.starts_at) === day)
  const move = (step: number) => {
    const [year, number] = month.split('-').map(Number)
    const next = new Date(Date.UTC(year, number - 1 + step, 1)).toISOString().slice(0, 7)
    setMonth(next)
    setSelected(next === today.slice(0, 7) ? today : `${next}-01`)
  }
  const chosen = on(selected)
  return (
    <QueryView query={query}>
      {() => (
        <div className="grid grid-cols-1 items-start gap-7 xl:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
          <section aria-label="Calendar" className="border-line bg-surface rounded-xl border p-3 sm:p-5">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg" aria-live="polite">{MONTH.format(new Date(`${month}-01T00:00:00Z`))}</h2>
              <div>
                <IconButton label="Previous month" onClick={() => move(-1)}><ChevronLeft className="size-5" aria-hidden /></IconButton>
                <IconButton label="Next month" onClick={() => move(1)}><ChevronRight className="size-5" aria-hidden /></IconButton>
              </div>
            </div>
            <div className="grid grid-cols-7 gap-1">
              {WEEKDAYS.map((name) => <span key={name} className="text-ink-3 pb-1 text-center text-sm"><span aria-hidden>{name.slice(0, 3)}</span></span>)}
              {days.map((day) => {
                const sessions = on(day)
                const isOther = !day.startsWith(month)
                return (
                  <button
                    key={day} type="button" aria-pressed={day === selected} onClick={() => setSelected(day)}
                    aria-label={`${new Date(`${day}T00:00:00Z`).toLocaleDateString('en-IN', { timeZone: 'UTC', weekday: 'long', day: 'numeric', month: 'long' })}, ${sessions.length || 'no'} ${sessions.length === 1 ? 'session' : 'sessions'}`}
                    className={`flex min-h-12 flex-col items-stretch gap-1 rounded-lg border p-1 text-left sm:min-h-20 sm:p-1.5 ${day === selected ? 'border-brand-ink bg-brand-soft' : 'hover:bg-raised border-transparent'} ${isOther ? 'opacity-45' : ''}`}
                  >
                    <span className={`flex size-6 items-center justify-center rounded-full text-sm tabular-nums ${day === today ? 'bg-brand font-semibold text-white' : ''}`}>{Number(day.slice(8))}</span>
                    {sessions.slice(0, 2).map((s) => (
                      <span key={s.id} className={`truncate rounded px-1 text-xs leading-5 max-sm:mx-auto max-sm:size-2 max-sm:rounded-full max-sm:p-0 ${s.status === 'PROPOSED' ? 'bg-warn-soft text-warn max-sm:bg-warn' : 'bg-info-soft text-info max-sm:bg-info'}`}>
                        <span className="max-sm:hidden">{slotTime(timeInputValue(s.starts_at))}</span>
                      </span>
                    ))}
                    {sessions.length > 2 && <span className="text-ink-3 text-xs">+{sessions.length - 2}</span>}
                  </button>
                )
              })}
            </div>
          </section>
          <section>
            <h2 className="mb-4 text-lg">{new Date(`${selected}T00:00:00Z`).toLocaleDateString('en-IN', { timeZone: 'UTC', weekday: 'long', day: 'numeric', month: 'long' })}</h2>
            {chosen.length ? <div className="space-y-4">{chosen.map((session) => <SessionItem key={session.id} session={session} />)}</div> : <p className="text-ink-3">Nothing on this day.</p>}
          </section>
        </div>
      )}
    </QueryView>
  )
}
