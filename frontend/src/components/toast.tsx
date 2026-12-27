import { CircleAlert, CircleCheck, Info, X } from 'lucide-react'
import { createContext, useCallback, useContext, useMemo, useRef, useState, type ReactNode } from 'react'
import { Link } from 'react-router'

type Tone = 'good' | 'bad' | 'info'
interface Item {
  id: number
  tone: Tone
  text: string
  link?: string
}
interface ToastValue {
  good: (text: string) => void
  bad: (text: string) => void
  info: (text: string, link?: string) => void
}

const Context = createContext<ToastValue | null>(null)
const icons = { good: CircleCheck, bad: CircleAlert, info: Info }
const colors = { good: 'text-good', bad: 'text-bad', info: 'text-info' }

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Item[]>([])
  const nextId = useRef(0)
  const remove = useCallback((id: number) => setItems((all) => all.filter((item) => item.id !== id)), [])
  const add = useCallback(
    (tone: Tone, text: string, link?: string) => {
      const id = ++nextId.current
      setItems((all) => [...all.slice(-2), { id, tone, text, link }])
      setTimeout(() => remove(id), tone === 'bad' ? 8000 : 5000)
    },
    [remove],
  )
  const value = useMemo(
    () => ({
      good: (text: string) => add('good', text),
      bad: (text: string) => add('bad', text),
      info: (text: string, link?: string) => add('info', text, link),
    }),
    [add],
  )
  return (
    <Context.Provider value={value}>
      {children}
      <div
        role="status"
        aria-live="polite"
        className="pointer-events-none fixed inset-x-4 bottom-20 z-50 flex flex-col items-end gap-2 lg:bottom-6"
      >
        {items.map(({ id, tone, text, link }) => {
          const Icon = icons[tone]
          return (
            <div
              key={id}
              className="border-line bg-raised shadow-pop pointer-events-auto flex w-full max-w-sm items-start gap-3 rounded-xl border p-3.5 text-sm"
            >
              <Icon className={`mt-0.5 size-4 shrink-0 ${colors[tone]}`} aria-hidden />
              {link ? (
                <Link to={link} onClick={() => remove(id)} className="min-w-0 flex-1 hover:underline">
                  {text}
                </Link>
              ) : (
                <p className="min-w-0 flex-1">{text}</p>
              )}
              <button onClick={() => remove(id)} aria-label="Dismiss" className="text-ink-3 hover:text-ink">
                <X className="size-4" aria-hidden />
              </button>
            </div>
          )
        })}
      </div>
    </Context.Provider>
  )
}

export function useToast() {
  const value = useContext(Context)
  if (!value) throw new Error('useToast needs ToastProvider')
  return value
}
