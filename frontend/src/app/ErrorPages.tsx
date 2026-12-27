import { useRouteError } from 'react-router'
import { Button, ButtonLink } from '@/components/button'
import { Logo } from '@/components/logo'
import { useTitle } from '@/lib/hooks'

export function NotFoundPage() {
  useTitle('Page not found')
  return (
    <main className="container-page flex min-h-dvh flex-col items-start justify-center gap-5">
      <Logo />
      <h1 className="text-3xl">There is no page here</h1>
      <p className="text-ink-2">The link may be old, or the address may have a typing mistake.</p>
      <ButtonLink to="/">Go to the home page</ButtonLink>
    </main>
  )
}

export function CrashPage() {
  const error = useRouteError()
  console.error(error)
  // A page file can disappear when a new version is released while the app is open.
  return (
    <main className="container-page flex min-h-dvh flex-col items-start justify-center gap-5">
      <h1 className="text-3xl">This page stopped working</h1>
      <p className="text-ink-2">Reload it to continue. Your saved work is not affected.</p>
      <Button onClick={() => location.reload()}>Reload the page</Button>
    </main>
  )
}
