import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link } from 'react-router'
import { usePublicSettings } from '@/components/announcement'
import { Button } from '@/components/button'
import { FormError, Input } from '@/components/form'
import { post } from '@/lib/api'
import { startSession } from '@/lib/auth'
import { applyErrors } from '@/lib/forms'
import { useTitle } from '@/lib/hooks'
import { useAction } from '@/lib/query'
import type { Me } from '@/lib/types'

interface Values {
  full_name: string
  email: string
  password: string
}

export default function SignUp() {
  useTitle('Create account')
  const settings = usePublicSettings().data
  const [problem, setProblem] = useState('')
  const { register, handleSubmit, setError, formState } = useForm<Values>()
  const { errors } = formState
  // The route guard moves on to onboarding as soon as there is a user.
  const save = useAction((values: Values) => post<Me>('/auth/register/', values), { onDone: startSession, quiet: true })

  if (settings && !settings.registration_open)
    return (
      <>
        <h1 className="text-3xl">Registrations are paused</h1>
        <p className="text-ink-2 mt-3">
          We are not taking new accounts right now. If you have one, <Link to="/login" className="text-brand-ink underline">log in</Link>.
        </p>
      </>
    )
  return (
    <>
      <h1 className="text-3xl">Create your account</h1>
      <p className="text-ink-2 mt-2 mb-7">Free for students. It takes about three minutes.</p>
      <form
        noValidate
        className="space-y-5"
        onSubmit={handleSubmit((values) => {
          setProblem('')
          save.mutate(values, {
            onError: (error) => setProblem(applyErrors(error, setError, ['full_name', 'email', 'password'])),
          })
        })}
      >
        <FormError>{problem}</FormError>
        <Input
          label="Full name" autoComplete="name" error={errors.full_name?.message}
          {...register('full_name', { required: 'Enter your name.' })}
        />
        <Input
          label="Email" type="email" autoComplete="email" error={errors.email?.message}
          hint="Use your college email if you have one. It verifies your college automatically."
          {...register('email', { required: 'Enter your email address.' })}
        />
        <Input
          label="Password" type="password" autoComplete="new-password" error={errors.password?.message}
          hint="At least 10 characters."
          {...register('password', { required: 'Choose a password.', minLength: { value: 10, message: 'Use at least 10 characters.' } })}
        />
        <Button type="submit" busy={save.isPending} className="w-full">
          Create account
        </Button>
      </form>
      <p className="text-ink-2 mt-6 text-center">
        Already have an account? <Link to="/login" className="text-brand-ink font-medium hover:underline">Log in</Link>
      </p>
    </>
  )
}
