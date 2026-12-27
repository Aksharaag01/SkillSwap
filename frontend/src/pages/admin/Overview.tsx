import { Link } from 'react-router'
import { RankedBars, StackedColumns } from '@/components/charts'
import { PersonLine } from '@/components/data'
import { QueryView } from '@/components/feedback'
import { Card, PageHeader } from '@/components/layout'
import { useGet } from '@/lib/query'
import type { AdminPerson, Dashboard, MonthMetrics } from '@/lib/types'

const MONTH = new Intl.DateTimeFormat('en-IN', { month: 'short', year: 'numeric', timeZone: 'UTC' })
const monthName = (month: string) => MONTH.format(new Date(`${month}-01T00:00:00Z`))
const percent = (value: number | null) => (value === null ? 'No data yet' : `${Math.round(value)}%`)

export default function Overview() {
  const query = useGet<Dashboard>('/admin/dashboard/')
  return (
    <>
      <PageHeader title="Overview">Totals only. Deleted accounts are not counted.</PageHeader>
      <QueryView query={query}>{(data) => <Content data={data} />}</QueryView>
    </>
  )
}

function Figure({ label, value, to }: { label: string; value: React.ReactNode; to?: string }) {
  const body = <><dt className="text-ink-2 text-sm">{label}</dt><dd className="mt-1 text-2xl font-semibold tabular-nums">{value}</dd></>
  return to ? <Link to={to} className="hover:bg-raised block p-5">{body}</Link> : <div className="p-5">{body}</div>
}

function Content({ data }: { data: Dashboard }) {
  const { totals, metrics } = data
  const { months } = metrics
  const current = months.at(-1)!
  const row = (month: MonthMetrics, ...keys: (keyof MonthMetrics)[]) => ({ label: monthName(month.month), values: Object.fromEntries(keys.map((key) => [key, Number(month[key])])) })
  return (
    <div className="space-y-7">
      <dl className="border-line bg-surface divide-line grid grid-cols-2 divide-x divide-y overflow-hidden rounded-xl border sm:grid-cols-4">
        <Figure label="Students" value={totals.students} to="/admin/users?role=STUDENT" />
        <Figure label="Active in 30 days" value={totals.active_30_days} />
        <Figure label="New in 7 days" value={totals.new_7_days} />
        <Figure label="Completed collaborations" value={totals.completed_collaborations} />
        <Figure label="Active projects" value={totals.active_projects} />
        <Figure label="Reported accounts" value={totals.reported_accounts} to="/admin/reports" />
        <Figure label="College checks waiting" value={totals.pending_verifications} to="/admin/verifications" />
        <Figure label="Achievements waiting" value={totals.pending_achievements} to="/admin/verifications?tab=achievements" />
      </dl>
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <StackedColumns
          title="Monthly successful collaborations" first="Month"
          note={`${current.successful_collaborations} so far this month. A session counts when both people confirm it. A project counts when a team of two or more completes it.`}
          series={[{ key: 'sessions_completed', label: 'Sessions' }, { key: 'projects_completed', label: 'Projects' }]}
          rows={months.map((m) => row(m, 'sessions_completed', 'projects_completed'))}
        />
        <Card title="This month">
          <dl className="divide-line -my-2.5 divide-y">
            {[
              ['Active students', current.active_users], ['New registrations', current.registrations],
              ['Came back from last month', percent(current.retention_percent)], ['Requests accepted', percent(current.acceptance_percent)],
              ['Milestones completed', current.milestones_completed], ['Active teams', metrics.active_teams],
              ['Finished onboarding', percent(metrics.profile_completion_percent)], ['Pairs who met more than once', percent(metrics.repeat_collaboration_percent)],
            ].map(([label, value]) => <div key={label} className="flex justify-between gap-4 py-2.5"><dt className="text-ink-2">{label}</dt><dd className="font-semibold tabular-nums">{value}</dd></div>)}
          </dl>
        </Card>
        <RankedBars
          title="Most listed skills" first="Skill" note="A skill that many want and few teach is a gap."
          series={[{ key: 'offered', label: 'Can teach' }, { key: 'wanted', label: 'Want to learn' }]}
          rows={data.skills.map(({ label, offered, wanted }) => ({ label, values: { offered, wanted } }))}
        />
        <RankedBars
          title="Students by college" first="College" note={data.without_college ? `${data.without_college} did not choose a college.` : 'The eight largest.'}
          series={[{ key: 'value', label: 'Students' }]} rows={data.colleges.map(({ label, value }) => ({ label, values: { value } }))}
        />
      </div>
      <Suspicious />
    </div>
  )
}

function Suspicious() {
  const query = useGet<{ kind: string; text: string; users: AdminPerson[] }[]>('/admin/suspicious/')
  return (
    <Card title="Unusual activity">
      <QueryView query={query} empty={<p className="text-ink-3">Nothing unusual.</p>}>
        {(items) => (
          <ul className="divide-line -my-4 divide-y">
            {items.map((item) => (
              <li key={`${item.kind}-${item.users.map((u) => u.id).join()}-${item.text}`} className="flex flex-wrap items-center justify-between gap-4 py-4">
                <div><p className="font-medium">{item.text}</p><p className="text-ink-3 text-sm">Nothing happens automatically. Look at the accounts first.</p></div>
                <div className="flex flex-wrap gap-5">
                  {item.users.map((user) => <Link key={user.id} to={`/admin/users?q=${encodeURIComponent(user.email)}`} className="hover:underline"><PersonLine person={{ ...user, handle: null }} detail={user.email} size="sm" /></Link>)}
                </div>
              </li>
            ))}
          </ul>
        )}
      </QueryView>
    </Card>
  )
}
