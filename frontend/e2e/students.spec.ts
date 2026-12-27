import { expect, test } from '@playwright/test'
import { django, signUp } from './helpers'

const asha = { name: 'Asha Kumar', email: 'asha@iitb.ac.in', teaches: 'Python', learns: 'Figma' }
const bala = { name: 'Bala Iyer', email: 'bala@example.com', teaches: 'Figma', learns: 'Python' }

test('two strangers match, learn, build and prove it', async ({ browser }) => {
  test.setTimeout(150_000)
  const [a, b] = await Promise.all([signUp(browser, asha), signUp(browser, bala)])

  await test.step('Asha finds Bala through the match and sends a request', async () => {
    await a.goto('/matches')
    const match = a.getByRole('article').filter({ hasText: bala.name })
    await expect(match.getByText('You can teach each other')).toBeVisible()
    await match.getByRole('button', { name: 'Why this score' }).click()
    await expect(a.getByRole('dialog').getByRole('meter')).toHaveCount(4)
    await a.getByRole('button', { name: 'Close' }).click()
    await match.getByRole('link', { name: 'View profile' }).click()
    await expect(a.getByText('Self-reported')).toBeVisible()
    await a.getByRole('button', { name: 'Send request' }).click()
    await a.getByRole('dialog').getByLabel('Message').fill('Python for Figma?')
    await a.getByRole('dialog').getByRole('button', { name: 'Send request' }).click()
    await expect(a.getByRole('button', { name: 'Cancel request' })).toBeVisible()
  })

  await test.step('Bala is told at once and accepts', async () => {
    await expect(b.getByRole('link', { name: 'Notifications, 1 unread' })).toBeVisible()
    await b.getByRole('link', { name: /^Requests/ }).first().click()
    await expect(b.getByText('Offers Python for your Figma')).toBeVisible()
    await b.getByRole('button', { name: 'Accept' }).click()
    await expect(b.getByText('No one is waiting for your reply')).toBeVisible()
  })

  await test.step('They chat live', async () => {
    await a.getByRole('button', { name: 'Message' }).click()
    await a.getByRole('textbox', { name: 'Message' }).fill('Hello Bala')
    await a.keyboard.press('Enter')
    await b.getByRole('link', { name: /^Messages/ }).first().click()
    await b.getByRole('navigation', { name: 'Conversations' }).getByRole('link', { name: /Asha Kumar/ }).click()
    await expect(b.getByRole('log')).toContainText('Hello Bala')
    await expect(a.getByText('Seen')).toBeVisible()
    await b.getByRole('textbox', { name: 'Message' }).fill('Hi! Tomorrow?')
    await expect(a.getByText('Bala Iyer is typing')).toBeVisible()
    await b.getByRole('button', { name: 'Send' }).click()
    await expect(a.getByRole('log')).toContainText('Hi! Tomorrow?')
    await expect(a.getByRole('log').getByText('Hello Bala')).toHaveCount(1)
  })

  await test.step('They plan a session and move it once', async () => {
    await a.getByRole('link', { name: 'Plan a session' }).click()
    const dialog = a.getByRole('dialog')
    await dialog.getByRole('button', { name: 'Send proposal' }).click()
    await expect(dialog.getByText('Choose a skill.')).toBeVisible()
    await dialog.getByRole('button', { name: 'Figma', exact: true }).click()
    await dialog.getByLabel('Topic').fill('Auto layout basics')
    await dialog.getByRole('button', { name: 'Send proposal' }).click()
    await expect(dialog).toBeHidden()

    await b.goto('/sessions?tab=proposals')
    await b.getByRole('button', { name: 'Suggest new time' }).click()
    await b.getByRole('dialog').getByLabel(/Starts at/).fill('19:30')
    await b.getByRole('button', { name: 'Send new time' }).click()
    await expect(b.getByText('Waiting for a reply')).toBeVisible()

    await a.goto('/sessions?tab=proposals')
    await expect(a.getByText(/7:30 pm to 8:30 pm/)).toBeVisible()
    await a.getByRole('button', { name: 'Accept' }).click()
    await expect(a.getByText('No proposal is waiting')).toBeVisible()
  })

  await test.step('After the session both confirm it, and Asha endorses Bala', async () => {
    django(`
from datetime import timedelta
from django.db.models import F
from apps.collaboration.models import LearningSession
LearningSession.objects.filter(topic='Auto layout basics').update(starts_at=F('starts_at') - timedelta(days=3), ends_at=F('ends_at') - timedelta(days=3))
`)
    for (const page of [a, b]) {
      await page.goto('/sessions?tab=to_confirm')
      await page.getByRole('button', { name: 'Confirm it took place' }).click()
    }
    await expect(b.getByText('Session completed')).toBeVisible()
    await a.goto('/dashboard')
    await a.getByRole('button', { name: /Give feedback/ }).click()
    const dialog = a.getByRole('dialog')
    for (const name of ['Reliability', 'Communication', 'Skill quality']) await dialog.getByRole('group', { name }).getByText('5 of 5').click({ force: true })
    await dialog.getByLabel('Figma').check()
    await dialog.getByLabel('Comment').fill('Patient and clear.')
    await dialog.getByRole('button', { name: 'Send feedback' }).click()
    await expect(dialog).toBeHidden()
    await b.goto('/skills')
    await expect(b.getByText('Peer-endorsed').first()).toBeVisible()
  })

  await test.step('Asha starts a project and Bala joins', async () => {
    await a.goto('/projects/new')
    await a.getByLabel('Title').fill('Campus bus tracker')
    await a.getByLabel('Description').fill('See where the bus is.')
    await a.getByLabel('Category').selectOption({ label: 'Web app' })
    await a.getByRole('button', { name: 'Create project' }).click()
    await expect(a.getByText('Add at least one skill the project needs.')).toBeVisible()
    await a.getByLabel('Skills the team needs').fill('Figma')
    await a.getByRole('option', { name: 'Figma' }).first().click()
    await a.getByRole('button', { name: 'Create project' }).click()
    await expect(a.getByText('Split the work into milestones')).toBeVisible()

    await b.goto('/projects')
    await b.getByRole('link', { name: 'Campus bus tracker' }).click()
    await b.getByRole('button', { name: 'Ask to join' }).click()
    await b.getByLabel('The role you want').fill('Designer')
    await b.getByRole('button', { name: 'Send request' }).click()
    await expect(b.getByRole('button', { name: 'Cancel my request' })).toBeVisible()

    await a.getByRole('button', { name: 'Team', exact: true }).click()
    await a.getByRole('button', { name: 'Accept' }).click()
    await expect(a.getByText('Designer')).toBeVisible()
  })

  await test.step('They finish it with confirmed work', async () => {
    await a.getByRole('button', { name: 'Milestones', exact: true }).click()
    await expect(a.getByRole('button', { name: 'Complete' })).toBeDisabled()
    await a.getByRole('button', { name: 'Add milestone' }).click()
    await a.getByRole('dialog').getByLabel('Title').fill('First version online')
    await a.getByRole('dialog').getByLabel('Who does it').selectOption({ label: 'Bala Iyer' })
    await a.getByRole('dialog').getByRole('button', { name: 'Save' }).click()
    await a.getByLabel('Status of First version online').selectOption({ label: 'Done' })
    await expect(a.getByText('1 of 1')).toBeVisible()

    await b.goto(a.url().split('?')[0] + '?tab=work')
    await b.getByRole('button', { name: 'Log my work' }).click()
    await b.getByRole('dialog').getByLabel('What did you do?').fill('Designed every screen')
    await b.getByRole('dialog').getByRole('button', { name: 'Figma', exact: true }).click()
    await b.getByRole('dialog').getByRole('button', { name: 'Log work' }).click()
    await expect(b.getByText('Waiting for a teammate')).toBeVisible()

    await a.getByRole('button', { name: 'Contributions', exact: true }).click()
    await a.getByRole('button', { name: 'Confirm this work' }).click()
    await expect(a.getByText('Confirmed by Asha Kumar')).toBeVisible()
    await a.getByRole('button', { name: 'Complete' }).click()
    await a.getByRole('button', { name: 'Complete project' }).click()
    await expect(a.getByText('Completed').first()).toBeVisible()
  })

  await test.step('A visitor sees the proof only after Bala makes the portfolio public', async () => {
    const visitor = await (await browser.newContext()).newPage()
    await b.goto('/portfolio')
    await b.getByRole('link', { name: 'View my page' }).click()
    await expect(b.getByRole('heading', { name: 'Bala Iyer' })).toBeVisible()
    const address = b.url()
    await visitor.goto(address)
    await expect(visitor.getByText('This page is not available')).toBeVisible()

    await b.goto('/portfolio')
    await b.getByLabel('Who can see it').selectOption({ label: 'Anyone with the link' })
    await expect(b.getByText('Saved')).toBeVisible()
    await visitor.reload()
    await expect(visitor.getByRole('heading', { name: 'Campus bus tracker' })).toBeVisible()
    await expect(visitor.getByRole('heading', { name: 'Designed every screen' })).toBeVisible()
    await expect(visitor.getByText('Evidence-backed').first()).toBeVisible()
    await expect(visitor.getByText('Patient and clear.')).toBeVisible()
    await expect(visitor.getByText(bala.email)).toHaveCount(0)
  })
})
