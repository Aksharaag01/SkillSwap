import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link } from 'react-router'
import { Button } from '@/components/button'
import { FormError, Input } from '@/components/form'
import { post } from '@/lib/api'
import { startSession } from '@/lib/auth'
import { applyErrors } from '@/lib/forms'
import { useTitle } from '@/lib/hooks'
import { useAction } from '@/lib/query'
import type { Me } from '@/lib/types'

interface Values {
  email: string
  password: string
}

export default function Login() {
  useTitle('Log in')
  const [problem, setProblem] = useState('')
  const { register, handleSubmit, setError, formState } = useForm<Values>()
  const { errors } = formState
  const save = useAction((values: Values) => post<Me>('/auth/login/', values), { onDone: startSession, quiet: true })
  return (
    <>
      <h1 className="mb-7 text-3xl">Log in</h1>
      <form
        noValidate
        className="space-y-5"
        onSubmit={handleSubmit((values) => {
          setProblem('')
          save.mutate(values, { onError: (error) => setProblem(applyErrors(error, setError, ['email', 'password'])) })
        })}
      >
        <FormError>{problem}</FormError>
        <Input label="Email" type="email" autoComplete="email" error={errors.email?.message} {...register('email', { required: 'Enter your email address.' })} />
        <Input
          label="Password" type="password" autoComplete="current-password" error={errors.password?.message}
          {...register('password', { required: 'Enter your password.' })}
        />
        <Button type="submit" busy={save.isPending} className="w-full">
          Log in
        </Button>
      </form>
      <p className="text-ink-2 mt-6 flex flex-wrap justify-between gap-2">
        <Link to="/forgot-password" className="text-brand-ink hover:underline">Forgot your password?</Link>
        <Link to="/signup" className="text-brand-ink hover:underline">Create an account</Link>
      </p>
    </>
  )
}
