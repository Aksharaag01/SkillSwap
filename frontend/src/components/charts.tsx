/** Small charts for the admin overview. Every value is also in the table under the chart. */
import { useState, type ReactNode } from 'react'

export interface Series {
  key: string
  label: string
}
export interface Row {
  label: string
  values: Record<string, number>
}
const COLORS = ['var(--series-1)', 'var(--series-2)']

/** A round axis maximum of 4 whole steps. */
export function axisMax(largest: number): number {
  const step = Math.max(1, largest / 4)
  const power = 10 ** Math.floor(Math.log10(step))
  const nice = [1, 2, 5, 10].find((n) => n * power >= step)! * power
  return nice * 4
}

function Legend({ series }: { series: Series[] }) {
  if (series.length < 2) return null
  return (
    <ul className="text-ink-2 mb-4 flex flex-wrap gap-x-5 gap-y-1 text-sm">
      {series.map((item, index) => <li key={item.key} className="flex items-center gap-2"><span className="size-2.5 rounded-sm" style={{ background: COLORS[index] }} />{item.label}</li>)}
    </ul>
  )
}

function DataTable({ rows, series, first }: { rows: Row[]; series: Series[]; first: string }) {
  return (
    <details className="mt-4 text-sm">
      <summary className="text-ink-2 hover:text-ink w-fit cursor-pointer">Show as table</summary>
      <div className="mt-2 overflow-x-auto">
        <table className="w-full text-left">
          <thead><tr className="text-ink-3"><th className="py-1 pr-4 font-medium">{first}</th>{series.map((s) => <th key={s.key} className="py-1 pr-4 text-right font-medium">{s.label}</th>)}</tr></thead>
          <tbody>{rows.map((row) => <tr key={row.label} className="border-line border-t"><th scope="row" className="py-1 pr-4 font-normal">{row.label}</th>{series.map((s) => <td key={s.key} className="py-1 pr-4 text-right tabular-nums">{row.values[s.key]}</td>)}</tr>)}</tbody>
        </table>
      </div>
    </details>
  )
}

function Tooltip({ row, series, style }: { row: Row; series: Series[]; style: React.CSSProperties }) {
  return (
    <div className="border-line bg-raised shadow-pop pointer-events-none absolute z-10 w-max rounded-lg border px-3 py-2 text-sm" style={style}>
      <p className="text-ink-2 mb-1">{row.label}</p>
      {series.map((item, index) => (
        <p key={item.key} className="flex items-center gap-2"><span className="h-0.5 w-3 rounded" style={{ background: COLORS[index] }} /><strong className="tabular-nums">{row.values[item.key]}</strong><span className="text-ink-2">{item.label}</span></p>
      ))}
    </div>
  )
}

function Figure({ title, note, children }: { title: string; note?: ReactNode; children: ReactNode }) {
  return (
    <section className="border-line bg-surface min-w-0 rounded-xl border p-5">
      <h2 className="text-lg">{title}</h2>
      {note && <p className="text-ink-2 mt-0.5 mb-4 text-sm">{note}</p>}
      {children}
    </section>
  )
}

interface ChartProps {
  title: string
  note?: ReactNode
  first: string
  rows: Row[]
  series: Series[]
}

/** Columns over time. The series are parts of one total, so they are stacked. */
export function StackedColumns({ title, note, first, rows, series }: ChartProps) {
  const [active, setActive] = useState<number | null>(null)
  const total = (row: Row) => series.reduce((sum, s) => sum + row.values[s.key], 0)
  const max = axisMax(Math.max(...rows.map(total)))
  return (
    <Figure title={title} note={note}>
      <Legend series={series} />
      <div className="flex gap-3">
        <div className="text-ink-3 flex h-48 flex-col-reverse justify-between text-right text-xs tabular-nums" aria-hidden>
          {[0, 1, 2, 3, 4].map((n) => <span key={n} className="-my-2 leading-4">{(max * n) / 4}</span>)}
        </div>
        <div className="min-w-0 flex-1">
          <div className="relative flex h-48">
            <div className="absolute inset-0 flex flex-col justify-between" aria-hidden>{[0, 1, 2, 3, 4].map((n) => <span key={n} className="border-line h-0 border-t" />)}</div>
            {rows.map((row, index) => (
              <div
                key={row.label} tabIndex={0} role="img" aria-label={`${row.label}: ${series.map((s) => `${row.values[s.key]} ${s.label.toLowerCase()}`).join(', ')}`}
                onPointerEnter={() => setActive(index)} onPointerLeave={() => setActive(null)} onFocus={() => setActive(index)} onBlur={() => setActive(null)}
                className="relative flex flex-1 flex-col-reverse items-center gap-0.5 outline-offset-0"
              >
                {series.map((item, n) => {
                  const isTop = !series.slice(n + 1).some((s) => row.values[s.key])
                  return row.values[item.key] > 0 && (
                    <span key={item.key} className={`w-6 max-w-[70%] ${isTop ? 'rounded-t' : ''} ${active !== null && active !== index ? 'opacity-50' : ''}`} style={{ height: `${(100 * row.values[item.key]) / max}%`, background: COLORS[n] }} />
                  )
                })}
                {active === index && <Tooltip row={row} series={series} style={{ bottom: `${(100 * total(row)) / max}%`, marginBottom: 6, ...(index < rows.length / 2 ? { left: 0 } : { right: 0 }) }} />}
              </div>
            ))}
          </div>
          <div className="text-ink-3 mt-2 flex text-xs" aria-hidden>{rows.map((row) => <span key={row.label} className="flex-1 text-center">{row.label.split(' ')[0]}</span>)}</div>
        </div>
      </div>
      <DataTable rows={rows} series={series} first={first} />
    </Figure>
  )
}

/** One group of bars per row, for comparing names. Each bar has its number at the end. */
export function RankedBars({ title, note, first, rows, series }: ChartProps) {
  const max = Math.max(1, ...rows.flatMap((row) => series.map((s) => row.values[s.key])))
  return (
    <Figure title={title} note={note}>
      <Legend series={series} />
      <ul className="space-y-3">
        {rows.map((row) => (
          <li key={row.label} className="grid grid-cols-[minmax(0,9.5rem)_minmax(0,1fr)] items-center gap-3 text-sm">
            <span className="truncate" title={row.label}>{row.label}</span>
            <span className="space-y-0.5">
              {series.map((item, index) => (
                <span key={item.key} className="flex items-center gap-2" title={`${row.label}: ${row.values[item.key]} ${item.label.toLowerCase()}`}>
                  <span className="h-2.5 rounded-r" style={{ width: `calc((100% - 2.5rem) * ${row.values[item.key] / max})`, background: COLORS[index] }} />
                  <span className="text-ink-2 text-xs leading-3.5 tabular-nums"><span className="sr-only">{item.label} </span>{row.values[item.key]}</span>
                </span>
              ))}
            </span>
          </li>
        ))}
      </ul>
      <DataTable rows={rows} series={series} first={first} />
    </Figure>
  )
}
