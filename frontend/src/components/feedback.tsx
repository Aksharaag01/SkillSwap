import type { UseQueryResult } from '@tanstack/react-query'
import { LoaderCircle, RotateCcw } from 'lucide-react'
import type { ReactNode } from 'react'
import type { ApiError } from '@/lib/api'
import { Button } from './button'

export function Loading({ label = 'Loading' }: { label?: string }) {
  return (
    <div role="status" className="text-ink-3 flex items-center justify-center gap-2.5 py-16 text-sm">
      <LoaderCircle className="size-5 animate-spin" aria-hidden />
      {label}
    </div>
  )
}

export function Empty({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="border-line flex flex-col items-center rounded-xl border border-dashed px-6 py-12 text-center">
      <h3 className="text-base">{title}</h3>
      {children && <p className="text-ink-2 mt-1.5 max-w-md text-sm">{children}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  )
}

export function ErrorState({ error, retry }: { error: ApiError; retry?: () => void }) {
  return (
    <div role="alert" className="border-line flex flex-col items-center rounded-xl border px-6 py-12 text-center">
      <h3 className="text-base">{error.status === 404 ? 'This page is not available' : 'This did not load'}</h3>
      <p className="text-ink-2 mt-1.5 max-w-md text-sm">
        {error.status === 404 ? 'It may have been removed, or it may be private.' : error.message}
      </p>
      {retry && error.status !== 404 && (
        <Button look="secondary" size="sm" className="mt-5" icon={<RotateCcw className="size-4" />} onClick={retry}>
          Try again
        </Button>
      )}
    </div>
  )
}

/** Shows the loading, error and empty states of a query, then its data. */
export function QueryView<T>({
  query, children, empty, isEmpty,
}: {
  query: UseQueryResult<T, ApiError>
  children: (data: T) => ReactNode
  empty?: ReactNode
  isEmpty?: (data: T) => boolean
}) {
  if (query.data !== undefined) {
    const none = isEmpty
      ? isEmpty(query.data)
      : Array.isArray(query.data)
        ? !query.data.length
        : (query.data as { count?: number } | null)?.count === 0
    return <>{empty && none ? empty : children(query.data)}</>
  }
  if (query.error) return <ErrorState error={query.error} retry={() => void query.refetch()} />
  return <Loading />
}
