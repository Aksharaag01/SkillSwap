import type { ReactNode } from 'react'
import { Navigate, Outlet, useLocation, useSearchParams } from 'react-router'
import { ErrorState, Loading } from '@/components/feedback'
import { CurrentUser, homeFor, useMe } from '@/lib/auth'
import type { Me, Role } from '@/lib/types'

function WithUser({ children }: { children: (me: Me | null) => ReactNode }) {
  const { me, isLoading, error, retry } = useMe()
  if (isLoading) return <Loading />
  if (me === undefined && error)
    return (
      <div className="container-page py-16">
        <ErrorState error={error} retry={() => void retry()} />
      </div>
    )
  return <>{children(me ?? null)}</>
}

/** The server checks every request. These guards only choose which page to show. */
export function RequireRole({ roles, onboarding }: { roles: Role[]; onboarding?: 'done' | 'open' }) {
  const { pathname, search } = useLocation()
  return (
    <WithUser>
      {(me) => {
        if (!me) return <Navigate to={`/login?next=${encodeURIComponent(pathname + search)}`} replace />
        if (!roles.includes(me.role)) return <Navigate to={homeFor(me)} replace />
        if (onboarding === 'done' && !me.onboarded) return <Navigate to="/onboarding" replace />
        if (onboarding === 'open' && me.onboarded) return <Navigate to="/dashboard" replace />
        return (
          <CurrentUser value={me}>
            <Outlet />
          </CurrentUser>
        )
      }}
    </WithUser>
  )
}

/** Login and sign-up pages. Someone who is already logged in goes on to the app. */
export function GuestOnly() {
  const [params] = useSearchParams()
  const next = params.get('next')
  // Only paths inside this app, never another site.
  const target = next && /^\/(?![/\\])/.test(next) ? next : null
  return (
    <WithUser>
      {(me) => (me ? <Navigate to={me.role === 'STUDENT' && !me.onboarded ? '/onboarding' : (target ?? homeFor(me))} replace /> : <Outlet />)}
    </WithUser>
  )
}
