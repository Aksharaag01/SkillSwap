import { Outlet, ScrollRestoration } from 'react-router'
import { ToastProvider } from '@/components/toast'
import { SocketProvider } from '@/lib/socket'

/** Providers that need the router. They wrap every page. */
export function Root() {
  return (
    <ToastProvider>
      <SocketProvider>
        <Outlet />
        <ScrollRestoration />
      </SocketProvider>
    </ToastProvider>
  )
}
