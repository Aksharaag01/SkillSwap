import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { useNavigate } from 'react-router'
import { Button } from '@/components/button'
import { PersonLine } from '@/components/data'
import { QueryView } from '@/components/feedback'
import { ChoiceChips, FormError, Input, Toggle } from '@/components/form'
import { Card, PageHeader } from '@/components/layout'
import { Modal, ModalActions } from '@/components/overlay'
import { del, patch, post } from '@/lib/api'
import { endSession, useCurrentUser } from '@/lib/auth'
import { applyErrors } from '@/lib/forms'
import { useAction, useGet } from '@/lib/query'
import { setTheme, useTheme } from '@/lib/theme'
import type { Person, Profile } from '@/lib/types'

export default function Settings() {
  const me = useCurrentUser()
  const theme = useTheme()
  const profile = useGet<Profile>('/profile/')
  const save = useAction((changes: Partial<Profile>) => patch('/profile/', changes), { refresh: ['/profile/'], success: 'Saved' })
  return (
    <>
      <PageHeader title="Settings">You are logged in as {me.email}.</PageHeader>
      <div className="max-w-2xl space-y-6">
        <Card title="Appearance">
          <ChoiceChips single label="Theme" options={[['dark', 'Dark'], ['light', 'Light']]} value={[theme]} onChange={([value]) => setTheme(value)} />
        </Card>
        <Card title="Privacy and email">
          <QueryView query={profile}>
            {(data) => (
              <div className="divide-line -my-3 divide-y">
                <Toggle
                  label="Show me to other students" hint="When this is off, you are not in search or matches. People you already know can still reach you."
                  checked={data.is_discoverable} disabled={save.isPending} onChange={(on) => save.mutate({ is_discoverable: on })}
                />
                <Toggle
                  label="Email me about requests and sessions" hint="You always get emails about your account, such as password changes."
                  checked={data.email_notifications} disabled={save.isPending} onChange={(on) => save.mutate({ email_notifications: on })}
                />
              </div>
            )}
          </QueryView>
        </Card>
        <Password />
        <Blocked />
        <DeleteAccount />
      </div>
    </>
  )
}

interface PasswordValues {
  current_password: string
  new_password: string
}

function Password() {
  const [problem, setProblem] = useState('')
  const { register, handleSubmit, setError, reset, formState: { errors } } = useForm<PasswordValues>()
  const save = useAction((values: PasswordValues) => post('/auth/password/change/', values), { quiet: true, success: 'Password changed. Your other devices are logged out.', onDone: () => reset() })
  return (
    <Card title="Password">
      <form
        noValidate className="space-y-5"
        onSubmit={handleSubmit((values) => {
          setProblem('')
          save.mutate(values, { onError: (error) => setProblem(applyErrors(error, setError, ['current_password', 'new_password'])) })
        })}
      >
        <FormError>{problem}</FormError>
        <Input label="Current password" type="password" autoComplete="current-password" error={errors.current_password?.message} {...register('current_password', { required: 'Enter your current password.' })} />
        <Input label="New password" type="password" autoComplete="new-password" hint="At least 10 characters." error={errors.new_password?.message} {...register('new_password', { required: 'Enter a new password.' })} />
        <Button type="submit" look="secondary" busy={save.isPending}>Change password</Button>
      </form>
    </Card>
  )
}

function Blocked() {
  const query = useGet<Person[]>('/auth/blocks/')
  const unblock = useAction((id: string) => del(`/auth/blocks/${id}/`), { refresh: ['/auth/blocks/', '/students/', '/matches/'], success: 'Unblocked' })
  return (
    <Card title="People you blocked">
      <QueryView query={query} empty={<p className="text-ink-3">Nobody.</p>}>
        {(people) => (
          <ul className="space-y-3">
            {people.map((person) => (
              <li key={person.id} className="flex items-center justify-between gap-4">
                <PersonLine person={{ ...person, handle: null }} size="sm" />
                <Button look="secondary" size="sm" disabled={unblock.isPending} onClick={() => unblock.mutate(person.id)}>Unblock</Button>
              </li>
            ))}
          </ul>
        )}
      </QueryView>
    </Card>
  )
}

function DeleteAccount() {
  const navigate = useNavigate()
  const [isOpen, setOpen] = useState(false)
  const [password, setPassword] = useState('')
  const remove = useAction(() => post('/auth/account/delete/', { password }), {
    quiet: true, success: 'Your account is deleted.',
    onDone: () => {
      void navigate('/')
      endSession()
    },
  })
  return (
    <Card title="Delete account">
      <p className="text-ink-2 mb-4">Your profile, skills and portfolio are deleted. Messages and finished projects stay with the people you worked with, without your name.</p>
      <Button look="danger" onClick={() => setOpen(true)}>Delete my account</Button>
      {isOpen && (
        <Modal title="Delete your account?" onClose={() => setOpen(false)}>
          <form
            onSubmit={(event) => {
              event.preventDefault()
              remove.mutate()
            }}
          >
            <p className="text-ink-2 mb-5">This cannot be undone.</p>
            <Input label="Your password" type="password" autoComplete="current-password" required value={password} error={remove.error?.message} onChange={(e) => setPassword(e.target.value)} />
            <ModalActions><Button look="secondary" onClick={() => setOpen(false)}>Keep my account</Button><Button type="submit" look="danger" busy={remove.isPending}>Delete for good</Button></ModalActions>
          </form>
        </Modal>
      )}
    </Card>
  )
}
