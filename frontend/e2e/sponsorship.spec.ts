import { expect, test, type Page } from '@playwright/test'

async function screenshot(page: Page, name: string) {
  if (process.env.HUB_CAPTURE_SCREENSHOTS === '1') {
    await page.screenshot({ path: `../docs/screenshots/${name}.png`, fullPage: name === 'public-inquiry-mobile' })
  }
}

test('public inquiry becomes an approved, evidence-linked sponsor recap', async ({ page }) => {
  const appErrors: string[] = []
  page.on('pageerror', error => appErrors.push(error.message))
  page.on('console', message => {
    // This flow intentionally exercises unauthenticated access and a rejected proof update.
    if (message.type() === 'error' && !/status of (401|422)\b/.test(message.text())) appErrors.push(message.text())
  })

  page.on('response', response => {
    if (response.status() >= 500) appErrors.push(`HTTP ${response.status()}: ${response.url()}`)
  })

  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  await expect(page).toHaveTitle(/Partnership Hub/)
  await expect(page.getByRole('heading', { name: 'Explore a partnership' })).toBeVisible()
  await page.keyboard.press('Tab')
  await expect(page.getByRole('link', { name: 'Skip to content' })).toBeFocused()
  await expect(page.getByLabel('Organization')).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  await page.getByRole('link', { name: 'Skip to content' }).evaluate(link => link.blur())
  await screenshot(page, 'public-inquiry-mobile')

  await page.getByLabel('Partnership interest').selectOption('Event sponsorship')
  await page.getByLabel('Organization').fill('Orchard Beacon Studio')
  await page.getByLabel('Contact name').fill('Morgan Sample')
  await page.getByLabel('Work email').fill('morgan@orchard.example.com')
  await page.getByLabel(/What would you like to explore/).fill('We would like to sponsor the event program.')
  await page.getByRole('button', { name: 'Submit inquiry' }).click()
  await expect(page.getByRole('heading', { name: 'Your inquiry was received.' })).toBeFocused()

  await page.setViewportSize({ width: 1536, height: 1024 })
  await page.getByRole('link', { name: 'Staff workspace' }).click()
  await expect(page.getByRole('heading', { name: 'Staff sign in' })).toBeVisible()
  await page.getByLabel('Staff email').fill('staff@partnership.example')
  const password = process.env.HUB_E2E_PASSWORD
  if (!password) throw new Error('Browser fixture password was not initialized.')
  await page.getByLabel('Password').fill(password)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Event dashboard' })).toBeVisible()
  await page.getByRole('button', { name: 'Overdue follow-ups' }).click()
  await expect(page.getByRole('button', { name: 'Northstar Atelier' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Orchard Beacon Studio' })).toHaveCount(0)
  await page.getByRole('button', { name: /Clear overdue/ }).click()

  await page.getByRole('button', { name: 'Orchard Beacon Studio' }).click()
  await expect(page.getByRole('heading', { name: 'Orchard Beacon Studio' })).toBeFocused()
  await page.getByLabel('Stage', { exact: true }).selectOption('Confirmed')
  await page.getByLabel('Partnership owner').selectOption({ label: 'Avery Moss' })
  await page.getByLabel('Next action').fill('Send event program proof')
  await page.getByLabel('Follow-up date').fill('2026-12-31')
  await page.getByLabel('Agreed amount (USD)').fill('1250.25')
  await page.getByRole('button', { name: 'Save pipeline changes' }).click()
  await expect(page.getByText('Pipeline changes saved.')).toBeVisible()
  await expect(page.getByText('Stage: New → Confirmed')).toBeVisible()
  await page.getByRole('button', { name: 'Confirmed sponsorships' }).click()
  await expect(page.getByRole('cell', { name: '$1,250.25' })).toBeVisible()
  await page.getByRole('button', { name: /Clear confirmed/ }).click()
  await page.evaluate(() => window.scrollTo(0, 0))
  await screenshot(page, 'staff-dashboard')

  await page.getByRole('button', { name: 'Add deliverable' }).click()
  await page.getByLabel('Deliverable title').fill('Program logo placement')
  await page.getByLabel('Delivery status').selectOption('Delivered')
  await page.getByRole('button', { name: 'Save deliverable' }).click()
  await expect(page.getByRole('alert')).toContainText('proof link')
  await page.getByLabel('Proof URL').fill('https://example.com/proof/program-logo')
  await page.getByRole('button', { name: 'Save deliverable' }).click()
  await expect(page.getByRole('link', { name: 'View proof for Program logo placement' })).toBeVisible()

  await page.getByRole('button', { name: 'Add deliverable' }).click()
  await page.getByLabel('Deliverable title').fill('Post-event social post')
  await page.getByRole('button', { name: 'Save deliverable' }).click()
  await expect(page.getByText('Post-event social post', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Generate draft' }).click()
  const recap = page.getByRole('region', { name: 'Sponsor recap' })
  await expect(recap.getByText('Simulated AI draft', { exact: true })).toBeVisible()
  await expect(recap.getByRole('link', { name: 'Delivered: Program logo placement' })).toBeVisible()
  await expect(recap.getByRole('link', { name: 'Post-event social post' })).toBeVisible()
  const original = await page.getByLabel('Recap text').inputValue()
  await page.getByLabel('Recap text').fill(original + '\n\nThank you for supporting this edition.')
  await expect(page.getByRole('button', { name: 'Approve recap' })).toBeDisabled()
  await page.getByRole('button', { name: 'Save recap edits' }).click()
  await expect(page.getByRole('button', { name: 'Approve recap' })).toBeEnabled()
  await page.getByRole('button', { name: 'Approve recap' }).click()
  await expect(recap.getByText(/Approved by Avery Moss/)).toBeVisible()
  if (process.env.HUB_CAPTURE_SCREENSHOTS === '1') {
    await recap.screenshot({ path: '../docs/screenshots/approved-recap.png' })
  }

  await page.reload()
  await page.getByRole('button', { name: 'Orchard Beacon Studio' }).click()
  await expect(recap.getByText(/Approved by Avery Moss/)).toBeVisible()
  await expect(recap.getByText(/Thank you for supporting this edition/)).toBeVisible()
  expect(appErrors).toEqual([])
})
