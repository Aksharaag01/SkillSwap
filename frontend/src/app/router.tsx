import { createBrowserRouter, type RouteObject } from 'react-router'
import { Loading } from '@/components/feedback'
import { AdminLayout } from './AdminLayout'
import { AppLayout } from './AppLayout'
import { CrashPage, NotFoundPage } from './ErrorPages'
import { GuestOnly, RequireRole } from './guards'
import { AuthLayout, PublicLayout } from './PublicLayout'
import { Root } from './Root'

/** Each page is its own download, loaded when it is first opened. */
const page = (path: string, load: () => Promise<{ default: React.ComponentType }>): RouteObject => ({
  path,
  lazy: async () => ({ Component: (await load()).default }),
})

export const routes: RouteObject[] = [
  {
    element: <Root />,
    errorElement: <CrashPage />,
    HydrateFallback: Loading,
    children: [
      {
        element: <PublicLayout />,
        children: [
          page('/', () => import('@/pages/Landing')),
          page('/p/:handle', () => import('@/pages/PublicPortfolio')),
        ],
      },
      {
        element: <AuthLayout />,
        children: [
          {
            element: <GuestOnly />,
            children: [
              page('/signup', () => import('@/pages/SignUp')),
              page('/login', () => import('@/pages/Login')),
              page('/forgot-password', () => import('@/pages/ForgotPassword')),
            ],
          },
          page('/reset-password', () => import('@/pages/ResetPassword')),
          page('/verify-email', () => import('@/pages/VerifyEmail')),
          page('/verify-college', () => import('@/pages/VerifyCollege')),
        ],
      },
      {
        element: <RequireRole roles={['STUDENT']} onboarding="open" />,
        children: [page('/onboarding', () => import('@/pages/Onboarding'))],
      },
      {
        element: <RequireRole roles={['STUDENT']} onboarding="done" />,
        children: [
          {
            element: <AppLayout />,
            children: [
              page('/dashboard', () => import('@/pages/Dashboard')),
              page('/profile', () => import('@/pages/MyProfile')),
              page('/skills', () => import('@/pages/Skills')),
              page('/assessments/:skillId', () => import('@/pages/Assessment')),
              page('/discover', () => import('@/pages/Discover')),
              page('/matches', () => import('@/pages/Matches')),
              page('/students/:handle', () => import('@/pages/StudentProfile')),
              page('/requests', () => import('@/pages/Requests')),
              page('/projects', () => import('@/pages/Projects')),
              page('/projects/new', () => import('@/pages/ProjectForm')),
              page('/projects/:id', () => import('@/pages/ProjectDetails')),
              page('/projects/:id/edit', () => import('@/pages/ProjectForm')),
              page('/projects/:id/workspace', () => import('@/pages/ProjectWorkspace')),
              page('/opportunities', () => import('@/pages/Opportunities')),
              page('/messages', () => import('@/pages/Messages')),
              page('/messages/:id', () => import('@/pages/Messages')),
              page('/sessions', () => import('@/pages/Sessions')),
              page('/portfolio', () => import('@/pages/Portfolio')),
              page('/notifications', () => import('@/pages/Notifications')),
              page('/settings', () => import('@/pages/Settings')),
            ],
          },
        ],
      },
      {
        element: <RequireRole roles={['PLATFORM_ADMIN', 'COLLEGE_ADMIN']} />,
        children: [
          {
            element: <AdminLayout />,
            children: [
              page('/admin/verifications', () => import('@/pages/admin/Verifications')),
              {
                element: <RequireRole roles={['PLATFORM_ADMIN']} />,
                children: [
                  page('/admin', () => import('@/pages/admin/Overview')),
                  page('/admin/users', () => import('@/pages/admin/Users')),
                  page('/admin/reports', () => import('@/pages/admin/Reports')),
                  page('/admin/directory', () => import('@/pages/admin/Directory')),
                  page('/admin/opportunities', () => import('@/pages/admin/Opportunities')),
                  page('/admin/activity', () => import('@/pages/admin/Activity')),
                  page('/admin/settings', () => import('@/pages/admin/PlatformSettings')),
                ],
              },
            ],
          },
        ],
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]

export const router = createBrowserRouter(routes)
