import { Star } from 'lucide-react'
import { useState } from 'react'
import { post } from '@/lib/api'
import { formatDate } from '@/lib/format'
import { useAction, useGet } from '@/lib/query'
import type { Id, PendingReview, Review } from '@/lib/types'
import { Button } from './button'
import { Avatar } from './data'
import { FormError, Textarea } from './form'
import { Modal, ModalActions } from './overlay'

export function Stars({ value }: { value: number }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-sm font-semibold tabular-nums">
      <Star className="text-warn size-4 fill-current" aria-hidden />
      {value.toFixed(1)}<span className="sr-only"> out of 5</span>
    </span>
  )
}

function StarInput({ label, value, onChange }: { label: string; value: number; onChange: (value: number) => void }) {
  return (
    <fieldset className="flex items-center justify-between gap-4">
      <legend className="contents"><span className="font-medium">{label}</span></legend>
      <div className="flex">
        {[1, 2, 3, 4, 5].map((star) => (
          <label key={star} className="has-focus-visible:outline-brand-ink cursor-pointer rounded p-1 has-focus-visible:outline-2">
            <input type="radio" name={label} value={star} checked={value === star} onChange={() => onChange(star)} className="sr-only" />
            <Star className={`size-6 ${star <= value ? 'text-warn fill-current' : 'text-line-strong'}`} aria-hidden />
            <span className="sr-only">{star} of 5</span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}

function ReviewDialog({ item, onClose }: { item: PendingReview; onClose: () => void }) {
  const [scores, setScores] = useState({ reliability: 0, communication: 0, skill_quality: 0 })
  const [comment, setComment] = useState('')
  const [endorsed, setEndorsed] = useState<Id[]>([])
  const send = useAction(
    () => post('/reviews/', { reviewee_id: item.person.id, session_id: item.session_id, project_id: item.project_id, ...scores, comment, endorsed_skill_ids: endorsed }),
    { refresh: ['/reviews/', '/students/', '/portfolios/'], quiet: true, success: `Feedback for ${item.person.full_name} saved`, onDone: onClose },
  )
  const isReady = Object.values(scores).every(Boolean)
  return (
    <Modal title={`Feedback for ${item.person.full_name}`} onClose={onClose}>
      <form
        className="space-y-5"
        onSubmit={(event) => {
          event.preventDefault()
          send.mutate()
        }}
      >
        <p className="text-ink-2">{item.title}. They see your name and your feedback, and it can appear in their portfolio.</p>
        <FormError>{send.error?.message}</FormError>
        <div className="space-y-2">
          <StarInput label="Reliability" value={scores.reliability} onChange={(reliability) => setScores({ ...scores, reliability })} />
          <StarInput label="Communication" value={scores.communication} onChange={(communication) => setScores({ ...scores, communication })} />
          <StarInput label="Skill quality" value={scores.skill_quality} onChange={(skill_quality) => setScores({ ...scores, skill_quality })} />
        </div>
        <Textarea label="Comment" optional maxLength={600} value={comment} onChange={(e) => setComment(e.target.value)} placeholder="What did they do well?" />
        {item.skills.length > 0 && (
          <fieldset>
            <legend className="mb-2 text-sm font-medium">Endorse a skill you saw in action (optional)</legend>
            <div className="space-y-1.5">
              {item.skills.map((skill) => (
                <label key={skill.id} className="flex cursor-pointer items-center gap-2.5">
                  <input
                    type="checkbox" className="accent-brand size-4" checked={endorsed.includes(skill.id)}
                    onChange={(e) => setEndorsed(e.target.checked ? [...endorsed, skill.id] : endorsed.filter((id) => id !== skill.id))}
                  />
                  {skill.name}
                </label>
              ))}
            </div>
          </fieldset>
        )}
        <ModalActions>
          <Button look="secondary" onClick={onClose}>Cancel</Button>
          <Button type="submit" busy={send.isPending} disabled={!isReady}>Send feedback</Button>
        </ModalActions>
      </form>
    </Modal>
  )
}

/** People you finished something with and have not given feedback yet. */
export function PendingReviews({ projectId }: { projectId?: Id }) {
  const all = useGet<PendingReview[]>('/reviews/pending/').data ?? []
  const [open, setOpen] = useState<PendingReview | null>(null)
  const [isAll, setAll] = useState(false)
  const items = projectId ? all.filter((item) => item.project_id === projectId) : all
  if (!items.length && !open) return null
  return (
    <section className="border-line bg-surface mb-7 rounded-xl border p-5">
      <h2 className="mb-1 text-lg">How did it go?</h2>
      <p className="text-ink-2 mb-4">Your feedback is what turns their work into proof.</p>
      <ul className="space-y-3">
        {items.slice(0, isAll ? undefined : 3).map((item) => (
          <li key={`${item.person.id}-${item.session_id ?? item.project_id}`} className="flex items-center gap-3">
            <Avatar person={item.person} size="sm" />
            <p className="min-w-0 flex-1"><span className="font-medium">{item.person.full_name}</span> <span className="text-ink-2">{item.title}</span></p>
            <Button look="secondary" size="sm" onClick={() => setOpen(item)}>Give feedback<span className="sr-only"> to {item.person.full_name}</span></Button>
          </li>
        ))}
      </ul>
      {!isAll && items.length > 3 && <Button look="quiet" size="sm" className="mt-3" onClick={() => setAll(true)}>Show all {items.length}</Button>}
      {open && <ReviewDialog item={open} onClose={() => setOpen(null)} />}
    </section>
  )
}

export function ReviewList({ reviews, action }: { reviews: Review[]; action?: (review: Review) => React.ReactNode }) {
  return (
    <ul className="space-y-5">
      {reviews.map((review) => (
        <li key={review.id}>
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <span className="font-semibold">{review.reviewer.full_name}</span>
            <Stars value={review.average} />
            {action?.(review)}
          </div>
          {review.comment && <p className="mt-1 break-words">{review.comment}</p>}
          <p className="text-ink-3 mt-1 text-sm">{review.context}, {formatDate(review.created_at)}</p>
        </li>
      ))}
    </ul>
  )
}
