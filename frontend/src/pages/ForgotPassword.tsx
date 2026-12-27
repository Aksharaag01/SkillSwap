import { useForm } from 'react-hook-form'
import { Link } from 'react-router'
import { Button } from '@/components/button'
import { FormError, Input } from '@/components/form'
import { post } from '@/lib/api'
import { useTitle } from '@/lib/hooks'
import { useAction } from '@/lib/query'

export default function ForgotPassword() {
  useTitle('Reset password')
  const { register, handleSubmit, getValues, formState } = useForm<{ email: string }>()
  const send = useAction((values: { email: string }) => post('/auth/password/forgot/', values), { quiet: true })
  if (send.isSuccess)
    return (
      <>
        <h1 className="text-3xl">Check your email</h1>
        <p className="text-ink-2 mt-3">
          If an account uses {getValues('email')}, a link to choose a new password is on its way. It works for one hour.
        </p>
        <Link to="/login" className="text-brand-ink mt-6 hover:underline">Back to log in</Link>
      </>
    )
  return (
    <>
      <h1 className="text-3xl">Reset your password</h1>
      <p className="text-ink-2 mt-2 mb-7">Enter your email and we will send you a link.</p>
      <form noValidate className="space-y-5" onSubmit={handleSubmit((values) => send.mutate(values))}>
        <FormError>{send.error?.message}</FormError>
        <Input
          label="Email" type="email" autoComplete="email" error={formState.errors.email?.message}
          {...register('email', { required: 'Enter your email address.' })}
        />
        <Button type="submit" busy={send.isPending} className="w-full">Send link</Button>
      </form>
    </>
  )
}
