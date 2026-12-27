import { SquareUser } from 'lucide-react'
import { Link } from 'react-router'
import { YEARS } from '@/lib/format'
import type { StudentCard as Student } from '@/lib/types'
import { PersonLine } from './data'
import { MatchReasons, ScoreRing } from './match'
import { SkillTags } from './skill'
import { ButtonLink } from './button'

export function StudentCard({ student, action, showReasons }: { student: Student; action?: React.ReactNode; showReasons?: boolean }) {
  const { user, match } = student
  const place = [user.college, user.department].filter(Boolean).join(' · ')
  return (
    <article className="border-line bg-surface flex flex-col gap-4 rounded-xl border p-5">
      <div className="flex items-start justify-between gap-3">
        <PersonLine
          person={user} verified={student.college_verified}
          detail={<><span className="block truncate">{place}</span>{student.academic_year && <span className="text-ink-3 block">{YEARS[student.academic_year]}</span>}</>}
        />
        {match && <ScoreRing score={match.total} />}
      </div>
      {showReasons && match && <MatchReasons match={match} />}
      <dl className="flex-1 space-y-3">
        <div>
          <dt className="text-ink-3 mb-1.5 text-sm">Can teach</dt>
          <dd><SkillTags items={student.skills_offered} limit={showReasons ? 3 : 4} /></dd>
        </div>
        <div>
          <dt className="text-ink-3 mb-1.5 text-sm">Wants to learn</dt>
          <dd><SkillTags items={student.skills_wanted} limit={3} /></dd>
        </div>
      </dl>
      <div className="flex flex-wrap items-center gap-2">
        {action ?? <ButtonLink to={`/students/${student.handle}`} look="secondary" size="sm">View profile</ButtonLink>}
        {student.has_portfolio && (
          <Link to={`/p/${student.handle}`} className="text-ink-2 hover:text-ink inline-flex items-center gap-1.5 px-2 text-sm font-medium">
            <SquareUser className="size-4" aria-hidden />
            Portfolio<span className="sr-only"> of {user.full_name}</span>
          </Link>
        )}
      </div>
    </article>
  )
}

export function CardGrid({ children }: { children: React.ReactNode }) {
  return <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">{children}</div>
}
