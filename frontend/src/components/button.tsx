import { LoaderCircle } from 'lucide-react'
import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { Link, type LinkProps } from 'react-router'

type Look = 'primary' | 'secondary' | 'quiet' | 'danger'
type Size = 'md' | 'sm'

const looks: Record<Look, string> = {
  primary: 'bg-brand text-white hover:bg-brand-hover',
  secondary: 'border border-line-strong/60 bg-surface text-ink hover:bg-raised',
  quiet: 'text-ink-2 hover:bg-raised hover:text-ink',
  danger: 'bg-bad-solid text-white hover:opacity-90',
}
const sizes: Record<Size, string> = { md: 'h-10 px-4 text-[15px]', sm: 'h-8 px-3 text-sm' }

export const buttonClass = (look: Look = 'primary', size: Size = 'md', extra = '') =>
  `inline-flex shrink-0 items-center justify-center gap-2 rounded-lg font-medium whitespace-nowrap transition-colors disabled:cursor-not-allowed disabled:opacity-55 ${looks[look]} ${sizes[size]} ${extra}`

interface Common {
  look?: Look
  size?: Size
  icon?: ReactNode
}

export function Button({
  look, size, icon, busy, children, className, disabled, type = 'button', ...rest
}: Common & { busy?: boolean } & ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type={type}
      className={buttonClass(look, size, className)}
      disabled={disabled || busy}
      aria-busy={busy || undefined}
      {...rest}
    >
      {busy ? <LoaderCircle className="size-4 animate-spin" aria-hidden /> : icon}
      {children}
    </button>
  )
}

export function ButtonLink({ look, size, icon, children, className, ...rest }: Common & LinkProps) {
  return (
    <Link className={buttonClass(look, size, className as string)} {...rest}>
      {icon}
      {children}
    </Link>
  )
}

/** A square button with an icon only. `label` is read by screen readers and shown on hover. */
export function IconButton({
  label, children, className = '', ...rest
}: { label: string } & ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={`text-ink-2 hover:bg-raised hover:text-ink inline-flex size-9 shrink-0 items-center justify-center rounded-lg transition-colors disabled:opacity-40 ${className}`}
      {...rest}
    >
      {children}
    </button>
  )
}
