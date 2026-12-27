import { Empty, QueryView } from '@/components/feedback'
import { PageHeader, Pagination, Tabs } from '@/components/layout'
import { OpportunityCard } from '@/components/opportunity-card'
import { CardGrid } from '@/components/student-card'
import { useFilters } from '@/lib/hooks'
import { useGet } from '@/lib/query'
import type { Opportunity, Page } from '@/lib/types'

export default function Opportunities() {
  const [filters, setFilters] = useFilters(['kind', 'page'])
  const query = useGet<Page<Opportunity>>('/opportunities/', filters)
  return (
    <>
      <PageHeader title="Opportunities">Internships, projects and challenges from companies. Applying is free.</PageHeader>
      <Tabs
        label="Kind" value={filters.kind} onChange={(kind) => setFilters({ kind })}
        tabs={[{ value: '', label: 'All' }, { value: 'INTERNSHIP', label: 'Internships' }, { value: 'PROJECT', label: 'Projects' }, { value: 'CHALLENGE', label: 'Challenges' }]}
      />
      <QueryView query={query} empty={<Empty title="Nothing is open here right now">Finish a project and collect feedback in the meantime. It makes your next application stronger.</Empty>}>
        {(page) => (
          <>
            <CardGrid>{page.results.map((item) => <OpportunityCard key={item.id} item={item} />)}</CardGrid>
            <Pagination page={page} onChange={(number) => setFilters({ page: number })} />
          </>
        )}
      </QueryView>
    </>
  )
}
