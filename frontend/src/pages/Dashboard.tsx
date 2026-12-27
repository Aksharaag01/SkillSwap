import { ArrowRight, Check } from 'lucide-react'
import { Link } from 'react-router'
import { ButtonLink } from '@/components/button'
import { Meter, PersonLine } from '@/components/data'
import { Empty, QueryView } from '@/components/feedback'
import { Card, PageHeader } from '@/components/layout'
import { ProjectCard } from '@/components/project-card'
import { PendingReviews } from '@/components/reviews'
import { SessionItem } from '@/components/session-item'
import { CardGrid, StudentCard } from '@/components/student-card'
import { useCurrentUser } from '@/lib/auth'
import { plural } from '@/lib/format'
import { useGet } from '@/lib/query'
import type { CollaborationRequest, LearningSession, OpportunityMatch, Page, Profile, Reputation, StudentCard as Student } from '@/lib/types'

/** Where each unfinished profile step is completed. */
const stepLinks: Record<string, string> = {
  skills_offered: '/skills', skills_wanted: '/skills', goals: '/profile?tab=goals', availability: '/profile?tab=availability',
  college_verified: '/profile?tab=college',
}

function More({ to, children }: { to: string; children: string }) {
  return <Link to={to} className="text-brand-ink inline-flex items-center gap-1 text-sm font-medium hover:underline">{children}<ArrowRight className="size-4" aria-hidden /></Link>
}

function Section({ title, link, children }: { title: string; link: React.ReactNode; children: React.ReactNode }) {
  return (
    <section>
      <div className="mb-4 flex items-end justify-between gap-4"><h2 className="text-xl">{title}</h2>{link}</div>
      {children}
    </section>
  )
}

export default function Dashboard() {
  const me = useCurrentUser()
  const enabled = me.email_verified
  const profile = useGet<Profile>('/profile/').data
  const reputation = useGet<Reputation>('/reputation/').data
  const requests = useGet<Page<CollaborationRequest>>('/requests/', { status: 'PENDING', page_size: 3 }, { enabled }).data
  const sessions = useGet<Page<LearningSession>>('/sessions/', { tab: 'upcoming', page_size: 2 }, { enabled })
  const proposals = useGet<Page<LearningSession>>('/sessions/', { tab: 'proposals', page_size: 20 }, { enabled }).data?.results.filter((s) => s.needs_my_response) ?? []
  const toConfirm = useGet<Page<LearningSession>>('/sessions/', { tab: 'to_confirm', page_size: 20 }, { enabled }).data?.results.filter((s) => !s.confirmed_by_me) ?? []
  const matches = useGet<Page<Student>>('/matches/learning/', { page_size: 3 }, { enabled })
  const opportunities = useGet<Page<OpportunityMatch>>('/matches/opportunities/', { page_size: 6 }, { enabled })
  const missing = profile?.completion.steps.filter((step) => !step.done) ?? []
  const attention = [...proposals, ...toConfirm]
  return (
    <>
      <PageHeader documentTitle="Home" title={`Hello, ${me.full_name.split(' ')[0]}`} actions={<><ButtonLink to="/discover">Find students</ButtonLink><ButtonLink to="/projects/new" look="secondary">Start a project</ButtonLink></>} />
      {!enabled && (
        <Card className="mb-7">
          <h2 className="text-lg">Confirm your email to start</h2>
          <p className="text-ink-2 mt-1">Open the link we sent to {me.email}. You can then see students, send requests and join projects.</p>
        </Card>
      )}
      <div className="grid grid-cols-1 items-start gap-8 lg:grid-cols-[minmax(0,1fr)_19rem]">
        <div className="min-w-0 space-y-10">
          {enabled && (
            <>
              <div>
                <PendingReviews />
                {attention.length > 0 && (
                  <Section title="Needs your answer" link={<More to="/sessions">All sessions</More>}>
                    <div className="space-y-4">{attention.map((session) => <SessionItem key={session.id} session={session} />)}</div>
                  </Section>
                )}
              </div>
              <Section title="Next sessions" link={<More to="/sessions">Calendar</More>}>
                <QueryView query={sessions} empty={<Empty title="Nothing planned" action={<ButtonLink to="/sessions" look="secondary">Plan a session</ButtonLink>}>Plan one with someone you are connected to.</Empty>}>
                  {(page) => <div className="space-y-4">{page.results.map((session) => <SessionItem key={session.id} session={session} />)}</div>}
                </QueryView>
              </Section>
            </>
          )}
        </div>
        <div className="space-y-6">
          {!!requests?.count && (
            <Card title={plural(requests.count, 'new request')} action={<More to="/requests">Reply</More>}>
              <ul className="space-y-4">{requests.results.map((item) => <li key={item.id}><PersonLine person={item.sender} size="sm" /></li>)}</ul>
            </Card>
          )}
          {reputation && (
            <Card title="Reputation" action={<More to="/profile">How it works</More>}>
              <p className="mb-4 flex items-baseline gap-1.5"><span className="text-4xl font-semibold tabular-nums">{Math.round(reputation.score)}</span><span className="text-ink-3">of 100</span></p>
              <p className="text-ink-2 text-sm">It grows with completed sessions, finished projects and feedback.</p>
            </Card>
          )}
          {profile && missing.length > 0 && (
            <Card title="Complete your profile">
              <Meter label="Profile" value={profile.completion.percent} text={`${profile.completion.percent}%`} />
              <ul className="mt-4 space-y-2">
                {profile.completion.steps.map((step) => (
                  <li key={step.key} className="flex items-center gap-2.5 text-sm">
                    {step.done ? <Check className="text-good size-4 shrink-0" aria-label="Done" /> : <span className="border-line-strong size-4 shrink-0 rounded-full border" />}
                    {step.done ? <span className="text-ink-3">{step.label}</span> : <Link to={stepLinks[step.key] ?? '/profile'} className="font-medium hover:underline">{step.label}</Link>}
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      </div>
      {enabled && (
        <div className="mt-10 space-y-10">
          <Section title="Your best matches" link={<More to="/matches">All matches</More>}>
            <QueryView query={matches} empty={<Empty title="No matches yet" action={<ButtonLink to="/skills" look="secondary">Edit my skills</ButtonLink>}>Add more skills that you want to learn.</Empty>}>
              {(page) => <CardGrid>{page.results.map((student) => <StudentCard key={student.id} student={student} showReasons />)}</CardGrid>}
            </QueryView>
          </Section>
          <Section title="Projects that need you" link={<More to="/matches?tab=opportunities">More like these</More>}>
            <QueryView
              query={opportunities} isEmpty={(page) => !page.results.some((item) => item.project)}
              empty={<Empty title="No open project needs your skills right now" action={<ButtonLink to="/projects" look="secondary">Browse projects</ButtonLink>} />}
            >
              {(page) => <CardGrid>{page.results.filter((item) => item.project).slice(0, 3).map(({ project, match }) => <ProjectCard key={project!.id} project={project!} match={match} />)}</CardGrid>}
            </QueryView>
          </Section>
        </div>
      )}
    </>
  )
}
