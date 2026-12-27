import { Pencil, Plus, Trash2 } from 'lucide-react'
import { useCallback, useState, type ReactNode } from 'react'
import { del, patch, post, type ApiError } from '@/lib/api'
import { useFilters } from '@/lib/hooks'
import { useAction, useGet } from '@/lib/query'
import type { Id, Page } from '@/lib/types'
import { Button, IconButton } from './button'
import { Empty, QueryView } from './feedback'
import { FormError } from './form'
import { Pagination } from './layout'
import { ConfirmButton, Modal, ModalActions } from './overlay'
import { SearchBox } from './student-filters'

/** List, search, add, edit and delete the entries of one admin directory. */
export function DirectoryTable<T extends { id: Id }, V>({ path, noun, nameOf, detailOf, blank, valuesOf, toBody, fields, isWide }: {
  path: string
  noun: string
  nameOf: (item: T) => string
  detailOf: (item: T) => ReactNode
  blank: V
  valuesOf: (item: T) => V
  toBody: (values: V) => unknown
  fields: (values: V, set: (changes: Partial<V>) => void, errors: Record<string, string>) => ReactNode
  isWide?: boolean
}) {
  const [filters, setFilters] = useFilters(['q', 'page'])
  const query = useGet<Page<T>>(path, filters)
  const search = useCallback((q: string) => setFilters({ q }), [setFilters])
  const [dialog, setDialog] = useState<{ item?: T } | null>(null)
  const refresh = ['/admin/', '/skills/', '/institutions/', '/opportunities/', '/matches/']
  const remove = useAction((id: Id) => del(`${path}${id}/`), { refresh, success: 'Deleted' })
  const save = useAction(({ item, values }: { item?: T; values: V }) => (item ? patch(`${path}${item.id}/`, toBody(values)) : post(path, toBody(values))), { refresh, quiet: true, success: 'Saved', onDone: () => setDialog(null) })
  const open = (item?: T) => {
    save.reset()
    setDialog({ item })
  }
  return (
    <>
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div className="w-full sm:w-72"><SearchBox label={`Search ${noun}`} value={filters.q} onChange={search} /></div>
        <Button icon={<Plus className="size-4" aria-hidden />} onClick={() => open()}>Add {noun}</Button>
      </div>
      <QueryView query={query} empty={<Empty title={`No ${noun} found`} />}>
        {(page) => (
          <>
            <ul className="divide-line border-line bg-surface divide-y rounded-xl border">
              {page.results.map((item) => (
                <li key={item.id} className="flex items-center gap-2 px-4 py-3">
                  <div className="min-w-0 flex-1"><p className="font-medium">{nameOf(item)}</p><div className="text-ink-2 text-sm">{detailOf(item)}</div></div>
                  <IconButton label={`Edit ${nameOf(item)}`} onClick={() => open(item)}><Pencil className="size-4" aria-hidden /></IconButton>
                  <ConfirmButton title={`Delete ${nameOf(item)}?`} body="This cannot be undone. An entry that is in use cannot be deleted." confirmLabel="Delete" onConfirm={() => remove.mutate(item.id)} trigger={(ask) => <IconButton label={`Delete ${nameOf(item)}`} onClick={ask}><Trash2 className="size-4" aria-hidden /></IconButton>} />
                </li>
              ))}
            </ul>
            <Pagination page={page} onChange={(number) => setFilters({ page: number })} />
          </>
        )}
      </QueryView>
      {dialog && (
        <EntryDialog title={`${dialog.item ? 'Edit' : 'Add'} ${noun}`} initial={dialog.item ? valuesOf(dialog.item) : blank} fields={fields} isWide={isWide} busy={save.isPending} error={save.error} onSave={(values) => save.mutate({ item: dialog.item, values })} onClose={() => setDialog(null)} />
      )}
    </>
  )
}

function EntryDialog<V>({ title, initial, fields, isWide, busy, error, onSave, onClose }: {
  title: string
  initial: V
  fields: (values: V, set: (changes: Partial<V>) => void, errors: Record<string, string>) => ReactNode
  isWide?: boolean
  busy: boolean
  error: ApiError | null
  onSave: (values: V) => void
  onClose: () => void
}) {
  const [values, setValues] = useState(initial)
  const errors = error?.fields ?? {}
  return (
    <Modal title={title} wide={isWide} onClose={onClose}>
      <form
        noValidate className="space-y-5"
        onSubmit={(event) => {
          event.preventDefault()
          onSave(values)
        }}
      >
        {!Object.keys(errors).length && <FormError>{error?.message}</FormError>}
        {fields(values, (changes) => setValues((now) => ({ ...now, ...changes })), errors)}
        <ModalActions><Button look="secondary" onClick={onClose}>Cancel</Button><Button type="submit" busy={busy}>Save</Button></ModalActions>
      </form>
    </Modal>
  )
}
