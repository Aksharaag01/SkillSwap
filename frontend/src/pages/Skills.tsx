import { QueryView } from '@/components/feedback'
import { PageHeader } from '@/components/layout'
import { SkillList } from '@/components/skill-editor'
import { TrustBadge } from '@/components/skill'
import { TRUST } from '@/lib/format'
import { useGet } from '@/lib/query'
import type { MySkill, TrustLabel } from '@/lib/types'

export default function Skills() {
  const skills = useGet<MySkill[]>('/profile/skills/')
  return (
    <>
      <PageHeader title="My skills">Your matches change as soon as you edit these lists.</PageHeader>
      <div className="grid grid-cols-1 items-start gap-8 lg:grid-cols-[minmax(0,1fr)_18rem]">
        <QueryView query={skills}>
          {(items) => (
            <div className="space-y-9">
              <SkillList allowAssessments kind="OFFERED" items={items.filter((i) => i.kind === 'OFFERED')} />
              <SkillList kind="WANTED" items={items.filter((i) => i.kind === 'WANTED')} />
            </div>
          )}
        </QueryView>
        <aside>
          <h2 className="mb-4 text-lg">What the labels mean</h2>
          <dl className="space-y-4">
            {(Object.keys(TRUST) as TrustLabel[]).map((label) => (
              <div key={label}>
                <dt><TrustBadge label={label} /></dt>
                <dd className="text-ink-2 mt-1.5 text-sm">{TRUST[label].meaning}</dd>
              </div>
            ))}
          </dl>
        </aside>
      </div>
    </>
  )
}
