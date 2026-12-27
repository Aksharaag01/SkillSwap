import { X } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Navigate, useNavigate, useParams } from 'react-router'
import { Button, IconButton } from '@/components/button'
import { ErrorState, Loading } from '@/components/feedback'
import { FormError, Input, optionsOf, Select, Textarea } from '@/components/form'
import { Card, PageHeader } from '@/components/layout'
import { SkillPicker } from '@/components/pickers'
import { patch, post } from '@/lib/api'
import { CATEGORIES, dayKey, LEVELS } from '@/lib/format'
import { applyErrors } from '@/lib/forms'
import { useAction, useGet } from '@/lib/query'
import type { Level, Named, ProjectCard, ProjectDetail } from '@/lib/types'

interface Values {
  title: string
  description: string
  category: string
  team_size: string
  deadline: string
  repository_url: string
  demo_url: string
}
const fields = ['title', 'description', 'category', 'team_size', 'deadline', 'repository_url', 'demo_url'] as const

/** Start a project at /projects/new, or edit one at /projects/:id/edit. */
export default function ProjectForm() {
  const { id } = useParams()
  const { data, error, refetch } = useGet<ProjectDetail>(`/projects/${id}/`, undefined, { enabled: !!id })
  if (!id) return <Form />
  if (error) return <ErrorState error={error} retry={() => void refetch()} />
  if (!data) return <Loading />
  return data.is_lead ? <Form project={data} /> : <Navigate to={`/projects/${id}`} replace />
}

function Form({ project }: { project?: ProjectDetail }) {
  const navigate = useNavigate()
  const [problem, setProblem] = useState('')
  const [skillError, setSkillError] = useState('')
  const [skills, setSkills] = useState<{ skill: Named; level: Level }[]>(
    project?.required_skills.map((item) => ({ skill: item.skill, level: item.min_proficiency })) ?? [],
  )
  // A completed project is evidence, so only its links can still change.
  const isLocked = project?.status === 'COMPLETED' || project?.status === 'ARCHIVED'
  const { register, handleSubmit, setError, formState: { errors } } = useForm<Values>({
    defaultValues: {
      title: project?.title ?? '', description: project?.description ?? '', category: project?.category ?? '',
      team_size: String(project?.team_size ?? 4), deadline: project?.deadline ?? '',
      repository_url: project?.repository_url ?? '', demo_url: project?.demo_url ?? '',
    },
  })
  const save = useAction(
    (values: Values) => {
      if (isLocked) return patch<ProjectCard>(`/projects/${project!.id}/`, { repository_url: values.repository_url, demo_url: values.demo_url })
      const body = {
        ...values, team_size: Number(values.team_size), deadline: values.deadline || null,
        skills: skills.map(({ skill, level }) => ({ skill_id: skill.id, min_proficiency: level })),
      }
      return project ? patch<ProjectCard>(`/projects/${project.id}/`, body) : post<ProjectCard>('/projects/', body)
    },
    {
      refresh: ['/projects/', '/matches/'], quiet: true, success: project ? 'Project saved' : 'Project created',
      onDone: (saved) => void navigate(`/projects/${saved.id}/workspace`),
    },
  )
  return (
    <>
      <PageHeader title={project ? 'Edit project' : 'Start a project'}>
        {isLocked ? 'This project is closed. You can still update its links.' : !project && 'Say what you want to build and who you need. We suggest students who fit.'}
      </PageHeader>
      <Card className="max-w-2xl">
        <form
          noValidate className="space-y-5"
          onSubmit={handleSubmit((values) => {
            setProblem('')
            if (!isLocked && !skills.length) return setSkillError('Add at least one skill the project needs.')
            save.mutate(values, {
              onError: (failure) => {
                if (failure.fields.skills) setSkillError(failure.fields.skills)
                else setProblem(applyErrors(failure, setError, fields))
              },
            })
          })}
        >
          <FormError>{problem}</FormError>
          {!isLocked && (
            <>
              <Input label="Title" maxLength={140} placeholder="Bus tracker for our campus" error={errors.title?.message} {...register('title', { required: 'Give the project a title.' })} />
              <Textarea
                label="Description" rows={6} maxLength={5000} placeholder="What will you build? Who is it for? What is done already?"
                error={errors.description?.message} {...register('description', { required: 'Describe the project.' })}
              />
              <div className="grid grid-cols-1 gap-5 sm:grid-cols-3">
                <Select label="Category" placeholder="Choose one" options={optionsOf(CATEGORIES)} error={errors.category?.message} {...register('category', { required: 'Choose a category.' })} />
                <Input label="Team size, with you" type="number" min={2} max={20} error={errors.team_size?.message} {...register('team_size')} />
                <Input label="Deadline" optional type="date" min={dayKey(new Date())} error={errors.deadline?.message} {...register('deadline')} />
              </div>
              <div className="space-y-3">
                <SkillPicker
                  label="Skills the team needs" value={null} exclude={skills.map((s) => s.skill.id)} error={skillError}
                  onChange={(skill) => {
                    if (skill) setSkills([...skills, { skill, level: 2 }])
                    setSkillError('')
                  }}
                />
                {skills.length > 0 && (
                  <ul className="divide-line border-line divide-y rounded-lg border">
                    {skills.map(({ skill, level }) => (
                      <li key={skill.id} className="flex items-center gap-3 py-1.5 pr-2 pl-4">
                        <span className="min-w-0 flex-1 truncate font-medium">{skill.name}</span>
                        <select
                          aria-label={`Lowest level for ${skill.name}`} value={level} className="border-line-strong/60 bg-bg h-8 rounded-lg border px-2 text-sm"
                          onChange={(e) => setSkills(skills.map((s) => (s.skill.id === skill.id ? { ...s, level: Number(e.target.value) as Level } : s)))}
                        >
                          {optionsOf(LEVELS).map(([value, name]) => <option key={value} value={value}>{name}</option>)}
                        </select>
                        <IconButton label={`Remove ${skill.name}`} onClick={() => setSkills(skills.filter((s) => s.skill.id !== skill.id))}><X className="size-4" aria-hidden /></IconButton>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </>
          )}
          <Input label="Code repository" optional placeholder="https://github.com/team/project" error={errors.repository_url?.message} {...register('repository_url')} />
          <Input label="Live demo" optional placeholder="https://" error={errors.demo_url?.message} {...register('demo_url')} />
          <div className="flex gap-2">
            <Button type="submit" busy={save.isPending}>{project ? 'Save changes' : 'Create project'}</Button>
            <Button look="quiet" onClick={() => void navigate(-1)}>Cancel</Button>
          </div>
        </form>
      </Card>
    </>
  )
}
