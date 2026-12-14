import { test } from '@playwright/test';
import { rows, openClis, settle, openTimeline, closeMenu } from './clis_helpers';

// temporary (deleted after use): what our sent drafts look like now
test('own rows after send', async ({ page }) => {
  test.setTimeout(180_000);
  await openClis(page);
  const all = (await rows(page).allInnerTexts()).map(t => t.replace(/\s+/g, ' '));
  const idx = all.map((t, i) => /akrad/.test(t) && /\b1 ตู้/.test(t) ? i : -1).filter(i => i >= 0).slice(0, 3);
  for (const i of idx) {
    console.log('ROW', all[i]);
    const m = await openTimeline(page, rows(page).nth(i));
    console.log('TIMELINE', (await m.innerText()).replace(/\s+/g, ' ').slice(0, 800));
    await page.keyboard.press('Escape'); await settle(page, 600);
  }
});
