import { useId, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes, type TextareaHTMLAttributes } from 'react'

const control =
  'w-full rounded-lg border bg-bg px-3 text-ink placeholder:text-ink-3 transition-colors focus:border-brand-ink focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-ink/40 disabled:opacity-60'
const border = (error?: string) => (error ? 'border-bad' : 'border-line-strong/60')

interface FieldProps {
  label: string
  hint?: ReactNode
  error?: string
  optional?: boolean
}

/** Label, hint and error, linked to the control for screen readers. */
function Field({
  label, hint, error, optional, children,
}: FieldProps & { children: (props: { id: string; 'aria-describedby'?: string; 'aria-invalid'?: true }) => ReactNode }) {
  const id = useId()
  const describedBy = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ')
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="text-sm font-medium">
        {label}
        {optional && <span className="text-ink-3 font-normal"> (optional)</span>}
      </label>
      {children({ id, 'aria-describedby': describedBy || undefined, 'aria-invalid': error ? true : undefined })}
      {hint && (
        <p id={`${id}-hint`} className="text-ink-3 text-sm">
          {hint}
        </p>
      )}
      {error && (
        <p id={`${id}-error`} className="text-bad text-sm">
          {error}
        </p>
      )}
    </div>
  )
}

const split = <T extends FieldProps>({ label, hint, error, optional, ...rest }: T) => ({
  field: { label, hint, error, optional },
  rest,
})

export function Input(props: FieldProps & InputHTMLAttributes<HTMLInputElement>) {
  const { field, rest } = split(props)
  return (
    <Field {...field}>
      {(aria) => <input {...aria} {...rest} className={`${control} ${border(field.error)} h-10`} />}
    </Field>
  )
}

export function Textarea(props: FieldProps & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  const { field, rest } = split(props)
  return (
    <Field {...field}>
      {(aria) => <textarea rows={4} {...aria} {...rest} className={`${control} ${border(field.error)} py-2`} />}
    </Field>
  )
}

export function Select({
  options, placeholder, ...props
}: FieldProps & {
  options: readonly (readonly [string | number, string])[]
  placeholder?: string
} & SelectHTMLAttributes<HTMLSelectElement>) {
  const { field, rest } = split(props)
  return (
    <Field {...field}>
      {(aria) => (
        <select {...aria} {...rest} className={`${control} ${border(field.error)} h-10`}>
          {placeholder !== undefined && <option value="">{placeholder}</option>}
          {options.map(([value, text]) => (
            <option key={value} value={value}>
              {text}
            </option>
          ))}
        </select>
      )}
    </Field>
  )
}

/** Record<value, label> to the [value, label] pairs that Select takes. */
export const optionsOf = (record: Record<string | number, string>) => Object.entries(record)

export function Toggle({
  label, hint, checked, onChange, disabled,
}: {
  label: string
  hint?: string
  checked: boolean
  onChange: (checked: boolean) => void
  disabled?: boolean
}) {
  const id = useId()
  return (
    <div className="flex items-start justify-between gap-6 py-3">
      <div>
        <label htmlFor={id} className="font-medium">
          {label}
        </label>
        {hint && (
          <p id={`${id}-hint`} className="text-ink-2 text-sm">
            {hint}
          </p>
        )}
      </div>
      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={checked}
        aria-describedby={hint ? `${id}-hint` : undefined}
        disabled={disabled}
        onClick={() => onChange(!checked)}
        className={`relative mt-0.5 h-6 w-11 shrink-0 rounded-full transition-colors disabled:opacity-60 ${checked ? 'bg-brand' : 'bg-line-strong/70'}`}
      >
        <span
          className={`absolute top-1 left-1 size-4 rounded-full bg-white transition-transform ${checked ? 'translate-x-5' : ''}`}
        />
      </button>
    </div>
  )
}

/** Choose several values from a short list. */
export function ChoiceChips<T extends string>({
  label, options, value, onChange, single,
}: {
  label: string
  options: readonly (readonly [T, string])[]
  value: readonly T[]
  onChange: (value: T[]) => void
  single?: boolean
}) {
  const toggle = (item: T) => {
    if (single) onChange([item])
    else onChange(value.includes(item) ? value.filter((v) => v !== item) : [...value, item])
  }
  return (
    <fieldset>
      <legend className="mb-2 text-sm font-medium">{label}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map(([item, text]) => (
          <button
            key={item}
            type="button"
            aria-pressed={value.includes(item)}
            onClick={() => toggle(item)}
            className={`rounded-lg border px-3 py-1.5 text-sm transition-colors ${
              value.includes(item)
                ? 'border-brand-ink bg-brand-soft text-brand-ink font-medium'
                : 'border-line-strong/60 text-ink-2 hover:bg-raised hover:text-ink'
            }`}
          >
            {text}
          </button>
        ))}
      </div>
    </fieldset>
  )
}

export function FormError({ children }: { children?: ReactNode }) {
  if (!children) return null
  return (
    <p role="alert" className="bg-bad-soft text-bad rounded-lg px-3.5 py-2.5 text-sm">
      {children}
    </p>
  )
}
