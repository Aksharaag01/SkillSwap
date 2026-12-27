/** The days shown for a month (YYYY-MM): whole weeks, from Monday to Sunday, as YYYY-MM-DD. */
export function monthGrid(month: string): string[] {
  const [year, number] = month.split('-').map(Number)
  const first = new Date(Date.UTC(year, number - 1, 1))
  const before = (first.getUTCDay() + 6) % 7
  const length = new Date(Date.UTC(year, number, 0)).getUTCDate()
  const cells = Math.ceil((before + length) / 7) * 7
  return Array.from({ length: cells }, (_, index) =>
    new Date(Date.UTC(year, number - 1, 1 - before + index)).toISOString().slice(0, 10),
  )
}
