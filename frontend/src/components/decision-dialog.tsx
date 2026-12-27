import { useState } from 'react'
import type { ApiError } from '@/lib/api'
import { Button } from './button'
import { FormError, Textarea } from './form'
import { Modal, ModalActions } from './overlay'

/** Asks an administrator for a reason before a decision that affects someone. */
export function DecisionDialog({ title, label, confirmLabel, danger, optional, busy, error, onConfirm, onClose }: {
  title: string
  label: string
  confirmLabel: string
  danger?: boolean
  optional?: boolean
  busy?: boolean
  error?: ApiError | null
  onConfirm: (note: string) => void
  onClose: () => void
}) {
  const [note, setNote] = useState('')
  return (
    <Modal title={title} onClose={onClose}>
      <form
        className="space-y-5"
        onSubmit={(event) => {
          event.preventDefault()
          onConfirm(note.trim())
        }}
      >
        <FormError>{error?.message}</FormError>
        <Textarea label={label} optional={optional} rows={3} maxLength={300} value={note} onChange={(e) => setNote(e.target.value)} />
        <ModalActions>
          <Button look="secondary" onClick={onClose}>Cancel</Button>
          <Button type="submit" look={danger ? 'danger' : 'primary'} busy={busy} disabled={!optional && !note.trim()}>{confirmLabel}</Button>
        </ModalActions>
      </form>
    </Modal>
  )
}
