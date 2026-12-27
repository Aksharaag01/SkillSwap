import { ClipboardCheck, Pencil, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { del, patch, post } from '@/lib/api'
import { LEVELS } from '@/lib/format'
import { applyErrors } from '@/lib/forms'
import { useAction } from '@/lib/query'
import type { MySkill, Named, SkillKind } from '@/lib/types'
import { Button, ButtonLink, IconButton } from './button'
import { ExternalLink } from './data'
import { Empty } from './feedback'
import { FormError, Input, optionsOf, Select, Textarea } from './form'
import { Modal, ModalActions } from './overlay'
import { SkillPicker } from './pickers'
import { TrustBadge } from './skill'

const STALE = ['/profile/', '/matches/', '/students/', '/portfolios/']

interface Values {
  proficiency: string
  description: string
  evidence_url: string
}

function SkillDialog({ kind, item, taken, onClose }: { kind: SkillKind; item?: MySkill; taken: string[]; onClose: () => void }) {
  const [skill, setSkill] = useState<Named | null>(item?.skill ?? null)
  const [skillError, setSkillError] = useState('')
  const [problem, setProblem] = useState('')
  const { register, handleSubmit, setError, formState } = useForm<Values>({
    defaultValues: { proficiency: String(item?.proficiency ?? 2), description: item?.description ?? '', evidence_url: item?.evidence_url ?? '' },
  })
  const offered = kind === 'OFFERED'
  const save = useAction(
    (values: Values) => {
      const body = { ...values, proficiency: Number(values.proficiency) }
      return item ? patch(`/profile/skills/${item.id}/`, body) : post('/profile/skills/', { ...body, kind, skill_id: skill!.id })
    },
    { refresh: STALE, onDone: onClose, quiet: true },
  )
  return (
    <Modal title={item ? `Edit ${item.skill.name}` : offered ? 'Add a skill you can teach' : 'Add a skill you want to learn'} onClose={onClose}>
      <form
        noValidate
        className="space-y-5"
        onSubmit={handleSubmit((values) => {
          if (!skill) return setSkillError('Choose a skill from the list.')
          setProblem('')
          save.mutate(values, {
            onError: (error) => {
              if (error.fields.skill_id) setSkillError(error.fields.skill_id)
              else setProblem(applyErrors(error, setError, ['proficiency', 'description', 'evidence_url']))
            },
          })
        })}
      >
        <FormError>{problem}</FormError>
        {!item && (
          <SkillPicker
            label="Skill" value={skill} error={skillError} exclude={taken}
            onChange={(value) => {
              setSkill(value)
              setSkillError('')
            }}
          />
        )}
        <Select label={offered ? 'Your level' : 'The level you want to reach'} options={optionsOf(LEVELS)} {...register('proficiency')} />
        <Textarea
          label={offered ? 'Your experience' : 'What you want to be able to do'} optional maxLength={400} rows={3}
          error={formState.errors.description?.message} {...register('description')}
        />
        {offered && (
          <Input
            label="Link to work that shows it" optional placeholder="https://" error={formState.errors.evidence_url?.message}
            hint="People can open it. It does not change your label by itself." {...register('evidence_url')}
          />
        )}
        <ModalActions>
          <Button look="secondary" onClick={onClose}>Cancel</Button>
          <Button type="submit" busy={save.isPending}>{item ? 'Save changes' : 'Add skill'}</Button>
        </ModalActions>
      </form>
    </Modal>
  )
}

export function SkillList({ kind, items, allowAssessments }: { kind: SkillKind; items: MySkill[]; allowAssessments?: boolean }) {
  const [dialog, setDialog] = useState<{ item?: MySkill } | null>(null)
  const remove = useAction((item: MySkill) => del(`/profile/skills/${item.id}/`), {
    refresh: STALE, success: (_, item) => `${item.skill.name} removed`,
  })
  const offered = kind === 'OFFERED'
  return (
    <section>
      <div className="mb-3 flex items-center justify-between gap-4">
        <h2 className="text-lg">{offered ? 'Skills you can teach' : 'Skills you want to learn'}</h2>
        <Button look="secondary" size="sm" icon={<Plus className="size-4" aria-hidden />} onClick={() => setDialog({})}>
          Add<span className="sr-only"> a skill you {offered ? 'can teach' : 'want to learn'}</span>
        </Button>
      </div>
      {items.length ? (
        <ul className="divide-line border-line bg-surface divide-y rounded-xl border">
          {items.map((item) => (
            <li key={item.id} className="flex items-start gap-3 p-4">
              <div className="min-w-0 flex-1">
                <p className="flex flex-wrap items-center gap-x-2.5 gap-y-1">
                  <span className="font-semibold">{item.skill.name}</span>
                  <span className="text-ink-3 text-sm">{LEVELS[item.proficiency]}</span>
                  {item.labels.map((label) => <TrustBadge key={label} label={label} />)}
                </p>
                {item.description && <p className="text-ink-2 mt-1 text-sm">{item.description}</p>}
                {item.evidence_url && <ExternalLink href={item.evidence_url} className="mt-1 text-sm">View linked work</ExternalLink>}
                {allowAssessments && item.can_assess && (
                  <ButtonLink to={`/assessments/${item.skill.id}`} look="secondary" size="sm" className="mt-3" icon={<ClipboardCheck className="size-4" aria-hidden />}>
                    Take the assessment
                  </ButtonLink>
                )}
              </div>
              <IconButton label={`Edit ${item.skill.name}`} onClick={() => setDialog({ item })}><Pencil className="size-4" aria-hidden /></IconButton>
              <IconButton label={`Remove ${item.skill.name}`} disabled={remove.isPending} onClick={() => remove.mutate(item)}><Trash2 className="size-4" aria-hidden /></IconButton>
            </li>
          ))}
        </ul>
      ) : (
        <Empty title={offered ? 'What do people ask you for help with?' : 'What would you like to learn next?'}>
          {offered ? 'It does not need to be technical. Public speaking and video editing count too.' : 'We look for students who can teach it.'}
        </Empty>
      )}
      {dialog && <SkillDialog kind={kind} item={dialog.item} taken={items.map((i) => i.skill.id)} onClose={() => setDialog(null)} />}
    </section>
  )
}
