import { join } from 'node:path'

const work = join(import.meta.dirname, '..', '.e2e')
export const EMAIL_DIR = join(work, 'mail')
export const PASSWORD = 'river-stone-42-lamp'
export const ADMIN = { email: 'admin@example.com', password: PASSWORD }
export const SHARED_ENV = {
  DATABASE_URL: process.env.E2E_DATABASE_URL ?? 'postgres://skillswap:skillswap@localhost:5432/skillswap_e2e',
  REDIS_URL: process.env.E2E_REDIS_URL ?? 'redis://localhost:6379/9',
  FRONTEND_URL: 'http://127.0.0.1:5174',
  EMAIL_URL: `filemail:///${EMAIL_DIR}`,
  MEDIA_ROOT: join(work, 'media'),
  PRIVATE_MEDIA_ROOT: join(work, 'private'),
}
