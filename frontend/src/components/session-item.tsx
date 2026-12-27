import { MapPin, Video } from 'lucide-react'
import { useState } from 'react'
import { post } from '@/lib/api'
import { useCurrentUser } from '@/lib/auth'
import { formatRange, safeUrl } from '@/lib/format'
import { useNow } from '@/lib/hooks'
import { useAction } from '@/lib/query'
import type { LearningSession, SessionStatus } from '@/lib/types'
import { Button, buttonClass } from './button'
import { Badge, PersonLine } from './data'
import { ConfirmButton } from './overlay'
import { RescheduleDialog } from './session-dialog'

export const SESSION_STALE = ['/sessions/', '/reviews/', '/reputation/', '/portfolios/']
const badges: Record<SessionStatus, { text: string; tone: 'warn' | 'good' | 'plain' }> = {
  PROPOSED: { text: 'Waiting for a reply', tone: 'warn' }, ACCEPTED: { text: 'Planned', tone: 'good' },
  COMPLETED: { text: 'Completed', tone: 'good' }, REJECTED: { text: 'Declined', tone: 'plain' }, CANCELLED: { text: 'Cancelled', tone: 'plain' },
}

function useSessionAction(action: 'accept' | 'reject' | 'cancel' | 'confirm') {
  return useAction((id: string) => post<LearningSession>(`/sessions/${id}/${action}/`), {
    refresh: SESSION_STALE,
    success: (session) =>
      ({
        accept: 'Session accepted', reject: 'Session declined', cancel: 'Session cancelled',
        confirm: session.status === 'COMPLETED' ? 'Session completed' : 'Confirmed. It counts when the other person confirms too.',
      })[action],
  })
}

export function SessionItem({ session }: { session: LearningSession }) {
  const me = useCurrentUser()
  const other = session.organizer.id === me.id ? session.partner : session.organizer
  const accept = useSessionAction('accept')
  const reject = useSessionAction('reject')
  const cancel = useSessionAction('cancel')
  const confirm = useSessionAction('confirm')
  const [isRescheduling, setRescheduling] = useState(false)
  const isBusy = accept.isPending || reject.isPending || cancel.isPending || confirm.isPending
  const now = useNow()
  const hasEnded = new Date(session.ends_at).getTime() <= now
  const hasStarted = new Date(session.starts_at).getTime() <= now
  const isOpen = session.status === 'PROPOSED' || (session.status === 'ACCEPTED' && !hasStarted)
  const teaching = { ME: `You teach ${session.skill.name}`, THEM: `You learn ${session.skill.name}`, BOTH: `You practise ${session.skill.name} together` }[session.teaching]
  const badge = badges[session.status]
  const meeting = safeUrl(session.meeting_url)
  return (
    <article className="border-line bg-surface rounded-xl border p-5">
      <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-3">
        <div className="min-w-0 flex-1 basis-72">
          <h3 className="text-[17px]">{session.topic}</h3>
          <p className="mt-0.5">{formatRange(session.starts_at, session.ends_at)}</p>
          <p className="text-ink-2 mt-0.5 text-sm">{teaching}</p>
        </div>
        <Badge tone={badge.tone}>{session.status === 'PROPOSED' && session.needs_my_response ? 'Needs your reply' : session.status === 'ACCEPTED' && hasEnded ? 'Did it happen?' : badge.text}</Badge>
      </div>
      {session.agenda && <p className="text-ink-2 mt-3 break-words whitespace-pre-line">{session.agenda}</p>}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <PersonLine
          person={other} size="sm"
          detail={
            <span className="flex items-center gap-1.5">
              {session.mode === 'ONLINE' ? <Video className="size-3.5" aria-hidden /> : <MapPin className="size-3.5" aria-hidden />}
              {session.mode === 'ONLINE' ? 'Online' : session.location || 'In person'}
            </span>
          }
        />
        <div className="flex flex-wrap items-center gap-2">
          {session.status === 'ACCEPTED' && !hasEnded && meeting && (
            <a href={meeting} target="_blank" rel="noreferrer noopener" className={buttonClass('primary', 'sm')}>Join the call</a>
          )}
          {session.status === 'PROPOSED' && session.needs_my_response && (
            <>
              <Button size="sm" disabled={isBusy} onClick={() => accept.mutate(session.id)}>Accept</Button>
              <Button size="sm" look="secondary" disabled={isBusy} onClick={() => reject.mutate(session.id)}>Decline</Button>
            </>
          )}
          {isOpen && <Button size="sm" look="secondary" disabled={isBusy} onClick={() => setRescheduling(true)}>Suggest new time</Button>}
          {(isOpen && !session.needs_my_response) || (session.status === 'ACCEPTED' && hasEnded && !session.confirmed_by_me && !session.confirmed_by_other) ? (
            <ConfirmButton
              title={hasEnded ? 'Did this session not take place?' : 'Cancel this session?'} confirmLabel={hasEnded ? 'It did not happen' : 'Cancel session'} onConfirm={() => cancel.mutate(session.id)}
              body={`${other.full_name} gets a notification.`}
              trigger={(open) => <Button size="sm" look="quiet" disabled={isBusy} onClick={open}>{hasEnded ? 'It did not happen' : 'Cancel session'}</Button>}
            />
          ) : null}
          {session.status === 'ACCEPTED' && hasEnded && (
            session.confirmed_by_me
              ? <p className="text-ink-2 text-sm">Waiting for {other.full_name} to confirm</p>
              : <Button size="sm" disabled={isBusy} onClick={() => confirm.mutate(session.id)}>Confirm it took place</Button>
          )}
        </div>
      </div>
      {isRescheduling && <RescheduleDialog session={session} onClose={() => setRescheduling(false)} />}
    </article>
  )
}
