import { defineConfig } from '@playwright/test'
import { join } from 'node:path'
import { ADMIN, EMAIL_DIR, SHARED_ENV } from './e2e/env'

/** The tests use their own ports, database and Redis number, so they never touch development data. */
export default defineConfig({
  testDir: './e2e',
  timeout: 90_000,
  expect: { timeout: 8_000 },
  workers: 2,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: SHARED_ENV.FRONTEND_URL,
    actionTimeout: 8_000,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    // Set CHROME_PATH to use a browser that is already installed.
    launchOptions: { executablePath: process.env.CHROME_PATH },
  },
  webServer: [
    {
      command: './e2e/start-backend.sh',
      url: 'http://127.0.0.1:8010/api/health/',
      env: { ...SHARED_ENV, EMAIL_DIR, ADMIN_EMAIL: ADMIN.email, ADMIN_PASSWORD: ADMIN.password },
      stdout: 'ignore',
      stderr: 'pipe',
    },
    {
      // The production build, so that the tests see what visitors get.
      command: 'npx vite build --outDir .e2e/dist && npx vite preview --outDir .e2e/dist --host 127.0.0.1 --port 5174 --strictPort',
      url: SHARED_ENV.FRONTEND_URL,
      env: { BACKEND_URL: 'http://127.0.0.1:8010' },
    },
  ],
  outputDir: join(import.meta.dirname, 'test-results'),
})
