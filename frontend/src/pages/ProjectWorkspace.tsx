import { Check, Pencil, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link, Navigate, useNavigate, useParams } from 'react-router'
import { Button, ButtonLink, IconButton } from '@/components/button'
import { Badge, ExternalLink, Meter, PersonLine } from '@/components/data'
import { Empty, ErrorState, Loading, QueryView } from '@/components/feedback'
import { FormError, Input, Select, Textarea } from '@/components/form'
import { PageHeader, Tabs } from '@/components/layout'
import { ConfirmButton, Modal, ModalActions } from '@/components/overlay'
import { SkillPicker } from '@/components/pickers'
import { StatusBadge } from '@/components/project-card'
import { JoinDialog } from '@/components/project-shared'
import { PendingReviews } from '@/components/reviews'
import { PlainSkills } from '@/components/skill'
import { CardGrid, StudentCard } from '@/components/student-card'
import { useInvitationAction } from '@/lib/actions'
import { del, patch, post } from '@/lib/api'
import { useCurrentUser } from '@/lib/auth'
import { formatDate, safeUrl, timeAgo } from '@/lib/format'
import { useFilters } from '@/lib/hooks'
import { useAction, useGet } from '@/lib/query'
import type { Contribution, Invitation, Milestone, MilestoneStatus, Named, Person, ProjectDetail, ProjectMember, ProjectStatus, StudentCard as Student } from '@/lib/types'

const COLUMNS: [MilestoneStatus, string][] = [['TODO', 'To do'], ['IN_PROGRESS', 'In progress'], ['DONE', 'Done']]

export default function ProjectWorkspace() {
  const { id } = useParams()
  const { data: project, error, refetch } = useGet<ProjectDetail>(`/projects/${id}/`)
  const [filters, setFilters] = useFilters(['tab'])
  if (error) return <ErrorState error={error} retry={() => void refetch()} />
  if (!project) return <Loading />
  if (!project.is_member) return <Navigate to={`/projects/${id}`} replace />
  const tab = (['work', 'team'] as const).find((t) => t === filters.tab) ?? 'milestones'
  const isOpen = !project.is_hidden && (project.status === 'RECRUITING' || project.status === 'IN_PROGRESS')
  return (
    <>
      <PageHeader documentTitle={project.title} title={<Link to={`/projects/${id}`} className="hover:underline">{project.title}</Link>} actions={<LeadActions project={project} />}>
        <span className="flex flex-wrap items-center gap-x-4 gap-y-1.5">
          <StatusBadge status={project.status} />
          {project.deadline && <span>Due {formatDate(project.deadline)}</span>}
          {safeUrl(project.repository_url) && <ExternalLink href={project.repository_url}>Code repository</ExternalLink>}
          {safeUrl(project.demo_url) && <ExternalLink href={project.demo_url}>Live demo</ExternalLink>}
        </span>
      </PageHeader>
      {project.is_hidden && <div className="mb-6"><FormError>A moderator has hidden this project. Only the team can see it, and it cannot be changed.</FormError></div>}
      {project.status === 'COMPLETED' && <PendingReviews projectId={project.id} />}
      <Tabs
        label="Workspace" value={tab} onChange={(value) => setFilters({ tab: value === 'milestones' ? '' : value })}
        tabs={[{ value: 'milestones', label: 'Milestones' }, { value: 'work', label: 'Contributions' }, { value: 'team', label: 'Team' }]}
      />
      {tab === 'milestones' && <Milestones project={project} isOpen={isOpen} />}
      {tab === 'work' && <Contributions project={project} canAdd={isOpen || (project.status === 'COMPLETED' && !project.is_hidden)} />}
      {tab === 'team' && <Team project={project} isOpen={isOpen} />}
    </>
  )
}

function LeadActions({ project }: { project: ProjectDetail }) {
  const navigate = useNavigate()
  const change = useAction((status: ProjectStatus) => post(`/projects/${project.id}/status/`, { status }), {
    refresh: ['/projects/', '/reputation/', '/reviews/', '/portfolios/', '/matches/'], success: 'Project updated',
  })
  const remove = useAction(() => del(`/projects/${project.id}/`), {
    success: 'Project deleted',
    onDone: () => void navigate('/projects?tab=mine', { replace: true }),
  })
  if (!project.is_lead || project.is_hidden) return null
  const { status } = project
  return (
    <>
      {status === 'RECRUITING' && <Button look="secondary" disabled={change.isPending} onClick={() => change.mutate('IN_PROGRESS')}>Start building</Button>}
      {status === 'IN_PROGRESS' && <Button look="secondary" disabled={change.isPending} onClick={() => change.mutate('RECRUITING')}>Look for teammates</Button>}
      {status === 'ARCHIVED' && <Button disabled={change.isPending} onClick={() => change.mutate('IN_PROGRESS')}>Reopen</Button>}
      {(status === 'RECRUITING' || status === 'IN_PROGRESS') && (
        <ConfirmButton
          title="Complete this project?" confirmLabel="Complete project" onConfirm={() => change.mutate('COMPLETED')}
          body="It moves to everyone's portfolio, and the team can leave feedback. A completed project cannot be reopened."
          trigger={(open) => <Button disabled={change.isPending || !project.milestones_done} title={project.milestones_done ? undefined : 'Finish at least one milestone first'} onClick={open}>Complete</Button>}
        />
      )}
      {status !== 'ARCHIVED' && <ButtonLink look="quiet" to={`/projects/${project.id}/edit`} icon={<Pencil className="size-4" aria-hidden />}>Edit</ButtonLink>}
      {(status === 'RECRUITING' || status === 'IN_PROGRESS') && (
        <ConfirmButton
          title="Archive this project?" confirmLabel="Archive" onConfirm={() => change.mutate('ARCHIVED')}
          body="Only the team can open an archived project. You can reopen it later."
          trigger={(open) => <Button look="quiet" disabled={change.isPending} onClick={open}>Archive</Button>}
        />
      )}
      {status === 'ARCHIVED' && (
        <ConfirmButton
          title="Delete this project?" confirmLabel="Delete project" onConfirm={() => remove.mutate()}
          body="Its milestones and contributions are deleted too. This cannot be undone."
          trigger={(open) => <Button look="quiet" busy={remove.isPending} onClick={open}>Delete</Button>}
        />
      )}
    </>
  )
}

// --- Milestones --------------------------------------------------------------
function Milestones({ project, isOpen }: { project: ProjectDetail; isOpen: boolean }) {
  const path = `/projects/${project.id}/milestones/`
  const query = useGet<Milestone[]>(path)
  const [dialog, setDialog] = useState<{ item?: Milestone } | null>(null)
  const refresh = ['/projects/']
  const move = useAction(({ id, status }: { id: string; status: MilestoneStatus }) => patch(`${path}${id}/`, { status }), { refresh })
  const remove = useAction((id: string) => del(`${path}${id}/`), { refresh, success: 'Milestone deleted' })
  const add = isOpen && <Button icon={<Plus className="size-4" aria-hidden />} onClick={() => setDialog({})}>Add milestone</Button>
  return (
    <>
      <QueryView query={query} empty={<Empty title="Split the work into milestones" action={add}>A milestone is a result the whole team can see, such as “First version is online”.</Empty>}>
        {(items) => (
          <>
            <div className="mb-5 flex flex-wrap items-end justify-between gap-4">
              <div className="w-64 max-w-full">
                <Meter label="Done" value={items.filter((i) => i.status === 'DONE').length} max={items.length} text={`${items.filter((i) => i.status === 'DONE').length} of ${items.length}`} />
              </div>
              {add}
            </div>
            <div className="grid grid-cols-1 items-start gap-5 md:grid-cols-3">
              {COLUMNS.map(([status, name]) => {
                const column = items.filter((item) => item.status === status)
                return (
                  <section key={status} aria-label={name}>
                    <h2 className="text-ink-2 mb-3 text-[15px]">{name} <span className="text-ink-3 font-normal">{column.length}</span></h2>
                    <ul className="space-y-3">
                      {column.map((item) => (
                        <li key={item.id} className="border-line bg-surface rounded-xl border p-4">
                          <h3 className="text-[15px]">{item.title}</h3>
                          {item.description && <p className="text-ink-2 mt-1 text-sm break-words">{item.description}</p>}
                          <p className="text-ink-3 mt-2 text-sm">
                            {[item.assignee?.full_name ?? 'Nobody assigned', item.status !== 'DONE' && item.due_date && `due ${formatDate(item.due_date)}`].filter(Boolean).join(', ')}
                          </p>
                          {isOpen && (
                            <div className="mt-3 flex items-center gap-1">
                              <select
                                aria-label={`Status of ${item.title}`} value={status} disabled={move.isPending}
                                onChange={(e) => move.mutate({ id: item.id, status: e.target.value as MilestoneStatus })}
                                className="border-line-strong/60 bg-bg mr-auto h-8 rounded-lg border px-2 text-sm"
                              >
                                {COLUMNS.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
                              </select>
                              <IconButton label={`Edit ${item.title}`} onClick={() => setDialog({ item })}><Pencil className="size-4" aria-hidden /></IconButton>
                              {project.is_lead && (
                                <ConfirmButton
                                  title="Delete this milestone?" body={item.title} confirmLabel="Delete" onConfirm={() => remove.mutate(item.id)}
                                  trigger={(open) => <IconButton label={`Delete ${item.title}`} onClick={open}><Trash2 className="size-4" aria-hidden /></IconButton>}
                                />
                              )}
                            </div>
                          )}
                        </li>
                      ))}
                      {!column.length && <li className="border-line text-ink-3 rounded-xl border border-dashed p-4 text-sm">Nothing here</li>}
                    </ul>
                  </section>
                )
              })}
            </div>
          </>
        )}
      </QueryView>
      {dialog && <MilestoneDialog path={path} item={dialog.item} team={project.members.map((m) => m.user)} onClose={() => setDialog(null)} />}
    </>
  )
}

function MilestoneDialog({ path, item, team, onClose }: { path: string; item?: Milestone; team: Person[]; onClose: () => void }) {
  const [title, setTitle] = useState(item?.title ?? '')
  const [description, setDescription] = useState(item?.description ?? '')
  const [assignee, setAssignee] = useState(item?.assignee?.id ?? '')
  const [due, setDue] = useState(item?.due_date ?? '')
  const save = useAction(
    () => {
      const body = { title, description, assignee_id: assignee || null, due_date: due || null }
      return item ? patch(`${path}${item.id}/`, body) : post(path, body)
    },
    { refresh: ['/projects/'], onDone: onClose, quiet: true },
  )
  const errors = save.error?.fields ?? {}
  return (
    <Modal title={item ? 'Edit milestone' : 'Add milestone'} onClose={onClose}>
      <form
        noValidate className="space-y-5"
        onSubmit={(event) => {
          event.preventDefault()
          save.mutate()
        }}
      >
        {!Object.keys(errors).length && <FormError>{save.error?.message}</FormError>}
        <Input label="Title" maxLength={160} value={title} error={errors.title} onChange={(e) => setTitle(e.target.value)} />
        <Textarea label="Details" optional rows={3} maxLength={1000} value={description} error={errors.description} onChange={(e) => setDescription(e.target.value)} />
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <Select label="Who does it" placeholder="Nobody yet" value={assignee} error={errors.assignee_id} onChange={(e) => setAssignee(e.target.value)} options={team.map((p) => [p.id, p.full_name] as const)} />
          <Input label="Due date" optional type="date" value={due} error={errors.due_date} onChange={(e) => setDue(e.target.value)} />
        </div>
        <ModalActions>
          <Button look="secondary" onClick={onClose}>Cancel</Button>
          <Button type="submit" busy={save.isPending}>Save</Button>
        </ModalActions>
      </form>
    </Modal>
  )
}

// --- Contributions -----------------------------------------------------------
function Contributions({ project, canAdd }: { project: ProjectDetail; canAdd: boolean }) {
  const me = useCurrentUser()
  const path = `/projects/${project.id}/contributions/`
  const query = useGet<Contribution[]>(path)
  const [isAdding, setAdding] = useState(false)
  const refresh = ['/projects/', '/reputation/', '/portfolios/', '/profile/skills/']
  const confirm = useAction((id: string) => post(`${path}${id}/confirm/`), { refresh, success: 'Confirmed. It now counts for your teammate.' })
  const remove = useAction((id: string) => del(`${path}${id}/`), { refresh, success: 'Entry deleted' })
  const add = canAdd && <Button icon={<Plus className="size-4" aria-hidden />} onClick={() => setAdding(true)}>Log my work</Button>
  return (
    <>
      <QueryView query={query} empty={<Empty title="No work logged yet" action={add}>Log what you did. When a teammate confirms it, it becomes proof for your portfolio.</Empty>}>
        {(items) => (
          <>
            <div className="mb-5 flex flex-wrap items-center justify-between gap-4">
              <p className="text-ink-2 max-w-xl">Confirm work you saw your teammates do. Confirmed work appears in their portfolio.</p>
              {add}
            </div>
            <ul className="divide-line border-line bg-surface divide-y rounded-xl border">
              {items.map((item) => (
                <li key={item.id} className="flex flex-wrap items-start gap-x-6 gap-y-3 p-5">
                  <div className="min-w-0 flex-1 basis-72 space-y-2">
                    <h3 className="text-base">{item.title}</h3>
                    <p className="text-ink-3 text-sm">{item.author.full_name}, {timeAgo(item.created_at).toLowerCase()}</p>
                    {item.description && <p className="text-ink-2 break-words">{item.description}</p>}
                    {item.skills.length > 0 && <PlainSkills skills={item.skills} />}
                    {safeUrl(item.url) && <ExternalLink href={item.url} className="text-sm">View the work</ExternalLink>}
                  </div>
                  <div className="flex items-center gap-2">
                    {item.confirmed_at ? (
                      <Badge tone="good"><Check className="size-3.5" aria-hidden />Confirmed{item.confirmed_by && ` by ${item.confirmed_by.full_name}`}</Badge>
                    ) : item.author.id === me.id ? (
                      <>
                        <Badge tone="warn">Waiting for a teammate</Badge>
                        <IconButton label={`Delete ${item.title}`} disabled={remove.isPending} onClick={() => remove.mutate(item.id)}><Trash2 className="size-4" aria-hidden /></IconButton>
                      </>
                    ) : (
                      <Button size="sm" disabled={confirm.isPending} onClick={() => confirm.mutate(item.id)}>Confirm this work</Button>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </>
        )}
      </QueryView>
      {isAdding && <ContributionDialog path={path} suggestions={project.required_skills.map((s) => s.skill)} onClose={() => setAdding(false)} />}
    </>
  )
}

function ContributionDialog({ path, suggestions, onClose }: { path: string; suggestions: Named[]; onClose: () => void }) {
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [url, setUrl] = useState('')
  const [skills, setSkills] = useState<Named[]>([])
  const save = useAction(() => post(path, { title, description, url, skill_ids: skills.map((s) => s.id) }), {
    refresh: ['/projects/'], onDone: onClose, quiet: true, success: 'Logged. A teammate can now confirm it.',
  })
  const errors = save.error?.fields ?? {}
  const toggle = (skill: Named) => setSkills(skills.some((s) => s.id === skill.id) ? skills.filter((s) => s.id !== skill.id) : [...skills, skill])
  const options = [...suggestions, ...skills.filter((s) => !suggestions.some((o) => o.id === s.id))]
  return (
    <Modal title="Log your work" onClose={onClose}>
      <form
        noValidate className="space-y-5"
        onSubmit={(event) => {
          event.preventDefault()
          save.mutate()
        }}
      >
        {!Object.keys(errors).length && <FormError>{save.error?.message}</FormError>}
        <Input label="What did you do?" maxLength={160} placeholder="Built the login page and its tests" value={title} error={errors.title} onChange={(e) => setTitle(e.target.value)} />
        <Textarea label="Details" optional rows={3} maxLength={1000} value={description} error={errors.description} onChange={(e) => setDescription(e.target.value)} />
        <Input label="Link to the work" optional placeholder="https://" value={url} error={errors.url} onChange={(e) => setUrl(e.target.value)} />
        <fieldset>
          <legend className="mb-2 text-sm font-medium">Skills you used</legend>
          <div className="mb-3 flex flex-wrap gap-2">
            {options.map((skill) => {
              const isOn = skills.some((s) => s.id === skill.id)
              return (
                <button
                  key={skill.id} type="button" aria-pressed={isOn} onClick={() => toggle(skill)}
                  className={`rounded-lg border px-3 py-1.5 text-sm ${isOn ? 'border-brand-ink bg-brand-soft text-brand-ink font-medium' : 'border-line-strong/60 text-ink-2 hover:bg-raised'}`}
                >
                  {skill.name}
                </button>
              )
            })}
          </div>
          <SkillPicker hideLabel label="Another skill" placeholder="Add another skill" value={null} exclude={options.map((s) => s.id)} onChange={(skill) => skill && setSkills([...skills, skill])} />
        </fieldset>
        <ModalActions>
          <Button look="secondary" onClick={onClose}>Cancel</Button>
          <Button type="submit" busy={save.isPending}>Log work</Button>
        </ModalActions>
      </form>
    </Modal>
  )
}

// --- Team --------------------------------------------------------------------
function Team({ project, isOpen }: { project: ProjectDetail; isOpen: boolean }) {
  const me = useCurrentUser()
  const navigate = useNavigate()
  const path = `/projects/${project.id}/`
  const refresh = ['/projects/', '/matches/', '/connections/']
  const update = useAction(({ id, ...body }: { id: string; role?: string; make_lead?: boolean }) => patch(`${path}members/${id}/`, body), { refresh, success: 'Team updated' })
  const remove = useAction((id: string) => del(`${path}members/${id}/`), { refresh, success: 'Member removed' })
  const leave = useAction(() => post(`${path}leave/`), { success: `You left ${project.title}`, refresh: ['/projects/'], onDone: () => void navigate('/projects?tab=mine', { replace: true }) })
  const [editing, setEditing] = useState<ProjectMember | null>(null)
  const canManage = project.is_lead && isOpen
  return (
    <div className="space-y-10">
      <ul className="divide-line border-line bg-surface divide-y rounded-xl border">
        {project.members.map((member) => (
          <li key={member.id} className="flex flex-wrap items-center justify-between gap-3 p-4">
            <PersonLine person={member.user} detail={member.role} />
            <div className="flex flex-wrap items-center gap-1">
              {member.is_lead && <Badge tone="brand">Lead</Badge>}
              {canManage && <Button look="quiet" size="sm" onClick={() => setEditing(member)}>Change role</Button>}
              {canManage && !member.is_lead && (
                <>
                  <ConfirmButton
                    title={`Make ${member.user.full_name} the lead?`} confirmLabel="Make lead" onConfirm={() => update.mutate({ id: member.id, make_lead: true })}
                    body="Only the lead can invite people, change the project and complete it. You stay on the team."
                    trigger={(open) => <Button look="quiet" size="sm" onClick={open}>Make lead</Button>}
                  />
                  <ConfirmButton
                    title={`Remove ${member.user.full_name}?`} confirmLabel="Remove" onConfirm={() => remove.mutate(member.id)}
                    body="They lose access to this workspace. Their logged work stays."
                    trigger={(open) => <Button look="quiet" size="sm" onClick={open}>Remove</Button>}
                  />
                </>
              )}
              {isOpen && member.user.id === me.id && !member.is_lead && (
                <ConfirmButton
                  title="Leave this project?" confirmLabel="Leave" onConfirm={() => leave.mutate()} body="The lead has to invite you again if you want to return."
                  trigger={(open) => <Button look="quiet" size="sm" onClick={open}>Leave project</Button>}
                />
              )}
            </div>
          </li>
        ))}
      </ul>
      {canManage && <Recruiting project={project} />}
      {editing && <RoleDialog member={editing} onClose={() => setEditing(null)} onSave={(role) => update.mutate({ id: editing.id, role })} />}
    </div>
  )
}

function RoleDialog({ member, onClose, onSave }: { member: ProjectMember; onClose: () => void; onSave: (role: string) => void }) {
  const [role, setRole] = useState(member.role)
  return (
    <Modal title={`Role of ${member.user.full_name}`} onClose={onClose}>
      <form
        onSubmit={(event) => {
          event.preventDefault()
          onSave(role)
          onClose()
        }}
      >
        <Input label="Role" maxLength={80} value={role} onChange={(e) => setRole(e.target.value)} />
        <ModalActions>
          <Button look="secondary" onClick={onClose}>Cancel</Button>
          <Button type="submit" disabled={!role.trim()}>Save role</Button>
        </ModalActions>
      </form>
    </Modal>
  )
}

/** For the lead: who is waiting, and who would fit. */
function Recruiting({ project }: { project: ProjectDetail }) {
  const isFull = project.member_count >= project.team_size
  const waiting = useGet<Invitation[]>(`/projects/${project.id}/invitations/`)
  const suggestions = useGet<Student[]>(`/projects/${project.id}/suggestions/`, undefined, { enabled: !isFull })
  const connections = useGet<Person[]>('/connections/', undefined, { enabled: !isFull }).data ?? []
  const [invitee, setInvitee] = useState<Person | null>(null)
  const accept = useInvitationAction('accept')
  const reject = useInvitationAction('reject')
  const cancel = useInvitationAction('cancel')
  const isBusy = accept.isPending || reject.isPending || cancel.isPending
  const taken = new Set([...project.members.map((m) => m.user.id), ...(waiting.data ?? []).map((i) => i.user.id)])
  const known = connections.filter((person) => !taken.has(person.id))
  return (
    <>
      {!!waiting.data?.length && (
        <section>
          <h2 className="mb-3 text-lg">Waiting for a reply</h2>
          <ul className="divide-line border-line bg-surface divide-y rounded-xl border">
            {waiting.data.map((item) => (
              <li key={item.id} className="flex flex-wrap items-center justify-between gap-3 p-4">
                <div>
                  <PersonLine person={item.user} detail={[item.kind === 'INVITE' ? 'Invited by you' : 'Wants to join', item.role].filter(Boolean).join(' as ')} />
                  {item.message && <p className="text-ink-2 mt-2 text-sm">{item.message}</p>}
                </div>
                <div className="flex gap-2">
                  {item.kind === 'INVITE' ? (
                    <Button look="secondary" size="sm" disabled={isBusy} onClick={() => cancel.mutate(item.id)}>Cancel invitation</Button>
                  ) : (
                    <>
                      <Button size="sm" disabled={isBusy} onClick={() => accept.mutate(item.id)}>Accept</Button>
                      <Button look="secondary" size="sm" disabled={isBusy} onClick={() => reject.mutate(item.id)}>Decline</Button>
                    </>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}
      {isFull ? (
        <p className="text-ink-2">Your team is full. Raise the team size to invite more people.</p>
      ) : (
        <section>
          <div className="mb-4 flex flex-wrap items-end justify-between gap-4">
            <div>
              <h2 className="text-lg">People who fit</h2>
              <p className="text-ink-2">They offer a skill that your team is still missing.</p>
            </div>
            {known.length > 0 && (
              <div className="w-60">
                <Select label="Invite someone you know" placeholder="Choose a connection" value="" onChange={(e) => setInvitee(known.find((p) => p.id === e.target.value) ?? null)} options={known.map((p) => [p.id, p.full_name] as const)} />
              </div>
            )}
          </div>
          <QueryView query={suggestions} empty={<Empty title="Your team covers every skill you listed">You can still invite someone you know.</Empty>}>
            {(students) => (
              <CardGrid>
                {students.map((student) => (
                  <StudentCard
                    key={student.id} student={student} showReasons
                    action={taken.has(student.user.id) ? <span className="text-ink-3 text-sm">Already invited</span> : <Button size="sm" onClick={() => setInvitee(student.user)}>Invite</Button>}
                  />
                ))}
              </CardGrid>
            )}
          </QueryView>
        </section>
      )}
      {invitee && <JoinDialog projectId={project.id} title={project.title} invitee={invitee} onClose={() => setInvitee(null)} />}
    </>
  )
}
