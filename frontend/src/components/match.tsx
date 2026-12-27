import { ArrowLeftRight } from 'lucide-react'
import type { MatchScore } from '@/lib/types'
import { Badge, Meter } from './data'

export function ScoreRing({ score, size = 52 }: { score: number; size?: number }) {
  const radius = 21
  const length = 2 * Math.PI * radius
  return (
    <div className="relative shrink-0" style={{ width: size, height: size }}>
      <svg viewBox="0 0 48 48" className="size-full -rotate-90" aria-hidden>
        <circle cx="24" cy="24" r={radius} fill="none" strokeWidth="4" className="stroke-raised" />
        <circle
          cx="24" cy="24" r={radius} fill="none" strokeWidth="4" strokeLinecap="round" className="stroke-brand-ink"
          strokeDasharray={`${(length * score) / 100} ${length}`}
        />
      </svg>
      <span className="absolute inset-0 flex items-center justify-center text-sm font-semibold tabular-nums">
        <span className="sr-only">Match score </span>
        {Math.round(score)}
      </span>
    </div>
  )
}

export function MatchReasons({ match, limit = 3 }: { match: MatchScore; limit?: number }) {
  return (
    <ul className="text-ink-2 space-y-1 text-sm">
      {match.is_reciprocal && (
        <li>
          <Badge tone="brand">
            <ArrowLeftRight className="size-3.5" aria-hidden />
            You can teach each other
          </Badge>
        </li>
      )}
      {match.reasons.slice(0, limit).map((reason) => (
        <li key={reason.text}>{reason.text}</li>
      ))}
    </ul>
  )
}

const parts = [
  ['skill', 'Skills', '40%'], ['goal', 'Goals and interests', '25%'], ['availability', 'Availability', '20%'],
  ['preference', 'How you work', '15%'],
] as const

export function MatchBreakdown({ match }: { match: MatchScore }) {
  return (
    <div className="space-y-4">
      {parts.map(([key, label, weight]) => (
        <div key={key}>
          <Meter label={`${label} (${weight} of the score)`} value={match[key]} />
          {match.reasons.filter((r) => r.component === key).map((r) => (
            <p key={r.text} className="text-ink-2 mt-1 text-sm">
              {r.text}
            </p>
          ))}
        </div>
      ))}
    </div>
  )
}
