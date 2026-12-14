import { test, expect, Page } from '@playwright/test';
import { td } from './spectra_auth';
import { openVsed, rows, settle, clickChip, rowMenuItems, closeMenu, createVsedDraft, vsedUrl, gotoRetry } from './vsed_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Vessel Schedule — row menu (FR-VS-05), calendar view (FR-VS-06), add/save (FR-VS-07)

const kinds = (items: string[]) => [...new Set(items.map(i => (/^XML/.test(i) ? 'XML' : i)))];

async function menuOf(page: Page, chip: string) {
  await openVsed(page);
  const n = await clickChip(page, chip);
  test.skip(n === 0, `BLOCKED: ระบบทดสอบไม่มีเอกสารสถานะ ${chip}`);
  const items = await rowMenuItems(page, rows(page).first());
  await closeMenu(page);
  test.info().annotations.push({ type: 'evidence', description: `${chip}: ${items.join(', ')}` });
  return items;
}

async function openCalendar(page: Page) {
  await openVsed(page);
  await page.getByRole('button', { name: 'ปฏิทิน' }).click();
  await expect(page.locator('.calendar-event').first()).toBeVisible({ timeout: 20000 });
  await settle(page, 800);
}

const events = (page: Page) => page.locator('.calendar-event:visible');
const monthCount = async (page: Page) => Number(((await page.getByText(/เรือในเดือนนี้\s*\d+\s*ลำ/).innerText()).match(/(\d+)\s*ลำ/) || ['', '0'])[1]);

/** Pick a value in one of the calendar's filter boxes (Port of Discharge / Message Function / TCD Status). */
async function calendarFilter(page: Page, box: string, value: string) {
  const sel = page.locator(`.ant-select[aria-label="${box}"]`).first();
  await sel.click();
  const dd = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden)').last();
  await expect(dd.locator('.ant-select-item-option').first()).toBeVisible({ timeout: 15000 });
  // typing the port code finds nothing (the box searches the hidden id, not the label):
  // note it as evidence and pick the option by scrolling the list instead
  await sel.locator('input').fill(value);
  await page.waitForTimeout(1200);
  const typed = await dd.locator('.ant-select-item-option').count();
  if (!typed) {
    test.info().annotations.push({ type: 'evidence', description: `พิมพ์ "${value}" ในตัวกรอง ${box} แล้วไม่พบตัวเลือก (ค้นด้วยรหัสท่าเรือไม่ได้) — เลือกจากรายการแทน` });
    await sel.locator('input').fill('');
    await page.waitForTimeout(800);
  }
  const opt = dd.locator(`.ant-select-item-option[title^="${value} "], .ant-select-item-option[title="${value}"]`).first();
  const holder = dd.locator('.rc-virtual-list-holder').first();
  const seen = new Set<string>();
  const hb = await holder.boundingBox();
  if (hb) await page.mouse.move(hb.x + 40, hb.y + 40);
  for (let i = 0; i < 80 && !(await opt.count()); i++) {
    for (const t of await dd.locator('.ant-select-item-option').evaluateAll(es => es.map(e => e.getAttribute('title') || ''))) seen.add(t);
    await page.mouse.wheel(0, 200);
    await page.waitForTimeout(120);
  }
  const thai = [...seen].filter(t => /^TH/.test(t));
  await expect(opt, `ตัวกรอง ${box} ไม่มี "${value}" — มีตัวเลือก ${seen.size} รายการ` +
    (thai.length ? ` (ท่าเรือไทย: ${thai.join(', ')})` : ' และไม่มีท่าเรือไทยเลย') + (typed ? '' : ', พิมพ์รหัสค้นหาไม่ได้')).toBeVisible({ timeout: 5000 });
  await opt.click();
  await page.keyboard.press('Escape');
  await settle(page, 2000);
}

async function calendarFilterCase(page: Page, tc: string) {
  const port = td(tc, 'Port');
  await openCalendar(page);
  const before = await monthCount(page);
  const all = (await events(page).allInnerTexts()).map(s => s.replace(/\s+/g, ' '));
  await calendarFilter(page, 'Port of Discharge', port);
  const after = await monthCount(page);
  const shown = (await events(page).allInnerTexts()).map(s => s.replace(/\s+/g, ' '));
  expect(after, `หลังกรอง Port ${port} ต้องเหลือเรือน้อยลง (${before} → ${after})`).toBeLessThan(before);
  expect(shown.length).toBeGreaterThan(0);
  // every vessel left really calls at that port: check them in the table
  for (const v of [...new Set(shown.map(s => s.split(' · ')[0]))].slice(0, 3)) {
    await gotoRetry(page, vsedUrl());
    await page.getByPlaceholder(/ค้นหาด้วย Vessel Name/).fill(v);
    await page.getByRole('button', { name: 'Search', exact: true }).click();
    await settle(page, 1500);
    const pods = await rows(page).evaluateAll(trs => trs.map(tr => (tr.querySelectorAll(':scope > td')[5]?.textContent || '').trim()));
    expect(pods, `เรือ ${v} ในปฏิทินต้องมีเที่ยวที่ Port ${port}`).toContain(port);
  }
  test.info().annotations.push({ type: 'evidence', description: `ก่อนกรอง ${before} ลำ (${all.length} รายการบนจอ) → ${after} ลำ` });
}

test.describe('Vessel Schedule — ปุ่มจัดการ ปฏิทิน และการเพิ่มข้อมูลเรือ', () => {
  // @tc_id 69E-VSED-036 @req_code FR-VS-05
  test('69E-VSED-036: ตรวจสอบปุ่มจัดการสำหรับสถานะ Close Vessel', async ({ page }) => {
    expect(kinds(await menuOf(page, 'Close Vessel')), 'Close Vessel ต้องมีเฉพาะ View, XML').toEqual(['View', 'XML']);
  });

  // @tc_id 69E-VSED-037 @req_code FR-VS-05
  test('69E-VSED-037: ตรวจสอบปุ่มจัดการสำหรับสถานะ Cancel', async ({ page }) => {
    expect(kinds(await menuOf(page, 'Cancel')), 'Cancel ต้องมีเฉพาะ View, XML').toEqual(['View', 'XML']);
  });

  // @tc_id 69E-VSED-038 @req_code FR-VS-06
  test('69E-VSED-038: ตรวจสอบการสลับมุมมองปฏิทิน', async ({ page }) => {
    await openCalendar(page);
    await expect(page.locator('thead th').filter({ hasText: 'VESSEL INFORMATION' })).toHaveCount(0);
    await expect(page.getByText(/เรือในเดือนนี้\s*\d+\s*ลำ/)).toBeVisible();
    expect(await events(page).count()).toBeGreaterThan(0);
    await page.getByRole('button', { name: 'ตาราง' }).click();
    await expect(rows(page).first()).toBeVisible({ timeout: 20000 });
  });

  // @tc_id 69E-VSED-039 @req_code FR-VS-06
  test('69E-VSED-039: ตรวจสอบสีของ Popup ข้อมูลเรือในปฏิทิน', async ({ page }) => {
    await openCalendar(page);
    const ev = events(page).first();
    const color = await ev.evaluate(e => getComputedStyle(e).color);
    await ev.hover();
    await page.waitForTimeout(1500);
    const popup = page.locator('.ant-popover:visible, .ant-tooltip:visible, .ant-modal-content:visible').last();
    if (!(await popup.count())) {
      await ev.click();
      await page.waitForTimeout(1500);
    }
    const shown = page.locator('.ant-popover:visible, .ant-tooltip:visible, .ant-modal-content:visible').last();
    expect(await shown.count(),
      `คลิกเรือในปฏิทินแล้วไม่มี Popup ข้อมูลเรือ — ระบบเปิดหน้า "${page.url().split('/manifest/')[1] || page.url()}" แทน`).toBeGreaterThan(0);
    const pc = await shown.evaluate(e => {
      const all = [e, ...Array.from(e.querySelectorAll('*'))] as HTMLElement[];
      return all.map(x => [getComputedStyle(x).color, getComputedStyle(x).borderTopColor, getComputedStyle(x).backgroundColor].join('|')).join(' ');
    });
    expect(pc, `Popup ต้องใช้สีเดียวกับรายการในปฏิทิน (${color})`).toContain(color.replace(')', '').replace('rgb(', ''));
  });

  // @tc_id 69E-VSED-040 @req_code FR-VS-06
  test('69E-VSED-040: ตรวจสอบการทำงานของตัวกรองในมุมมองปฏิทิน', async ({ page }) => {
    await calendarFilterCase(page, '69E-VSED-040');
  });

  // @tc_id 69E-VSED-041 @req_code FR-VS-06
  test('69E-VSED-041: ตรวจสอบการทำงานของตัวกรอง (Filter) ในมุมมองปฏิทิน', async ({ page }) => {
    await calendarFilterCase(page, '69E-VSED-041');
  });

  // @tc_id 69E-VSED-042 @req_code FR-VS-07
  test('69E-VSED-042: ทดสอบการบันทึกข้อมูลเรือและสร้างเลข Draft ตามรูปแบบที่กำหนด', async ({ page }) => {
    const { ref } = await createVsedDraft(page);
    const d = new Date();
    const ymd = `${String(d.getFullYear()).slice(2)}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`;
    expect(ref, 'เลข Draft ต้องเป็น DF-VSYYMMDDXXXXXX ของวันนี้').toMatch(new RegExp(`^DF-VS${ymd}\\d{6}$`));
    await expect(page.getByText('Vessel Schedule Created.')).toBeVisible();
  });

  // @tc_id 69E-VSED-043 @req_code FR-VS-07
  test('69E-VSED-043: ทดสอบค่าเริ่มต้น Message Function และการซ่อน Sender Registration ID', async ({ page }) => {
    await openVsed(page);
    await page.getByRole('button', { name: /Add Vessel Schedule/ }).click();
    const mf = page.locator('#vsed_inbound_message_function');
    await expect(mf).toBeVisible({ timeout: 30000 });
    await expect(mf).toBeDisabled();
    await expect(page.locator('.ant-select').filter({ has: mf })).toContainText('2 - Pre Arrival');
    await expect(page.getByText(/Sender Registration/i)).toHaveCount(0);
  });
});
