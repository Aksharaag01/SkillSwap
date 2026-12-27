import { useEffect, useRef, useState } from 'react'
import { useParams } from 'react-router'
import { Button, ButtonLink } from '@/components/button'
import { ErrorState, Loading } from '@/components/feedback'
import { Card, PageHeader } from '@/components/layout'
import { post, put } from '@/lib/api'
import { useAction } from '@/lib/query'
import type { Assessment as Quiz, Id } from '@/lib/types'

interface Result {
  score: number
  passed: boolean
  pass_percent: number
}

export default function Assessment() {
  const { skillId } = useParams()
  const path = `/assessments/${skillId}/`
  const [hasStarted, setStarted] = useState(false)
  const [answers, setAnswers] = useState<Record<Id, number>>({})
  const start = useAction(() => post<Quiz>(path), { quiet: true })
  const submit = useAction(() => put<Result>(path, { answers }), { refresh: ['/profile/', '/reputation/', '/portfolios/'] })

  if (submit.data)
    return (
      <>
        <PageHeader title={submit.data.passed ? 'You passed' : 'Not this time'} />
        <Card className="max-w-xl">
          <p className="text-4xl font-semibold tabular-nums">{submit.data.score}%</p>
          <p className="text-ink-2 mt-2 mb-6">
            {submit.data.passed
              ? `${start.data?.skill.name} is now labelled assessment-verified on your profile and portfolio.`
              : `You need ${submit.data.pass_percent}% to pass. You can try again in 24 hours, with different questions.`}
          </p>
          <ButtonLink to="/skills">Back to my skills</ButtonLink>
        </Card>
      </>
    )
  if (!hasStarted)
    return (
      <>
        <PageHeader title="Skill assessment" />
        <Card className="max-w-xl">
          <ul className="text-ink-2 mb-6 list-disc space-y-1.5 pl-5">
            <li>Five multiple-choice questions, ten minutes.</li>
            <li>You need four right answers to pass.</li>
            <li>After you start, you can try again only after 24 hours.</li>
          </ul>
          <Button
            onClick={() => {
              setStarted(true)
              start.mutate()
            }}
          >
            Start now
          </Button>
        </Card>
      </>
    )
  if (start.error)
    return (
      <>
        <PageHeader title="Skill assessment" />
        <ErrorState error={start.error} />
        <ButtonLink to="/skills" look="secondary" className="mt-6">Back to my skills</ButtonLink>
      </>
    )
  if (!start.data) return <Loading label="Preparing your questions" />

  const quiz = start.data
  const answered = Object.keys(answers).length
  return (
    <>
      <PageHeader title={`${quiz.skill.name} assessment`} actions={<Countdown until={quiz.expires_at} onEnd={() => !submit.isPending && submit.mutate()} />} />
      <ol className="max-w-2xl space-y-5">
        {quiz.questions.map((question, index) => (
          <li key={question.id}>
            <Card>
              <fieldset>
                <legend className="mb-4 font-semibold">{index + 1}. <CodeText text={question.prompt} /></legend>
                <div className="space-y-2">
                  {question.options.map((option, choice) => (
                    <label
                      key={option}
                      className={`flex cursor-pointer items-start gap-3 rounded-lg border px-3.5 py-2.5 ${answers[question.id] === choice ? 'border-brand-ink bg-brand-soft' : 'border-line hover:bg-raised'}`}
                    >
                      <input
                        type="radio" name={question.id} className="accent-brand mt-1.5" checked={answers[question.id] === choice}
                        onChange={() => setAnswers({ ...answers, [question.id]: choice })}
                      />
                      <CodeText text={option} />
                    </label>
                  ))}
                </div>
              </fieldset>
            </Card>
          </li>
        ))}
      </ol>
      <div className="mt-6 flex items-center gap-4">
        <Button busy={submit.isPending} disabled={answered < quiz.questions.length} onClick={() => submit.mutate()}>Submit answers</Button>
        <p className="text-ink-3 text-sm">{answered} of {quiz.questions.length} answered</p>
      </div>
    </>
  )
}

/** Shows text between backticks as code. */
function CodeText({ text }: { text: string }) {
  return (
    <span>
      {text.split('`').map((part, index) => (index % 2 ? <code key={index} className="bg-raised rounded px-1.5 py-0.5 text-[0.9em]">{part}</code> : part))}
    </span>
  )
}

function Countdown({ until, onEnd }: { until: string; onEnd: () => void }) {
  const secondsLeft = () => Math.max(0, Math.round((new Date(until).getTime() - Date.now()) / 1000))
  const [left, setLeft] = useState(secondsLeft)
  const ended = useRef(false)
  useEffect(() => {
    const timer = setInterval(() => setLeft(secondsLeft()), 1000)
    return () => clearInterval(timer)
  })
  useEffect(() => {
    if (left === 0 && !ended.current) {
      ended.current = true
      onEnd()
    }
  }, [left, onEnd])
  return (
    <p role="timer" className={`font-semibold tabular-nums ${left < 60 ? 'text-bad' : ''}`}>
      {Math.floor(left / 60)}:{String(left % 60).padStart(2, '0')} left
    </p>
  )
}
