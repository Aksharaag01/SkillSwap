/** Actions that several pages share. */
import { post } from './api'
import { useAction } from './query'
import type { Id } from './types'

export function useRequestAction(action: 'accept' | 'reject' | 'cancel') {
  return useAction((id: Id) => post(`/requests/${id}/${action}/`), {
    refresh: ['/requests/', '/students/', '/connections/', '/conversations/', '/matches/'],
    success: { accept: 'Request accepted. You can now chat.', reject: 'Request declined', cancel: 'Request cancelled' }[action],
  })
}

export function useInvitationAction(action: 'accept' | 'reject' | 'cancel') {
  return useAction((id: Id) => post(`/project-invitations/${id}/${action}/`), {
    refresh: ['/project-invitations/', '/projects/', '/matches/', '/connections/'],
    success: { accept: 'Accepted', reject: 'Declined', cancel: 'Cancelled' }[action],
  })
}
