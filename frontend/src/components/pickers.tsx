import { Search } from 'lucide-react'
import { useId, useState } from 'react'
import { useDebounced } from '@/lib/hooks'
import { useGet } from '@/lib/query'
import type { Institution, Named, Page, Skill } from '@/lib/types'

/** Search a directory on the server and choose one entry. */
function SearchPicker<T extends Named>({
  path, detail, noResults, label, value, onChange, error, exclude = [], placeholder, hideLabel,
}: {
  path: string
  detail: (item: T) => string
  noResults: string
  label: string
  value: Named | null
  onChange: (item: T | null) => void
  error?: string
  exclude?: string[]
  placeholder?: string
  hideLabel?: boolean
}) {
  const id = useId()
  const [text, setText] = useState('')
  const [isOpen, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const query = useDebounced(text.trim(), 200)
  const results = useGet<Page<T>>(path, { q: query, page_size: 20 }, { enabled: isOpen })
  const options = (results.data?.results ?? []).filter((item) => !exclude.includes(item.id))

  const choose = (item: T) => {
    onChange(item)
    setText('')
    setOpen(false)
  }
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className={hideLabel ? 'sr-only' : 'text-sm font-medium'}>
        {label}
      </label>
      <div className="relative">
        <Search className="text-ink-3 pointer-events-none absolute top-3 left-3 size-4" aria-hidden />
        <input
          id={id}
          role="combobox"
          aria-expanded={isOpen}
          aria-controls={`${id}-list`}
          aria-activedescendant={isOpen && options[active] ? `${id}-${active}` : undefined}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? `${id}-error` : undefined}
          autoComplete="off"
          placeholder={placeholder}
          value={isOpen ? text : (value?.name ?? '')}
          onFocus={() => setOpen(true)}
          onBlur={() => setOpen(false)}
          onChange={(event) => {
            setText(event.target.value)
            setOpen(true)
            setActive(0)
            if (!event.target.value && value) onChange(null)
          }}
          onKeyDown={(event) => {
            if (event.key === 'ArrowDown') setActive((n) => Math.min(n + 1, options.length - 1))
            else if (event.key === 'ArrowUp') setActive((n) => Math.max(n - 1, 0))
            else if (event.key === 'Enter' && isOpen && options[active]) choose(options[active])
            else if (event.key === 'Escape' && isOpen) setOpen(false)
            else return
            event.preventDefault()
            event.stopPropagation()
          }}
          className={`bg-bg focus:border-brand-ink focus-visible:ring-brand-ink/40 placeholder:text-ink-3 h-10 w-full rounded-lg border pr-3 pl-9 focus:outline-none focus-visible:ring-2 ${error ? 'border-bad' : 'border-line-strong/60'}`}
        />
        {isOpen && (
          <ul
            id={`${id}-list`}
            role="listbox"
            aria-label={label}
            className="border-line bg-raised shadow-pop absolute z-20 mt-1 max-h-60 w-full overflow-y-auto rounded-lg border p-1"
          >
            {options.map((item, index) => (
              <li
                key={item.id}
                id={`${id}-${index}`}
                role="option"
                aria-selected={index === active}
                // mousedown runs before blur closes the list
                onMouseDown={(event) => {
                  event.preventDefault()
                  choose(item)
                }}
                onMouseEnter={() => setActive(index)}
                className={`flex cursor-pointer justify-between gap-3 rounded-md px-2.5 py-1.5 text-sm ${index === active ? 'bg-brand-soft' : ''}`}
              >
                {item.name}
                <span className="text-ink-3 shrink-0">{detail(item)}</span>
              </li>
            ))}
            {!options.length && (
              <li className="text-ink-3 px-2.5 py-2 text-sm">
                {results.isFetching ? 'Searching' : noResults}
              </li>
            )}
          </ul>
        )}
      </div>
      {error && (
        <p id={`${id}-error`} className="text-bad text-sm">
          {error}
        </p>
      )}
    </div>
  )
}


type PickerProps<T> = Pick<
  Parameters<typeof SearchPicker<T & Named>>[0],
  'label' | 'value' | 'onChange' | 'error' | 'exclude' | 'placeholder' | 'hideLabel'
>

export function SkillPicker(props: PickerProps<Skill>) {
  return (
    <SearchPicker<Skill>
      path="/skills/" detail={(skill) => skill.category} noResults="No skill has that name"
      placeholder="Search skills" {...props}
    />
  )
}

export function CollegePicker(props: PickerProps<Institution>) {
  return (
    <SearchPicker<Institution>
      path="/institutions/" detail={(college) => college.city} noResults="We do not have that college yet"
      placeholder="Search by name or city" {...props}
    />
  )
}
