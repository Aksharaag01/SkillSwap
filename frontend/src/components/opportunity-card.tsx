import { ArrowUpRight } from 'lucide-react'
import { formatDate, OPPORTUNITY_KINDS, safeUrl } from '@/lib/format'
import type { MatchScore, Mode, Opportunity } from '@/lib/types'
import { buttonClass } from './button'
import { Badge } from './data'
import { MatchReasons, ScoreRing } from './match'
import { PlainSkills } from './skill'

const MODES: Record<Mode, string> = { ONLINE: 'Remote', IN_PERSON: 'On site', FLEXIBLE: 'Hybrid' }

export function OpportunityCard({ item, match }: { item: Opportunity; match?: MatchScore }) {
  return (
    <article className="border-line bg-surface flex flex-col gap-3.5 rounded-xl border p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-[17px]">{item.title}</h3>
          <p className="text-ink-2 mt-0.5 text-sm">{item.company.name}</p>
        </div>
        {match ? <ScoreRing score={match.total} /> : <Badge tone="brand">{OPPORTUNITY_KINDS[item.kind]}</Badge>}
      </div>
      {match && <MatchReasons match={match} />}
      <p className="text-ink-2 line-clamp-4 flex-1 text-[15px]">{item.description}</p>
      <PlainSkills skills={item.skills} />
      <p className="text-ink-3 text-sm">
        {[match && OPPORTUNITY_KINDS[item.kind], MODES[item.mode], item.location, `Closes ${formatDate(item.closes_on)}`].filter(Boolean).join(' · ')}
      </p>
      <a href={safeUrl(item.apply_url)} target="_blank" rel="noreferrer noopener" className={buttonClass('secondary', 'sm', 'self-start')}>
        Apply on their site <ArrowUpRight className="size-4" aria-hidden />
      </a>
    </article>
  )
}
