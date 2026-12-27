import { AxiosError, type AxiosResponse } from 'axios'
import { describe, expect, it } from 'vitest'
import { axisMax } from '@/components/charts'
import { toApiError } from './api'
import { monthGrid } from './calendar'
import { addMessage, inReadingOrder } from './chat'
import { dayKey, formatRange, safeUrl, sentence, slotTime, timeAgo, toIso } from './format'
import type { Message } from './types'

describe('dates', () => {
  it('reads and writes times in India Standard Time, whatever the device zone is', () => {
    expect(toIso('2027-01-10', '18:30')).toBe('2027-01-10T13:00:00.000Z')
    expect(formatRange('2027-01-10T13:00:00Z', '2027-01-10T14:00:00Z')).toBe('Sun, 10 Jan, 6:30 pm to 7:30 pm')
  })
  it('puts a late evening in UTC on the next Indian day', () => {
    expect(dayKey('2027-01-10T20:00:00Z')).toBe('2027-01-11')
  })
  it('says how long ago something happened', () => {
    const now = Date.parse('2027-01-10T12:00:00Z')
    expect(timeAgo('2027-01-10T11:59:50Z', now)).toBe('Just now')
    expect(timeAgo('2027-01-10T11:15:00Z', now)).toBe('45 min ago')
    expect(timeAgo('2027-01-09T12:00:00Z', now)).toBe('1 day ago')
  })
  it('writes slot times with am and pm', () => {
    expect([slotTime('00:30'), slotTime('12:00'), slotTime('18:15')]).toEqual(['12:30 am', '12 pm', '6:15 pm'])
  })
})

describe('monthGrid', () => {
  it('shows whole weeks from Monday to Sunday', () => {
    const days = monthGrid('2026-12')
    expect(days).toHaveLength(35)
    expect([days[0], days.at(-1)]).toEqual(['2026-11-30', '2027-01-03'])
  })
  it('handles a leap February that fills its weeks', () => {
    const days = monthGrid('2028-02')
    expect(days).toContain('2028-02-29')
    expect(days.length % 7).toBe(0)
  })
})

describe('safeUrl', () => {
  it('allows web addresses only', () => {
    expect(safeUrl('https://example.com')).toBe('https://example.com')
    expect(safeUrl('javascript:alert(1)')).toBeUndefined()
    expect(safeUrl('data:text/html,x')).toBeUndefined()
    expect(safeUrl('')).toBeUndefined()
  })
})

describe('chat', () => {
  const message = (id: string) => ({ id }) as Message
  const data = { pages: [{ results: [message('3'), message('2')], next_cursor: 'x' }, { results: [message('1')], next_cursor: null }], pageParams: ['', 'x'] }
  it('shows the oldest message first', () => {
    expect(inReadingOrder(data).map((m) => m.id)).toEqual(['1', '2', '3'])
  })
  it('adds a new message once, even when it arrives twice', () => {
    const once = addMessage(data, message('4'))
    expect(inReadingOrder(addMessage(once, message('4'))).map((m) => m.id)).toEqual(['1', '2', '3', '4'])
  })
})

describe('toApiError', () => {
  const failure = (status: number, data: unknown) => new AxiosError('x', 'x', undefined, undefined, { status, data } as AxiosResponse)
  it('keeps the message and the first problem of each field', () => {
    const error = toApiError(failure(400, { error: { code: 'invalid', message: 'Check the form.', fields: { email: ['Taken.', 'Bad.'], skills: { 0: { skill_id: ['Unknown.'] } } } } }))
    expect(error).toMatchObject({ status: 400, code: 'invalid', message: 'Check the form.', fields: { email: 'Taken.', skills: 'Unknown.' } })
  })
  it('does not show technical text for a crash or a lost connection', () => {
    expect(toApiError(failure(502, '<html>Bad gateway</html>')).message).toMatch(/on our side/)
    expect(toApiError(new AxiosError('Network Error')).message).toMatch(/could not reach/)
  })
})

it('gives the chart axis whole, round steps', () => {
  expect([0, 3, 6, 14, 230].map(axisMax)).toEqual([4, 4, 8, 20, 400])
})
it('turns codes into sentences', () => {
  expect(sentence('user.suspended')).toBe('User suspended')
})
