import { CalendarClock, Users } from 'lucide-react'
import { Link } from 'react-router'
import { CATEGORIES, formatDate, PROJECT_STATUSES } from '@/lib/format'
import type { MatchScore, ProjectCard as Project, ProjectStatus } from '@/lib/types'
import { Avatar, Badge } from './data'
import { MatchReasons, ScoreRing } from './match'
import { PlainSkills } from './skill'

const tones = { RECRUITING: 'brand', IN_PROGRESS: 'info', COMPLETED: 'good', ARCHIVED: 'plain' } as const

export function StatusBadge({ status }: { status: ProjectStatus }) {
  return <Badge tone={tones[status]}>{PROJECT_STATUSES[status]}</Badge>
}

export function ProjectCard({ project, match, to }: { project: Project; match?: MatchScore; to?: string }) {
  return (
    <article className="border-line bg-surface flex flex-col gap-3.5 rounded-xl border p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="text-[17px]">
            <Link to={to ?? `/projects/${project.id}`} className="hover:underline">{project.title}</Link>
          </h3>
          <p className="text-ink-3 mt-0.5 text-sm">{CATEGORIES[project.category]}</p>
        </div>
        {match ? <ScoreRing score={match.total} /> : <StatusBadge status={project.status} />}
      </div>
      {match ? <MatchReasons match={match} /> : <p className="text-ink-2 line-clamp-3 text-[15px]">{project.description}</p>}
      <div className="flex-1"><PlainSkills skills={project.required_skills.map((item) => item.skill)} /></div>
      <div className="text-ink-2 flex flex-wrap items-center gap-x-4 gap-y-1.5 text-sm">
        <span className="flex min-w-0 items-center gap-2"><Avatar person={project.lead} size="sm" /><span className="truncate">{project.lead.full_name}</span></span>
        <span className="flex items-center gap-1.5"><Users className="size-4" aria-hidden />{project.member_count} of {project.team_size}</span>
        {project.deadline && <span className="flex items-center gap-1.5"><CalendarClock className="size-4" aria-hidden />{formatDate(project.deadline)}</span>}
      </div>
    </article>
  )
}
