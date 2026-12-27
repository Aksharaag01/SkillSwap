import { X } from 'lucide-react'
import { useEffect, useId, useRef, useState, type ReactNode } from 'react'
import { Button, IconButton } from './button'

/** A modal built on <dialog>, which traps focus and closes on Escape. Render it only while open. */
export function Modal({
  title, onClose, children, wide,
}: {
  title: string
  onClose: () => void
  children: ReactNode
  wide?: boolean
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const id = useId()
  useEffect(() => {
    const dialog = ref.current
    dialog?.showModal()
    return () => dialog?.close()
  }, [])
  return (
    <dialog
      ref={ref}
      aria-labelledby={id}
      onCancel={(event) => {
        event.preventDefault()
        onClose()
      }}
      onMouseDown={(event) => event.target === ref.current && onClose()}
      className={`border-line bg-surface text-ink shadow-pop m-auto max-h-[calc(100dvh-2rem)] w-[calc(100%-2rem)] overflow-hidden rounded-2xl border p-0 open:flex ${wide ? 'max-w-2xl' : 'max-w-lg'}`}
    >
      <div className="flex min-h-0 w-full flex-col">
        <header className="border-line flex items-center justify-between gap-4 border-b py-3 pr-3 pl-6">
          <h2 id={id} className="text-lg">
            {title}
          </h2>
          <IconButton label="Close" onClick={onClose}>
            <X className="size-5" aria-hidden />
          </IconButton>
        </header>
        <div className="overflow-y-auto px-6 py-5">{children}</div>
      </div>
    </dialog>
  )
}

export function ModalActions({ children }: { children: ReactNode }) {
  return <div className="mt-6 flex flex-wrap justify-end gap-2">{children}</div>
}

/** A button that asks before it acts. For actions that are hard to undo. */
export function ConfirmButton({
  title, body, confirmLabel, onConfirm, trigger,
}: {
  title: string
  body: ReactNode
  confirmLabel: string
  onConfirm: () => void
  trigger: (open: () => void) => ReactNode
}) {
  const [isOpen, setOpen] = useState(false)
  return (
    <>
      {trigger(() => setOpen(true))}
      {isOpen && (
        <Modal title={title} onClose={() => setOpen(false)}>
          <p className="text-ink-2">{body}</p>
          <ModalActions>
            <Button look="secondary" onClick={() => setOpen(false)}>
              Keep it
            </Button>
            <Button
              look="danger"
              onClick={() => {
                setOpen(false)
                onConfirm()
              }}
            >
              {confirmLabel}
            </Button>
          </ModalActions>
        </Modal>
      )}
    </>
  )
}
