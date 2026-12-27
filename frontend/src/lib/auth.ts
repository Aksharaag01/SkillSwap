import { useQuery } from '@tanstack/react-query'
import { createContext, use } from 'react'
import { ApiError, get, post } from './api'
import { queryClient } from './query'
import type { Me } from './types'

export const ME_KEY = ['/auth/me/', {}]

/** The logged-in person. `null` means nobody is logged in, `undefined` means still loading. */
export function useMe() {
  const query = useQuery<Me | null, ApiError>({
    queryKey: ME_KEY,
    queryFn: async () => {
      try {
        return await get<Me>('/auth/me/')
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) return null
        throw error
      }
    },
    staleTime: 60_000,
  })
  return { me: query.data, isLoading: query.isPending, error: query.error, retry: query.refetch }
}

/** Filled by the route guard. Pages read it from here, so at logout the guard redirects before they lose their user. */
export const CurrentUser = createContext<Me | null>(null)

/** For pages behind a guard, where somebody is always logged in. */
export function useCurrentUser(): Me {
  const me = use(CurrentUser)
  if (!me) throw new Error('useCurrentUser needs a logged-in user')
  return me
}

/** Drops anything cached for the previous visitor. The ME query stays, because the guards are watching it. */
function changeVisitor(me: Me | null) {
  queryClient.removeQueries({ predicate: ({ queryKey }) => queryKey[0] !== ME_KEY[0] })
  queryClient.setQueryData(ME_KEY, me)
}

/** After login or registration. */
export const startSession = (me: Me) => changeVisitor(me)
export const endSession = () => changeVisitor(null)

export async function logOut() {
  await post('/auth/logout/')
  endSession()
}

export const homeFor = (me: Me) => {
  if (me.role === 'PLATFORM_ADMIN') return '/admin'
  if (me.role === 'COLLEGE_ADMIN') return '/admin/verifications'
  return me.onboarded ? '/dashboard' : '/onboarding'
}
