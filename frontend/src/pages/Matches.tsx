import { useCallback, useState } from 'react'
import { Button, ButtonLink } from '@/components/button'
import { Empty, QueryView } from '@/components/feedback'
import { PageHeader, Pagination, Tabs } from '@/components/layout'
import { MatchBreakdown } from '@/components/match'
import { OpportunityCard } from '@/components/opportunity-card'
import { Modal } from '@/components/overlay'
import { ProjectCard } from '@/components/project-card'
import { CardGrid, StudentCard } from '@/components/student-card'
import { STUDENT_FILTERS, StudentFilters, studentParams } from '@/components/student-filters'
import { useFilters } from '@/lib/hooks'
import { useGet } from '@/lib/query'
import type { OpportunityMatch, Page, StudentCard as Student } from '@/lib/types'

export default function Matches() {
  const [filters, setFilters] = useFilters([...STUDENT_FILTERS, 'tab', 'reciprocal'])
  const change = useCallback((changes: Partial<typeof filters>) => setFilters(changes), [setFilters])
  const tab = filters.tab === 'opportunities' ? 'opportunities' : 'people'
  return (
    <>
      <PageHeader title="Your matches">
        Each score is 40% skills, 25% goals, 20% shared free time and 15% how you like to work.
      </PageHeader>
      <Tabs
        label="Kind of match" value={tab} onChange={(value) => setFilters({ tab: value === 'people' ? '' : value })}
        tabs={[{ value: 'people', label: 'People to learn with' }, { value: 'opportunities', label: 'Projects and opportunities' }]}
      />
      {tab === 'people' ? (
        <>
          <StudentFilters values={filters} onChange={change} />
          <label className="mb-5 flex w-fit cursor-pointer items-center gap-2.5">
            <input type="checkbox" className="accent-brand size-4" checked={filters.reciprocal === 'true'} onChange={(e) => change({ reciprocal: e.target.checked ? 'true' : '' })} />
            Only people I can teach something too
          </label>
          <People params={{ ...studentParams(filters), reciprocal: filters.reciprocal }} onPage={(page) => change({ page })} />
        </>
      ) : (
        <Opportunities page={filters.page} onPage={(page) => change({ page })} />
      )}
    </>
  )
}

function People({ params, onPage }: { params: Record<string, string>; onPage: (page: string) => void }) {
  const query = useGet<Page<Student>>('/matches/learning/', params)
  const [open, setOpen] = useState<Student | null>(null)
  return (
    <>
      <QueryView
        query={query}
        empty={
          <Empty title="No matches yet" action={<ButtonLink to="/skills">Edit my skills</ButtonLink>}>
            Add more skills you want to learn, or remove a filter. New students join every week.
          </Empty>
        }
      >
        {(page) => (
          <>
            <CardGrid>
              {page.results.map((student) => (
                <StudentCard
                  key={student.id} student={student} showReasons
                  action={
                    <>
                      <ButtonLink to={`/students/${student.handle}`} look="secondary" size="sm">View profile</ButtonLink>
                      <Button look="quiet" size="sm" onClick={() => setOpen(student)}>Why this score</Button>
                    </>
                  }
                />
              ))}
            </CardGrid>
            <Pagination page={page} onChange={onPage} />
          </>
        )}
      </QueryView>
      {open?.match && (
        <Modal title={`${Math.round(open.match.total)} out of 100 with ${open.user.full_name}`} onClose={() => setOpen(null)}>
          <MatchBreakdown match={open.match} />
        </Modal>
      )}
    </>
  )
}

function Opportunities({ page, onPage }: { page: string; onPage: (page: string) => void }) {
  const query = useGet<Page<OpportunityMatch>>('/matches/opportunities/', { page })
  return (
    <QueryView
      query={query}
      empty={
        <Empty title="Nothing needs your skills right now" action={<ButtonLink to="/projects" look="secondary">Browse all projects</ButtonLink>}>
          We compare open projects and opportunities with the skills you can teach.
        </Empty>
      }
    >
      {(data) => (
        <>
          <CardGrid>
            {data.results.map(({ match, project, opportunity }) =>
              project ? (
                <ProjectCard key={project.id} project={project} match={match} />
              ) : (
                <OpportunityCard key={opportunity!.id} item={opportunity!} match={match} />
              ),
            )}
          </CardGrid>
          <Pagination page={data} onChange={onPage} />
        </>
      )}
    </QueryView>
  )
}
