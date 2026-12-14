import { test, expect, Page } from '@playwright/test';
import { td } from './spectra_auth';
import {
  openVsed, rows, settle, colTexts, hoursLeft, CHIPS, chipCount, clickChip, totalItems, createVsedDraft, saveVsed, vsedUrl,
} from './vsed_helpers';
import { gotoRetry } from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Vessel Schedule — closing filter (≤ 12 ชม.) and colours (FR-VS-03), status cards (FR-VS-04)

const closingBtn = (page: Page) => page.getByRole('button', { name: /ต้องปิดลำเรือ/ });

/** Rewrite the list request on its way out (nothing is changed on the site). */
async function tamperListRequest(page: Page, change: (body: any) => void) {
  await page.route('**/filter-data-vessel-schedule', route => {
    const body = JSON.parse(route.request().postData() || '{}');
    change(body);
    return route.continue({ postData: JSON.stringify(body) });
  });
}

async function noTechnicalError(page: Page) {
  expect(await page.locator('.ant-message, .ant-notification').filter({ hasText: /500|Internal|Exception|stack|undefined/i }).count(),
    'ต้องไม่แสดง Error ทางเทคนิค').toBe(0);
}

test.describe('Vessel Schedule — ปิดลำเรือ และการ์ดสถานะ', () => {
  // @tc_id 69E-VSED-018 @req_code FR-VS-03
  test('69E-VSED-018: ตรวจสอบการทำงานของตัวกรอง ETA < 12 ชม. และการปลดสีแถว', async ({ page }) => {
    await openVsed(page);
    await closingBtn(page).click();
    await settle(page, 2000);
    const etas = await colTexts(page, 'ETA/ATA');
    expect(etas.length, 'ต้องมีเรือที่ต้องปิดลำ').toBeGreaterThan(0);
    for (const e of etas) {
      const h = hoursLeft(e);
      expect(h, `แถว "${e}" ต้องมีเวลานับถอยหลัง`).not.toBeNull();
      expect(h!, `แถว "${e}" ต้องเหลือไม่เกิน 12 ชม.`).toBeLessThanOrEqual(12);
    }
    // the rows are highlighted (red when overdue, yellow when close)
    const marks = await rows(page).evaluateAll(trs => trs.map(tr => tr.className + '|' + getComputedStyle(tr.querySelector('td')!).backgroundColor));
    for (const m of marks) expect(m, 'แถวที่ต้องปิดลำต้องมีสีเตือน').toMatch(/danger|warning|rgb\((2[3-5]\d), (2[0-4]\d|1\d\d), /);
  });

  // @tc_id 69E-VSED-019 @req_code FR-VS-03
  test('69E-VSED-019: ตรวจสอบการทำงานของตัวกรอง ≤ 12 ชม. เมื่อไม่มีข้อมูลเรือที่มี RCN', async ({ page }) => {
    await openVsed(page);
    await closingBtn(page).click();
    await settle(page, 2000);
    const rcn = await colTexts(page, 'RCN No./Reference No.');
    expect(rcn.length).toBeGreaterThan(0);
    for (const r of rcn) expect(r, 'BR-14: นับถอยหลังเฉพาะเรือที่มี RCN').toMatch(/^\d{17}/);
  });

  // @tc_id 69E-VSED-020 @req_code FR-VS-03
  test('69E-VSED-020: ตรวจสอบการแสดงสี ETA/ATA เมื่อข้อมูลวันที่ผิดรูปแบบ', async ({ page }) => {
    const bad = td('69E-VSED-020', 'Invalid Date');
    const { ref, url } = await createVsedDraft(page);
    const eta = page.locator('#date_vsed_inbound_expected_arrival_date');
    const before = await eta.inputValue();
    await eta.click(); await eta.fill(bad); await page.keyboard.press('Tab');
    await saveVsed(page);
    expect(await eta.inputValue(), 'วันที่ผิดรูปแบบต้องไม่ถูกเก็บ').not.toContain(bad);
    // the list still shows a real date (with its colour) for our draft
    await gotoRetry(page, vsedUrl());
    await clickChip(page, 'Draft');
    const row = rows(page).filter({ hasText: ref }).first();
    await expect(row).toBeVisible();
    const cell = (await row.locator(':scope > td').nth(4).innerText()).replace(/\s+/g, ' ');
    expect(cell).toMatch(/ETA \d{2}\/\d{2}\/\d{4}/);
    expect(cell).toContain(before.replace(/-/g, '/'));
    expect(page.url()).not.toBe(url);
  });

  // @tc_id 69E-VSED-021 @req_code FR-VS-03
  test('69E-VSED-021: ตรวจสอบการจัดการ Error เมื่อกรองข้อมูล ≤ 12 ชม. ด้วยค่า Input ที่ผิดรูปแบบ', async ({ page }) => {
    await openVsed(page);
    const all = await totalItems(page);
    for (const bad of [-1, 'ABC']) {
      await tamperListRequest(page, b => { if (b.filters?.vss_closing_due !== undefined) b.filters.vss_closing_due = bad; });
      const answer = page.waitForResponse(r => /filter-data-vessel-schedule/.test(r.url()));
      await closingBtn(page).click();
      const res = await answer;
      await settle(page, 1500);
      await noTechnicalError(page);
      expect(res.status(), `ค่าตัวกรอง ${bad} ต้องไม่ทำให้ระบบหลังบ้านล่ม`).toBeLessThan(500);
      // either a clear warning, or the bad value is ignored (no wrong filtering)
      const warned = await page.locator('.ant-message, .ant-notification').filter({ hasText: /Invalid filter|ไม่ถูกต้อง/i }).count();
      const shown = await totalItems(page);
      expect(warned > 0 || shown <= all, `ค่าตัวกรอง ${bad}: แสดง ${shown} รายการ`).toBe(true);
      await page.unroute('**/filter-data-vessel-schedule');
      await closingBtn(page).click();
      await settle(page, 1500);
    }
  });

  // @tc_id 69E-VSED-022 @req_code FR-VS-04
  test('69E-VSED-022: ตรวจสอบการแสดงผลการ์ดสรุปสถานะ 3 ใบ', async ({ page }) => {
    await openVsed(page);
    for (const title of ['Draft / Error / Sent', 'Pre Arrival Accept / Close Vessel', 'Cancel']) {
      await expect(page.getByText(title, { exact: true }).first(), `ต้องมีการ์ด "${title}"`).toBeVisible();
    }
    for (const c of CHIPS) expect(await chipCount(page, c)).toBeGreaterThanOrEqual(0);
  });

  // @tc_id 69E-VSED-023 @req_code FR-VS-04
  test('69E-VSED-023: ตรวจสอบการกรองข้อมูลตารางด้วยการกดการ์ดสถานะ', async ({ page }) => {
    await openVsed(page);
    const n = await clickChip(page, 'Draft');
    expect(await totalItems(page), 'จำนวนรายการต้องตรงกับการ์ด Draft').toBe(n);
    for (const t of await colTexts(page, 'TCD')) expect(t).toContain('Draft');
  });

  // @tc_id 69E-VSED-024 @req_code FR-VS-04
  test('69E-VSED-024: ตรวจสอบการแสดงชื่อสถานะ Sent', async ({ page }) => {
    await openVsed(page);
    await expect(page.getByRole('button', { name: /^Sent: \d+$/ })).toBeVisible();
    expect(await page.getByRole('button', { name: /^Send: \d+$/ }).count()).toBe(0);
    await clickChip(page, 'Sent');
    const body = (await page.locator('main, body').first().innerText());
    expect(body).toContain('Sent');
    // status words in the table (TCD / MD / Port columns) must also say Sent, never Send
    const bad = (await rows(page).allInnerTexts()).map(s => s.replace(/\s+/g, ' ')).filter(s => /\bSend\b/.test(s));
    expect(bad, `ต้องไม่ใช้คำว่า Send เป็นชื่อสถานะ — พบใน ${bad.length} แถว เช่น "${(bad[0] || '').slice(0, 160)}"`).toEqual([]);
    expect(body).not.toMatch(/\bSend\b/);
  });

  // @tc_id 69E-VSED-025 @req_code FR-VS-04
  test('69E-VSED-025: ตรวจสอบการแจ้งเตือนเมื่อส่งค่า Filter สถานะผิดพลาด', async ({ page }) => {
    await openVsed(page);
    const all = await totalItems(page);
    const bad = td('69E-VSED-025', 'Status');
    await tamperListRequest(page, b => { b.cardStatusIds = [bad]; b.cardFilterKeys = [bad]; });
    const answer = page.waitForResponse(r => /filter-data-vessel-schedule/.test(r.url()));
    await page.getByRole('button', { name: /^Draft: \d+$/ }).click();
    const res = await answer;
    await settle(page, 1500);
    expect(res.status(), `สถานะ "${bad}" ต้องไม่ทำให้ระบบหลังบ้านล่ม`).toBeLessThan(500);
    await noTechnicalError(page);
    const warned = await page.locator('.ant-message, .ant-notification').filter({ hasText: /Invalid status|ไม่ถูกต้อง/i }).count();
    const shown = await totalItems(page);
    // an unknown status must not return the wrong rows
    expect(warned > 0 || shown === 0 || shown === all, `สถานะ "${bad}" แสดง ${shown} รายการ โดยไม่แจ้งเตือน`).toBe(true);
  });
});
