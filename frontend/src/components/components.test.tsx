import { act, fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as api from '@/lib/api'
import type { LearningSession, PendingReview } from '@/lib/types'
import { card, person, renderApp, skill } from '@/test/render'
import { RequestDialog } from './request-dialog'
import { PendingReviews } from './reviews'
import { SessionItem } from './session-item'
import { SkillTag, TrustBadge } from './skill'
import { SearchBox } from './student-filters'

vi.mock('@/lib/api', async (original) => ({ ...(await original<typeof api>()), get: vi.fn(), post: vi.fn() }))
const get = vi.mocked(api.get)
const post = vi.mocked(api.post)
beforeEach(() => {
  get.mockResolvedValue([])
  post.mockResolvedValue({})
})

describe('trust labels', () => {
  it('names a claim as self-reported and gives it no proof icon', () => {
    renderApp(<TrustBadge label="SELF_REPORTED" />)
    const badge = screen.getByText('Self-reported')
    expect(badge.querySelector('svg')).toBeNull()
    expect(badge).toHaveAttribute('title', 'Added by the student. Nobody has checked it yet.')
  })
  it('lists each kind of proof on a compact skill', () => {
    renderApp(<SkillTag item={skill('React', 'OFFERED', ['EVIDENCE_BACKED', 'PEER_ENDORSED'])} />)
    expect(screen.getByText('Evidence-backed')).toBeInTheDocument()
    expect(screen.getByText('Peer-endorsed')).toBeInTheDocument()
  })
})

describe('RequestDialog', () => {
  it('suggests the swap that fits both people and sends it', async () => {
    get.mockResolvedValue([skill('Python', 'OFFERED'), skill('React', 'OFFERED'), skill('Figma', 'WANTED')])
    renderApp(<RequestDialog student={card('Diya', ['Branding', 'Figma'], ['React'])} onClose={vi.fn()} />)
    expect(await screen.findByRole('button', { name: 'Swap skills' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByLabelText('You learn')).toHaveValue('Figma')
    expect(screen.getByLabelText('You teach')).toHaveValue('React')
    await userEvent.click(screen.getByRole('button', { name: 'Send request' }))
    expect(post).toHaveBeenCalledWith('/requests/', { recipient_id: 'diya', kind: 'SWAP', message: '', skill_id: 'Figma', offered_skill_id: 'React' })
  })
  it('offers only teaming up when the other person teaches nothing', async () => {
    renderApp(<RequestDialog student={card('Diya', [], ['React'])} onClose={vi.fn()} />)
    expect(screen.queryByRole('button', { name: 'Learn from them' })).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Send request' }))
    expect(post).toHaveBeenCalledWith('/requests/', expect.objectContaining({ kind: 'TEAM_UP', skill_id: null }))
  })
  it('keeps the dialog open and shows why a request was refused', async () => {
    post.mockRejectedValue(new api.ApiError('There is already a request.', 409, 'duplicate'))
    const onClose = vi.fn()
    renderApp(<RequestDialog student={card('Diya', [], [])} onClose={onClose} />)
    await userEvent.click(screen.getByRole('button', { name: 'Send request' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('There is already a request.')
    expect(onClose).not.toHaveBeenCalled()
  })
})

describe('SessionItem', () => {
  const HOUR = 3_600_000
  const session = (hoursFromNow: number, changes: Partial<LearningSession>): LearningSession => ({
    id: 's1', organizer: person('Diya'), partner: person('Aarav'), skill: { id: 'f', name: 'Figma' }, topic: 'Auto layout', agenda: '',
    starts_at: new Date(Date.now() + hoursFromNow * HOUR).toISOString(), ends_at: new Date(Date.now() + (hoursFromNow + 1) * HOUR).toISOString(),
    mode: 'ONLINE', meeting_url: 'https://meet.example.com/x', location: '', status: 'ACCEPTED', completed_at: null, teaching: 'THEM',
    needs_my_response: false, confirmed_by_me: false, confirmed_by_other: false, ...changes,
  })
  const buttons = () => screen.queryAllByRole('button').map((b) => b.textContent).filter(Boolean)

  it('lets only the person who was asked accept a proposal', () => {
    renderApp(<SessionItem session={session(5, { status: 'PROPOSED', needs_my_response: true })} />)
    expect(buttons()).toEqual(['Accept', 'Decline', 'Suggest new time'])
  })
  it('lets the person who asked wait, move or cancel', () => {
    renderApp(<SessionItem session={session(5, { status: 'PROPOSED' })} />)
    expect(buttons()).toEqual(['Suggest new time', 'Cancel session'])
  })
  it('asks for confirmation only after the session ended', () => {
    renderApp(<SessionItem session={session(-3, {})} />)
    expect(buttons()).toEqual(['It did not happen', 'Confirm it took place'])
    expect(screen.queryByRole('link', { name: 'Join the call' })).toBeNull()
  })
  it('waits for the other person after my confirmation', () => {
    renderApp(<SessionItem session={session(-3, { confirmed_by_me: true })} />)
    expect(buttons()).toEqual([])
    expect(screen.getByText('Waiting for Diya to confirm')).toBeInTheDocument()
  })
  it('does not link to an unsafe meeting address', () => {
    renderApp(<SessionItem session={session(1, { meeting_url: 'javascript:alert(1)' })} />)
    expect(screen.queryByRole('link', { name: 'Join the call' })).toBeNull()
  })
})

describe('PendingReviews', () => {
  it('needs all three ratings, then sends them with the endorsed skill', async () => {
    const pending: PendingReview = { person: person('Diya'), session_id: 's1', project_id: null, title: 'Auto layout', completed_at: '', skills: [{ id: 'f', name: 'Figma' }] }
    get.mockResolvedValue([pending])
    renderApp(<PendingReviews />)
    await userEvent.click(await screen.findByRole('button', { name: /Give feedback/ }))
    const dialog = within(screen.getByRole('dialog'))
    const submit = dialog.getByRole('button', { name: 'Send feedback' })
    for (const name of ['Reliability', 'Communication', 'Skill quality']) {
      expect(submit).toBeDisabled()
      await userEvent.click(within(dialog.getByRole('group', { name })).getByRole('radio', { name: '4 of 5' }))
    }
    await userEvent.click(dialog.getByRole('checkbox', { name: 'Figma' }))
    await userEvent.click(submit)
    expect(post).toHaveBeenCalledWith('/reviews/', {
      reviewee_id: 'diya', session_id: 's1', project_id: null, reliability: 4, communication: 4, skill_quality: 4, comment: '', endorsed_skill_ids: ['f'],
    })
  })
})

describe('SearchBox', () => {
  it('waits until typing stops, and keeps the text while the address bar catches up', async () => {
    vi.useFakeTimers()
    const onChange = vi.fn()
    renderApp(<SearchBox label="Search" value="" onChange={onChange} />)
    const box = screen.getByRole('searchbox')
    fireEvent.change(box, { target: { value: 'py' } })
    fireEvent.change(box, { target: { value: 'pyt' } })
    expect(onChange).not.toHaveBeenCalled()
    act(() => vi.advanceTimersByTime(300))
    expect(onChange).toHaveBeenCalledExactlyOnceWith('pyt')
    expect(box).toHaveValue('pyt')
    vi.useRealTimers()
    await waitFor(() => expect(box).toHaveValue('pyt'))
  })
})
