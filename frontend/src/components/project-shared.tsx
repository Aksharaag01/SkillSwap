import { useState } from 'react'
import { post } from '@/lib/api'
import { useAction } from '@/lib/query'
import type { Id, Person } from '@/lib/types'
import { Button } from './button'
import { FormError, Input, Textarea } from './form'
import { Modal, ModalActions } from './overlay'

const STALE = ['/projects/', '/project-invitations/', '/matches/']

/** Ask to join a project, or invite someone to it. Both send a role and a message. */
export function JoinDialog({ projectId, title, invitee, onClose }: { projectId: Id; title: string; invitee?: Person; onClose: () => void }) {
  const [role, setRole] = useState('')
  const [message, setMessage] = useState('')
  const send = useAction(
    () => post(`/projects/${projectId}/${invitee ? 'invite' : 'join'}/`, { role, message, ...(invitee && { user_id: invitee.id }) }),
    { refresh: STALE, quiet: true, onDone: onClose, success: invitee ? `${invitee.full_name} is invited` : 'Request sent to the project lead' },
  )
  return (
    <Modal title={invitee ? `Invite ${invitee.full_name}` : `Ask to join ${title}`} onClose={onClose}>
      <form
        className="space-y-5"
        onSubmit={(event) => {
          event.preventDefault()
          send.mutate()
        }}
      >
        <FormError>{send.error?.message}</FormError>
        <Input label={invitee ? 'Their role' : 'The role you want'} optional maxLength={80} placeholder="Backend developer" value={role} onChange={(e) => setRole(e.target.value)} />
        <Textarea
          label="Message" optional maxLength={500} value={message} onChange={(e) => setMessage(e.target.value)}
          placeholder={invitee ? 'Say what you need help with.' : 'Say what you can do for the team.'}
        />
        <ModalActions>
          <Button look="secondary" onClick={onClose}>Cancel</Button>
          <Button type="submit" busy={send.isPending}>{invitee ? 'Send invitation' : 'Send request'}</Button>
        </ModalActions>
      </form>
    </Modal>
  )
}
