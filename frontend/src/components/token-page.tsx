import { useEffect, useRef } from 'react'
import { useSearchParams } from 'react-router'
import { post } from '@/lib/api'
import { homeFor, useMe } from '@/lib/auth'
import { useTitle } from '@/lib/hooks'
import { useAction } from '@/lib/query'
import { ButtonLink } from './button'
import { Loading } from './feedback'

/** A page opened from an email. It confirms the token in the link, once. */
export function TokenPage({ path, title, done, failed }: { path: string; title: string; done: string; failed: string }) {
  useTitle(title)
  const [params] = useSearchParams()
  const { me } = useMe()
  const token = params.get('token') ?? ''
  const { mutate, isSuccess, error } = useAction(() => post(path, { token }), { refresh: ['/auth/me/', '/profile/'], quiet: true })
  const started = useRef(false)
  useEffect(() => {
    if (started.current) return
    started.current = true
    mutate()
  }, [mutate])

  if (!isSuccess && !error) return <Loading label="Checking your link" />
  return (
    <>
      <h1 className="text-3xl">{isSuccess ? title : 'This link did not work'}</h1>
      <p className="text-ink-2 mt-3 mb-6">{isSuccess ? done : `${error?.message} ${failed}`}</p>
      <ButtonLink to={me ? homeFor(me) : '/login'}>{me ? 'Continue' : 'Log in'}</ButtonLink>
    </>
  )
}
