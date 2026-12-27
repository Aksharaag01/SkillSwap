import { useQueryClient } from '@tanstack/react-query'
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { useToast } from '@/components/toast'
import { useMe } from './auth'
import { refresh } from './query'
import type { Id, Message, Notification } from './types'

export type SocketEvent =
  | { type: 'message.new'; message: Message; client_id?: string }
  | { type: 'conversation.read'; conversation: Id; user: Id; last_read_at: string; unread_count?: number }
  | { type: 'typing'; conversation: Id; user: Id }
  | { type: 'notification.new'; notification: Notification; unread_count: number }
  | { type: 'error'; code: string; message: string; client_id: string }
  | { type: 'ready' | 'pong' }

type Listener = (event: SocketEvent) => void
interface SocketValue {
  isOnline: boolean
  /** False when the socket is down. The caller then uses the REST API. */
  send: (event: object) => boolean
  listen: (listener: Listener) => () => void
}

const Context = createContext<SocketValue | null>(null)
const UNAUTHENTICATED = 4401
const PING_EVERY = 25_000

/** One connection for chat and notifications. It reconnects with growing pauses. */
export function SocketProvider({ children }: { children: ReactNode }) {
  const { me } = useMe()
  const client = useQueryClient()
  const toast = useToast()
  const [isOnline, setOnline] = useState(false)
  const socket = useRef<WebSocket | null>(null)
  const listeners = useRef(new Set<Listener>())
  const userId = me?.id

  useEffect(() => {
    if (!userId) return
    let attempts = 0
    let stopped = false
    let retry: ReturnType<typeof setTimeout>
    let wasConnected = false

    const connect = () => {
      const scheme = location.protocol === 'https:' ? 'wss' : 'ws'
      const ws = new WebSocket(`${scheme}://${location.host}/ws/`)
      socket.current = ws
      ws.onmessage = ({ data }) => {
        const event = JSON.parse(data) as SocketEvent
        if (event.type === 'ready') {
          attempts = 0
          setOnline(true)
          // Catch up on whatever happened while the connection was down.
          if (wasConnected) void refresh(client, '/conversations/', '/notifications/')
          wasConnected = true
        }
        if (event.type === 'notification.new') {
          client.setQueryData(['/notifications/unread-count/', {}], { unread_count: event.unread_count })
          void refresh(client, ...pathsFor(event.notification.kind))
          const isOpenChat = event.notification.link === location.pathname
          if (!isOpenChat) toast.info(event.notification.title, event.notification.link)
        }
        if (event.type === 'conversation.read' && event.unread_count !== undefined) {
          client.setQueryData(['/notifications/unread-count/', {}], { unread_count: event.unread_count })
        }
        listeners.current.forEach((listener) => listener(event))
      }
      ws.onclose = ({ code }) => {
        setOnline(false)
        if (stopped) return
        if (code === UNAUTHENTICATED) {
          // The session ended, for example after a suspension. The route guard then shows the login page.
          void refresh(client, '/auth/me/')
          return
        }
        attempts += 1
        retry = setTimeout(connect, Math.min(30_000, 500 * 2 ** attempts) * (0.5 + Math.random() / 2))
      }
    }
    connect()
    const ping = setInterval(() => {
      if (socket.current?.readyState === WebSocket.OPEN) socket.current.send('{"type":"ping"}')
    }, PING_EVERY)
    return () => {
      stopped = true
      clearTimeout(retry)
      clearInterval(ping)
      socket.current?.close()
      setOnline(false)
    }
  }, [userId, client, toast])

  const send = useCallback((event: object) => {
    if (socket.current?.readyState !== WebSocket.OPEN) return false
    socket.current.send(JSON.stringify(event))
    return true
  }, [])
  const listen = useCallback((listener: Listener) => {
    listeners.current.add(listener)
    return () => void listeners.current.delete(listener)
  }, [])
  const value = useMemo(() => ({ isOnline, send, listen }), [isOnline, send, listen])
  return <Context.Provider value={value}>{children}</Context.Provider>
}

/** Which data a notification makes out of date. */
function pathsFor(kind: string): string[] {
  const base = ['/notifications/']
  if (kind.startsWith('REQUEST')) return [...base, '/requests/', '/students/', '/connections/']
  if (kind.startsWith('PROJECT') || kind === 'MILESTONE_UPDATE') return [...base, '/projects/', '/project-invitations/']
  if (kind.startsWith('SESSION')) return [...base, '/sessions/', '/reviews/', '/reputation/']
  if (kind === 'MESSAGE') return [...base, '/conversations/']
  if (kind === 'VERIFICATION') return [...base, '/profile/', '/portfolio', '/auth/me/']
  return [...base, '/reputation/', '/portfolio']
}

export function useSocket() {
  const value = useContext(Context)
  if (!value) throw new Error('useSocket needs SocketProvider')
  return value
}

export function useSocketEvent(listener: Listener) {
  const { listen } = useSocket()
  const latest = useRef(listener)
  useEffect(() => {
    latest.current = listener
  })
  useEffect(() => listen((event) => latest.current(event)), [listen])
}
