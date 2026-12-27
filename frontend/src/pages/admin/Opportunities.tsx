import { X } from 'lucide-react'
import { DirectoryTable } from '@/components/directory-table'
import { Input, optionsOf, Select, Textarea, Toggle } from '@/components/form'
import { IconButton } from '@/components/button'
import { PageHeader, Tabs } from '@/components/layout'
import { SkillPicker } from '@/components/pickers'
import { dayKey, formatDate, OPPORTUNITY_KINDS } from '@/lib/format'
import { useFilters } from '@/lib/hooks'
import { useGet } from '@/lib/query'
import type { Mode, Named, Opportunity, Page } from '@/lib/types'

type Company = Opportunity['company']
const MODES: [Mode, string][] = [['ONLINE', 'Remote'], ['IN_PERSON', 'On site'], ['FLEXIBLE', 'Hybrid']]

export default function Opportunities() {
  const [filters, setFilters] = useFilters(['tab', 'q'])
  const tab = filters.tab === 'companies' ? 'companies' : 'listings'
  return (
    <>
      <PageHeader title="Opportunities">Published listings appear in the matches of students with the right skills.</PageHeader>
      <Tabs label="Opportunities" value={tab} onChange={(value) => setFilters({ tab: value === 'companies' ? 'companies' : '', q: '' })} tabs={[{ value: 'listings', label: 'Listings' }, { value: 'companies', label: 'Companies' }]} />
      {tab === 'listings' ? <Listings /> : <Companies />}
    </>
  )
}

interface Values { company_id: string; title: string; description: string; kind: string; mode: string; location: string; skills: Named[]; apply_url: string; closes_on: string; is_published: boolean }

function Listings() {
  const companies = useGet<Page<Company>>('/admin/companies/', { page_size: 100 }).data?.results ?? []
  return (
    <DirectoryTable<Opportunity, Values>
      key="listings" path="/admin/opportunities/" noun="listing" isWide nameOf={(o) => o.title}
      detailOf={(o) => [o.company.name, OPPORTUNITY_KINDS[o.kind], `closes ${formatDate(o.closes_on)}`, !o.is_published ? 'draft' : o.closes_on < dayKey(new Date()) && 'closed'].filter(Boolean).join(' · ')}
      blank={{ company_id: '', title: '', description: '', kind: 'INTERNSHIP', mode: 'ONLINE', location: '', skills: [], apply_url: '', closes_on: '', is_published: false }}
      valuesOf={({ company, title, description, kind, mode, location, skills, apply_url, closes_on, is_published }) => ({ company_id: company.id, title, description, kind, mode, location, skills, apply_url, closes_on, is_published })}
      toBody={({ skills, ...rest }) => ({ ...rest, skill_ids: skills.map((s) => s.id) })}
      fields={(v, set, errors) => (
        <>
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
            <Select label="Company" placeholder={companies.length ? 'Choose one' : 'Add a company first'} value={v.company_id} error={errors.company_id && 'Choose a company.'} options={companies.map((c) => [c.id, c.name] as const)} onChange={(e) => set({ company_id: e.target.value })} />
            <Select label="Kind" value={v.kind} options={optionsOf(OPPORTUNITY_KINDS)} onChange={(e) => set({ kind: e.target.value })} />
          </div>
          <Input label="Title" maxLength={160} value={v.title} error={errors.title} onChange={(e) => set({ title: e.target.value })} />
          <Textarea label="Description" rows={5} maxLength={5000} value={v.description} error={errors.description} onChange={(e) => set({ description: e.target.value })} />
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-3">
            <Select label="Where" value={v.mode} options={MODES} onChange={(e) => set({ mode: e.target.value })} />
            <Input label="Location" optional maxLength={120} value={v.location} error={errors.location} onChange={(e) => set({ location: e.target.value })} />
            <Input label="Closes on" type="date" value={v.closes_on} error={errors.closes_on && 'Choose a date.'} onChange={(e) => set({ closes_on: e.target.value })} />
          </div>
          <div className="space-y-2.5">
            <SkillPicker label="Skills it needs" value={null} error={errors.skill_ids && 'Add at least one skill.'} exclude={v.skills.map((s) => s.id)} onChange={(skill) => skill && set({ skills: [...v.skills, skill] })} />
            {v.skills.length > 0 && <ul className="flex flex-wrap gap-2">{v.skills.map((s) => <li key={s.id} className="border-line bg-raised flex items-center rounded-lg border pl-3 text-sm">{s.name}<IconButton label={`Remove ${s.name}`} className="size-8" onClick={() => set({ skills: v.skills.filter((o) => o.id !== s.id) })}><X className="size-3.5" aria-hidden /></IconButton></li>)}</ul>}
          </div>
          <Input label="Application link" placeholder="https://" value={v.apply_url} error={errors.apply_url} onChange={(e) => set({ apply_url: e.target.value })} />
          <Toggle label="Published" checked={v.is_published} onChange={(is_published) => set({ is_published })} />
        </>
      )}
    />
  )
}

function Companies() {
  return (
    <DirectoryTable<Company, { name: string; website: string; description: string }>
      key="companies" path="/admin/companies/" noun="company" nameOf={(c) => c.name} detailOf={(c) => c.website || 'No website'}
      blank={{ name: '', website: '', description: '' }} valuesOf={({ name, website, description }) => ({ name, website, description })} toBody={(v) => v}
      fields={(v, set, errors) => (
        <>
          <Input label="Name" maxLength={160} value={v.name} error={errors.name} onChange={(e) => set({ name: e.target.value })} />
          <Input label="Website" optional placeholder="https://" value={v.website} error={errors.website} onChange={(e) => set({ website: e.target.value })} />
          <Textarea label="Description" optional rows={3} maxLength={1000} value={v.description} error={errors.description} onChange={(e) => set({ description: e.target.value })} />
        </>
      )}
    />
  )
}
