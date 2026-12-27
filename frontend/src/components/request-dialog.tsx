import { useState } from 'react'
import { post } from '@/lib/api'
import { useAction, useGet } from '@/lib/query'
import type { CollaborationRequest, MySkill, StudentCard } from '@/lib/types'
import { Button } from './button'
import { ChoiceChips, FormError, Select, Textarea } from './form'
import { Modal, ModalActions } from './overlay'

type Kind = CollaborationRequest['kind']

export function RequestDialog({ student, onClose }: { student: StudentCard; onClose: () => void }) {
  const mySkills = useGet<MySkill[]>('/profile/skills/').data ?? []
  const wanted = new Set(mySkills.filter((s) => s.kind === 'WANTED').map((s) => s.skill.id))
  const theyWant = new Set(student.skills_wanted.map((s) => s.skill.id))
  // Put the skills that fit best first.
  const theirs = student.skills_offered.toSorted((a, b) => Number(wanted.has(b.skill.id)) - Number(wanted.has(a.skill.id)))
  const mine = mySkills.filter((s) => s.kind === 'OFFERED').toSorted((a, b) => Number(theyWant.has(b.skill.id)) - Number(theyWant.has(a.skill.id)))

  const kinds: [Kind, string][] = [
    ...(theirs.length && mine.length ? [['SWAP', 'Swap skills'] as [Kind, string]] : []),
    ...(theirs.length ? [['LEARN', 'Learn from them'] as [Kind, string]] : []),
    ['TEAM_UP', 'Team up'],
  ]
  const [chosenKind, setKind] = useState<Kind | null>(null)
  const kind = chosenKind ?? kinds[0][0]
  const [skill, setSkill] = useState('')
  const [offered, setOffered] = useState('')
  const [message, setMessage] = useState('')
  const send = useAction(
    () =>
      post('/requests/', {
        recipient_id: student.user.id, kind, message,
        skill_id: kind === 'TEAM_UP' ? null : skill || theirs[0].skill.id,
        offered_skill_id: kind === 'SWAP' ? offered || mine[0].skill.id : null,
      }),
    { refresh: ['/requests/', '/students/', '/matches/'], success: `Request sent to ${student.user.full_name}`, onDone: onClose, quiet: true },
  )
  return (
    <Modal title={`Send a request to ${student.user.full_name}`} onClose={onClose}>
      <form
        className="space-y-5"
        onSubmit={(event) => {
          event.preventDefault()
          send.mutate()
        }}
      >
        <FormError>{send.error?.message}</FormError>
        <ChoiceChips single label="What would you like to do?" options={kinds} value={[kind]} onChange={([value]) => setKind(value)} />
        {kind !== 'TEAM_UP' && (
          <Select label="You learn" value={skill || theirs[0]?.skill.id} onChange={(e) => setSkill(e.target.value)} options={theirs.map((s) => [s.skill.id, s.skill.name] as const)} />
        )}
        {kind === 'SWAP' && (
          <Select label="You teach" value={offered || mine[0]?.skill.id} onChange={(e) => setOffered(e.target.value)} options={mine.map((s) => [s.skill.id, s.skill.name] as const)} />
        )}
        <Textarea
          label="Message" optional maxLength={500} value={message} onChange={(e) => setMessage(e.target.value)}
          placeholder="Say what you want to do and why you thought of them."
        />
        <ModalActions>
          <Button look="secondary" onClick={onClose}>Cancel</Button>
          <Button type="submit" busy={send.isPending}>Send request</Button>
        </ModalActions>
      </form>
    </Modal>
  )
}
