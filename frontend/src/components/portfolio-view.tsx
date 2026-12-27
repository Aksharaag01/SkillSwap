import { ArrowUpRight } from 'lucide-react'
import type { ReactNode } from 'react'
import { CATEGORIES, formatDate, LEVELS, plural, safeUrl, TRUST, YEARS } from '@/lib/format'
import type { Portfolio, TrustLabel } from '@/lib/types'
import { Avatar, Badge, CollegeVerified, ExternalLink, Meter } from './data'
import { ReviewList } from './reviews'
import { PlainSkills, TrustBadge } from './skill'

function Section({ title, note, children }: { title: string; note?: string; children: ReactNode }) {
  return (
    <section className="border-line border-t py-9">
      <h2 className="text-xl">{title}</h2>
      {note && <p className="text-ink-2 mt-1">{note}</p>}
      <div className="mt-5">{children}</div>
    </section>
  )
}

/** The public portfolio. Proof comes first, claims come last and are marked as claims. */
export function PortfolioView({ data, actions }: { data: Portfolio; actions?: ReactNode }) {
  const { person, settings } = data
  const proven = data.skills.filter((s) => !s.labels.includes('SELF_REPORTED'))
  const claimed = data.skills.filter((s) => s.labels.includes('SELF_REPORTED'))
  const links = [['GitHub', data.github_url], ['LinkedIn', data.linkedin_url], ['Website', data.website_url]].filter(([, url]) => safeUrl(url))
  const place = [person.college, person.department, data.academic_year && YEARS[data.academic_year]].filter(Boolean).join(' · ')
  const labels = [...new Set(data.skills.flatMap((s) => s.labels))] as TrustLabel[]
  return (
    <article>
      <header className="flex flex-wrap items-start gap-x-7 gap-y-5 pb-9">
        <Avatar person={person} size="xl" />
        <div className="min-w-0 flex-1 basis-72">
          <h1 className="flex items-center gap-2 text-3xl sm:text-4xl">{person.full_name}{data.college_verified && <CollegeVerified />}</h1>
          {settings.headline && <p className="mt-1.5 text-lg">{settings.headline}</p>}
          {place && <p className="text-ink-2 mt-1">{place}</p>}
          {data.bio && <p className="mt-4 max-w-2xl break-words">{data.bio}</p>}
          {links.length > 0 && <div className="mt-4 flex flex-wrap gap-x-5 gap-y-1">{links.map(([name, url]) => <ExternalLink key={name} href={url}>{name}</ExternalLink>)}</div>}
        </div>
        {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
      </header>

      {data.projects.length > 0 && (
        <Section title="Completed projects">
          <ul className="space-y-7">
            {data.projects.map((project) => (
              <li key={project.id}>
                <div className="flex flex-wrap items-baseline justify-between gap-x-4">
                  <h3 className="text-lg">{project.title}</h3>
                  <p className="text-ink-3 text-sm">{formatDate(project.completed_at)}</p>
                </div>
                <p className="text-ink-2 text-sm">{project.role} in a team of {project.team_count}, {CATEGORIES[project.category].toLowerCase()}</p>
                <p className="my-2.5 max-w-3xl break-words whitespace-pre-line">{project.description}</p>
                <PlainSkills skills={project.skills} />
                <div className="mt-2.5 flex gap-5">
                  {safeUrl(project.demo_url) && <ExternalLink href={project.demo_url}>Live demo<ArrowUpRight className="size-4" aria-hidden /></ExternalLink>}
                  {safeUrl(project.repository_url) && <ExternalLink href={project.repository_url}>Code<ArrowUpRight className="size-4" aria-hidden /></ExternalLink>}
                </div>
              </li>
            ))}
          </ul>
        </Section>
      )}
      {data.contributions.length > 0 && (
        <Section title="Confirmed contributions" note="A teammate confirmed each of these.">
          <ul className="grid gap-x-10 gap-y-6 md:grid-cols-2">
            {data.contributions.map((item) => (
              <li key={item.id}>
                <h3 className="text-base">{safeUrl(item.url) ? <ExternalLink href={item.url}>{item.title}</ExternalLink> : item.title}</h3>
                {item.description && <p className="text-ink-2 mt-1 break-words">{item.description}</p>}
                <p className="text-ink-3 mt-1 text-sm">{item.project}{item.confirmed_by && `, confirmed by ${item.confirmed_by.full_name}`}</p>
              </li>
            ))}
          </ul>
        </Section>
      )}
      {data.skills.length > 0 && (
        <Section title="Skills">
          <div className="space-y-6">
            {proven.length > 0 && (
              <ul className="grid gap-x-10 gap-y-5 md:grid-cols-2">
                {proven.map((item) => (
                  <li key={item.id}>
                    <p className="flex flex-wrap items-center gap-x-2.5 gap-y-1"><span className="font-semibold">{item.skill.name}</span><span className="text-ink-3 text-sm">{LEVELS[item.proficiency]}</span></p>
                    <div className="mt-1.5 flex flex-wrap gap-1.5">{item.labels.map((label) => <TrustBadge key={label} label={label} />)}</div>
                    <p className="text-ink-2 mt-1.5 text-sm">
                      {[item.endorsement_count > 0 && plural(item.endorsement_count, 'endorsement'), item.evidence_count > 0 && `${plural(item.evidence_count, 'confirmed contribution')}`].filter(Boolean).join(', ')}
                    </p>
                  </li>
                ))}
              </ul>
            )}
            {claimed.length > 0 && (
              <div>
                <TrustBadge label="SELF_REPORTED" />
                <ul className="mt-2.5 flex flex-wrap gap-1.5">
                  {claimed.map((item) => <li key={item.id} className="border-line-strong/70 rounded-md border border-dashed px-2 py-0.5 text-sm">{item.skill.name} <span className="text-ink-3 text-xs">{LEVELS[item.proficiency]}</span></li>)}
                </ul>
              </div>
            )}
            <dl className="text-ink-3 space-y-0.5 text-sm">
              {labels.map((label) => <div key={label}><dt className="inline font-medium">{TRUST[label].name}: </dt><dd className="inline">{TRUST[label].meaning}</dd></div>)}
            </dl>
          </div>
        </Section>
      )}
      {data.reputation && (
        <Section title={`Reputation: ${Math.round(data.reputation.score)} of 100`} note="Calculated from activity on SkillSwap. Nobody can edit it.">
          <div className="grid gap-x-10 gap-y-5 md:grid-cols-2">
            {data.reputation.components.map((part) => (
              <div key={part.key}>
                <Meter label={part.label} value={part.points} max={part.max_points} text={`${Math.round(part.points)} of ${part.max_points}`} />
                <p className="text-ink-3 mt-1 text-sm">{part.explanation}</p>
              </div>
            ))}
          </div>
        </Section>
      )}
      {data.reviews.length > 0 && <Section title="Feedback from collaborators"><ReviewList reviews={data.reviews} /></Section>}
      {!!data.session_count && (
        <Section title={plural(data.session_count, 'completed session')} note="Both people confirmed that each session took place.">
          <ul className="space-y-1.5">
            {data.sessions.map((session) => <li key={session.id}>{session.taught ? 'Taught' : 'Learned'} {session.skill} <span className="text-ink-3 text-sm">{formatDate(session.completed_at)}</span></li>)}
          </ul>
        </Section>
      )}
      {data.achievements.length > 0 && (
        <Section title="Achievements">
          <ul className="space-y-4">
            {data.achievements.map((item) => (
              <li key={item.id}>
                <p className="flex flex-wrap items-center gap-2.5">
                  <span className="font-semibold">{safeUrl(item.proof_url) ? <ExternalLink href={item.proof_url}>{item.title}</ExternalLink> : item.title}</span>
                  {item.status === 'VERIFIED' ? <Badge tone="good">Verified by SkillSwap</Badge> : <TrustBadge label="SELF_REPORTED" />}
                </p>
                <p className="text-ink-2 text-sm">{item.issuer}, {formatDate(item.achieved_on)}</p>
              </li>
            ))}
          </ul>
        </Section>
      )}
      {data.repositories.length > 0 && (
        <Section title="Repositories" note="Added by the student. SkillSwap has not checked who owns them.">
          <ul className="grid gap-x-10 gap-y-5 md:grid-cols-2">
            {data.repositories.map((repo) => (
              <li key={repo.id}>{safeUrl(repo.url) ? <ExternalLink href={repo.url} className="font-semibold">{repo.name}</ExternalLink> : repo.name}{repo.description && <p className="text-ink-2 text-sm">{repo.description}</p>}</li>
            ))}
          </ul>
        </Section>
      )}
    </article>
  )
}
