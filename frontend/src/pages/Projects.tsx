import { Plus } from 'lucide-react'
import { useCallback } from 'react'
import { ButtonLink } from '@/components/button'
import { Empty, QueryView } from '@/components/feedback'
import { optionsOf } from '@/components/form'
import { PageHeader, Pagination, Tabs } from '@/components/layout'
import { SkillPicker } from '@/components/pickers'
import { ProjectCard } from '@/components/project-card'
import { CardGrid } from '@/components/student-card'
import { FilterSelect, SearchBox } from '@/components/student-filters'
import { CATEGORIES, PROJECT_STATUSES } from '@/lib/format'
import { useFilters } from '@/lib/hooks'
import { useGet } from '@/lib/query'
import type { Page, ProjectCard as Project } from '@/lib/types'

export default function Projects() {
  const [filters, setFilters] = useFilters(['tab', 'q', 'skill', 'skill_name', 'category', 'status', 'page'])
  const isMine = filters.tab === 'mine'
  const { q, skill, category, status, page } = filters
  const query = useGet<Page<Project>>('/projects/', { q, skill, category, status, page, mine: isMine ? 'true' : '' })
  const search = useCallback((text: string) => setFilters({ q: text }), [setFilters])
  const isFiltered = !!(q || skill || category || status)
  const start = <ButtonLink to="/projects/new" icon={<Plus className="size-4" aria-hidden />}>Start a project</ButtonLink>
  return (
    <>
      <PageHeader title="Projects" actions={start}>Join a team that needs your skills, or start your own.</PageHeader>
      <Tabs
        label="Projects" value={isMine ? 'mine' : 'all'} onChange={(tab) => setFilters({ tab: tab === 'mine' ? 'mine' : '' })}
        tabs={[{ value: 'all', label: 'Find a project' }, { value: 'mine', label: 'My projects' }]}
      />
      <div className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <SearchBox label="Search projects" value={q} onChange={search} />
        <SkillPicker
          hideLabel label="Needs skill" placeholder="Needs skill" value={skill ? { id: skill, name: filters.skill_name || 'Chosen skill' } : null}
          onChange={(value) => setFilters({ skill: value?.id ?? '', skill_name: value?.name ?? '' })}
        />
        <FilterSelect label="Any category" value={category} onChange={(value) => setFilters({ category: value })} options={optionsOf(CATEGORIES)} />
        <FilterSelect
          label="Any status" value={status} onChange={(value) => setFilters({ status: value })}
          options={optionsOf(PROJECT_STATUSES).filter(([key]) => isMine || key !== 'ARCHIVED')}
        />
      </div>
      <QueryView
        query={query}
        empty={
          isFiltered ? (
            <Empty title="No project fits these filters">Remove one filter and look again.</Empty>
          ) : isMine ? (
            <Empty title="You are not in a project yet" action={start}>Finished projects are the strongest part of a portfolio.</Empty>
          ) : (
            <Empty title="No projects yet" action={start}>Yours can be the first one.</Empty>
          )
        }
      >
        {(data) => (
          <>
            <CardGrid>
              {data.results.map((project) => (
                <ProjectCard key={project.id} project={project} to={isMine ? `/projects/${project.id}/workspace` : undefined} />
              ))}
            </CardGrid>
            <Pagination page={data} onChange={(number) => setFilters({ page: number })} />
          </>
        )}
      </QueryView>
    </>
  )
}
