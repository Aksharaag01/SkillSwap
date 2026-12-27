import { BadgeCheck } from 'lucide-react'
import type { ReactNode } from 'react'
import { Link } from 'react-router'
import type { Person } from '@/lib/types'

type Tone = 'plain' | 'brand' | 'good' | 'warn' | 'bad' | 'info'
const tones: Record<Tone, string> = {
  plain: 'bg-raised text-ink-2', brand: 'bg-brand-soft text-brand-ink', good: 'bg-good-soft text-good',
  warn: 'bg-warn-soft text-warn', bad: 'bg-bad-soft text-bad', info: 'bg-info-soft text-info',
}

export function Badge({ tone = 'plain', children }: { tone?: Tone; children: ReactNode }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium whitespace-nowrap ${tones[tone]}`}>
      {children}
    </span>
  )
}

const avatarColors = ['#4b47c4', '#2a6f97', '#7a4a9e', '#29735c', '#8a4f38', '#94456b']
const avatarSizes = { sm: 'size-8 text-xs', md: 'size-10 text-sm', lg: 'size-14 text-lg', xl: 'size-24 text-3xl' }

export function Avatar({ person, size = 'md' }: { person: Pick<Person, 'full_name' | 'avatar'>; size?: keyof typeof avatarSizes }) {
  const box = `${avatarSizes[size]} shrink-0 rounded-full`
  // The name is always written next to the picture, so the picture itself is decoration.
  if (person.avatar) return <img src={person.avatar} alt="" className={`${box} object-cover`} />
  const words = person.full_name.trim().split(/\s+/)
  const initials = (words[0]?.[0] ?? '') + (words.length > 1 ? words.at(-1)![0] : '')
  const hash = [...person.full_name].reduce((sum, letter) => sum + letter.charCodeAt(0), 0)
  return (
    <span
      aria-hidden
      className={`${box} inline-flex items-center justify-center font-semibold text-white uppercase`}
      style={{ background: avatarColors[hash % avatarColors.length] }}
    >
      {initials}
    </span>
  )
}

export function PersonLine({
  person, detail, size = 'md', verified,
}: {
  person: Person
  detail?: ReactNode
  size?: 'sm' | 'md' | 'lg'
  verified?: boolean
}) {
  const place = [person.college, person.department].filter(Boolean).join(' · ')
  return (
    <div className="flex min-w-0 items-center gap-3">
      <Avatar person={person} size={size} />
      <div className="min-w-0">
        <p className="flex items-center gap-1.5 font-semibold">
          {person.handle ? (
            <Link to={`/students/${person.handle}`} className="truncate hover:underline">
              {person.full_name}
            </Link>
          ) : (
            <span className="truncate">{person.full_name}</span>
          )}
          {verified && <CollegeVerified />}
        </p>
        {(detail ?? place) && <p className="text-ink-2 truncate text-sm">{detail ?? place}</p>}
      </div>
    </div>
  )
}

export function CollegeVerified() {
  return (
    <span title="College verified" className="text-info shrink-0">
      <BadgeCheck className="size-4" aria-hidden />
      <span className="sr-only">College verified</span>
    </span>
  )
}

/** A bar for one part of a score. */
export function Meter({ label, value, max = 100, text }: { label: string; value: number; max?: number; text?: string }) {
  const percent = Math.max(0, Math.min(100, (100 * value) / max))
  return (
    <div>
      <div className="mb-1 flex justify-between gap-3 text-sm">
        <span className="text-ink-2">{label}</span>
        <span className="font-medium tabular-nums">{text ?? Math.round(value)}</span>
      </div>
      <div
        role="meter" aria-label={label} aria-valuenow={value} aria-valuemin={0} aria-valuemax={max}
        className="bg-raised h-1.5 overflow-hidden rounded-full"
      >
        <div className="bg-brand-ink h-full rounded-full" style={{ width: `${percent}%` }} />
      </div>
    </div>
  )
}

export function ExternalLink({ href, children, className = '' }: { href: string; children: ReactNode; className?: string }) {
  return (
    <a href={href} target="_blank" rel="noreferrer noopener" className={`text-brand-ink inline-flex items-center gap-1.5 hover:underline ${className}`}>
      {children}
    </a>
  )
}
