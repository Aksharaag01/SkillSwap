import { useInfiniteQuery, useQueryClient, type InfiniteData } from '@tanstack/react-query'
import { ArrowLeft, CalendarPlus, Flag, SendHorizontal } from 'lucide-react'
import { Fragment, useCallback, useEffect, useRef, useState } from 'react'
import { NavLink, useParams } from 'react-router'
import { Button, ButtonLink, IconButton } from '@/components/button'
import { Avatar, PersonLine } from '@/components/data'
import { Empty, ErrorState, Loading, QueryView } from '@/components/feedback'
import { CountBadge, PageHeader } from '@/components/layout'
import { ReportDialog } from '@/components/report-dialog'
import { useToast } from '@/components/toast'
import { get, post, toApiError, type ApiError } from '@/lib/api'
import { useCurrentUser } from '@/lib/auth'
import { addMessage, inReadingOrder, type MessagePage } from '@/lib/chat'
import { dayKey, formatDay, formatTime, timeAgo } from '@/lib/format'
import { useTitle } from '@/lib/hooks'
import { refresh, useGet } from '@/lib/query'
import { useSocket, useSocketEvent } from '@/lib/socket'
import type { Conversation, Id, Message, Page } from '@/lib/types'

export default function Messages() {
  const { id } = useParams()
  const client = useQueryClient()
  const conversations = useGet<Page<Conversation>>('/conversations/', { page_size: 50 })
  useTitle('Messages')
  useSocketEvent((event) => {
    if (event.type === 'message.new' || event.type === 'conversation.read') void refresh(client, '/conversations/')
  })
  return (
    <>
      <div className={id ? 'max-md:hidden' : ''}><PageHeader title="Messages" /></div>
      <QueryView
        query={conversations}
        empty={id ? undefined : <Empty title="No conversations yet" action={<ButtonLink to="/matches">See your matches</ButtonLink>}>A chat opens when a request is accepted, or when you join a project.</Empty>}
      >
        {(page) => (
          <div className="border-line bg-surface grid overflow-hidden rounded-xl border md:h-[calc(100dvh-11rem)] md:grid-cols-[18rem_minmax(0,1fr)]">
            <nav aria-label="Conversations" className={`border-line overflow-y-auto md:border-r ${id ? 'max-md:hidden' : ''}`}>
              <ul>{page.results.map((item) => <li key={item.id}><Row item={item} /></li>)}</ul>
            </nav>
            {id ? <Thread key={id} id={id} /> : <div className="text-ink-3 hidden items-center justify-center md:flex">Choose a conversation</div>}
          </div>
        )}
      </QueryView>
    </>
  )
}

function Row({ item }: { item: Conversation }) {
  const me = useCurrentUser()
  const { last_message: last, other } = item
  if (!other) return null
  return (
    <NavLink to={`/messages/${item.id}`} className={({ isActive }) => `flex items-center gap-3 px-4 py-3 ${isActive ? 'bg-brand-soft' : 'hover:bg-raised'}`}>
      <Avatar person={other} />
      <span className="min-w-0 flex-1">
        <span className="flex items-baseline justify-between gap-2">
          <span className="truncate font-semibold">{other.full_name}</span>
          {last && <span className="text-ink-3 shrink-0 text-xs">{timeAgo(last.created_at)}</span>}
        </span>
        <span className="flex items-center justify-between gap-2">
          <span className={`truncate text-sm ${item.unread ? 'text-ink font-medium' : 'text-ink-2'}`}>
            {last ? `${last.sender === me.id ? 'You: ' : ''}${last.is_removed ? 'Message removed' : last.body}` : 'Say hello'}
          </span>
          {item.unread > 0 && <CountBadge>{item.unread}</CountBadge>}
        </span>
      </span>
    </NavLink>
  )
}

interface Outgoing {
  clientId: string
  body: string
  error?: string
}

function Thread({ id }: { id: Id }) {
  const me = useCurrentUser()
  const client = useQueryClient()
  const toast = useToast()
  const { send, isOnline } = useSocket()
  const conversation = useGet<Conversation>(`/conversations/${id}/`)
  const key = [`/conversations/${id}/messages/`]
  const history = useInfiniteQuery<MessagePage, ApiError, InfiniteData<MessagePage>, string[], string>({
    queryKey: key,
    queryFn: ({ pageParam }) => get<MessagePage>(key[0], { cursor: pageParam }),
    initialPageParam: '',
    getNextPageParam: (last) => last.next_cursor,
  })
  const [outgoing, setOutgoing] = useState<Outgoing[]>([])
  const [isTyping, setTyping] = useState(false)
  const [reported, setReported] = useState<Message | null>(null)
  const typingTimer = useRef<ReturnType<typeof setTimeout>>(undefined)
  const bottom = useRef<HTMLDivElement>(null)
  const messages = history.data ? inReadingOrder(history.data) : []
  const newest = messages.at(-1)
  const other = conversation.data?.other

  const store = (message: Message) => client.setQueryData<InfiniteData<MessagePage>>(key, (data) => data && addMessage(data, message))

  useSocketEvent((event) => {
    if (event.type === 'message.new' && event.message.conversation === id) {
      store(event.message)
      setOutgoing((all) => all.filter((item) => item.clientId !== event.client_id))
      if (event.message.sender !== me.id) setTyping(false)
    } else if (event.type === 'typing' && event.conversation === id) {
      setTyping(true)
      clearTimeout(typingTimer.current)
      typingTimer.current = setTimeout(() => setTyping(false), 4000)
    } else if (event.type === 'error' && event.client_id) {
      setOutgoing((all) => all.map((item) => (item.clientId === event.client_id ? { ...item, error: event.message } : item)))
    }
  })
  useEffect(() => () => clearTimeout(typingTimer.current), [])

  // Tell the server that the newest message was seen, while the tab is in front.
  const newestIncoming = messages.findLast((message) => message.sender !== me.id)?.id
  const markRead = useCallback(() => {
    if (!newestIncoming || document.visibilityState !== 'visible') return
    if (!send({ type: 'conversation.read', conversation: id })) {
      void post(`/conversations/${id}/read/`).then(() => refresh(client, '/conversations/', '/notifications/'), () => undefined)
    }
  }, [client, id, newestIncoming, send])
  useEffect(() => {
    markRead()
    document.addEventListener('visibilitychange', markRead)
    return () => document.removeEventListener('visibilitychange', markRead)
  }, [markRead])

  useEffect(() => {
    // Newer browsers return a promise here, so the result must not become the effect's clean-up.
    void bottom.current?.scrollIntoView({ block: 'nearest' })
  }, [newest?.id, outgoing.length, isTyping])

  const deliver = async (item: Outgoing) => {
    setOutgoing((all) => [...all.filter((o) => o.clientId !== item.clientId), { ...item, error: undefined }])
    if (send({ type: 'message.send', conversation: id, body: item.body, client_id: item.clientId })) return
    // The live connection is down, so the message goes over the normal API.
    try {
      store(await post<Message>(key[0], { body: item.body }))
      setOutgoing((all) => all.filter((o) => o.clientId !== item.clientId))
      void refresh(client, '/conversations/')
    } catch (error) {
      setOutgoing((all) => all.map((o) => (o.clientId === item.clientId ? { ...o, error: toApiError(error).message } : o)))
    }
  }

  if (conversation.error) return <div className="p-5"><ErrorState error={conversation.error} /></div>
  if (!conversation.data || !other) return <Loading />
  const readAt = conversation.data.other_last_read_at
  const seenId = messages.findLast((m) => m.sender === me.id && readAt && m.created_at <= readAt)?.id
  return (
    <section aria-label={`Chat with ${other.full_name}`} className="flex min-h-0 flex-col max-md:h-[calc(100dvh-11rem)]">
      <header className="border-line flex items-center justify-between gap-3 border-b px-3 py-2.5 sm:px-4">
        <div className="flex min-w-0 items-center gap-2">
          <span className="md:hidden"><NavLink to="/messages" aria-label="All conversations" className="text-ink-2 inline-flex size-9 items-center justify-center"><ArrowLeft className="size-5" aria-hidden /></NavLink></span>
          <PersonLine person={other} size="sm" />
        </div>
        {other.handle && <ButtonLink look="secondary" size="sm" to={`/sessions?with=${other.id}`} icon={<CalendarPlus className="size-4" aria-hidden />}><span className="max-sm:sr-only">Plan a session</span></ButtonLink>}
      </header>
      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-4" role="log" aria-label="Messages">
        {history.error && <ErrorState error={history.error} retry={() => void history.refetch()} />}
        {history.isPending && <Loading />}
        {history.hasNextPage && (
          <div className="mb-4 text-center"><Button look="quiet" size="sm" busy={history.isFetchingNextPage} onClick={() => void history.fetchNextPage()}>Show earlier messages</Button></div>
        )}
        {history.data && !messages.length && !outgoing.length && <p className="text-ink-3 py-10 text-center">Say hello, and suggest a first session.</p>}
        <ol className="flex flex-col gap-1.5">
          {messages.map((message, index) => {
            const isMine = message.sender === me.id
            const previous = messages[index - 1]
            const isNewDay = !previous || dayKey(previous.created_at) !== dayKey(message.created_at)
            return (
              <Fragment key={message.id}>
                {isNewDay && <li className="text-ink-3 my-3 text-center text-sm">{formatDay(message.created_at)}</li>}
                <li className={`group flex items-end gap-1.5 ${isMine ? 'justify-end' : ''}`}>
                  <Bubble mine={isMine} faded={message.is_removed}>
                    {message.is_removed ? 'This message was removed by a moderator.' : message.body}
                    <span className={`ml-2.5 text-xs whitespace-nowrap ${isMine ? 'text-white/75' : 'text-ink-3'}`}>{formatTime(message.created_at)}</span>
                  </Bubble>
                  {!isMine && !message.is_removed && (
                    <IconButton label="Report message" className="opacity-0 group-hover:opacity-100 focus-visible:opacity-100 max-md:opacity-60" onClick={() => setReported(message)}><Flag className="size-3.5" aria-hidden /></IconButton>
                  )}
                </li>
                {message.id === seenId && <li className="text-ink-3 text-right text-xs">Seen</li>}
              </Fragment>
            )
          })}
          {outgoing.map((item) => (
            <li key={item.clientId} className="flex flex-col items-end">
              <Bubble mine faded>{item.body}</Bubble>
              {item.error ? (
                <span className="text-bad mt-1 text-sm">{item.error} <button type="button" className="font-medium underline" onClick={() => void deliver(item)}>Try again</button></span>
              ) : (
                <span className="text-ink-3 text-xs">Sending</span>
              )}
            </li>
          ))}
        </ol>
        <p role="status" className="text-ink-3 mt-2 h-5 text-sm">{isTyping && `${other.full_name} is typing`}</p>
        <div ref={bottom} />
      </div>
      {!isOnline && <p role="status" className="text-ink-3 px-4 pb-1 text-sm">Reconnecting. You can still send messages.</p>}
      <Composer
        onSend={(body) => void deliver({ clientId: crypto.randomUUID?.() ?? String(Date.now()), body })}
        onTyping={() => send({ type: 'typing', conversation: id })}
        onTooLong={() => toast.bad('A message can have up to 4000 characters.')}
      />
      {reported && <ReportDialog target={{ type: 'MESSAGE', id: reported.id, name: `message from ${other.full_name}` }} onClose={() => setReported(null)} />}
    </section>
  )
}

function Bubble({ mine, faded, children }: { mine?: boolean; faded?: boolean; children: React.ReactNode }) {
  return (
    <div className={`max-w-[80%] rounded-2xl px-3.5 py-2 break-words whitespace-pre-wrap ${mine ? 'bg-brand rounded-br-md text-white' : 'bg-raised rounded-bl-md'} ${faded ? 'opacity-70' : ''}`}>{children}</div>
  )
}

const TYPING_EVERY = 2500

function Composer({ onSend, onTyping, onTooLong }: { onSend: (body: string) => void; onTyping: () => void; onTooLong: () => void }) {
  const [text, setText] = useState('')
  const lastTyping = useRef(0)
  const submit = () => {
    const body = text.trim()
    if (!body) return
    if (body.length > 4000) return onTooLong()
    onSend(body)
    setText('')
    lastTyping.current = 0
  }
  return (
    <form
      className="border-line flex items-end gap-2 border-t p-3"
      onSubmit={(event) => {
        event.preventDefault()
        submit()
      }}
    >
      <textarea
        aria-label="Message" placeholder="Write a message" rows={1} value={text}
        onChange={(event) => {
          setText(event.target.value)
          if (Date.now() - lastTyping.current > TYPING_EVERY) {
            lastTyping.current = Date.now()
            onTyping()
          }
        }}
        onKeyDown={(event) => {
          if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
            event.preventDefault()
            submit()
          }
        }}
        className="border-line-strong/60 bg-bg placeholder:text-ink-3 focus:border-brand-ink field-sizing-content max-h-36 min-h-10 flex-1 resize-none rounded-lg border px-3 py-2 focus:outline-none"
      />
      <Button type="submit" aria-label="Send" disabled={!text.trim()} icon={<SendHorizontal className="size-4" aria-hidden />} />
    </form>
  )
}
