import { test, expect, Page } from '@playwright/test';
import { openVsed, clickChip as vsedChip, rows, settle, CHIPS as VSED_CHIPS, colTexts, hoursLeft, rowMenuItems, closeMenu } from './vsed_helpers';
import {
  openSaop, clickChip, readySaop, emptySaop, validateSaop, sendSaop, skipIfNoAnswer, openTimeline, rowItem, goStep,
  cellTexts, openColumnFilter, timelineDates, MAIN_RCN, saopRow,
} from './saop_helpers';
import { note, flat, peekCancel, ownOrFirst, blocked, OTHERS, saopToAccept, OWN_SAOP } from './e2e_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// End-to-end flows of Vessel Schedule (closing, cancel) and Ship Agent Operator (SAOPER) on the real Sea screens.

test.describe('E2E — Vessel Schedule และ Ship Agent Operator', () => {
  test.beforeEach(() => test.setTimeout(300_000));

  // @tc_id 69E-E2E-009 @req_code FR-VS-05, FR-VS-10
  test('69E-E2E-009: [E2E] การแก้ไขข้อมูลหลังจากสถานะ Partial Accept', async ({ page }) => {
    await openVsed(page);
    const chips = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
    note(`สถานะใน Vessel Schedule: ${VSED_CHIPS.join(', ')}`);
    expect(chips).toContain('Pre Arrival Accept');
    blocked('Vessel Schedule ไม่มีสถานะ Partial Accept (VSED ส่งทั้งใบ มีแค่ Draft/Error/Sent/Pre Arrival Accept/Close Vessel/Cancel) จึงไม่มีเอกสารให้ทดสอบ');
  });

  // @tc_id 69E-E2E-010 @req_code FR-VS-03, FR-VS-13
  test('69E-E2E-010: [E2E] การปิดลำเรือ (Closed Vessel) สำหรับเรือที่ ETA < 12 ชม.', async ({ page }) => {
    await openVsed(page);
    await vsedChip(page, 'Pre Arrival Accept');
    await page.getByRole('button', { name: /ต้องปิดลำเรือ/ }).click();
    await settle(page, 2000);
    const etas = await colTexts(page, 'ETA/ATA');
    test.skip(!etas.length, 'BLOCKED: ไม่มีเรือ Pre Arrival Accept ที่ ETA เหลือ < 12 ชม. ในระบบทดสอบ');
    const c = await peekCancel(page, rows(page).first(), 'Closed Vessel');
    note(`ETA ${etas[0]} (${hoursLeft(etas[0])} ชม.) · เมนู: ${c.items.join(', ')} · Closed Vessel เปิด "${c.text.slice(0, 160)}" (ไม่ยืนยัน)`);
    expect(c.items, 'ต้องมีปุ่ม Closed Vessel').toContain('Closed Vessel');
    expect(c.text, 'ต้องมี Modal ยืนยันการปิดลำเรือ').not.toBe('');
    blocked(`ยืนยันปิดลำเรือจริงไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-011 @req_code FR-VS-14
  test('69E-E2E-011: [E2E] การยกเลิกเอกสาร (CANMAN) สำหรับเรือที่ส่งไปแล้ว', async ({ page }) => {
    const seen: string[] = [];
    for (const chip of ['Sent', 'Pre Arrival Accept']) {
      await openVsed(page);
      if (!(await vsedChip(page, chip))) { seen.push(`${chip}: ไม่มีเอกสาร`); continue; }
      const c = await peekCancel(page, rows(page).first());
      seen.push(`${chip}: เมนู ${c.items.join('/')} · "${c.text.slice(0, 100)}" ช่องเหตุผล ${c.reason}`);
    }
    note(seen.join(' · '));
    expect(seen.some(s => /Cancel/.test(s.split('·')[0])), 'เอกสาร Sent/Accept ต้องมีคำสั่ง Cancel').toBe(true);
    blocked(`ยืนยันยกเลิกจริงไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-013 @req_code FR-SA-01, FR-SA-03, FR-SA-04, FR-SA-05, FR-SA-06, FR-SA-08
  test('69E-E2E-013: [E2E] ทดสอบการสร้างและส่งข้อมูล SAOPER สำเร็จจนถึงสถานะ Accept', async ({ page }) => {
    await saopToAccept(page);
  });

  // @tc_id 69E-E2E-014 @req_code FR-SA-02, FR-SA-06, FR-SA-08
  test('69E-E2E-014: [E2E] ทดสอบการแก้ไขข้อมูลหลังจากได้รับสถานะ Error', async ({ page }) => {
    await openSaop(page);
    test.skip(!(await clickChip(page, 'Error')), 'BLOCKED: ไม่มี SAOPER สถานะ Error ในระบบทดสอบ');
    const { row, own } = await ownOrFirst(page, OWN_SAOP);
    const items = await rowMenuItems(page, row);
    await closeMenu(page);
    const tl = await flat(await openTimeline(page, row));
    await page.keyboard.press('Escape');
    note(`เมนู: ${items.join(', ')} · Timeline: ${tl.slice(0, 200)}`);
    expect(items, 'สถานะ Error ต้องแก้ไขได้').toContain('Edit');
    expect(tl).toMatch(/Error/);
    if (!own) blocked(`แก้ไขและส่งใหม่บนเอกสารของผู้อื่นไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-015 @req_code FR-SA-01
  test('69E-E2E-015: [E2E] ทดสอบการค้นหาและกรองข้อมูลในหน้าตาราง SAOPER', async ({ page }) => {
    await openSaop(page);
    const dd = await openColumnFilter(page, 'ETA/ATA');
    const inputs = dd.locator('input');
    for (const [i, v] of [[0, '01/12/2026'], [1, '31/12/2026']] as [number, string][]) {
      await inputs.nth(i).click();
      await inputs.nth(i).pressSequentially(v);
      await page.keyboard.press('Enter');
      await page.waitForTimeout(400);
    }
    await dd.locator('button[id^="button_search_column_"]').or(dd.getByRole('button', { name: 'Search', exact: true })).first().click();
    await settle(page, 1500);
    await page.getByPlaceholder(/ค้นหาด้วย Vessel Name/).fill(MAIN_RCN);
    await page.getByRole('button', { name: 'Search', exact: true }).click();
    await settle(page, 2000);
    const head = (await page.locator('.ant-table-thead th').allInnerTexts()).map(s => s.replace(/\s+/g, ' ').trim()).filter(Boolean);
    const names = await cellTexts(page, 'Vessel Name / Voyage No. / RCN No.');
    note(`หัวตาราง: ${head.join(', ')} · ผล ${names.length}: ${names.slice(0, 3).join(' | ')}`);
    expect(names.length).toBeGreaterThan(0);
    for (const n of names) expect(n, 'ทุกแถวต้องตรงกับ RCN ที่ค้นหา').toContain(MAIN_RCN);
    for (const h of [/Vessel Name/, /Voyage/, /RCN/, /TCD|Status|สถานะ/]) expect(head.join(' | ')).toMatch(h);
  });

  // @tc_id 69E-E2E-016 @req_code FR-SA-08
  test('69E-E2E-016: [E2E] ทดสอบการยกเลิกเอกสาร (CANMAN)', async ({ page }) => {
    await openSaop(page);
    await clickChip(page, 'Accept');
    const row = rows(page).first();
    const items = await rowMenuItems(page, row);
    await closeMenu(page);
    await rowItem(page, row, 'Edit');
    await goStep(page, 'รายการ Container Operator');
    const header = (await page.getByRole('button').allInnerTexts()).map(s => s.trim()).filter(Boolean);
    const whole = header.filter(b => /CANMAN|Cancel All|ยกเลิกทั้งใบ|ยกเลิกเอกสาร|ส่ง Cancel/.test(b));
    const c = await peekCancel(page, rows(page).first());
    note(`เมนูแถว: ${items.join(', ')} · ปุ่มบนหน้า: ${header.slice(0, 12).join(', ')} · ยกเลิกราย Operator: "${c.text.slice(0, 120)}" (ไม่ยืนยัน)`);
    expect(items.concat(whole).some(i => /Cancel|ยกเลิก/.test(i)), "ต้องมีปุ่ม 'ยกเลิกเอกสาร' ทั้งใบ").toBe(true);
    blocked(`ยืนยันยกเลิกจริงไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-018 @req_code FR-SA-06, FR-SA-07
  test('69E-E2E-018: [E2E] ทดสอบการตรวจสอบความถูกต้อง (Validation) และ Modal Timeline', async ({ page }) => {
    const d = await emptySaop(page);
    const v = await validateSaop(page);
    note(`${d.ref} ไม่มี Operator: "${v.result.slice(0, 160)}" · ${v.panel}`);
    expect(`${v.result} ${v.panel}`, 'ต้องแจ้งจำนวนรายการที่ไม่ผ่าน (BR-19)').toMatch(/ไม่ผ่าน \(?[1-9]\d*\)?/);
    await openSaop(page);
    await clickChip(page, 'Accept');
    const tl = await flat(await openTimeline(page, rows(page).first()));
    const dates = timelineDates(tl);
    note(`Timeline: ${tl.slice(0, 200)}`);
    expect(dates.length).toBeGreaterThan(1);
    for (let i = 1; i < dates.length; i++) expect(dates[i - 1] >= dates[i], 'รายการล่าสุดต้องอยู่บนสุด').toBe(true);
  });
});
