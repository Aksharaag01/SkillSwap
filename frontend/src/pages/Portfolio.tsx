import { ExternalLink as Open, Pencil, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Button, ButtonLink, IconButton } from '@/components/button'
import { Badge, ExternalLink } from '@/components/data'
import { QueryView } from '@/components/feedback'
import { FormError, Input, Select, Textarea, Toggle } from '@/components/form'
import { Card, PageHeader } from '@/components/layout'
import { ConfirmButton, Modal, ModalActions } from '@/components/overlay'
import { del, patch, post } from '@/lib/api'
import { useCurrentUser } from '@/lib/auth'
import { dayKey, formatDate, plural } from '@/lib/format'
import { useAction, useGet } from '@/lib/query'
import type { Achievement, AchievementStatus, Portfolio as Contents, PortfolioSettings, Repository, Visibility } from '@/lib/types'

const STALE = ['/portfolio/', '/portfolios/', '/reputation/']
const VISIBILITY: [Visibility, string][] = [['PUBLIC', 'Anyone with the link'], ['STUDENTS', 'Logged-in students'], ['PRIVATE', 'Only me']]

export default function Portfolio() {
  const me = useCurrentUser()
  const settings = useGet<PortfolioSettings>('/portfolio/')
  const contents = useGet<Contents>(`/portfolios/${me.handle}/`)
  return (
    <>
      <PageHeader title="Portfolio" actions={<ButtonLink to={`/p/${me.handle}`} icon={<Open className="size-4" aria-hidden />}>View my page</ButtonLink>}>
        Completed projects, confirmed contributions, sessions and feedback are added by themselves.
      </PageHeader>
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="space-y-6">
          <Repositories />
          <Achievements />
        </div>
        <div className="space-y-6">
          <QueryView query={settings}>{(data) => <SettingsCard settings={data} />}</QueryView>
          {contents.data && (
            <Card title="Added automatically">
              <ul className="text-ink-2 space-y-1.5">
                <li>{plural(contents.data.projects.length, 'completed project')}</li>
                <li>{plural(contents.data.contributions.length, 'confirmed contribution')}</li>
                {contents.data.session_count !== null && <li>{plural(contents.data.session_count, 'completed session')}</li>}
                {contents.data.settings.show_feedback && <li>{plural(contents.data.reviews.length, 'review')}</li>}
              </ul>
            </Card>
          )}
        </div>
      </div>
    </>
  )
}

function SettingsCard({ settings }: { settings: PortfolioSettings }) {
  const [headline, setHeadline] = useState(settings.headline)
  const save = useAction((changes: Partial<PortfolioSettings>) => patch('/portfolio/', changes), { refresh: STALE, success: 'Saved' })
  const switches: ['show_reputation' | 'show_feedback' | 'show_sessions', string][] = [['show_reputation', 'Show my reputation'], ['show_feedback', 'Show feedback'], ['show_sessions', 'Show sessions']]
  return (
    <Card title="Your page">
      <form
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault()
          save.mutate({ headline })
        }}
      >
        <Input label="Headline" optional maxLength={140} placeholder="Backend developer who likes maps" value={headline} onChange={(e) => setHeadline(e.target.value)} />
        {headline !== settings.headline && <Button type="submit" size="sm" busy={save.isPending}>Save headline</Button>}
        <Select label="Who can see it" value={settings.visibility} options={VISIBILITY} disabled={save.isPending} onChange={(e) => save.mutate({ visibility: e.target.value as Visibility })} />
      </form>
      <div className="mt-3">{switches.map(([key, label]) => <Toggle key={key} label={label} checked={settings[key]} disabled={save.isPending} onChange={(on) => save.mutate({ [key]: on })} />)}</div>
    </Card>
  )
}

function Repositories() {
  const query = useGet<Repository[]>('/portfolio/repositories/')
  const [dialog, setDialog] = useState<{ item?: Repository } | null>(null)
  const remove = useAction((id: string) => del(`/portfolio/repositories/${id}/`), { refresh: STALE, success: 'Repository removed' })
  return (
    <Card title="Repositories" action={<Button look="secondary" size="sm" icon={<Plus className="size-4" aria-hidden />} onClick={() => setDialog({})}>Add<span className="sr-only"> repository</span></Button>}>
      <QueryView query={query} empty={<p className="text-ink-3">Link public code that you are proud of.</p>}>
        {(items) => (
          <ul className="divide-line -my-3 divide-y">
            {items.map((item) => (
              <li key={item.id} className="flex items-start gap-2 py-3">
                <div className="min-w-0 flex-1"><ExternalLink href={item.url} className="font-medium">{item.name}</ExternalLink>{item.description && <p className="text-ink-2 text-sm">{item.description}</p>}</div>
                <IconButton label={`Edit ${item.name}`} onClick={() => setDialog({ item })}><Pencil className="size-4" aria-hidden /></IconButton>
                <IconButton label={`Remove ${item.name}`} disabled={remove.isPending} onClick={() => remove.mutate(item.id)}><Trash2 className="size-4" aria-hidden /></IconButton>
              </li>
            ))}
          </ul>
        )}
      </QueryView>
      {dialog && <RepositoryDialog item={dialog.item} onClose={() => setDialog(null)} />}
    </Card>
  )
}

function RepositoryDialog({ item, onClose }: { item?: Repository; onClose: () => void }) {
  const [values, setValues] = useState({ name: item?.name ?? '', url: item?.url ?? '', description: item?.description ?? '' })
  const save = useAction(() => (item ? patch(`/portfolio/repositories/${item.id}/`, values) : post('/portfolio/repositories/', values)), { refresh: STALE, quiet: true, onDone: onClose, success: 'Saved' })
  const errors = save.error?.fields ?? {}
  return (
    <Modal title={item ? 'Edit repository' : 'Add repository'} onClose={onClose}>
      <form noValidate className="space-y-5" onSubmit={(event) => { event.preventDefault(); save.mutate() }}>
        {!Object.keys(errors).length && <FormError>{save.error?.message}</FormError>}
        <Input label="Name" maxLength={120} value={values.name} error={errors.name} onChange={(e) => setValues({ ...values, name: e.target.value })} />
        <Input label="Address" placeholder="https://github.com/you/project" value={values.url} error={errors.url} onChange={(e) => setValues({ ...values, url: e.target.value })} />
        <Textarea label="Description" optional rows={3} maxLength={300} value={values.description} error={errors.description} onChange={(e) => setValues({ ...values, description: e.target.value })} />
        <ModalActions><Button look="secondary" onClick={onClose}>Cancel</Button><Button type="submit" busy={save.isPending}>Save</Button></ModalActions>
      </form>
    </Modal>
  )
}

const statuses: Record<AchievementStatus, { text: string; tone: 'plain' | 'warn' | 'good' | 'bad' }> = {
  SELF_REPORTED: { text: 'Self-reported', tone: 'plain' }, PENDING: { text: 'In review', tone: 'warn' },
  VERIFIED: { text: 'Verified', tone: 'good' }, REJECTED: { text: 'Not verified', tone: 'bad' },
}

function Achievements() {
  const query = useGet<Achievement[]>('/portfolio/achievements/')
  const [dialog, setDialog] = useState<{ item?: Achievement } | null>(null)
  const remove = useAction((id: string) => del(`/portfolio/achievements/${id}/`), { refresh: STALE, success: 'Achievement removed' })
  const review = useAction((id: string) => post(`/portfolio/achievements/${id}/request-review/`), { refresh: STALE, success: 'Sent for review' })
  return (
    <Card title="Achievements" action={<Button look="secondary" size="sm" icon={<Plus className="size-4" aria-hidden />} onClick={() => setDialog({})}>Add<span className="sr-only"> achievement</span></Button>}>
      <QueryView query={query} empty={<p className="text-ink-3">Hackathons, certificates and awards. Add a link as proof, and we can verify it.</p>}>
        {(items) => (
          <ul className="divide-line -my-3 divide-y">
            {items.map((item) => (
              <li key={item.id} className="flex items-start gap-2 py-3">
                <div className="min-w-0 flex-1">
                  <p className="flex flex-wrap items-center gap-2"><span className="font-medium">{item.title}</span><Badge tone={statuses[item.status].tone}>{statuses[item.status].text}</Badge></p>
                  <p className="text-ink-2 text-sm">{item.issuer}, {formatDate(item.achieved_on)}</p>
                  {item.decision_note && <p className="text-ink-2 mt-1 text-sm">Reviewer: {item.decision_note}</p>}
                  {(item.status === 'SELF_REPORTED' || item.status === 'REJECTED') && item.proof_url && (
                    <Button look="secondary" size="sm" className="mt-2" disabled={review.isPending} onClick={() => review.mutate(item.id)}>Ask for verification</Button>
                  )}
                </div>
                <IconButton label={`Edit ${item.title}`} onClick={() => setDialog({ item })}><Pencil className="size-4" aria-hidden /></IconButton>
                <ConfirmButton title="Remove this achievement?" body={item.title} confirmLabel="Remove" onConfirm={() => remove.mutate(item.id)} trigger={(open) => <IconButton label={`Remove ${item.title}`} onClick={open}><Trash2 className="size-4" aria-hidden /></IconButton>} />
              </li>
            ))}
          </ul>
        )}
      </QueryView>
      {dialog && <AchievementDialog item={dialog.item} onClose={() => setDialog(null)} />}
    </Card>
  )
}

function AchievementDialog({ item, onClose }: { item?: Achievement; onClose: () => void }) {
  const [values, setValues] = useState({ title: item?.title ?? '', issuer: item?.issuer ?? '', achieved_on: item?.achieved_on ?? '', proof_url: item?.proof_url ?? '' })
  const save = useAction(() => (item ? patch(`/portfolio/achievements/${item.id}/`, values) : post('/portfolio/achievements/', values)), { refresh: STALE, quiet: true, onDone: onClose, success: 'Saved' })
  const errors = save.error?.fields ?? {}
  return (
    <Modal title={item ? 'Edit achievement' : 'Add achievement'} onClose={onClose}>
      <form noValidate className="space-y-5" onSubmit={(event) => { event.preventDefault(); save.mutate() }}>
        {!Object.keys(errors).length && <FormError>{save.error?.message}</FormError>}
        <Input label="Title" maxLength={160} placeholder="Second place, Smart India Hackathon" value={values.title} error={errors.title} onChange={(e) => setValues({ ...values, title: e.target.value })} />
        <Input label="Given by" maxLength={120} value={values.issuer} error={errors.issuer} onChange={(e) => setValues({ ...values, issuer: e.target.value })} />
        <Input label="Date" type="date" max={dayKey(new Date())} value={values.achieved_on} error={errors.achieved_on && 'Choose a date.'} onChange={(e) => setValues({ ...values, achieved_on: e.target.value })} />
        <Input label="Link to proof" optional placeholder="https://" value={values.proof_url} error={errors.proof_url} hint="A certificate or results page. We need it to verify the achievement." onChange={(e) => setValues({ ...values, proof_url: e.target.value })} />
        {item?.status === 'VERIFIED' && <p className="text-ink-2 text-sm">After a change, it has to be verified again.</p>}
        <ModalActions><Button look="secondary" onClick={onClose}>Cancel</Button><Button type="submit" busy={save.isPending}>Save</Button></ModalActions>
      </form>
    </Modal>
  )
}
