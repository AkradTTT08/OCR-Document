import { test, expect, Page } from '@playwright/test';
import {
  createVsedDraft, openOwnDraft, validateVsed, saveVsed, refOnPage, downloadXml, xmlProblems, openVsed, clickChip, rows, settle,
  filterColumn, colTexts, hoursLeft, pickDate, rowMenuItems, closeMenu, gotoRetry, vsedUrl, search, dismissAlert,
} from './vsed_helpers';
import { note, flat, sendRowOrBlock, peekCancel, timelineOf, ownOrFirst, blocked, OTHERS, vsedToAccept } from './e2e_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// End-to-end flows of Vessel Schedule (VSED) on the real Sea screens, with our own Draft vessels.

const V = '#input_text_vsed_inbound_';

/** Leave a mandatory field empty, validate, fill it again, validate again. */
async function validateFixValidate(page: Page) {
  const d = await createVsedDraft(page);
  const name = page.locator(`${V}vessel_name`);
  const before = await name.inputValue();
  await name.fill('');
  const bad = await flat(await validateVsed(page));
  await page.keyboard.press('Escape');
  await settle(page, 600);
  const field = await page.locator('.ant-form-item-explain-error').allInnerTexts();
  await name.fill(before);
  await saveVsed(page);
  const good = await flat(await validateVsed(page));
  await page.keyboard.press('Escape');
  note(`${d.ref}: ลบ Vessel Name → "${bad.slice(0, 140)}" ${field.join(' | ')} · กรอกกลับ → "${good.slice(0, 100)}"`);
  expect(bad, 'ต้องแจ้งจำนวนที่ไม่ผ่าน').toMatch(/ไม่ผ่าน \([1-9]\d*\)/);
  expect(`${bad} ${field.join(' ')}`, 'ต้องระบุฟิลด์ Vessel Name').toMatch(/Vessel Name|ชื่อเรือ/i);
  expect(good, 'กรอกครบแล้วต้องผ่าน').not.toMatch(/ไม่ผ่าน \([1-9]/);
}

test.describe('E2E — Vessel Schedule', () => {
  test.beforeEach(() => test.setTimeout(300_000));

  // @tc_id 69E-E2E-001 @req_code FR-VS-07, FR-VS-08, FR-VS-09, FR-VS-12
  test('69E-E2E-001: [E2E] ทดสอบการสร้างและส่งข้อมูล Vessel Schedule จนถึงสถานะ Accept', async ({ page }) => {
    await vsedToAccept(page);
  });

  // @tc_id 69E-E2E-002 @req_code FR-VS-05, FR-VS-07, FR-VS-12, FR-VS-10
  test('69E-E2E-002: [E2E] ทดสอบการแก้ไขข้อมูลเรือที่สถานะ Draft และส่งข้อมูลใหม่', async ({ page }) => {
    test.setTimeout(420_000);
    const d = await createVsedDraft(page);
    await openOwnDraft(page, d.ref, 'Edit');
    const voyage = `E${d.voyage.slice(1)}`;
    await page.locator(`${V}voyage_number`).fill(voyage);
    await pickDate(page, 'date_vsed_inbound_expected_arrival_date', new Date(Date.now() + 6 * 86400000));
    await saveVsed(page);
    await dismissAlert(page);
    expect(await refOnPage(page), 'เลข Draft ต้องคงเดิม').toBe(d.ref);
    const row = await openOwnDraft(page, d.ref, '');
    await expect(row, 'ตารางต้องแสดงค่าที่แก้ไข').toContainText(voyage);
    await sendRowOrBlock(page, row, d.ref);
    await gotoRetry(page, vsedUrl());
    await search(page, voyage);
    const tl = await timelineOf(page, rows(page).filter({ hasText: voyage }).first());
    expect(tl, 'Timeline ต้องแสดงการส่งครั้งล่าสุด').toMatch(/Sent/);
  });

  // @tc_id 69E-E2E-003 @req_code FR-VS-09
  test('69E-E2E-003: [E2E] ทดสอบการตรวจสอบความถูกต้อง (Validation) และการแจ้งเตือน Error', async ({ page }) => {
    await validateFixValidate(page);
  });

  // @tc_id 69E-E2E-004 @req_code FR-VS-03
  test('69E-E2E-004: [E2E] ทดสอบการกรองข้อมูลเรือที่ต้องปิดลำเรือ (≤ 12 ชม.)', async ({ page }) => {
    await openVsed(page);
    await page.getByRole('button', { name: /ต้องปิดลำเรือ/ }).click();
    await settle(page, 2000);
    const etas = await colTexts(page, 'ETA/ATA');
    const hours = etas.map(hoursLeft);
    note(`แถวหลังกรอง ${etas.length}: ${etas.slice(0, 5).join(' | ')}`);
    test.skip(!etas.length, 'BLOCKED: ไม่มีเรือที่ ETA เหลือ ≤ 12 ชม. ในระบบทดสอบตอนนี้');
    expect(hours.every(h => h !== null), 'ทุกแถวต้องแสดงเวลานับถอยหลัง').toBe(true);
    expect(hours.filter(h => (h as number) > 12), 'ต้องแสดงเฉพาะเรือที่เหลือ ≤ 12 ชม.').toEqual([]);
    const color = await rows(page).first().locator('td').filter({ hasText: /ชม\./ }).first().evaluate(e => {
      const s = getComputedStyle(e.querySelector('span, div') || e); return `${s.color} ${s.backgroundColor}`;
    });
    note(`สีช่อง ETA: ${color}`);
    expect(color, 'ช่อง ETA ต้องเปลี่ยนสีตามสถานะ').not.toMatch(/^rgba?\(0, 0, 0(, 0\.\d+)?\) rgba\(0, 0, 0, 0\)$/);
  });

  // @tc_id 69E-E2E-005 @req_code FR-VS-14
  test('69E-E2E-005: [E2E] ทดสอบการยกเลิกเอกสาร (CANMAN) สำหรับเรือที่สถานะ Original Accept', async ({ page }) => {
    await openVsed(page);
    await filterColumn(page, 'Message Function', ['9 - Original']);
    await filterColumn(page, 'TCD', ['Accept']);
    test.skip((await rows(page).count()) === 0, 'BLOCKED: ไม่มี VSED สถานะ Original Accept ในระบบทดสอบ');
    const c = await peekCancel(page, rows(page).first());
    note(`เมนู: ${c.items.join(', ')} · Cancel เปิด "${c.text.slice(0, 160)}" · ช่องเหตุผล ${c.reason} · ไม่ยืนยัน (กันคำขอ ${c.tried.length})`);
    expect(c.items, 'Original Accept ต้องยกเลิกได้').toContain('Cancel');
    expect(c.reason, 'Modal ต้องมีช่องเหตุผลการยกเลิก').toBeGreaterThan(0);
    blocked(`ยืนยันยกเลิกจริงไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-006 @req_code FR-VS-05, FR-VS-10
  test('69E-E2E-006: [E2E] ทดสอบ Flow การแก้ไขข้อมูลหลังจากได้รับสถานะ Reject', async ({ page }) => {
    await openVsed(page);
    test.skip(!(await clickChip(page, 'Error')), 'BLOCKED: ไม่มี VSED สถานะ Error/Reject ในระบบทดสอบ');
    const { row, own } = await ownOrFirst(page);
    const tl = await timelineOf(page, row);
    const items = await rowMenuItems(page, row);
    await closeMenu(page);
    note(`${own ? 'ของเรา' : 'ของผู้อื่น'} · Timeline: ${tl.slice(0, 200)} · เมนู: ${items.join(', ')}`);
    expect(tl, 'Timeline ต้องบอกว่าติดปัญหาที่ใด').toMatch(/Error|Reject/);
    expect(items, 'สถานะ Error ต้องแก้ไขได้').toContain('Edit');
    if (!own) blocked(`แก้ไขและส่งใหม่บนเอกสารของผู้อื่นไม่ได้ — ${OTHERS}`);
    await sendRowOrBlock(page, row, 'VSED สถานะ Error ของเรา');
  });

  // @tc_id 69E-E2E-007 @req_code FR-VS-01, FR-VS-07, FR-VS-08, FR-VS-09, FR-VS-12
  test('69E-E2E-007: [E2E] สร้างและส่งข้อมูล VSED จนถึงสถานะ Accept', async ({ page }) => {
    await vsedToAccept(page);
  });

  // @tc_id 69E-E2E-008 @req_code FR-VS-09
  test('69E-E2E-008: [E2E] ตรวจสอบความถูกต้อง (Validation) และแก้ไขข้อมูล', async ({ page }) => {
    await validateFixValidate(page);
  });
});
