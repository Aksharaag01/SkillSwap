import { useState } from 'react'
import { post } from '@/lib/api'
import { useAction } from '@/lib/query'
import type { Id, Report } from '@/lib/types'
import { Button } from './button'
import { Select, Textarea } from './form'
import { Modal, ModalActions } from './overlay'

export const REPORT_REASONS: Record<string, string> = {
  SPAM: 'Spam', HARASSMENT: 'Harassment', FAKE: 'Fake profile or claim', INAPPROPRIATE: 'Inappropriate content', OTHER: 'Something else',
}

export interface ReportTarget {
  type: Report['target_type']
  id: Id
  name: string
}

export function ReportDialog({ target, onClose }: { target: ReportTarget; onClose: () => void }) {
  const [reason, setReason] = useState('SPAM')
  const [details, setDetails] = useState('')
  const send = useAction(() => post('/reports/', { target_type: target.type, target_id: target.id, reason, details }), {
    success: 'Thank you. A moderator will look at your report.', onDone: onClose,
  })
  return (
    <Modal title={`Report ${target.name}`} onClose={onClose}>
      <div className="space-y-5">
        <Select label="What is wrong?" value={reason} onChange={(e) => setReason(e.target.value)} options={Object.entries(REPORT_REASONS)} />
        <Textarea label="Details" optional maxLength={1000} value={details} onChange={(e) => setDetails(e.target.value)} hint="The person you report does not see who reported them." />
        <ModalActions>
          <Button look="secondary" onClick={onClose}>Cancel</Button>
          <Button busy={send.isPending} onClick={() => send.mutate()}>Send report</Button>
        </ModalActions>
      </div>
    </Modal>
  )
}
