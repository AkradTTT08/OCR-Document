import { test, expect, Page } from '@playwright/test';
import {
  openClis, rows, settle, cellTexts, filterColumn, openColumnFilter, search, totalItems, messages, openAdd, addContainer,
  createClisDraft, goStep, containerPopup,
} from './clis_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Container List (CLIS) — list columns, filters and search checks (FR-CL-01), against the real screens

const headers = async (page: Page) =>
  (await page.locator('.ant-table-thead th').allInnerTexts()).map(s => s.replace(/\s+/g, ' ').trim()).filter(Boolean);

/** Type into the ETA/ATA (Arrival Date) range filter and press Search; returns what the boxes kept. */
async function typeArrival(page: Page, text: string) {
  const dd = await openColumnFilter(page, 'ETA/ATA');
  // a date range: Start date and End date boxes; both get the same text
  const inputs = dd.locator('input');
  for (const i of [0, 1]) {
    await inputs.nth(i).click();
    await inputs.nth(i).pressSequentially(text);
    await page.keyboard.press('Enter');
    await page.waitForTimeout(400);
  }
  const kept = `${await inputs.nth(0).inputValue()} – ${await inputs.nth(1).inputValue()}`;
  const request = page.waitForRequest(r => /filter-data-container-list/.test(r.url()), { timeout: 8000 }).catch(() => null);
  await dd.locator('button[id^="button_search_column_"]').or(dd.getByRole('button', { name: 'Search', exact: true })).first().click();
  const req = await request;
  await settle(page, 1200);
  return { kept, body: req?.postData() || '' };
}

/** Warning for a bad search value: a message, or the field shown in its error state. */
async function warned(page: Page, re: RegExp) {
  const msg = await messages(page).filter({ hasText: re }).count();
  const state = await page.locator('.ant-picker-status-error, .ant-input-status-error, .ant-picker-dropdown .ant-picker-status-error').count();
  return msg + state > 0;
}

test.describe('Container List — ตารางและการค้นหา', () => {
  test.beforeEach(() => test.setTimeout(180_000));

  // @tc_id 69E-CLIS-001 @req_code FR-CL-01
  test('69E-CLIS-001: ตรวจสอบการแสดงผลคอลัมน์ในหน้าตาราง Container List', async ({ page }) => {
    await openClis(page);
    const h = await headers(page);
    const first = (await rows(page).first().innerText()).replace(/\s+/g, ' ');
    // what the SRS lists, and where the screen shows it
    const need: [string, (h: string[]) => boolean][] = [
      ['Vessel Name', h => h.includes('Vessel Name')],
      ['Voyage No.', () => /Voy\. \S+/.test(first)],                          // in the Vessel Name cell
      ['RCN No.', () => /\b\d{17}\b/.test(first)],                            // in the Vessel Name cell
      ['Arrival Date', h => h.includes('ETA/ATA')],
      ['Disch. Port', h => h.some(x => /^(POD|Disch\. Port)$/.test(x))],
      ['Berth', h => h.includes('Berth')],
      ['Reference No.', h => h.includes('Reference No.')],
      ['Oper.', h => h.includes('Oper.')],
      ['Shed', h => h.some(x => /^Shed/.test(x))],
      ['ตู้/ขนาด/ประเภท', h => h.some(x => /ตู้.*ไซต์ตู้.*ประเภทตู้|ตู้\/ขนาด\/ประเภท/.test(x))],
      ['Gross Weight', h => h.includes('Gross Weight')],
      ['TCD', h => h.includes('TCD')],
      ['MD', h => h.includes('MD')],
      ['Port', h => h.includes('Port')],
      ['Create By', h => h.includes('Create By')],
    ];
    const missing = need.filter(([, ok]) => !ok(h)).map(([n]) => n);
    test.info().annotations.push({ type: 'evidence', description: `หัวตาราง: ${h.join(' | ')}` });
    expect(missing, `คอลัมน์ที่ไม่มีในตาราง Container List: ${missing.join(', ')} (หัวตาราง: ${h.join(', ')})`).toEqual([]);
  });

  // @tc_id 69E-CLIS-002 @req_code FR-CL-01
  test('69E-CLIS-002: ตรวจสอบการกรองข้อมูลตู้/ขนาด/ประเภท และหน่วยงาน', async ({ page }) => {
    await openClis(page);
    const before = await totalItems(page);
    await filterColumn(page, "ตู้ทั้งหมด - ไซต์ตู้ - ประเภทตู้", ["20'"]);
    await filterColumn(page, 'TCD', ['Accept']);
    const after = await totalItems(page);
    const cont = await cellTexts(page, 'ตู้ทั้งหมด - ไซต์ตู้ - ประเภทตู้');
    const tcd = await cellTexts(page, 'TCD');
    test.info().annotations.push({ type: 'evidence', description: `ก่อนกรอง ${before} รายการ → ขนาด 20' และ TCD Accept เหลือ ${after}` });
    expect(cont.length, 'ต้องมีรายการที่ตรงเงื่อนไข').toBeGreaterThan(0);
    expect(after).toBeLessThanOrEqual(before);
    for (const [i, c] of cont.entries()) {
      expect(c, `แถว ${i + 1} ต้องมีตู้ขนาด 20'`).toContain("20'");
      expect(tcd[i], `แถว ${i + 1} ต้องมีสถานะ TCD เป็น Accept`).toMatch(/^Accept\b/);
    }
  });

  // @tc_id 69E-CLIS-003 @req_code FR-CL-01
  test('69E-CLIS-003: ตรวจสอบการเปลี่ยน Label Load Port เป็น POL', async ({ page }) => {
    await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    await page.getByRole('button', { name: /เพิ่มตู้$/ }).click();
    const popup = containerPopup(page);
    await expect(popup).toContainText('Container No.');
    const text = (await popup.innerText()).replace(/\s+/g, ' ');
    const headersText = (await headers(page)).join(' | ');
    expect(text + headersText, 'ต้องไม่มีคำว่า Load Port เหลืออยู่').not.toMatch(/Load Port/i);
    const label = (text.match(/(POL|Port of Loading[^*]*)\s*\*/) || ['', ''])[1].trim();
    test.info().annotations.push({ type: 'evidence', description: `ชื่อช่องท่าเรือต้นทางในหน้าเพิ่มตู้: "${label}"` });
    expect(label, `ช่องท่าเรือต้นทางต้องชื่อ POL (ตอนนี้แสดงเป็น "${label}")`).toMatch(/\bPOL\b/);
  });

  // @tc_id 69E-CLIS-004 @req_code FR-CL-01
  test('69E-CLIS-004: ตรวจสอบการแจ้งเตือนเมื่อกรอกข้อมูลค้นหาผิดรูปแบบ', async ({ page }) => {
    await openClis(page);
    const { kept, body } = await typeArrival(page, 'ABC-DEF');
    test.info().annotations.push({ type: 'evidence', description: `ช่อง Arrival Date เก็บค่า "${kept}" · คำขอค้นหา: ${body.slice(0, 200)}` });
    expect(body, 'ค่าที่ผิดรูปแบบต้องไม่ถูกส่งไปค้นหา').not.toContain('ABC-DEF');
    expect(await warned(page, /Invalid Date|รูปแบบวันที่|ไม่ถูกต้อง/i), 'ต้องแจ้ง "Invalid Date Format" เมื่อกรอก ABC-DEF').toBe(true);
  });

  // @tc_id 69E-CLIS-005 @req_code FR-CL-01
  test('69E-CLIS-005: ตรวจสอบการแจ้งเตือนเมื่อกรอกข้อมูลเกินขอบเขต (RCN No.)', async ({ page }) => {
    await openClis(page);
    const box = page.getByPlaceholder(/ค้นหาด้วย Vessel Name/);
    await box.fill('');
    await box.pressSequentially('12345678901234567890');
    const v = await box.inputValue();
    await page.getByRole('button', { name: 'Search', exact: true }).click();
    await settle(page, 1500);
    const warn = await messages(page).filter({ hasText: /RCN|เกิน|exceed/i }).count();
    test.info().annotations.push({ type: 'evidence', description: `พิมพ์ 20 หลักแล้วช่องค้นหาเก็บ ${v.length} หลัก · ข้อความแจ้งเตือน ${warn} รายการ` });
    // either the box keeps at most 15 digits, or the search is refused with a message
    expect(v.length <= 15 || warn > 0, `RCN 20 หลักต้องถูกตัดเหลือ 15 หลักหรือแจ้งเตือน (ช่องเก็บ ${v.length} หลัก ไม่มีคำเตือน)`).toBe(true);
  });

  // @tc_id 69E-CLIS-006 @req_code FR-CL-01
  test('69E-CLIS-006: ตรวจสอบการแจ้งเตือนเมื่อค้นหาข้อมูลด้วยฟิลด์บังคับที่เป็นค่าว่าง', async ({ page }) => {
    await openClis(page);
    const all = await totalItems(page);
    await page.getByPlaceholder(/ค้นหาด้วย Vessel Name/).fill('');
    await page.getByRole('button', { name: 'Search', exact: true }).click();
    await settle(page, 1500);
    const warn = await messages(page).filter({ hasText: /กรุณาระบุข้อมูลที่ต้องการค้นหา/ }).count();
    test.info().annotations.push({ type: 'evidence', description: `กด Search โดยช่องว่าง: แสดง ${await totalItems(page)} รายการ (ทั้งหมด ${all})` });
    expect(warn, 'ต้องแจ้ง "กรุณาระบุข้อมูลที่ต้องการค้นหา"').toBeGreaterThan(0);
  });

  // @tc_id 69E-CLIS-007 @req_code FR-CL-01
  test('69E-CLIS-007: ตรวจสอบการแจ้งเตือนเมื่อกรอกข้อมูลค้นหาเกินขอบเขต (RCN No. เกิน 15 หลัก)', async ({ page }) => {
    await openClis(page);
    const box = page.getByPlaceholder(/ค้นหาด้วย Vessel Name/);
    await box.fill('1234567890123456');
    await page.getByRole('button', { name: 'Search', exact: true }).click();
    await settle(page, 1500);
    const msg = await messages(page).allInnerTexts();
    test.info().annotations.push({ type: 'evidence', description: `ช่องเก็บ ${(await box.inputValue()).length} หลัก · ข้อความ: ${msg.join(' | ') || '-'}` });
    expect(msg.join(' '), 'ต้องแจ้ง "ข้อมูล RCN No. เกินขอบเขตที่กำหนด (สูงสุด 15 หลัก)"').toMatch(/RCN.*เกินขอบเขต|สูงสุด 15/);
  });

  // @tc_id 69E-CLIS-008 @req_code FR-CL-01
  test('69E-CLIS-008: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลค้นหาผิดรูปแบบในหน้าตาราง Container List', async ({ page }) => {
    await openClis(page);
    const { kept, body } = await typeArrival(page, '32/13/2569');
    test.info().annotations.push({ type: 'evidence', description: `ช่อง Arrival Date เก็บค่า "${kept}" · คำขอค้นหา: ${body.slice(0, 200)}` });
    expect(body, 'วันที่ผิดต้องไม่ถูกส่งไปค้นหา').not.toMatch(/32\/13|2569-13/);
    expect(await warned(page, /Invalid Date|รูปแบบวันที่|ไม่ถูกต้อง/i), 'ต้องแจ้ง "Invalid Date Format" เมื่อกรอก 32/13/2569').toBe(true);
  });
});
