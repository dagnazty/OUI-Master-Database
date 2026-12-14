// Exercise the deployed app in Chrome and refresh the README illustrations.
const { chromium } = require('playwright-core')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const site = 'https://dagnazty.dev/oui/'
const manifest = JSON.parse(fs.readFileSync('api/v4/index.json', 'utf8'))
const count = (n) => n.toLocaleString('en-US')

async function check() {
  const browser = await chromium.launch({ channel: 'chrome', headless: true })
  try {
    const context = await browser.newContext({
      viewport: { width: 1360, height: 1000 },
      locale: 'en-US',
      reducedMotion: 'reduce',
    })
    const page = await context.newPage()
    page.setDefaultTimeout(25000)
    const errors = []
    page.on('pageerror', (err) => errors.push(err.message))
    const ready = async (selector, part) => {
      const matches = page.locator(selector)
      const element = part
        ? matches.filter({ hasText: part }).first()
        : matches.first()
      await element.waitFor()
      await page.evaluate(() => document.fonts.ready.then(() => true))
      assert.ok(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth + 1,
        ),
        'Overflow in ' + page.url(),
      )
    }
    const snap = async (name) =>
      page.screenshot({ path: 'docs/' + name + '.png', animations: 'disabled' })
    await page.goto(site)
    await ready('#stats .metric', count(manifest.total))
    await ready('#lookup h1', 'ATLAS')
    await snap('atlas')
    await page.locator('nav a[href="#directory"]').click()
    await ready('#directory-search')
    await page.locator('#directory-search input').fill('Espressif')
    await page.locator('#directory-search button').click()
    await page.waitForURL(/#directory\?q=Espressif/)
    await page.locator('.org-grid a[href="#org?q=Espressif"]').click()
    await ready('.info-card')
    await ready('h2', 'Espressif')
    await ready('.info-card', 'Microcontrollers')
    await snap('profile')
    await page.locator('nav a[href="#insights"]').click()
    await ready('.status-strip', count(manifest.atlas.statuses.deregistered))
    await ready('#reading')
    await snap('insights')
    await page.locator('.status-strip a[href*="deregistered"]').click()
    await ready('.datagrid .retired', 'Deregistered')
    await page.locator('.datagrid .row').first().click()
    await ready('#content .warning', 'Deregistered on')
    await page.locator('[data-history]').click()
    await ready('.timeline', 'Removed')
    await page.locator('nav a[href="#changes"]').click()
    await ready('.pills', 'Changed')
    await page.setViewportSize({ width: 390, height: 844 })
    await ready('#compare')
    await page.locator('nav a[href="#lookup"]').click()
    await ready('#lookup h1')
    await snap('mobile')
    await page.locator('nav a[href="#directory"]').click()
    await ready('.org-grid .profile-card')
    await page.locator('nav a[href="#downloads"]').click()
    await ready('#content [data-offline]')
    await page.locator('#content [data-offline]').click()
    await page
      .getByRole('button', { name: /Saved offline/ })
      .waitFor({ timeout: 75000 })
    await context.setOffline(true)
    await page.reload({ waitUntil: 'domcontentloaded' })
    await ready('#content [data-offline]')
    await page.locator('nav a[href="#lookup"]').click()
    await ready('#stats .metric', count(manifest.total))
    await page.locator('#query').fill('Nintendo')
    await page.locator('#query').press('Enter')
    await ready('.datagrid .row')
    await page.locator('.datagrid .row').first().click()
    await ready('[data-history]')
    await page.locator('[data-history]').click()
    await ready('.timeline')
    await page.locator('nav a[href="#changes"]').click()
    await ready('.pills', 'Changed')
    assert.deepEqual(errors, [])
    console.log(
      'Desktop, mobile, organization filters, retirement history and offline reload passed.',
    )
  } finally {
    await browser.close()
  }
}
check().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
