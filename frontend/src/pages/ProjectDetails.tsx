import { Flag } from 'lucide-react'
import { useState } from 'react'
import { useParams } from 'react-router'
import { Button, ButtonLink } from '@/components/button'
import { ExternalLink, Meter, PersonLine } from '@/components/data'
import { ErrorState, Loading } from '@/components/feedback'
import { Card, PageHeader } from '@/components/layout'
import { StatusBadge } from '@/components/project-card'
import { JoinDialog } from '@/components/project-shared'
import { ReportDialog } from '@/components/report-dialog'
import { useInvitationAction } from '@/lib/actions'
import { CATEGORIES, formatDate, LEVELS, safeUrl } from '@/lib/format'
import { useGet } from '@/lib/query'
import type { ProjectDetail } from '@/lib/types'

export default function ProjectDetails() {
  const { id } = useParams()
  const { data: project, error, refetch } = useGet<ProjectDetail>(`/projects/${id}/`)
  const [isReporting, setReporting] = useState(false)
  if (error) return <ErrorState error={error} retry={() => void refetch()} />
  if (!project) return <Loading />
  const facts = [
    ['Team', `${project.member_count} of ${project.team_size} people`],
    ['Deadline', project.deadline && formatDate(project.deadline)],
    ['Started', formatDate(project.created_at)],
    ['Completed', project.completed_at && formatDate(project.completed_at)],
  ].filter(([, value]) => value)
  return (
    <>
      <PageHeader documentTitle={project.title} title={project.title} actions={<Actions project={project} />}>
        <span className="flex flex-wrap items-center gap-2.5"><StatusBadge status={project.status} />{CATEGORIES[project.category]}</span>
      </PageHeader>
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="space-y-6">
          <Card title="About this project">
            <p className="break-words whitespace-pre-line">{project.description}</p>
            <div className="mt-4 flex flex-wrap gap-x-5 gap-y-1">
              {safeUrl(project.repository_url) && <ExternalLink href={project.repository_url}>Code repository</ExternalLink>}
              {safeUrl(project.demo_url) && <ExternalLink href={project.demo_url}>Live demo</ExternalLink>}
            </div>
          </Card>
          <Card title="Skills the team needs">
            <ul className="divide-line -my-2 divide-y">
              {project.required_skills.map(({ skill, min_proficiency }) => {
                const isMissing = project.missing_skill_ids.includes(skill.id)
                return (
                  <li key={skill.id} className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-2.5">
                    <span><span className="font-medium">{skill.name}</span> <span className="text-ink-3 text-sm">{LEVELS[min_proficiency]} or above</span></span>
                    <span className={`text-sm font-medium ${isMissing ? 'text-warn' : 'text-good'}`}>{isMissing ? 'Still needed' : 'On the team'}</span>
                  </li>
                )
              })}
            </ul>
          </Card>
        </div>
        <div className="space-y-6">
          <Card title="Team">
            <ul className="space-y-4">
              {project.members.map((member) => (
                <li key={member.id}><PersonLine person={member.user} detail={member.role} /></li>
              ))}
            </ul>
          </Card>
          <Card>
            <dl className="grid grid-cols-2 gap-4">
              {facts.map(([name, value]) => (
                <div key={name}><dt className="text-ink-3 text-sm">{name}</dt><dd>{value}</dd></div>
              ))}
            </dl>
            {project.milestone_count > 0 && (
              <div className="mt-5">
                <Meter label="Milestones done" value={project.milestones_done} max={project.milestone_count} text={`${project.milestones_done} of ${project.milestone_count}`} />
              </div>
            )}
          </Card>
          {!project.is_member && (
            <Button look="quiet" size="sm" icon={<Flag className="size-4" aria-hidden />} onClick={() => setReporting(true)}>Report project</Button>
          )}
        </div>
      </div>
      {isReporting && <ReportDialog target={{ type: 'PROJECT', id: project.id, name: project.title }} onClose={() => setReporting(false)} />}
    </>
  )
}

function Actions({ project }: { project: ProjectDetail }) {
  const [isJoining, setJoining] = useState(false)
  const accept = useInvitationAction('accept')
  const reject = useInvitationAction('reject')
  const cancel = useInvitationAction('cancel')
  const pending = project.my_invitation
  if (project.is_member) return <ButtonLink to={`/projects/${project.id}/workspace`}>Open workspace</ButtonLink>
  if (pending?.kind === 'INVITE')
    return (
      <>
        <Button busy={accept.isPending} onClick={() => accept.mutate(pending.id)}>Accept invitation</Button>
        <Button look="secondary" busy={reject.isPending} onClick={() => reject.mutate(pending.id)}>Decline</Button>
      </>
    )
  if (pending) return <Button look="secondary" busy={cancel.isPending} onClick={() => cancel.mutate(pending.id)}>Cancel my request</Button>
  if (project.status !== 'RECRUITING') return null
  if (project.member_count >= project.team_size) return <p className="text-ink-2">This team is full.</p>
  return (
    <>
      <Button onClick={() => setJoining(true)}>Ask to join</Button>
      {isJoining && <JoinDialog projectId={project.id} title={project.title} onClose={() => setJoining(false)} />}
    </>
  )
}
