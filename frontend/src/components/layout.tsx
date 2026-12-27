import { ChevronLeft, ChevronRight } from 'lucide-react'
import type { ReactNode } from 'react'
import { useTitle } from '@/lib/hooks'
import type { Page } from '@/lib/types'
import { Button } from './button'

export function PageHeader({
  title, children, actions, documentTitle,
}: {
  title: ReactNode
  children?: ReactNode
  actions?: ReactNode
  documentTitle?: string
}) {
  useTitle(documentTitle ?? (typeof title === 'string' ? title : ''))
  return (
    <header className="mb-7 flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
      <div className="min-w-0">
        <h1 className="text-2xl sm:text-[28px]">{title}</h1>
        {children && <div className="text-ink-2 mt-1.5 max-w-2xl">{children}</div>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </header>
  )
}

export function Card({
  title, action, children, className = '',
}: {
  title?: ReactNode
  action?: ReactNode
  children: ReactNode
  className?: string
}) {
  return (
    <section className={`border-line bg-surface rounded-xl border p-5 ${className}`}>
      {title && (
        <div className="mb-4 flex items-center justify-between gap-4">
          <h2 className="text-lg">{title}</h2>
          {action}
        </div>
      )}
      {children}
    </section>
  )
}

export function Tabs<T extends string>({
  label, tabs, value, onChange,
}: {
  label: string
  tabs: readonly { value: T; label: string; count?: number }[]
  value: T
  onChange: (value: T) => void
}) {
  return (
    <div role="group" aria-label={label} className="border-line mb-6 flex gap-1 overflow-x-auto border-b">
      {tabs.map((tab) => (
        <button
          key={tab.value}
          type="button"
          aria-pressed={tab.value === value}
          onClick={() => onChange(tab.value)}
          className={`-mb-px flex items-center gap-2 border-b-2 px-3 py-2.5 text-[15px] font-medium whitespace-nowrap transition-colors ${
            tab.value === value ? 'border-brand-ink text-ink' : 'text-ink-2 hover:text-ink border-transparent'
          }`}
        >
          {tab.label}
          {!!tab.count && <CountBadge>{tab.count}</CountBadge>}
        </button>
      ))}
    </div>
  )
}

export function CountBadge({ children }: { children: ReactNode }) {
  return (
    <span className="bg-brand min-w-5 rounded-full px-1.5 text-center text-xs leading-5 font-semibold text-white tabular-nums">
      {children}
    </span>
  )
}

export function Pagination({ page, onChange }: { page: Page<unknown>; onChange: (page: string) => void }) {
  if (page.total_pages <= 1) return null
  return (
    <nav aria-label="Pages" className="mt-8 flex items-center justify-center gap-4">
      <Button
        look="secondary" size="sm" disabled={page.page <= 1} icon={<ChevronLeft className="size-4" />}
        onClick={() => onChange(String(page.page - 1))}
      >
        Previous
      </Button>
      <span className="text-ink-2 text-sm tabular-nums">
        Page {page.page} of {page.total_pages}
      </span>
      <Button
        look="secondary" size="sm" disabled={page.page >= page.total_pages}
        onClick={() => onChange(String(page.page + 1))}
      >
        Next
        <ChevronRight className="size-4" />
      </Button>
    </nav>
  )
}
