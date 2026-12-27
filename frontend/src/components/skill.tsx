import { ClipboardCheck, FolderCheck, UserCheck } from 'lucide-react'
import { LEVELS, TRUST } from '@/lib/format'
import type { Named, StudentSkill, TrustLabel } from '@/lib/types'

const looks: Record<TrustLabel, { icon: typeof UserCheck | null; style: string }> = {
  EVIDENCE_BACKED: { icon: FolderCheck, style: 'bg-good-soft text-good' },
  ASSESSMENT_VERIFIED: { icon: ClipboardCheck, style: 'bg-brand-soft text-brand-ink' },
  PEER_ENDORSED: { icon: UserCheck, style: 'bg-info-soft text-info' },
  // Dashed and grey on purpose: an unchecked claim must never look like a verified one.
  SELF_REPORTED: { icon: null, style: 'border border-dashed border-line-strong text-ink-2' },
}

export function TrustBadge({ label }: { label: TrustLabel }) {
  const { icon: Icon, style } = looks[label]
  return (
    <span title={TRUST[label].meaning} className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium whitespace-nowrap ${style}`}>
      {Icon && <Icon className="size-3.5" aria-hidden />}
      {TRUST[label].name}
    </span>
  )
}

/** A compact skill with its level and the icons of the proof behind it. */
export function SkillTag({ item }: { item: StudentSkill }) {
  const proofs = item.labels.filter((label) => label !== 'SELF_REPORTED')
  const isClaim = item.kind === 'OFFERED' && !proofs.length
  return (
    <span
      title={item.kind === 'OFFERED' ? item.labels.map((label) => TRUST[label].name).join(', ') : `Wants to reach ${LEVELS[item.proficiency].toLowerCase()}`}
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-sm ${isClaim ? 'border-line-strong/70 border-dashed' : 'border-line bg-raised'}`}
    >
      {item.skill.name}
      <span className="text-ink-3 text-xs">{LEVELS[item.proficiency]}</span>
      {proofs.map((label) => {
        const Icon = looks[label].icon!
        return (
          <span key={label} className={looks[label].style.split(' ')[1]}>
            <Icon className="size-3.5" aria-hidden />
            <span className="sr-only">{TRUST[label].name}</span>
          </span>
        )
      })}
    </span>
  )
}

export function SkillTags({ items, limit = 4 }: { items: StudentSkill[]; limit?: number }) {
  if (!items.length) return <span className="text-ink-3 text-sm">None yet</span>
  return (
    <div className="flex flex-wrap gap-1.5">
      {items.slice(0, limit).map((item) => (
        <SkillTag key={item.id} item={item} />
      ))}
      {items.length > limit && <span className="text-ink-3 px-1 py-0.5 text-sm">+{items.length - limit} more</span>}
    </div>
  )
}

export function PlainSkills({ skills }: { skills: Named[] }) {
  return (
    <div className="flex flex-wrap gap-1.5">
      {skills.map((skill) => (
        <span key={skill.id} className="border-line bg-raised rounded-md border px-2 py-0.5 text-sm">
          {skill.name}
        </span>
      ))}
    </div>
  )
}
