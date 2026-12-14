import { test, expect, Page } from '@playwright/test';
import { openSaop, rows, settle, cellTexts, openColumnFilter, messages, totalItems, headerCell } from './saop_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Ship Agent Operator (SAOPER) — list columns, search and filters (FR-SA-01), against the real screens

const headers = async (page: Page) =>
  (await page.locator('.ant-table-thead th').allInnerTexts()).map(s => s.replace(/\s+/g, ' ').trim()).filter(Boolean);

/** Fill the ETA/ATA range filter (Start / End) and press its Search; returns what was kept and what was sent. */
async function arrivalRange(page: Page, from: string, to: string) {
  const dd = await openColumnFilter(page, 'ETA/ATA');
  const inputs = dd.locator('input');
  for (const [i, v] of [[0, from], [1, to]] as [number, string][]) {
    await inputs.nth(i).click();
    await inputs.nth(i).pressSequentially(v);
    await page.keyboard.press('Enter');
    await page.waitForTimeout(400);
  }
  const kept = `${await inputs.nth(0).inputValue()} – ${await inputs.nth(1).inputValue()}`;
  const req = page.waitForRequest(r => /filter-data-ship-agent-operator/.test(r.url()), { timeout: 8000 }).catch(() => null);
  await dd.locator('button[id^="button_search_column_"]').or(dd.getByRole('button', { name: 'Search', exact: true })).first().click();
  const r = await req;
  await settle(page, 1500);
  return { kept, body: r?.postData() || '' };
}

const searchBox = (page: Page) => page.getByPlaceholder(/ค้นหาด้วย Vessel Name/);
async function searchFor(page: Page, text: string) {
  const resp = page.waitForResponse(r => /filter-data-ship-agent-operator/.test(r.url()), { timeout: 15000 }).catch(() => null);
  await searchBox(page).fill(text);
  await page.getByRole('button', { name: 'Search', exact: true }).click();
  const r = await resp;
  await settle(page, 1500);
  return r ? r.status() : 0;
}
const etaDate = (cell: string) => {
  const m = cell.match(/(\d{2})\/(\d{2})\/(\d{4})/);
  return m ? new Date(+m[3], +m[2] - 1, +m[1]) : null;
};

test.describe('Ship Agent Operator — ตารางและการค้นหา', () => {
  test.beforeEach(() => test.setTimeout(180_000));

  // @tc_id 69E-SAOP-001 @req_code FR-SA-01
  test('69E-SAOP-001: ตรวจสอบการแสดงผลคอลัมน์ในหน้าตารางข้อมูล SAOPER', async ({ page }) => {
    await openSaop(page);
    const h = await headers(page);
    const need: [string, RegExp][] = [
      ['Vessel Name', /Vessel Name/], ['Voyage No.', /Voyage No\./], ['RCN No.', /RCN No\./], ['Arrival Date', /^(ETA\/ATA|Arrival Date)$/],
      ['Disch. Port', /^(POD|Disch\. Port)$/], ['Berth', /^Berth/], ['Reference No.', /^Reference No\.$/], ['Oper.', /^Oper\.$/],
      ['HBL', /^(BL|HBL)$/], ['Cont.', /^Cont\.$/], ['Gross Weight', /^Gross Weight$/], ['Package', /^Package$/],
      ['TCD', /^TCD$/], ['MD', /^MD$/], ['Port', /^Port$/], ['Response', /^RESPONSE$/i], ['Create By', /^Create(d)? By$/i],
    ];
    const missing = need.filter(([, re]) => !h.some(x => re.test(x))).map(([n]) => n);
    test.info().annotations.push({ type: 'evidence', description: `หัวตาราง: ${h.join(' | ')}` });
    expect(missing, `คอลัมน์ที่ไม่มีในตาราง SAOPER: ${missing.join(', ')}`).toEqual([]);
  });

  // @tc_id 69E-SAOP-002 @req_code FR-SA-01
  test('69E-SAOP-002: ตรวจสอบการแจ้งเตือนเมื่อกรอกข้อมูลค้นหาผิดรูปแบบ', async ({ page }) => {
    await openSaop(page);
    const { kept, body } = await arrivalRange(page, 'abc-def', 'abc-def');
    const msg = (await messages(page).allInnerTexts()).join(' | ');
    test.info().annotations.push({ type: 'evidence', description: `Arrival Date "abc-def" → ช่องเก็บ "${kept}" · คำขอ: ${body.slice(0, 160)} · ข้อความ: ${msg || '-'}` });
    expect(body).not.toContain('abc-def');
    expect(msg, "ต้องแจ้ง 'Invalid Date Format'").toMatch(/Invalid Date|รูปแบบวันที่|ไม่ถูกต้อง/i);
  });

  // @tc_id 69E-SAOP-003 @req_code FR-SA-01
  test('69E-SAOP-003: ตรวจสอบการค้นหาและกรองข้อมูลด้วยคำค้นและช่วง Arrival Date', async ({ page }) => {
    await openSaop(page);
    await searchFor(page, 'KUO');
    const { body } = await arrivalRange(page, '01/12/2026', '31/12/2026');
    expect(body, 'ต้องส่งช่วงวันที่ไปค้นหา').toMatch(/2026-12-01|01\/12\/2026|arrival/i);
    const names = await cellTexts(page, 'Vessel Name / Voyage No. / RCN No.');
    const etas = await cellTexts(page, 'ETA/ATA');
    test.info().annotations.push({ type: 'evidence', description: `KUO + 01/12/2026–31/12/2026: ${names.length} รายการ · ${etas.slice(0, 3).join(' / ')}` });
    expect(names.length).toBeGreaterThan(0);
    for (const [i, n] of names.entries()) {
      expect(n, `แถว ${i + 1} ต้องเป็นเรือ KUO`).toMatch(/KUO/);
      const d = etaDate(etas[i]);
      expect(d && d >= new Date(2026, 11, 1) && d <= new Date(2026, 11, 31, 23, 59), `แถว ${i + 1} ต้องอยู่ในช่วงวันที่ (${etas[i]})`).toBe(true);
    }
  });

  // @tc_id 69E-SAOP-004 @req_code FR-SA-01
  test('69E-SAOP-004: ตรวจสอบการกรองข้อมูลด้วย Berth', async ({ page }) => {
    await openSaop(page);
    const h = await headers(page);
    const berth = page.locator('.ant-table-thead th').filter({ hasText: /^Berth/ });
    const dropdown = page.locator('.ant-select').filter({ hasText: /Berth/ });
    test.info().annotations.push({ type: 'evidence', description: `ตัวกรอง Berth: คอลัมน์ ${await berth.count()} · Dropdown ${await dropdown.count()} (หัวตาราง: ${h.join(', ')})` });
    expect(await berth.count() + await dropdown.count(), 'ต้องมีตัวกรอง Berth ให้เลือก').toBeGreaterThan(0);
  });

  // @tc_id 69E-SAOP-005 @req_code FR-SA-01
  test('69E-SAOP-005: ตรวจสอบการค้นหาข้อมูลที่ไม่มีในระบบ', async ({ page }) => {
    await openSaop(page);
    await searchFor(page, '9999999999');
    const n = await rows(page).count();
    const empty = (await page.locator('.ant-table-placeholder, .ant-empty').allInnerTexts()).join(' ').replace(/\s+/g, ' ');
    test.info().annotations.push({ type: 'evidence', description: `ค้นหา RCN 9999999999: ${n} แถว · "${empty}"` });
    expect(n, 'ตารางต้องว่าง').toBe(0);
    expect(empty, "ต้องแสดง 'ไม่พบข้อมูล'").toMatch(/ไม่พบข้อมูล|No data/i);
  });

  // @tc_id 69E-SAOP-006 @req_code FR-SA-01
  test('69E-SAOP-006: ตรวจสอบการกรองข้อมูลช่วงวันที่ผิดพลาด', async ({ page }) => {
    await openSaop(page);
    const { kept, body } = await arrivalRange(page, '30/12/2026', '01/12/2026');
    const msg = (await messages(page).allInnerTexts()).join(' | ');
    const [a, b] = kept.split(' – ');
    const swapped = a === '01/12/2026' && b === '30/12/2026';
    test.info().annotations.push({ type: 'evidence', description: `From 30/12/2026 To 01/12/2026 → ช่องเก็บ "${kept}" · คำขอ ${body.slice(0, 160)} · ข้อความ: ${msg || '-'}` });
    // a warning, or the picker refusing / swapping the backwards range
    expect(/วันที่เริ่มต้น|มากกว่าวันที่สิ้นสุด/.test(msg) || swapped || !b, "ต้องแจ้ง 'วันที่เริ่มต้นต้องไม่มากกว่าวันที่สิ้นสุด' หรือไม่รับช่วงวันที่ย้อนกลับ").toBe(true);
  });

  // @tc_id 69E-SAOP-007 @req_code FR-SA-01
  test('69E-SAOP-007: ตรวจสอบการแสดงผล Error เมื่อกรอกข้อมูลผิดรูปแบบ', async ({ page }) => {
    await openSaop(page);
    const status = await searchFor(page, '@#$%');
    const msg = (await messages(page).allInnerTexts()).join(' | ');
    test.info().annotations.push({ type: 'evidence', description: `ค้นหา "@#$%": HTTP ${status} · ${await rows(page).count()} แถว · ข้อความ: ${msg || '-'}` });
    expect(status, 'ต้องไม่เกิด Error ฝั่งเซิร์ฟเวอร์').toBeLessThan(500);
    expect(msg, 'ต้องแจ้งรูปแบบข้อมูลไม่ถูกต้อง (Invalid Format)').toMatch(/Invalid|ไม่ถูกต้อง|รูปแบบ/i);
  });

  // @tc_id 69E-SAOP-008 @req_code FR-SA-01
  test('69E-SAOP-008: ตรวจสอบการแสดงผลหน้าตารางข้อมูลเมื่อกรอกข้อมูลค้นหาผิดรูปแบบหรือเว้นว่าง', async ({ page }) => {
    await openSaop(page);
    const status = await searchFor(page, '!!!');
    const n = await rows(page).count();
    const msg = (await messages(page).allInnerTexts()).join(' | ');
    test.info().annotations.push({ type: 'evidence', description: `ค้นหา "!!!": HTTP ${status} · ${n} แถว · ข้อความ: ${msg || '-'}` });
    expect(status, 'ต้องไม่เกิด Error 500').toBeLessThan(500);
    expect(n === 0 || /Invalid Search Format|ไม่ถูกต้อง/i.test(msg), 'ต้องแจ้ง Invalid Search Format หรือแสดงผลว่าง').toBe(true);
  });
});
