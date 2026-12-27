import { expect, type Browser, type Page } from '@playwright/test'
import { execFileSync } from 'node:child_process'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { EMAIL_DIR, PASSWORD, SHARED_ENV } from './env'

const backend = join(import.meta.dirname, '..', '..', 'backend')
const python = process.env.PYTHON ?? (existsSync(join(backend, '.venv/bin/python')) ? '.venv/bin/python' : 'python')

/** For steps that need time to pass. Everything else goes through the browser. */
export const django = (code: string) => execFileSync(python, ['manage.py', 'shell', '-c', code], { cwd: backend, env: { ...process.env, ...SHARED_ENV } })

/** The newest link in an email to this address. */
export async function linkFor(address: string, path: string): Promise<string> {
  let link = ''
  await expect
    .poll(() => {
      const mails = readdirSync(EMAIL_DIR).sort().flatMap((file) => readFileSync(join(EMAIL_DIR, file), 'utf8').split(/^-{79}$/m))
      const text = mails.filter((mail) => mail.includes(`To: ${address}`)).join('\n').replaceAll('=\n', '').replaceAll('=3D', '=').replaceAll('&amp;', '&')
      link = text.match(new RegExp(`${path}\\?[\\w:.=&-]+`, 'g'))?.at(-1) ?? ''
      return link
    })
    .not.toBe('')
  return link
}

export interface NewStudent {
  name: string
  email: string
  teaches: string
  learns: string
}

async function addSkill(page: Page, button: RegExp, skill: string) {
  await page.getByRole('button', { name: button }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Skill', { exact: true }).fill(skill)
  await dialog.getByRole('option', { name: skill }).first().click()
  await dialog.getByRole('button', { name: 'Add skill' }).click()
  await expect(dialog).toBeHidden()
}

/** Sign up, finish all four onboarding steps and confirm the email address. */
export async function signUp(browser: Browser, student: NewStudent): Promise<Page> {
  const page = await (await browser.newContext()).newPage()
  await page.goto('/signup')
  await page.getByLabel('Full name').fill(student.name)
  await page.getByLabel('Email').fill(student.email)
  await page.getByLabel('Password').fill(PASSWORD)
  await page.getByRole('button', { name: 'Create account' }).click()

  await expect(page.getByRole('heading', { name: 'Tell us about you' })).toBeVisible()
  await page.getByLabel('College').fill('Bombay')
  await page.getByRole('option', { name: /Bombay/ }).click()
  await page.getByLabel('Branch').selectOption({ label: 'Computer Science and Engineering' })
  await page.getByLabel('Year').selectOption({ label: 'Third year' })
  await page.getByRole('button', { name: 'Continue' }).click()

  await addSkill(page, /can teach/, student.teaches)
  await addSkill(page, /want to learn/, student.learns)
  await page.getByRole('button', { name: 'Continue' }).click()

  await page.getByRole('button', { name: 'Learn new skills' }).click()
  await page.getByRole('button', { name: 'Build projects' }).click()
  await page.getByRole('button', { name: 'Online' }).click()
  await page.getByRole('button', { name: 'Continue' }).click()

  await page.getByRole('button', { name: 'Add time' }).click()
  await page.getByRole('button', { name: 'Finish and see my matches' }).click()
  await expect(page.getByText('Confirm your email to start')).toBeVisible()

  await page.goto(await linkFor(student.email, '/verify-email'))
  await expect(page.getByRole('heading', { name: 'Your email is confirmed' })).toBeVisible()
  await page.getByRole('link', { name: 'Continue' }).click()
  await expect(page.getByRole('heading', { name: `Hello, ${student.name.split(' ')[0]}` })).toBeVisible()
  return page
}

export async function logIn(page: Page, email: string) {
  await page.goto('/login')
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password').fill(PASSWORD)
  await page.getByRole('button', { name: 'Log in' }).click()
}
