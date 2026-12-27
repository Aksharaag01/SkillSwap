import { Check } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/button'
import { QueryView } from '@/components/feedback'
import { Logo } from '@/components/logo'
import { AvailabilityForm, BasicsForm, GoalsForm } from '@/components/profile-forms'
import { SkillList } from '@/components/skill-editor'
import { ThemeButton } from '@/components/theme-button'
import { post } from '@/lib/api'
import { logOut } from '@/lib/auth'
import { useTitle } from '@/lib/hooks'
import { useAction, useGet } from '@/lib/query'
import type { MySkill, Profile } from '@/lib/types'

const steps = ['About you', 'Skills', 'Goals', 'Availability']
const intros = [
  'Other students see your name, college, branch and year.',
  'Add at least one skill. Adding both kinds gives you matches where you teach each other.',
  'We use these to find people who want the same things.',
  'When are you usually free? Times are in India Standard Time.',
]

export default function Onboarding() {
  useTitle('Set up your profile')
  const [step, setStep] = useState(0)
  const profile = useGet<Profile>('/profile/')
  const skills = useGet<MySkill[]>('/profile/skills/')
  // When this succeeds, the route guard opens the dashboard.
  const finish = useAction(() => post('/profile/complete-onboarding/'), { refresh: ['/auth/me/', '/profile/'] })
  const leave = useAction(logOut)
  const next = () => {
    setStep(step + 1)
    window.scrollTo(0, 0)
  }
  return (
    <div className="mx-auto max-w-2xl px-4 pb-24 sm:px-6">
      <header className="flex h-16 items-center justify-between">
        <Logo />
        <div className="flex items-center gap-1">
          <ThemeButton />
          <Button look="quiet" size="sm" onClick={() => leave.mutate()}>Log out</Button>
        </div>
      </header>
      <ol className="my-8 grid grid-cols-4 gap-2">
        {steps.map((name, index) => (
          <li key={name} aria-current={index === step ? 'step' : undefined}>
            <button
              type="button" disabled={index >= step} onClick={() => setStep(index)}
              className={`w-full border-t-2 pt-2 text-left text-sm font-medium ${index <= step ? 'border-brand-ink' : 'border-line text-ink-3'} ${index < step ? 'text-ink-2 hover:text-ink' : ''}`}
            >
              {index < step && <Check className="text-good mr-1 inline size-4" aria-label="Done" />}
              {name}
            </button>
          </li>
        ))}
      </ol>
      <h1 className="text-3xl">{['Tell us about you', 'What can you teach, and what do you want to learn?', 'What are you here for?', 'When can you meet?'][step]}</h1>
      <p className="text-ink-2 mt-2 mb-8">{intros[step]}</p>
      <QueryView query={profile}>
        {(data) => (
          <>
            {step === 0 && <BasicsForm short profile={data} submitLabel="Continue" onSaved={next} />}
            {step === 1 && (
              <QueryView query={skills}>
                {(items) => (
                  <div className="space-y-9">
                    <SkillList kind="OFFERED" items={items.filter((i) => i.kind === 'OFFERED')} />
                    <SkillList kind="WANTED" items={items.filter((i) => i.kind === 'WANTED')} />
                    <div className="flex items-center gap-4">
                      <Button disabled={!items.length} onClick={next}>Continue</Button>
                      {!items.length && <p className="text-ink-3 text-sm">Add at least one skill to continue.</p>}
                    </div>
                  </div>
                )}
              </QueryView>
            )}
            {step === 2 && <GoalsForm profile={data} submitLabel="Continue" onSaved={next} />}
            {step === 3 && <AvailabilityForm profile={data} submitLabel="Finish and see my matches" onSaved={() => finish.mutate()} />}
          </>
        )}
      </QueryView>
    </div>
  )
}
