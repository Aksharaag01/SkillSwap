import { Ban, Flag } from 'lucide-react'
import { useState } from 'react'
import { Navigate, useNavigate, useParams } from 'react-router'
import { Button, ButtonLink } from '@/components/button'
import { ConnectButtons } from '@/components/connect'
import { Avatar, CollegeVerified, ExternalLink } from '@/components/data'
import { ErrorState, Loading } from '@/components/feedback'
import { Card } from '@/components/layout'
import { MatchBreakdown } from '@/components/match'
import { ConfirmButton } from '@/components/overlay'
import { ReportDialog } from '@/components/report-dialog'
import { TrustBadge } from '@/components/skill'
import { post } from '@/lib/api'
import { useCurrentUser } from '@/lib/auth'
import { COMMITMENTS, GOALS, LEVELS, MODES, safeUrl, YEARS } from '@/lib/format'
import { useTitle } from '@/lib/hooks'
import { useAction, useGet } from '@/lib/query'
import type { StudentDetail } from '@/lib/types'

export default function StudentProfile() {
  const { handle } = useParams()
  const me = useCurrentUser()
  const { data: student, error, refetch } = useGet<StudentDetail>(`/students/${handle}/`, undefined, { enabled: handle !== me.handle })
  const navigate = useNavigate()
  const [isReporting, setReporting] = useState(false)
  useTitle(student?.user.full_name ?? 'Student')
  const block = useAction(() => post('/auth/blocks/', { user_id: student!.user.id }), {
    refresh: ['/students/', '/matches/', '/requests/', '/conversations/', '/auth/blocks/'],
    success: `${student?.user.full_name} is blocked. You can undo this in Settings.`,
    onDone: () => void navigate('/discover'),
  })
  if (handle === me.handle) return <Navigate to="/profile" replace />
  if (error) return <ErrorState error={error} retry={() => void refetch()} />
  if (!student) return <Loading />

  const { user } = student
  const links = [['GitHub', student.github_url], ['LinkedIn', student.linkedin_url], ['Website', student.website_url]].filter(([, url]) => url && safeUrl(url))
  const facts = [
    ['Goals', student.goals.map((g) => GOALS[g]).join(', ')],
    ['Interests', student.interests.map((i) => i.name).join(', ')],
    ['Likes to meet', student.collaboration_mode && MODES[student.collaboration_mode]],
    ['Time each week', student.commitment && COMMITMENTS[student.commitment]],
  ].filter(([, value]) => value)
  return (
    <>
      <header className="mb-8 flex flex-wrap items-start gap-x-6 gap-y-5">
        <Avatar person={user} size="xl" />
        <div className="min-w-0 flex-1 basis-72">
          <h1 className="flex items-center gap-2 text-3xl">{user.full_name}{student.college_verified && <CollegeVerified />}</h1>
          <p className="text-ink-2 mt-1">
            {[user.college, user.department, student.academic_year && YEARS[student.academic_year]].filter(Boolean).join(' · ')}
          </p>
          {student.bio && <p className="mt-3 max-w-2xl">{student.bio}</p>}
          <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1">
            {links.map(([name, url]) => <ExternalLink key={name} href={url}>{name}</ExternalLink>)}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <ConnectButtons student={student} />
          {student.has_portfolio && <ButtonLink to={`/p/${student.handle}`} look="secondary">View portfolio</ButtonLink>}
        </div>
      </header>

      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="space-y-6">
          <Card title="Can teach">
            {student.skills_offered.length ? (
              <ul className="divide-line -my-3 divide-y">
                {student.skills_offered.map((item) => (
                  <li key={item.id} className="py-3">
                    <p className="flex flex-wrap items-center gap-x-2.5 gap-y-1">
                      <span className="font-semibold">{item.skill.name}</span>
                      <span className="text-ink-3 text-sm">{LEVELS[item.proficiency]}</span>
                      {item.labels.map((label) => <TrustBadge key={label} label={label} />)}
                    </p>
                    {item.description && <p className="text-ink-2 mt-1 text-sm">{item.description}</p>}
                    {safeUrl(item.evidence_url) && <ExternalLink href={item.evidence_url} className="mt-1 text-sm">View linked work</ExternalLink>}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-ink-3">No skills listed yet.</p>
            )}
          </Card>
          <Card title="Wants to learn">
            {student.skills_wanted.length ? (
              <ul className="space-y-2">
                {student.skills_wanted.map((item) => (
                  <li key={item.id}>
                    <span className="font-semibold">{item.skill.name}</span>
                    <span className="text-ink-3 text-sm">, up to {LEVELS[item.proficiency].toLowerCase()}</span>
                    {item.description && <p className="text-ink-2 text-sm">{item.description}</p>}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-ink-3">No skills listed yet.</p>
            )}
          </Card>
        </div>
        <div className="space-y-6">
          {student.match && (
            <Card title={`${Math.round(student.match.total)} out of 100 match`}>
              <MatchBreakdown match={student.match} />
            </Card>
          )}
          {facts.length > 0 && (
            <Card>
              <dl className="space-y-3">
                {facts.map(([name, value]) => (
                  <div key={name}>
                    <dt className="text-ink-3 text-sm">{name}</dt>
                    <dd>{value}</dd>
                  </div>
                ))}
              </dl>
            </Card>
          )}
          <div className="flex gap-1">
            <Button look="quiet" size="sm" icon={<Flag className="size-4" aria-hidden />} onClick={() => setReporting(true)}>Report</Button>
            <ConfirmButton
              title={`Block ${user.full_name}?`} confirmLabel="Block" onConfirm={() => block.mutate()}
              body="You will not see each other or be able to send messages. Pending requests and sessions between you are cancelled."
              trigger={(open) => <Button look="quiet" size="sm" icon={<Ban className="size-4" aria-hidden />} onClick={open}>Block</Button>}
            />
          </div>
        </div>
      </div>
      {isReporting && <ReportDialog target={{ type: 'USER', id: user.id, name: user.full_name }} onClose={() => setReporting(false)} />}
    </>
  )
}
