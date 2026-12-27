import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { useSearchParams } from 'react-router'
import { Button, ButtonLink } from '@/components/button'
import { FormError, Input } from '@/components/form'
import { post } from '@/lib/api'
import { applyErrors } from '@/lib/forms'
import { useTitle } from '@/lib/hooks'
import { useAction } from '@/lib/query'

export default function ResetPassword() {
  useTitle('Choose a new password')
  const [params] = useSearchParams()
  const [problem, setProblem] = useState('')
  const { register, handleSubmit, setError, formState } = useForm<{ password: string }>()
  const save = useAction(
    ({ password }: { password: string }) =>
      post('/auth/password/reset/', { uid: params.get('uid') ?? '', token: params.get('token') ?? '', password }),
    { quiet: true },
  )
  if (!params.get('uid') || !params.get('token'))
    return (
      <>
        <h1 className="text-3xl">This link is incomplete</h1>
        <p className="text-ink-2 mt-3 mb-6">Open the whole link from the email, or ask for a new one.</p>
        <ButtonLink to="/forgot-password">Get a new link</ButtonLink>
      </>
    )
  if (save.isSuccess)
    return (
      <>
        <h1 className="text-3xl">Your password has changed</h1>
        <p className="text-ink-2 mt-3 mb-6">You have been logged out everywhere. Log in with the new password.</p>
        <ButtonLink to="/login">Log in</ButtonLink>
      </>
    )
  return (
    <>
      <h1 className="mb-7 text-3xl">Choose a new password</h1>
      <form
        noValidate
        className="space-y-5"
        onSubmit={handleSubmit((values) => save.mutate(values, { onError: (error) => setProblem(applyErrors(error, setError, ['password'])) }))}
      >
        <FormError>{problem}</FormError>
        <Input
          label="New password" type="password" autoComplete="new-password" hint="At least 10 characters."
          error={formState.errors.password?.message}
          {...register('password', { required: 'Choose a password.', minLength: { value: 10, message: 'Use at least 10 characters.' } })}
        />
        <Button type="submit" busy={save.isPending} className="w-full">Change password</Button>
      </form>
    </>
  )
}
