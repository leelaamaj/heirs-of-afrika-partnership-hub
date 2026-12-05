import { randomBytes } from 'node:crypto'
import { defineConfig, devices } from '@playwright/test'

process.env.HUB_E2E_PASSWORD ??= randomBytes(18).toString('hex')

export default defineConfig({
  testDir: './e2e',
  forbidOnly: !!process.env.CI,
  workers: 1,
  use: { ...devices['Desktop Chrome'], baseURL: 'http://127.0.0.1:4175', trace: 'retain-on-failure' },
  webServer: [
    { command: 'bash e2e/server.sh', url: 'http://127.0.0.1:8123/api/health', timeout: 30_000 },
    {
      command: 'npm run dev -- --host 127.0.0.1 --port 4175 --strictPort',
      url: 'http://127.0.0.1:4175',
      env: { HUB_API_TARGET: 'http://127.0.0.1:8123' },
      timeout: 30_000,
    },
  ],
})
