import { useState } from 'react'
import { post } from '@/lib/api'
import { dayKey, timeInputValue, toIso } from '@/lib/format'
import { useAction, useGet } from '@/lib/query'
import type { LearningSession, MySkill, Named, Person, StudentDetail } from '@/lib/types'
import { Button } from './button'
import { ChoiceChips, FormError, Input, Select, Textarea } from './form'
import { Modal, ModalActions } from './overlay'
import { SkillPicker } from './pickers'

const DURATIONS = [[30, '30 minutes'], [45, '45 minutes'], [60, '1 hour'], [90, '1 hour 30 minutes'], [120, '2 hours'], [180, '3 hours']] as const
const STALE = ['/sessions/', '/reviews/']

/** Day, start and length. Errors for either end of the session are shown on the start time. */
function useWhen(session?: LearningSession) {
  const [day, setDay] = useState(() => dayKey(session?.starts_at ?? new Date(Date.now() + 86_400_000)))
  const [time, setTime] = useState(session ? timeInputValue(session.starts_at) : '18:00')
  const [minutes, setMinutes] = useState(session ? Math.round((+new Date(session.ends_at) - +new Date(session.starts_at)) / 60_000) : 60)
  const options = DURATIONS.some(([value]) => value === minutes) ? DURATIONS : [[minutes, `${minutes} minutes`] as const, ...DURATIONS]
  const isValid = !!day && !!time
  const body = () => {
    const starts_at = toIso(day, time)
    return { starts_at, ends_at: new Date(+new Date(starts_at) + minutes * 60_000).toISOString() }
  }
  const inputs = (error?: string) => (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
      <Input label="Day" type="date" min={dayKey(new Date())} value={day} error={error} onChange={(e) => setDay(e.target.value)} />
      <Input label="Starts at (IST)" type="time" value={time} onChange={(e) => setTime(e.target.value)} />
      <Select label="Length" value={minutes} options={options} onChange={(e) => setMinutes(Number(e.target.value))} />
    </div>
  )
  return { body, inputs, isValid }
}

export function RescheduleDialog({ session, onClose }: { session: LearningSession; onClose: () => void }) {
  const when = useWhen(session)
  const save = useAction(() => post(`/sessions/${session.id}/reschedule/`, when.body()), {
    refresh: STALE, quiet: true, onDone: onClose, success: 'New time sent. The other person has to accept it.',
  })
  const fields = save.error?.fields ?? {}
  return (
    <Modal title="Suggest a new time" onClose={onClose}>
      <form
        className="space-y-5"
        onSubmit={(event) => {
          event.preventDefault()
          save.mutate()
        }}
      >
        {!Object.keys(fields).length && <FormError>{save.error?.message}</FormError>}
        {when.inputs(fields.starts_at ?? fields.ends_at)}
        <ModalActions>
          <Button look="secondary" onClick={onClose}>Cancel</Button>
          <Button type="submit" busy={save.isPending} disabled={!when.isValid}>Send new time</Button>
        </ModalActions>
      </form>
    </Modal>
  )
}

export function SessionDialog({ people, partner: fixed, onClose }: { people: Person[]; partner?: Person; onClose: () => void }) {
  const [partnerId, setPartnerId] = useState(fixed?.id ?? people[0]?.id ?? '')
  const partner = fixed ?? people.find((p) => p.id === partnerId)
  const profile = useGet<StudentDetail>(`/students/${partner?.handle}/`, undefined, { enabled: !!partner?.handle }).data
  const mine = useGet<MySkill[]>('/profile/skills/').data ?? []
  const [teaching, setTeaching] = useState<'ME' | 'THEM' | 'BOTH'>('THEM')
  const [chosen, setChosen] = useState<Named | null>(null)
  const [topic, setTopic] = useState('')
  const [agenda, setAgenda] = useState('')
  const [mode, setMode] = useState<'ONLINE' | 'IN_PERSON'>('ONLINE')
  const [place, setPlace] = useState('')
  const when = useWhen()

  const suggested = (teaching === 'ME' ? mine.filter((s) => s.kind === 'OFFERED') : (profile?.skills_offered ?? [])).slice(0, 6)
  const save = useAction(
    () =>
      post('/sessions/', {
        partner_id: partnerId, skill_id: chosen?.id, teaching, topic, agenda, mode, ...when.body(),
        meeting_url: mode === 'ONLINE' ? place : '', location: mode === 'IN_PERSON' ? place : '',
      }),
    { refresh: STALE, quiet: true, onDone: onClose, success: `Proposal sent to ${partner?.full_name}` },
  )
  const fields = save.error?.fields ?? {}
  return (
    <Modal wide title="Plan a session" onClose={onClose}>
      <form
        noValidate className="space-y-5"
        onSubmit={(event) => {
          event.preventDefault()
          save.mutate()
        }}
      >
        {!Object.keys(fields).length && <FormError>{save.error?.message}</FormError>}
        {!fixed && <Select label="With" value={partnerId} error={fields.partner_id} onChange={(e) => setPartnerId(e.target.value)} options={people.map((p) => [p.id, p.full_name] as const)} />}
        <ChoiceChips
          single label="Who teaches?" value={[teaching]}
          options={[['THEM', partner?.full_name ?? 'They do'], ['ME', 'I do'], ['BOTH', 'We practise together']]}
          onChange={([value]) => {
            setTeaching(value)
            setChosen(null)
          }}
        />
        <div className="space-y-2.5">
          <SkillPicker label="Skill" value={chosen} error={fields.skill_id && 'Choose a skill.'} onChange={setChosen} />
          {!chosen && suggested.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {suggested.map(({ skill }) => (
                <button key={skill.id} type="button" onClick={() => setChosen(skill)} className="border-line-strong/60 text-ink-2 hover:bg-raised hover:text-ink rounded-lg border px-2.5 py-1 text-sm">{skill.name}</button>
              ))}
            </div>
          )}
        </div>
        <Input label="Topic" maxLength={160} placeholder="Joins and subqueries" value={topic} error={fields.topic} onChange={(e) => setTopic(e.target.value)} />
        {when.inputs(fields.starts_at ?? fields.ends_at)}
        <ChoiceChips single label="Where?" value={[mode]} options={[['ONLINE', 'Online'], ['IN_PERSON', 'In person']]} onChange={([value]) => { setMode(value); setPlace('') }} />
        {mode === 'ONLINE' ? (
          <Input label="Meeting link" optional placeholder="https://meet.google.com/..." value={place} error={fields.meeting_url} onChange={(e) => setPlace(e.target.value)} />
        ) : (
          <Input label="Place" optional maxLength={160} placeholder="Library, first floor" value={place} error={fields.location} onChange={(e) => setPlace(e.target.value)} />
        )}
        <Textarea label="Agenda" optional rows={3} maxLength={1000} value={agenda} error={fields.agenda} onChange={(e) => setAgenda(e.target.value)} />
        <ModalActions>
          <Button look="secondary" onClick={onClose}>Cancel</Button>
          <Button type="submit" busy={save.isPending} disabled={!when.isValid || !partnerId}>Send proposal</Button>
        </ModalActions>
      </form>
    </Modal>
  )
}
