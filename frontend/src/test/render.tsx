import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import type { ReactNode } from 'react'
import { createMemoryRouter, RouterProvider, type RouteObject } from 'react-router'
import { ToastProvider } from '@/components/toast'
import { CurrentUser, ME_KEY } from '@/lib/auth'
import type { Me, Person, StudentCard, StudentSkill, TrustLabel } from '@/lib/types'

export const person = (name: string): Person => ({
  id: name.toLowerCase(), full_name: name, handle: name.toLowerCase(), avatar: null, college: 'IIT Bombay', department: 'Design',
})
export const student: Me = { ...person('Aarav'), email: 'aarav@example.com', role: 'STUDENT', email_verified: true, onboarded: true, college_verified: true }

export const skill = (name: string, kind: StudentSkill['kind'], labels: TrustLabel[] = ['SELF_REPORTED']): StudentSkill => ({
  id: `${kind}-${name}`, skill: { id: name, name, category: 'Tech' }, kind, proficiency: 3, description: '', evidence_url: '', labels, endorsement_count: 0, evidence_count: 0,
})
export const card = (name: string, offered: string[], wanted: string[]): StudentCard => ({
  id: name, handle: name.toLowerCase(), user: person(name), academic_year: 2, bio: '', college_verified: false, has_portfolio: false, reputation_score: 0, match: null,
  skills_offered: offered.map((s) => skill(s, 'OFFERED')), skills_wanted: wanted.map((s) => skill(s, 'WANTED')),
})

/** Render inside the providers that every page has. `me` is the logged-in person. */
export function renderApp(ui: ReactNode | RouteObject[], { path = '/', me = student }: { path?: string; me?: Me | null } = {}) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: Infinity } } })
  client.setQueryData(ME_KEY, me)
  const router = createMemoryRouter(Array.isArray(ui) ? (ui as RouteObject[]) : [{ path: '*', element: <CurrentUser value={me}>{ui as ReactNode}</CurrentUser> }], { initialEntries: [path] })
  render(
    <QueryClientProvider client={client}>
      <ToastProvider><RouterProvider router={router} /></ToastProvider>
    </QueryClientProvider>,
  )
  return { client, router }
}
