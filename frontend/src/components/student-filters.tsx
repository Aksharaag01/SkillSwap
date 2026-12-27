import { Search, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { LEVELS } from '@/lib/format'
import { useGet } from '@/lib/query'
import type { Institution, Named, Page } from '@/lib/types'
import { Button } from './button'
import { optionsOf } from './form'
import { CollegePicker, SkillPicker } from './pickers'

export const STUDENT_FILTERS = ['q', 'skill', 'level', 'college', 'department', 'page', 'skill_name', 'college_name'] as const
export type StudentFilterValues = Record<(typeof STUDENT_FILTERS)[number], string>

/** What the API needs, without the names that are kept only for display. */
export const studentParams = ({ q, skill, level, college, department, page }: StudentFilterValues) => ({ q, skill, level, college, department, page })

const selectClass = 'border-line-strong/60 bg-bg focus:border-brand-ink h-10 w-full rounded-lg border px-3 focus:outline-none'

export function SearchBox({ value, onChange, label }: { value: string; onChange: (value: string) => void; label: string }) {
  const [text, setText] = useState(value)
  const [seen, setSeen] = useState(value)
  const [sent, setSent] = useState(value)
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined)
  useEffect(() => () => clearTimeout(timer.current), [])
  // The value also changes from outside, for example with Clear. The box then follows it.
  if (value !== seen) {
    setSeen(value)
    if (value !== sent) {
      setText(value)
      setSent(value)
    }
  }
  const type = (next: string) => {
    setText(next)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => {
      setSent(next)
      onChange(next)
    }, 300)
  }
  return (
    <div className="relative">
      <Search className="text-ink-3 pointer-events-none absolute top-3 left-3 size-4" aria-hidden />
      <input
        type="search" aria-label={label} placeholder={label} value={text} onChange={(event) => type(event.target.value)}
        className="border-line-strong/60 bg-bg placeholder:text-ink-3 focus:border-brand-ink h-10 w-full rounded-lg border pr-3 pl-9 focus:outline-none"
      />
    </div>
  )
}

export function FilterSelect({ label, value, onChange, options }: { label: string; value: string; onChange: (value: string) => void; options: readonly (readonly [string, string])[] }) {
  return (
    <select aria-label={label} value={value} onChange={(event) => onChange(event.target.value)} className={selectClass}>
      <option value="">{label}</option>
      {options.map(([key, text]) => <option key={key} value={key}>{text}</option>)}
    </select>
  )
}

export function StudentFilters({ values, onChange }: { values: StudentFilterValues; onChange: (changes: Partial<StudentFilterValues>) => void }) {
  const departments = useGet<Named[]>('/departments/', undefined, { staleTime: Infinity }).data ?? []
  // A shared link can hold the college id without its name.
  const colleges = useGet<Page<Institution>>('/institutions/', { page_size: 50 }, { enabled: !!values.college && !values.college_name })
  const collegeName = values.college_name || colleges.data?.results.find((c) => c.id === values.college)?.name || 'Chosen college'
  const isFiltered = !!(values.q || values.skill || values.level || values.college || values.department)
  return (
    <div className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-[1.3fr_1.2fr_1fr_1.2fr_1.2fr_auto]">
      <SearchBox label="Name or skill" value={values.q} onChange={(q) => onChange({ q })} />
      <SkillPicker
        hideLabel label="Can teach" placeholder="Can teach" value={values.skill ? { id: values.skill, name: values.skill_name || 'Chosen skill' } : null}
        onChange={(skill) => onChange({ skill: skill?.id ?? '', skill_name: skill?.name ?? '' })}
      />
      <FilterSelect
        label="Any level" value={values.level} onChange={(level) => onChange({ level })}
        options={optionsOf(LEVELS).map(([key, name]) => [key, key === '4' ? name : `${name} or above`] as const)}
      />
      <CollegePicker
        hideLabel label="College" placeholder="Any college" value={values.college ? { id: values.college, name: collegeName } : null}
        onChange={(college) => onChange({ college: college?.id ?? '', college_name: college?.name ?? '' })}
      />
      <FilterSelect label="Any branch" value={values.department} onChange={(department) => onChange({ department })} options={departments.map((d) => [d.id, d.name] as const)} />
      {isFiltered && (
        <Button look="quiet" icon={<X className="size-4" aria-hidden />} onClick={() => onChange(Object.fromEntries(STUDENT_FILTERS.map((name) => [name, ''])))}>Clear</Button>
      )}
    </div>
  )
}
