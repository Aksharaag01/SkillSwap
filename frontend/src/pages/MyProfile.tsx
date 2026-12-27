import { Camera } from 'lucide-react'
import { useRef, useState } from 'react'
import { Button, ButtonLink } from '@/components/button'
import { Avatar, CollegeVerified, Meter } from '@/components/data'
import { QueryView } from '@/components/feedback'
import { FormError, Input, Textarea } from '@/components/form'
import { Card, PageHeader, Tabs } from '@/components/layout'
import { AvailabilityForm, BasicsForm, GoalsForm } from '@/components/profile-forms'
import { ReviewList } from '@/components/reviews'
import { ReportDialog } from '@/components/report-dialog'
import { del, post, upload } from '@/lib/api'
import { useCurrentUser } from '@/lib/auth'
import { formatDate } from '@/lib/format'
import { useFilters } from '@/lib/hooks'
import { useAction, useGet } from '@/lib/query'
import type { Page, Profile, Reputation, Review, Verification } from '@/lib/types'

const TABS = [
  { value: 'about', label: 'About you' }, { value: 'goals', label: 'Goals' }, { value: 'availability', label: 'Free time' },
  { value: 'reputation', label: 'Reputation' }, { value: 'college', label: 'College verification' },
] as const
type Tab = (typeof TABS)[number]['value']

export default function MyProfile() {
  const me = useCurrentUser()
  const profile = useGet<Profile>('/profile/')
  const [filters, setFilters] = useFilters(['tab'])
  const tab = TABS.find((t) => t.value === filters.tab)?.value ?? 'about'
  return (
    <>
      <PageHeader title="My profile" actions={<><ButtonLink look="secondary" to="/skills">Edit skills</ButtonLink>{me.handle && <ButtonLink look="secondary" to={`/p/${me.handle}`}>View portfolio</ButtonLink>}</>}>
        Students see this when they find you.
      </PageHeader>
      <QueryView query={profile}>
        {(data) => (
          <>
            <Photo profile={data} verified={me.college_verified} />
            <Tabs<Tab> label="Profile" value={tab} tabs={TABS} onChange={(value) => setFilters({ tab: value === 'about' ? '' : value })} />
            <div className="max-w-2xl">
              {tab === 'about' && <BasicsForm profile={data} submitLabel="Save changes" />}
              {tab === 'goals' && <GoalsForm profile={data} submitLabel="Save changes" />}
              {tab === 'availability' && (
                <>
                  <p className="text-ink-2 mb-5">The times you are usually free each week, in India Standard Time.</p>
                  <AvailabilityForm profile={data} submitLabel="Save free time" />
                </>
              )}
              {tab === 'reputation' && <ReputationTab />}
              {tab === 'college' && <College profile={data} />}
            </div>
          </>
        )}
      </QueryView>
    </>
  )
}

function Photo({ profile, verified }: { profile: Profile; verified: boolean }) {
  const input = useRef<HTMLInputElement>(null)
  const refresh = ['/profile/', '/auth/me/', '/portfolios/']
  const save = useAction((avatar: File) => upload('/profile/avatar/', { avatar }), { refresh, success: 'Photo updated' })
  const remove = useAction(() => del('/profile/avatar/'), { refresh, success: 'Photo removed' })
  return (
    <div className="mb-8 flex flex-wrap items-center gap-5">
      <Avatar person={profile} size="xl" />
      <div>
        <p className="flex items-center gap-1.5 text-xl font-semibold">{profile.full_name}{verified && <CollegeVerified />}</p>
        <div className="mt-2 flex gap-1">
          <Button look="secondary" size="sm" busy={save.isPending} icon={<Camera className="size-4" aria-hidden />} onClick={() => input.current?.click()}>{profile.avatar ? 'Change photo' : 'Add photo'}</Button>
          {profile.avatar && <Button look="quiet" size="sm" busy={remove.isPending} onClick={() => remove.mutate()}>Remove</Button>}
        </div>
        <input
          ref={input} type="file" accept="image/png,image/jpeg,image/webp" className="hidden" aria-label="Profile photo"
          onChange={(event) => {
            const file = event.target.files?.[0]
            if (file) save.mutate(file)
            event.target.value = ''
          }}
        />
      </div>
      {profile.completion.percent < 100 && <div className="w-full max-w-60 sm:ml-auto"><Meter label="Profile complete" value={profile.completion.percent} text={`${profile.completion.percent}%`} /></div>}
    </div>
  )
}

function ReputationTab() {
  const reputation = useGet<Reputation>('/reputation/')
  const reviews = useGet<Page<Review>>('/reviews/', { page_size: 50 })
  const [reported, setReported] = useState<Review | null>(null)
  return (
    <div className="space-y-9">
      <QueryView query={reputation}>
        {(data) => (
          <Card>
            <p className="mb-6 flex items-baseline gap-1.5"><span className="text-5xl font-semibold tabular-nums">{Math.round(data.score)}</span><span className="text-ink-3">of 100</span></p>
            <div className="space-y-5">
              {data.components.map((part) => (
                <div key={part.key}>
                  <Meter label={part.label} value={part.points} max={part.max_points} text={`${Math.round(part.points)} of ${part.max_points}`} />
                  <p className="text-ink-2 mt-1 text-sm">{part.explanation}</p>
                </div>
              ))}
            </div>
          </Card>
        )}
      </QueryView>
      <section>
        <h2 className="mb-4 text-lg">Feedback you received</h2>
        <QueryView query={reviews} empty={<p className="text-ink-3">Feedback appears here after you finish a session or a project.</p>}>
          {(page) => <ReviewList reviews={page.results} action={(review) => <Button look="quiet" size="sm" onClick={() => setReported(review)}>Report</Button>} />}
        </QueryView>
      </section>
      {reported && <ReportDialog target={{ type: 'REVIEW', id: reported.id, name: `feedback from ${reported.reviewer.full_name}` }} onClose={() => setReported(null)} />}
    </div>
  )
}

function College({ profile }: { profile: Profile }) {
  const history = useGet<Verification[]>('/profile/verification/')
  const [email, setEmail] = useState(profile.college_email)
  const [note, setNote] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const sendLink = useAction(() => post('/profile/college-email/', { email }), { quiet: true, success: `We sent a link to ${email}. Open it to finish.` })
  const submit = useAction(() => upload('/profile/verification/', { document: file!, note }), {
    refresh: ['/profile/verification/'], quiet: true, success: 'Sent. We usually answer within two days.', onDone: () => setFile(null),
  })
  if (profile.college_verified_at)
    return <Card title="Your college is verified"><p className="text-ink-2">{profile.institution?.name} was confirmed on {formatDate(profile.college_verified_at)}. If you change your college, you need to verify again.</p></Card>
  const latest = history.data?.[0]
  const isWaiting = latest?.status === 'PENDING'
  return (
    <div className="space-y-6">
      {latest && (
        <Card title={isWaiting ? 'We are checking your document' : latest.status === 'REJECTED' ? 'Your document was not accepted' : 'Your document was accepted'}>
          <p className="text-ink-2">Sent on {formatDate(latest.created_at)} for {latest.institution}. {latest.decision_note}</p>
        </Card>
      )}
      <Card title="Use your college email">
        <form
          className="space-y-5"
          onSubmit={(event) => {
            event.preventDefault()
            sendLink.mutate()
          }}
        >
          <p className="text-ink-2">The fastest way. We send a link to your address and compare its domain with your college.</p>
          <Input label="College email" type="email" required value={email} error={sendLink.error?.message} onChange={(e) => setEmail(e.target.value)} />
          <Button type="submit" busy={sendLink.isPending}>Send link</Button>
        </form>
      </Card>
      {!isWaiting && (
        <Card title="Or send a document">
          <form
            className="space-y-5"
            onSubmit={(event) => {
              event.preventDefault()
              submit.mutate()
            }}
          >
            <p className="text-ink-2">A student ID or enrolment letter. Only reviewers can open it, and it is deleted after the decision.</p>
            <FormError>{submit.error?.message}</FormError>
            <Input label="Document" type="file" required accept="image/png,image/jpeg,application/pdf" className="py-1.5" hint="PDF, JPG or PNG, up to 5 MB." onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
            <Textarea label="Note" optional rows={2} maxLength={300} value={note} onChange={(e) => setNote(e.target.value)} />
            <Button type="submit" look="secondary" busy={submit.isPending} disabled={!file}>Send for review</Button>
          </form>
        </Card>
      )}
    </div>
  )
}
