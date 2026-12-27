import { Outlet } from 'react-router'
import { Announcement } from '@/components/announcement'
import { ButtonLink } from '@/components/button'
import { Logo } from '@/components/logo'
import { ThemeButton } from '@/components/theme-button'
import { homeFor, useMe } from '@/lib/auth'

export function PublicLayout() {
  const { me } = useMe()
  return (
    <div className="flex min-h-dvh flex-col">
      <Announcement />
      <header className="container-page flex h-16 items-center justify-between gap-3">
        <Logo />
        <div className="flex items-center gap-2">
          <ThemeButton />
          {me ? (
            <ButtonLink to={homeFor(me)}>Open SkillSwap</ButtonLink>
          ) : (
            <>
              <ButtonLink to="/login" look="quiet">
                Log in
              </ButtonLink>
              <ButtonLink to="/signup" className="max-sm:hidden">
                Create account
              </ButtonLink>
            </>
          )}
        </div>
      </header>
      <main className="flex-1">
        <Outlet />
      </main>
      <footer className="border-line mt-24 border-t">
        <div className="container-page text-ink-3 flex flex-wrap items-center justify-between gap-3 py-8 text-sm">
          <Logo />
          <p>Learn Together. Build Together. Get Discovered.</p>
        </div>
      </footer>
    </div>
  )
}

export function AuthLayout() {
  return (
    <div className="flex min-h-dvh flex-col">
      <Announcement />
      <header className="container-page flex h-16 items-center justify-between">
        <Logo />
        <ThemeButton />
      </header>
      <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center px-4 pt-6 pb-24">
        <Outlet />
      </main>
    </div>
  )
}
