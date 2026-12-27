import { act, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { ME_KEY, useCurrentUser, useMe } from '@/lib/auth'
import type { Me } from '@/lib/types'
import { renderApp, student } from '@/test/render'
import { GuestOnly, RequireRole } from './guards'

const routes = [
  { element: <RequireRole roles={['STUDENT']} onboarding="done" />, children: [{ path: '/dashboard', element: 'dashboard' }, { path: '/projects', element: 'projects' }] },
  { element: <RequireRole roles={['STUDENT']} onboarding="open" />, children: [{ path: '/onboarding', element: 'onboarding' }] },
  { element: <RequireRole roles={['PLATFORM_ADMIN']} />, children: [{ path: '/admin', element: 'admin' }] },
  { element: <GuestOnly />, children: [{ path: '/login', element: 'login' }] },
]
const newStudent: Me = { ...student, onboarded: false }
const admin: Me = { ...student, role: 'PLATFORM_ADMIN' }

describe('route guards', () => {
  it.each<[string, Me | null, string, string]>([
    ['a visitor goes to login', null, '/dashboard', 'login'],
    ['a new student finishes onboarding first', newStudent, '/dashboard', 'onboarding'],
    ['onboarding is shown once', student, '/onboarding', 'dashboard'],
    ['a student cannot open the admin area', student, '/admin', 'dashboard'],
    ['an administrator goes to the admin area', admin, '/dashboard', 'admin'],
    ['login sends a student back to the page they wanted', student, '/login?next=%2Fprojects', 'projects'],
    ['login ignores an address on another site', student, '/login?next=%2F%2Fevil.example', 'dashboard'],
    ['login ignores a disguised address', student, '/login?next=%2F%5Cevil.example', 'dashboard'],
  ])('%s', async (_, me, path, expected) => {
    renderApp(routes, { path, me })
    expect(await screen.findByText(expected)).toBeInTheDocument()
  })
  it('logging out leaves the page without breaking it', async () => {
    const Page = () => {
      useMe() // Pages may watch the session themselves too.
      return <>{useCurrentUser().full_name}</>
    }
    const { client } = renderApp([{ element: <RequireRole roles={['STUDENT']} />, children: [{ path: '/dashboard', element: <Page /> }] }, { path: '/login', element: 'login' }], { path: '/dashboard' })
    await screen.findByText(student.full_name)
    act(() => client.setQueryData(ME_KEY, null))
    expect(await screen.findByText('login')).toBeInTheDocument()
  })
  it('remembers the page a visitor wanted', async () => {
    const { router } = renderApp(routes, { path: '/projects?tab=mine', me: null })
    await screen.findByText('login')
    expect(router.state.location.search).toBe('?next=%2Fprojects%3Ftab%3Dmine')
  })
})
