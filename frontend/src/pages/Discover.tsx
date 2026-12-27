import { useCallback, useState } from 'react'
import { ButtonLink } from '@/components/button'
import { Empty, QueryView } from '@/components/feedback'
import { PageHeader, Pagination } from '@/components/layout'
import { CardGrid, StudentCard } from '@/components/student-card'
import { FilterSelect, STUDENT_FILTERS, StudentFilters, studentParams } from '@/components/student-filters'
import { plural } from '@/lib/format'
import { useFilters } from '@/lib/hooks'
import { useGet } from '@/lib/query'
import type { Page, SectionKey, Sections, StudentCard as Student } from '@/lib/types'

const groups: [SectionKey, string, string][] = [
  ['recommended', 'Recommended for you', 'Your strongest matches overall.'],
  ['partners', 'Learning partners', 'You can teach each other something.'],
  ['experts', 'Skill experts', 'Advanced or expert in at least one skill.'],
  ['teammates', 'Potential teammates', 'They want to build, and bring skills you do not have.'],
  ['recently_active', 'Recently active', 'On SkillSwap in the last few days.'],
]

export default function Discover() {
  const [filters, setFilters] = useFilters([...STUDENT_FILTERS, 'sort', 'all'])
  const isSearching = !!(filters.q || filters.skill || filters.level || filters.college || filters.department || filters.all)
  const change = useCallback((changes: Partial<typeof filters>) => setFilters(changes), [setFilters])
  return (
    <>
      <PageHeader
        title="Discover students"
        actions={isSearching ? <ButtonLink to="/discover" look="secondary">Back to suggestions</ButtonLink> : <ButtonLink to="/discover?all=1" look="secondary">See everyone</ButtonLink>}
      >
        Find someone to learn from, teach or build with.
      </PageHeader>
      <StudentFilters values={filters} onChange={change} />
      {isSearching ? <Results filters={filters} onChange={change} /> : <Suggestions />}
    </>
  )
}

function Results({ filters, onChange }: { filters: ReturnType<typeof useFilters<(typeof STUDENT_FILTERS)[number] | 'sort' | 'all'>>[0]; onChange: (changes: Partial<typeof filters>) => void }) {
  const query = useGet<Page<Student>>('/students/', { ...studentParams(filters), sort: filters.sort })
  return (
    <QueryView query={query} empty={<Empty title="No student fits these filters">Remove one filter, or lower the level.</Empty>}>
      {(page) => (
        <>
          <div className="mb-4 flex items-center justify-between gap-4">
            <p className="text-ink-2">{plural(page.count, 'student')}</p>
            <div className="w-44">
              <FilterSelect
                label="Highest reputation" value={filters.sort} onChange={(sort) => onChange({ sort })}
                options={[['active', 'Recently active'], ['name', 'Name']]}
              />
            </div>
          </div>
          <CardGrid>{page.results.map((student) => <StudentCard key={student.id} student={student} />)}</CardGrid>
          <Pagination page={page} onChange={(number) => onChange({ page: number })} />
        </>
      )}
    </QueryView>
  )
}

function Suggestions() {
  const query = useGet<Sections>('/students/sections/')
  const [current, setCurrent] = useState<SectionKey | null>(null)
  return (
    <QueryView
      query={query} isEmpty={(sections) => Object.values(sections).every((list) => !list.length)}
      empty={<Empty title="You are one of the first students here">Invite classmates to join. New profiles appear on this page right away.</Empty>}
    >
      {(sections) => {
        const available = groups.filter(([key]) => sections[key].length)
        const [key, , text] = available.find(([k]) => k === current) ?? available[0]
        return (
          <>
            <div role="group" aria-label="Groups of students" className="mb-3 flex flex-wrap gap-2">
              {available.map(([value, name]) => (
                <button
                  key={value} type="button" aria-pressed={value === key} onClick={() => setCurrent(value)}
                  className={`rounded-lg px-3 py-1.5 text-[15px] font-medium ${value === key ? 'bg-brand-soft text-brand-ink' : 'text-ink-2 hover:bg-raised hover:text-ink'}`}
                >
                  {name}
                </button>
              ))}
            </div>
            <p className="text-ink-2 mb-5">{text}</p>
            <CardGrid>{sections[key].map((student) => <StudentCard key={student.id} student={student} showReasons={key === 'recommended' || key === 'partners'} />)}</CardGrid>
          </>
        )
      }}
    </QueryView>
  )
}
