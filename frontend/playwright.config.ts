import { defineConfig, devices } from '@playwright/test'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const chrome = process.env.CAREERPILOT_CHROMIUM
const port = 5182
export default defineConfig({
  testDir: './e2e',
  workers: 1,
  timeout: 40_000,
  use: {
    ...devices['Desktop Chrome'],
    baseURL: `http://127.0.0.1:${port}`,
    launchOptions: chrome ? { executablePath: chrome } : {},
    trace: 'retain-on-failure',
  },
  webServer: [{
    command: `${process.env.CAREERPILOT_PYTHON || 'python'} -m uvicorn app.main:app --host 127.0.0.1 --port 8012`,
    cwd: '../backend',
    url: 'http://127.0.0.1:8012/api/health',
    env: {
      APP_ENV: 'development', DEMO_ENABLED: 'true', LLM_API_KEY: '', ADZUNA_APP_KEY: '',
      MONGO_URL: process.env.CAREERPILOT_TEST_MONGO_URL || '',
      SQLITE_PATH: join(mkdtempSync(join(tmpdir(), 'careerpilot-test-')), 'test.db'),
      WEB_ORIGINS: `http://127.0.0.1:${port}`,
    },
  }, {
    command: `npm run dev -- --host 127.0.0.1 --port ${port} --strictPort`,
    url: `http://127.0.0.1:${port}`,
    env: { VITE_API_PROXY: 'http://127.0.0.1:8012' },
  }],
})
