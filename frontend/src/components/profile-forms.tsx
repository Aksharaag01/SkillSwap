/** The parts of a student profile. Onboarding and My Profile both use them. */
import { Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Controller, useForm } from 'react-hook-form'
import { patch, put } from '@/lib/api'
import { COMMITMENTS, GOALS, MODES, slotTime, WEEKDAYS, YEARS } from '@/lib/format'
import { applyErrors } from '@/lib/forms'
import { useAction, useGet } from '@/lib/query'
import type { Commitment, Goal, Institution, Mode, Named, Profile, Slot } from '@/lib/types'
import { Button, IconButton } from './button'
import { ChoiceChips, FormError, Input, optionsOf, Select, Textarea } from './form'
import { CollegePicker } from './pickers'

const STALE = ['/profile/', '/auth/me/', '/portfolios/', '/matches/', '/students/']

interface FormProps {
  profile: Profile
  submitLabel: string
  onSaved?: () => void
}

interface BasicValues {
  full_name: string
  college: Named | null
  department_id: string
  academic_year: string
  bio: string
  github_url: string
  linkedin_url: string
  website_url: string
}

export function BasicsForm({ profile, submitLabel, onSaved, short }: FormProps & { short?: boolean }) {
  const departments = useGet<Named[]>('/departments/').data ?? []
  const [problem, setProblem] = useState('')
  const { register, control, handleSubmit, setError, formState } = useForm<BasicValues>({
    defaultValues: {
      full_name: profile.full_name,
      college: profile.institution,
      department_id: profile.department?.id ?? '',
      academic_year: String(profile.academic_year ?? ''),
      bio: profile.bio,
      github_url: profile.github_url,
      linkedin_url: profile.linkedin_url,
      website_url: profile.website_url,
    },
  })
  const { errors } = formState
  const save = useAction(
    ({ college, academic_year, ...rest }: BasicValues) =>
      patch('/profile/', { ...rest, institution_id: college?.id, academic_year: Number(academic_year) }),
    { refresh: STALE, success: onSaved ? undefined : 'Profile saved', onDone: onSaved, quiet: true },
  )
  return (
    <form
      noValidate
      className="space-y-5"
      onSubmit={handleSubmit((values) => {
        setProblem('')
        save.mutate(values, {
          onError: (error) =>
            setProblem(
              applyErrors(error, setError, [
                'full_name', 'department_id', 'academic_year', 'bio', 'github_url', 'linkedin_url', 'website_url',
              ]),
            ),
        })
      })}
    >
      <FormError>{problem}</FormError>
      {!short && <Input label="Full name" error={errors.full_name?.message} {...register('full_name', { required: 'Enter your name.' })} />}
      <Controller
        control={control}
        name="college"
        rules={{ required: 'Choose your college.' }}
        render={({ field }) => (
          <CollegePicker
            label="College" value={field.value} error={errors.college?.message}
            onChange={(college: Institution | null) => field.onChange(college)}
          />
        )}
      />
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
        <Select
          // The options arrive after the form, so the choice is applied again when they do.
          key={departments.length}
          label="Branch" placeholder="Choose your branch" options={departments.map((d) => [d.id, d.name] as const)}
          error={errors.department_id?.message} {...register('department_id', { required: 'Choose your branch.' })}
        />
        <Select
          label="Year" placeholder="Choose your year" options={optionsOf(YEARS)}
          error={errors.academic_year?.message} {...register('academic_year', { required: 'Choose your year.' })}
        />
      </div>
      <Textarea
        label="About you" optional maxLength={600} placeholder="What are you working on? What do people ask you for help with?"
        error={errors.bio?.message} {...register('bio')}
      />
      <Input label="GitHub profile" optional placeholder="https://github.com/your-name" error={errors.github_url?.message} {...register('github_url')} />
      <Input label="LinkedIn profile" optional placeholder="https://linkedin.com/in/your-name" error={errors.linkedin_url?.message} {...register('linkedin_url')} />
      {!short && <Input label="Website" optional placeholder="https://" error={errors.website_url?.message} {...register('website_url')} />}
      <Button type="submit" busy={save.isPending}>{submitLabel}</Button>
    </form>
  )
}

export function GoalsForm({ profile, submitLabel, onSaved }: FormProps) {
  const interests = useGet<Named[]>('/interests/').data ?? []
  const [goals, setGoals] = useState<Goal[]>(profile.goals)
  const [chosen, setChosen] = useState<string[]>(profile.interests.map((i) => i.id))
  const [mode, setMode] = useState<Mode[]>(profile.collaboration_mode ? [profile.collaboration_mode] : [])
  const [commitment, setCommitment] = useState<Commitment[]>(profile.commitment ? [profile.commitment] : [])
  const save = useAction(
    () =>
      patch('/profile/', {
        goals, interest_ids: chosen, collaboration_mode: mode[0] ?? '', commitment: commitment[0] ?? '',
      }),
    { refresh: STALE, success: onSaved ? undefined : 'Preferences saved', onDone: onSaved },
  )
  return (
    <div className="space-y-6">
      <ChoiceChips label="What do you want to do here?" options={Object.entries(GOALS) as [Goal, string][]} value={goals} onChange={setGoals} />
      <ChoiceChips label="Interests" options={interests.map((i) => [i.id, i.name] as const)} value={chosen} onChange={setChosen} />
      <ChoiceChips single label="How do you like to meet?" options={Object.entries(MODES) as [Mode, string][]} value={mode} onChange={setMode} />
      <ChoiceChips single label="How much time can you give?" options={Object.entries(COMMITMENTS) as [Commitment, string][]} value={commitment} onChange={setCommitment} />
      <Button busy={save.isPending} onClick={() => save.mutate()}>{submitLabel}</Button>
    </div>
  )
}

export function AvailabilityForm({ profile, submitLabel, onSaved }: FormProps) {
  const [slots, setSlots] = useState<Slot[]>(profile.availability.map((s) => ({ ...s, start_time: s.start_time.slice(0, 5), end_time: s.end_time.slice(0, 5) })))
  const [day, setDay] = useState(0)
  const [start, setStart] = useState('18:00')
  const [end, setEnd] = useState('20:00')
  const [problem, setProblem] = useState('')
  const save = useAction(() => put('/profile/availability/', { slots }), {
    refresh: STALE, success: onSaved ? undefined : 'Availability saved', onDone: onSaved,
  })

  const add = () => {
    if (end <= start) return setProblem('The end time must be after the start time.')
    if (slots.some((s) => s.weekday === day && s.start_time < end && start < s.end_time))
      return setProblem(`This overlaps another slot on ${WEEKDAYS[day]}.`)
    setProblem('')
    setSlots([...slots, { weekday: day, start_time: start, end_time: end }].sort((a, b) => a.weekday - b.weekday || a.start_time.localeCompare(b.start_time)))
  }
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 items-end gap-3 sm:grid-cols-[1.4fr_1fr_1fr_auto]">
        <Select label="Day" options={WEEKDAYS.map((name, index) => [index, name] as const)} value={day} onChange={(e) => setDay(Number(e.target.value))} />
        <Input label="From" type="time" value={start} onChange={(e) => setStart(e.target.value)} />
        <Input label="To" type="time" value={end} onChange={(e) => setEnd(e.target.value)} />
        <Button look="secondary" icon={<Plus className="size-4" aria-hidden />} onClick={add}>Add time</Button>
      </div>
      <FormError>{problem}</FormError>
      {slots.length ? (
        <ul className="divide-line border-line divide-y rounded-lg border">
          {slots.map((slot, index) => (
            <li key={`${slot.weekday}-${slot.start_time}`} className="flex items-center gap-4 py-1.5 pr-2 pl-4">
              <span className="w-28 font-medium">{WEEKDAYS[slot.weekday]}</span>
              <span className="text-ink-2 flex-1">{slotTime(slot.start_time)} to {slotTime(slot.end_time)}</span>
              <IconButton label={`Remove ${WEEKDAYS[slot.weekday]} at ${slotTime(slot.start_time)}`} onClick={() => setSlots(slots.filter((_, i) => i !== index))}>
                <Trash2 className="size-4" aria-hidden />
              </IconButton>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-ink-3 text-sm">No times yet. Without them, matches cannot check when you are both free.</p>
      )}
      <Button busy={save.isPending} onClick={() => save.mutate()}>{submitLabel}</Button>
    </div>
  )
}
