import { DirectoryTable } from '@/components/directory-table'
import { Input, Select, Textarea, Toggle } from '@/components/form'
import { PageHeader, Tabs } from '@/components/layout'
import { plural } from '@/lib/format'
import { useFilters } from '@/lib/hooks'
import { useGet } from '@/lib/query'
import type { Institution, Named } from '@/lib/types'

interface AdminInstitution extends Institution { website: string; is_active: boolean; domains: string[]; student_count: number }
interface AdminSkill extends Named { category: string; category_id: string; is_active: boolean; student_count: number; question_count: number }

export default function Directory() {
  const [filters, setFilters] = useFilters(['tab', 'q'])
  const tab = filters.tab === 'skills' ? 'skills' : 'colleges'
  return (
    <>
      <PageHeader title="Directory">The colleges and skills that students choose from.</PageHeader>
      <Tabs label="Directory" value={tab} onChange={(value) => setFilters({ tab: value === 'skills' ? 'skills' : '', q: '' })} tabs={[{ value: 'colleges', label: 'Colleges' }, { value: 'skills', label: 'Skills' }]} />
      {tab === 'colleges' ? <Colleges /> : <Skills />}
    </>
  )
}

function Colleges() {
  return (
    <DirectoryTable<AdminInstitution, { name: string; short_name: string; city: string; state: string; website: string; domains: string; is_active: boolean }>
      key="colleges" path="/admin/institutions/" noun="college" isWide nameOf={(c) => c.name}
      detailOf={(c) => [`${c.city}, ${c.state}`, c.domains.join(', ') || 'no email domain', plural(c.student_count, 'student'), !c.is_active && 'hidden'].filter(Boolean).join(' · ')}
      blank={{ name: '', short_name: '', city: '', state: '', website: '', domains: '', is_active: true }}
      valuesOf={({ name, short_name, city, state, website, domains, is_active }) => ({ name, short_name, city, state, website, domains: domains.join('\n'), is_active })}
      toBody={(v) => ({ ...v, domains: v.domains.toLowerCase().split(/[\s,]+/).filter(Boolean) })}
      fields={(v, set, errors) => (
        <>
          <Input label="Name" maxLength={200} value={v.name} error={errors.name} onChange={(e) => set({ name: e.target.value })} />
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-3">
            <Input label="Short name" optional maxLength={40} value={v.short_name} error={errors.short_name} onChange={(e) => set({ short_name: e.target.value })} />
            <Input label="City" maxLength={80} value={v.city} error={errors.city} onChange={(e) => set({ city: e.target.value })} />
            <Input label="State" maxLength={80} value={v.state} error={errors.state} onChange={(e) => set({ state: e.target.value })} />
          </div>
          <Input label="Website" optional placeholder="https://" value={v.website} error={errors.website} onChange={(e) => set({ website: e.target.value })} />
          <Textarea label="Student email domains" optional rows={3} hint="One on each line, such as vit.ac.in. Anyone with an address at these domains is verified without a review, so add only domains the college controls." value={v.domains} error={errors.domains} onChange={(e) => set({ domains: e.target.value })} />
          <Toggle label="Students can choose it" checked={v.is_active} onChange={(is_active) => set({ is_active })} />
        </>
      )}
    />
  )
}

function Skills() {
  const categories = useGet<Named[]>('/skill-categories/').data ?? []
  return (
    <DirectoryTable<AdminSkill, { name: string; category_id: string; is_active: boolean }>
      key="skills" path="/admin/skills/" noun="skill" nameOf={(s) => s.name}
      detailOf={(s) => [s.category, plural(s.student_count, 'student'), s.question_count ? plural(s.question_count, 'assessment question') : 'no assessment', !s.is_active && 'hidden'].filter(Boolean).join(' · ')}
      blank={{ name: '', category_id: '', is_active: true }} valuesOf={({ name, category_id, is_active }) => ({ name, category_id, is_active })} toBody={(v) => v}
      fields={(v, set, errors) => (
        <>
          <Input label="Name" maxLength={80} value={v.name} error={errors.name} onChange={(e) => set({ name: e.target.value })} />
          <Select label="Category" placeholder="Choose one" value={v.category_id} error={errors.category_id && 'Choose a category.'} options={categories.map((c) => [c.id, c.name] as const)} onChange={(e) => set({ category_id: e.target.value })} />
          <Toggle label="Students can choose it" checked={v.is_active} onChange={(is_active) => set({ is_active })} />
        </>
      )}
    />
  )
}
