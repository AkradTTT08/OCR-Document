import { test, expect, Page } from '@playwright/test';
import { login } from './spectra_auth';
import { gotoRetry } from './mman_helpers';
import { openVsed, vsedUrl, rows, settle, search, colTexts, totalItems } from './vsed_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Vessel Schedule (VSED) list — FR-VS-01, written against the real screen
// (Manifest › Sea Manifest › Inbound (VSED) › Vessel Schedule (Inbound)).

const GROUPS = ['VESSEL INFORMATION', 'REFERENCE', 'RESPONSE'];
const LEAF = ['Vessel Name/Callsign', 'Voyage No.', 'ETA/ATA', 'POD', 'Berth', 'RCN No./Reference No.', 'Message Function', 'TCD', 'MD', 'Port'];

async function headers(page: Page) {
  return (await page.locator('thead th').allInnerTexts()).map(s => s.replace(/\s+/g, ' ').trim()).filter(Boolean);
}

/** A search with odd input must end in an empty table or a clear message — never a technical error. */
async function expectCleanSearch(page: Page, text: string) {
  const serverErrors: string[] = [];
  page.on('response', r => { if (r.status() >= 500 && /vessel-schedule/.test(r.url())) serverErrors.push(`${r.status()} ${r.url()}`); });
  await search(page, text);
  expect(serverErrors, 'การค้นหาต้องไม่ทำให้ระบบหลังบ้าน Error (HTTP 5xx)').toEqual([]);
  const tech = page.locator('.ant-message, .ant-notification').filter({ hasText: /500|Internal|Exception|SQL|syntax|undefined|stack/i });
  expect(await tech.count(), 'ต้องไม่แสดงข้อความ Error ทางเทคนิค').toBe(0);
  const empty = page.locator('.ant-empty, .ant-table-placeholder').filter({ hasText: /No data|ไม่พบข้อมูล|ไม่มีข้อมูล/i });
  const warn = page.locator('.ant-message, .ant-notification, .ant-form-item-explain-error').filter({ hasText: /Invalid|ไม่ถูกต้อง|รูปแบบ/i });
  if (await rows(page).count()) {
    // rows may only be shown when they really contain the text
    for (const t of await rows(page).allInnerTexts()) expect(t, `ผลการค้นหา "${text}" ต้องเกี่ยวข้องกับคำค้น`).toContain(text);
  } else {
    await expect(empty.or(warn).first(), 'ตารางว่างต้องบอกว่าไม่พบข้อมูล หรือแจ้งรูปแบบไม่ถูกต้อง').toBeVisible();
  }
}

test.describe('Vessel Schedule — รายการ', () => {
  // @tc_id 69E-VSED-001 @req_code FR-VS-01
  test('69E-VSED-001: ตรวจสอบการแสดงผลตาราง Vessel Schedule แยกเมนู Inbound/Outbound', async ({ page }) => {
    await openVsed(page, 'inbound');
    for (const h of [...GROUPS, ...LEAF]) expect(await headers(page)).toContain(h);
    // 25 rows a page, the rest behind the pager (the list does not load everything at once)
    expect(await rows(page).count()).toBeLessThanOrEqual(25);
    await gotoRetry(page, vsedUrl('outbound'));
    await expect(page.getByRole('heading', { name: 'Vessel Schedule (Outbound)' })).toBeVisible({ timeout: 30000 });
    await expect(rows(page).first()).toBeVisible({ timeout: 30000 });
    for (const h of GROUPS) expect(await headers(page)).toContain(h);
    expect(page.url()).toContain('/outbound/vessel_schedule');
  });

  // @tc_id 69E-VSED-002 @req_code FR-VS-01
  test('69E-VSED-002: ตรวจสอบรูปแบบข้อมูล Gross Weight ตาม BR-08', async ({ page }) => {
    await openVsed(page);
    const gw = (await colTexts(page, 'Gross Weight')).filter(t => t && t !== '-');
    expect(gw.length).toBeGreaterThan(0);
    for (const t of gw) expect(t, 'Gross Weight ต้องเป็นรูปแบบ 1,234.567 KGM').toMatch(/^\d{1,3}(,\d{3})*\.\d{3} KGM$/);
  });

  // @tc_id 69E-VSED-003 @req_code FR-VS-01
  test('69E-VSED-003: ตรวจสอบการแจ้งเตือนเมื่อค้นหาด้วยอักขระพิเศษ', async ({ page }) => {
    await openVsed(page);
    await expectCleanSearch(page, '!@#$');
  });

  // @tc_id 69E-VSED-004 @req_code FR-VS-01
  test('69E-VSED-004: ตรวจสอบการแสดงผลคอลัมน์กลุ่มข้อมูล VESSEL INFORMATION, REFERENCE และ RESPONSE', async ({ page }) => {
    await openVsed(page);
    const h = await headers(page);
    for (const x of [...GROUPS, ...LEAF]) expect(h, `ต้องมีคอลัมน์ ${x}`).toContain(x);
    // BR: groups sit in this order, left to right
    expect(h.indexOf('VESSEL INFORMATION')).toBeLessThan(h.indexOf('REFERENCE'));
    expect(h.indexOf('REFERENCE')).toBeLessThan(h.indexOf('RESPONSE'));
  });

  // @tc_id 69E-VSED-005 @req_code FR-VS-01
  test('69E-VSED-005: ตรวจสอบการแสดงผลหน้าตารางข้อมูลเมื่อระบบโหลดข้อมูลผิดพลาดหรือว่างเปล่า', async ({ page }) => {
    // an empty result from the server (nothing is changed on the site)
    await page.route('**/filter-data-vessel-schedule', async route => {
      const res = await route.fetch();
      const body = await res.json();
      const empty = (o: any): any => Array.isArray(o) ? [] : (o && typeof o === 'object' ? Object.fromEntries(Object.entries(o).map(([k, v]) => [k, /total|count/i.test(k) && typeof v === 'number' ? 0 : empty(v)])) : o);
      await route.fulfill({ response: res, json: empty(body) });
    });
    await openVsedEmpty(page);
    await expect(page.locator('.ant-empty, .ant-table-placeholder').filter({ hasText: /No data|ไม่พบข้อมูล|ไม่มีข้อมูล/i }).first()).toBeVisible();
    expect(await page.locator('.ant-message, .ant-notification').filter({ hasText: /Error|500/i }).count()).toBe(0);
  });

  // @tc_id 69E-VSED-006 @req_code FR-VS-01
  test('69E-VSED-006: ตรวจสอบการแสดงผลหน้าตารางข้อมูลเมื่อกรอกข้อมูลค้นหาผิดรูปแบบ', async ({ page }) => {
    await openVsed(page);
    await expectCleanSearch(page, '@#$%^&*');
  });

  // @tc_id 69E-VSED-007 @req_code FR-VS-01
  test('69E-VSED-007: ตรวจสอบการแสดงผลคอลัมน์กลุ่ม VESSEL INFORMATION, REFERENCE และ RESPONSE ในหน้าตาราง Vessel Schedule', async ({ page }) => {
    await openVsed(page);
    const h = await headers(page);
    for (const x of [...LEAF, 'Cargo', 'Gross Weight', 'SAOPER', 'CLIS', 'MMAN', 'Create By']) expect(h, `ต้องมีคอลัมน์ ${x}`).toContain(x);
  });

  // @tc_id 69E-VSED-008 @req_code FR-VS-01
  test('69E-VSED-008: ตรวจสอบการแจ้งเตือนเมื่อกรอกข้อมูลค้นหาในตาราง Vessel Schedule ผิดรูปแบบ', async ({ page }) => {
    await openVsed(page);
    await expectCleanSearch(page, '@#$%^&*');
    // a text longer than 255 characters
    await expectCleanSearch(page, 'X'.repeat(300));
    expect(await totalItems(page)).toBe(0);
  });
});

/** The list page when the server returns nothing: no first row to wait for. */
async function openVsedEmpty(page: Page) {
  await login(page);
  await gotoRetry(page, vsedUrl());
  await expect(page.getByRole('heading', { name: 'Vessel Schedule (Inbound)' })).toBeVisible({ timeout: 30000 });
  await settle(page, 2000);
}
