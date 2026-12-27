import { useState } from 'react'
import { Button } from '@/components/button'
import { Badge, PersonLine } from '@/components/data'
import { DecisionDialog } from '@/components/decision-dialog'
import { Empty, QueryView } from '@/components/feedback'
import { PageHeader, Pagination, Tabs } from '@/components/layout'
import { REPORT_REASONS } from '@/components/report-dialog'
import { post } from '@/lib/api'
import { timeAgo } from '@/lib/format'
import { useFilters } from '@/lib/hooks'
import { useAction, useGet } from '@/lib/query'
import type { Page, Report } from '@/lib/types'

type Verb = 'DISMISS' | 'WARN' | 'HIDE_CONTENT' | 'SUSPEND'
const verbs: Record<Verb, { title: string; label: string; confirm: string }> = {
  DISMISS: { title: 'Dismiss this report?', label: 'Note for other administrators', confirm: 'Dismiss' },
  WARN: { title: 'Warn this person?', label: 'Warning. The person will see it.', confirm: 'Send warning' },
  HIDE_CONTENT: { title: 'Remove this content?', label: 'Reason. The person will see it.', confirm: 'Remove content' },
  SUSPEND: { title: 'Suspend this account?', label: 'Reason. The person will see it.', confirm: 'Suspend account' },
}
const targets: Record<Report['target_type'], string> = { USER: 'Profile', PROJECT: 'Project', MESSAGE: 'Message', REVIEW: 'Feedback' }

export default function Reports() {
  const [filters, setFilters] = useFilters(['status', 'page'])
  const status = filters.status || 'OPEN'
  const query = useGet<Page<Report>>('/admin/reports/', { status, page: filters.page })
  const [decision, setDecision] = useState<{ report: Report; verb: Verb } | null>(null)
  const resolve = useAction(({ id, action, note }: { id: string; action: Verb; note: string }) => post(`/admin/reports/${id}/resolve/`, { action, note }), {
    refresh: ['/admin/'], quiet: true, success: 'Report closed', onDone: () => setDecision(null),
  })
  const ask = (report: Report, verb: Verb) => {
    resolve.reset()
    setDecision({ report, verb })
  }
  return (
    <>
      <PageHeader title="Reports">The person reported never sees who reported them.</PageHeader>
      <Tabs label="Status" value={status} onChange={(value) => setFilters({ status: value === 'OPEN' ? '' : value })} tabs={[{ value: 'OPEN', label: 'Open' }, { value: 'ACTIONED', label: 'Action taken' }, { value: 'DISMISSED', label: 'Dismissed' }]} />
      <QueryView query={query} empty={<Empty title={status === 'OPEN' ? 'No open reports' : 'Nothing here yet'} />}>
        {(page) => (
          <>
            <ul className="space-y-4">
              {page.results.map((report) => (
                <li key={report.id} className="border-line bg-surface rounded-xl border p-5">
                  <div className="flex flex-wrap items-start justify-between gap-4">
                    <PersonLine person={{ ...report.reported_user, handle: null }} detail={report.reported_user.email} />
                    <div className="flex items-center gap-2"><Badge>{targets[report.target_type]}</Badge><Badge tone="warn">{REPORT_REASONS[report.reason]}</Badge>{!report.reported_user.is_active && <Badge tone="bad">Suspended</Badge>}</div>
                  </div>
                  {report.snapshot && <blockquote className="border-line-strong text-ink-2 mt-4 max-h-40 overflow-y-auto border-l-2 pl-4 break-words whitespace-pre-line">{report.snapshot}</blockquote>}
                  {report.details && <p className="mt-3 break-words">{report.details}</p>}
                  <p className="text-ink-3 mt-2 text-sm">Reported by {report.reporter.full_name} ({report.reporter.email}), {timeAgo(report.created_at).toLowerCase()}</p>
                  {report.resolution_note && <p className="text-ink-2 mt-2 text-sm">Decision: {report.resolution_note}</p>}
                  {report.status === 'OPEN' && (
                    <div className="mt-4 flex flex-wrap gap-2">
                      <Button size="sm" look="secondary" onClick={() => ask(report, 'DISMISS')}>Dismiss</Button>
                      <Button size="sm" look="secondary" onClick={() => ask(report, 'WARN')}>Warn</Button>
                      {report.target_type !== 'USER' && <Button size="sm" look="secondary" onClick={() => ask(report, 'HIDE_CONTENT')}>Remove content</Button>}
                      {report.reported_user.is_active && <Button size="sm" look="danger" onClick={() => ask(report, 'SUSPEND')}>Suspend</Button>}
                    </div>
                  )}
                </li>
              ))}
            </ul>
            <Pagination page={page} onChange={(number) => setFilters({ page: number })} />
          </>
        )}
      </QueryView>
      {decision && (
        <DecisionDialog
          title={verbs[decision.verb].title} label={verbs[decision.verb].label} confirmLabel={verbs[decision.verb].confirm} danger={decision.verb === 'SUSPEND'} optional={decision.verb === 'DISMISS'}
          busy={resolve.isPending} error={resolve.error} onConfirm={(note) => resolve.mutate({ id: decision.report.id, action: decision.verb, note })} onClose={() => setDecision(null)}
        />
      )}
    </>
  )
}
