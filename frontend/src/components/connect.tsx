/** What you can do with another student: connect, reply, message. */
import { MessageCircle, UserPlus } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { useRequestAction } from '@/lib/actions'
import { post } from '@/lib/api'
import { useAction } from '@/lib/query'
import type { Conversation, Id, StudentDetail } from '@/lib/types'
import { Button } from './button'
import { RequestDialog } from './request-dialog'

export function MessageButton({ userId, size, look }: { userId: Id; size?: 'sm'; look?: 'primary' | 'secondary' }) {
  const navigate = useNavigate()
  const open = useAction(() => post<Conversation>('/conversations/', { user_id: userId }), {
    refresh: ['/conversations/'], onDone: (conversation) => void navigate(`/messages/${conversation.id}`),
  })
  return (
    <Button look={look} size={size} busy={open.isPending} icon={<MessageCircle className="size-4" aria-hidden />} onClick={() => open.mutate()}>
      Message
    </Button>
  )
}

export function ConnectButtons({ student }: { student: StudentDetail }) {
  const [isOpen, setOpen] = useState(false)
  const accept = useRequestAction('accept')
  const reject = useRequestAction('reject')
  const cancel = useRequestAction('cancel')
  const { status, request_id: id } = student.relationship
  if (status === 'CONNECTED') return student.relationship.can_message ? <MessageButton userId={student.user.id} /> : null
  if (status === 'SENT')
    return <Button look="secondary" busy={cancel.isPending} onClick={() => cancel.mutate(id!)}>Cancel request</Button>
  if (status === 'RECEIVED')
    return (
      <>
        <Button busy={accept.isPending} onClick={() => accept.mutate(id!)}>Accept request</Button>
        <Button look="secondary" busy={reject.isPending} onClick={() => reject.mutate(id!)}>Decline</Button>
      </>
    )
  return (
    <>
      <Button icon={<UserPlus className="size-4" aria-hidden />} onClick={() => setOpen(true)}>Send request</Button>
      {isOpen && <RequestDialog student={student} onClose={() => setOpen(false)} />}
    </>
  )
}
