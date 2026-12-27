import { ArrowRight, BadgeCheck, ClipboardCheck, FolderCheck, UserCheck } from 'lucide-react'
import { usePublicSettings } from '@/components/announcement'
import { ButtonLink } from '@/components/button'
import { Avatar } from '@/components/data'
import { TrustBadge } from '@/components/skill'
import { homeFor, useMe } from '@/lib/auth'
import { useTitle } from '@/lib/hooks'
import type { TrustLabel } from '@/lib/types'

const steps = [
  ['Discover', 'List what you can teach and what you want to learn.'],
  ['Match', 'See students who fit, with a score and the reasons behind it.'],
  ['Collaborate', 'Chat, plan a session and learn from each other.'],
  ['Build', 'Find the teammates your project is missing and ship it.'],
  ['Verify', 'Teammates confirm your work and endorse the skills they saw.'],
  ['Get discovered', 'Share a portfolio where every claim shows its proof.'],
]

const audience = [
  ['You want to learn', 'Find someone on your campus who already knows it and wants something you know.'],
  ['You can teach', 'Explaining a skill is the fastest way to prove you have it. Every confirmed session counts.'],
  ['You need a team', 'Post the idea. SkillSwap looks at the skills your team lacks and suggests who can fill them.'],
  ['You want an internship', 'Show finished projects and confirmed contributions, not only a list of keywords.'],
]

const comparison = [
  ['How you learn', 'Watching recorded lessons alone', 'Live sessions with a student who knows the topic'],
  ['What you pay', 'A fee for each course', 'Nothing. You swap skills'],
  ['What you finish with', 'A certificate of completion', 'Projects, confirmed work and feedback'],
  ['What a recruiter sees', 'A claim', 'The claim, and the evidence for it'],
]

export default function Landing() {
  useTitle('')
  const { me } = useMe()
  const isOpen = usePublicSettings().data?.registration_open ?? true
  const start = me ? (
    <ButtonLink to={homeFor(me)}>Open SkillSwap</ButtonLink>
  ) : isOpen ? (
    <ButtonLink to="/signup">
      Create your free account <ArrowRight className="size-4" aria-hidden />
    </ButtonLink>
  ) : (
    <p className="text-ink-2">New registrations are paused right now.</p>
  )
  return (
    <>
      <section className="container-page grid items-center gap-12 pt-10 pb-20 lg:grid-cols-[1.05fr_1fr] lg:gap-16 lg:pt-20 lg:pb-28">
        <div>
          <h1 className="text-[2.6rem] leading-[1.06] sm:text-6xl">
            Learn together.
            <br />
            Build together.
            <br />
            <span className="text-brand-ink">Get discovered.</span>
          </h1>
          <p className="text-ink-2 mt-6 max-w-lg text-lg">
            SkillSwap connects students who want to learn, teach and build. The work you do together becomes a
            portfolio that people can trust.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            {start}
            <a href="#how" className="text-ink-2 hover:text-ink px-3 py-2 font-medium">
              See how it works
            </a>
          </div>
        </div>
        <ProofExample />
      </section>

      <section id="how" className="border-line bg-surface border-y">
        <div className="container-page py-20">
          <h2 className="max-w-xl text-3xl">From “I want to learn this” to “here is what I built”</h2>
          <ol className="mt-12 grid gap-x-10 gap-y-9 sm:grid-cols-2 lg:grid-cols-3">
            {steps.map(([title, text], index) => (
              <li key={title} className="border-line border-t pt-4">
                <h3 className="text-lg">
                  <span className="text-brand-ink mr-2 tabular-nums">{index + 1}.</span>
                  {title}
                </h3>
                <p className="text-ink-2 mt-1.5">{text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="container-page grid gap-12 py-24 lg:grid-cols-[1fr_1.5fr] lg:gap-20">
        <div>
          <h2 className="text-3xl">Made for students who would rather do it with someone</h2>
          <p className="text-ink-2 mt-4">Free for students at any college in India.</p>
        </div>
        <dl className="grid gap-x-10 gap-y-8 sm:grid-cols-2">
          {audience.map(([title, text]) => (
            <div key={title}>
              <dt className="text-lg font-semibold">{title}</dt>
              <dd className="text-ink-2 mt-1.5">{text}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="container-page pb-8">
        <h2 className="max-w-2xl text-3xl">How it differs from an online course</h2>
        <div className="border-line mt-8 overflow-x-auto rounded-xl border">
          <table className="w-full min-w-[38rem] text-left">
            <thead className="bg-surface text-sm">
              <tr>
                <td className="px-5 py-3.5" />
                <th scope="col" className="text-ink-2 px-5 py-3.5 font-medium">Course platform</th>
                <th scope="col" className="text-brand-ink px-5 py-3.5 font-semibold">SkillSwap</th>
              </tr>
            </thead>
            <tbody>
              {comparison.map(([topic, course, swap]) => (
                <tr key={topic} className="border-line border-t">
                  <th scope="row" className="px-5 py-4 font-medium">{topic}</th>
                  <td className="text-ink-2 px-5 py-4">{course}</td>
                  <td className="px-5 py-4">{swap}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="container-page pt-20">
        <div className="bg-brand-soft rounded-2xl px-6 py-12 sm:px-12">
          <h2 className="max-w-lg text-3xl">You already know something another student wants to learn</h2>
          <p className="text-ink-2 mt-3 mb-7 max-w-lg">Add two skills and see your first matches in a few minutes.</p>
          {start}
        </div>
      </section>
    </>
  )
}

const example: { skill: string; level: string; labels: TrustLabel[]; proof: string }[] = [
  { skill: 'React', level: 'Advanced', labels: ['EVIDENCE_BACKED', 'PEER_ENDORSED'], proof: 'Used in Study Circle. Endorsed by 2 collaborators.' },
  { skill: 'JavaScript', level: 'Expert', labels: ['ASSESSMENT_VERIFIED'], proof: 'Passed a timed assessment.' },
  { skill: 'Node.js', level: 'Intermediate', labels: ['SELF_REPORTED'], proof: 'Not checked yet, and it says so.' },
]

/** An illustration built from the same components as a real portfolio. */
function ProofExample() {
  return (
    <figure className="m-0">
      <div className="border-line bg-surface shadow-pop rounded-2xl border p-6">
        <div className="flex items-center gap-3">
          <Avatar person={{ full_name: 'Aarav Mehta', avatar: null }} size="lg" />
          <div>
            <p className="flex items-center gap-1.5 text-lg font-semibold">
              Aarav Mehta <BadgeCheck className="text-info size-4" aria-label="College verified" />
            </p>
            <p className="text-ink-2 text-sm">Computer Science, third year</p>
          </div>
        </div>
        <ul className="divide-line mt-5 divide-y">
          {example.map((item) => (
            <li key={item.skill} className="py-4 last:pb-0">
              <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1.5">
                <span className="font-semibold">{item.skill}</span>
                <span className="text-ink-3 mr-auto text-sm">{item.level}</span>
                {item.labels.map((label) => <TrustBadge key={label} label={label} />)}
              </div>
              <p className="text-ink-2 mt-1 text-sm">{item.proof}</p>
            </li>
          ))}
        </ul>
      </div>
      <figcaption className="text-ink-3 mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm">
        <span>Example portfolio. Labels are earned through:</span>
        <span className="flex items-center gap-1.5"><FolderCheck className="text-good size-4" aria-hidden /> finished projects</span>
        <span className="flex items-center gap-1.5"><ClipboardCheck className="text-brand-ink size-4" aria-hidden /> assessments</span>
        <span className="flex items-center gap-1.5"><UserCheck className="text-info size-4" aria-hidden /> collaborators</span>
      </figcaption>
    </figure>
  )
}
