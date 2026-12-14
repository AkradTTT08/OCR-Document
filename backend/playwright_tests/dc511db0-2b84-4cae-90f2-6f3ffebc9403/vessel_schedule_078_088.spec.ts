import { test, expect, Page, Locator } from '@playwright/test';
import {
  createVsedDraft, openOwnDraft, openVsed, rows, settle, clickChip, rowMenuItems, closeMenu, rowItem, blockWrites, colTexts,
  hoursLeft, openRowTimeline, downloadXml, xmlProblems, alertBox,
} from './vsed_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Vessel Schedule — Ezybus down (FR-VS-12), Closed Vessel (FR-VS-13), Cancel (FR-VS-14).
// Closing or cancelling a real vessel belongs to other testers: those steps run with every write
// request stopped in the browser, so the screens and the request are checked and nothing changes.

const box = (page: Page) => page.locator('.ant-modal-content:visible, .alert-overlay:visible').last();

/** A Pre Arrival Accept row that is due for closing (≤ 12 ชม.). */
async function dueRow(page: Page): Promise<Locator> {
  await openVsed(page);
  await clickChip(page, 'Pre Arrival Accept');
  await page.getByRole('button', { name: /ต้องปิดลำเรือ/ }).click();
  await settle(page, 2000);
  test.skip((await rows(page).count()) === 0, 'BLOCKED: ไม่มีเรือ Pre Arrival Accept ที่ต้องปิดลำภายใน 12 ชม. ในระบบทดสอบ');
  return rows(page).first();
}

async function openCancel(page: Page, row: Locator) {
  await rowItem(page, row, 'Cancel');
  const dlg = page.locator('.ant-modal-content:visible').filter({ hasText: 'ยกเลิกเอกสาร Vessel Schedule' }).last();
  await expect(dlg).toBeVisible({ timeout: 15000 });
  return dlg;
}

test.describe('Vessel Schedule — ปิดลำเรือ และยกเลิกเอกสาร', () => {
  // @tc_id 69E-VSED-078 @req_code FR-VS-12
  test('69E-VSED-078: ตรวจสอบการส่งข้อมูล VSED กรณีระบบ Ezybus ไม่ตอบสนอง (Negative Case)', async ({ page }) => {
    test.setTimeout(300_000);
    const { ref } = await createVsedDraft(page);
    const row = await openOwnDraft(page, ref, '');
    await page.route('**/e_custom/submit', r => r.abort('timedout'));
    await rowItem(page, row, 'ส่งข้อมูล');
    await expect(box(page)).toContainText(/ใช่หรือไม่/);
    await box(page).getByRole('button', { name: /^(Confirm|ยืนยัน|ตกลง)$/ }).click();
    const msg = page.locator('.ant-message, .ant-notification, .alert-overlay:visible').filter({ hasText: /เชื่อมต่อ|Ezybus|ลองใหม่|ไม่สำเร็จ|Network/i }).first();
    await expect(msg, 'ต้องแจ้ง "ไม่สามารถเชื่อมต่อ Ezybus ได้ กรุณาลองใหม่อีกครั้ง"').toBeVisible({ timeout: 30000 });
    await expect(msg).toContainText(/Ezybus|เชื่อมต่อ/);
    await page.unroute('**/e_custom/submit');
    const again = await openOwnDraft(page, ref, '');
    const tl = await openRowTimeline(page, again, 0);
    await expect(tl, 'ส่งไม่ได้ต้องไม่บันทึกการส่งลง Timeline').not.toContainText(/Sent/);
  });

  // @tc_id 69E-VSED-080 @req_code FR-VS-13
  test('69E-VSED-080: ตรวจสอบการแสดงผลปุ่ม Closed Vessel เฉพาะรายการที่ต้องปิดลำเรือ (≤12 ชม.)', async ({ page }) => {
    test.setTimeout(240_000);
    await openVsed(page);
    await clickChip(page, 'Pre Arrival Accept');
    const etas = await colTexts(page, 'ETA/ATA');
    const wrong: string[] = [];
    let far = 0, near = 0;
    for (let i = 0; i < Math.min(etas.length, 10); i++) {
      const h = hoursLeft(etas[i]);
      if (h === null) continue;
      const items = await rowMenuItems(page, rows(page).nth(i));
      await closeMenu(page);
      const has = items.includes('Closed Vessel');
      if (h > 12) { far++; if (has) wrong.push(`เหลือ ${Math.round(h)} ชม. แต่มีปุ่ม Closed Vessel (${etas[i]})`); }
      else { near++; if (!has) wrong.push(`เหลือ ${Math.round(h)} ชม. แต่ไม่มีปุ่ม Closed Vessel`); }
    }
    test.info().annotations.push({ type: 'evidence', description: `ตรวจ ${far} แถวที่เหลือ > 12 ชม., ${near} แถวที่ ≤ 12 ชม.` });
    expect(far + near).toBeGreaterThan(0);
    expect(wrong, 'ปุ่ม Closed Vessel ต้องแสดงเฉพาะเรือที่เหลือ ≤ 12 ชม.').toEqual([]);
  });

  // @tc_id 69E-VSED-081 @req_code FR-VS-13
  test('69E-VSED-081: ตรวจสอบการทำงานของ Modal ยืนยันก่อนส่งข้อมูล Closed Vessel', async ({ page }) => {
    const row = await dueRow(page);
    const ref = ((await row.innerText()).match(/[A-Z]{4}\d{9}/) || [''])[0];
    const tried = await blockWrites(page);
    await rowItem(page, row, 'Closed Vessel');
    await expect(box(page)).toContainText(new RegExp(`ปิด Vessel Schedule.*${ref}.*ใช่หรือไม่`));
    await box(page).getByRole('button', { name: /^(Confirm|ยืนยัน)$/ }).click();
    await settle(page, 2500);
    expect(tried.length, 'กดยืนยันแล้วต้องส่งข้อมูลปิดลำเรือ').toBeGreaterThan(0);
    test.info().annotations.push({ type: 'evidence', description: `คำขอที่ระบบส่ง (ถูกหยุดไว้ในเบราว์เซอร์): ${tried.join(', ')}` });
  });

  // @tc_id 69E-VSED-082 @req_code FR-VS-13
  test('69E-VSED-082: ตรวจสอบการอัปเดตสถานะในคอลัมน์ Closed Vessel', async ({ page }) => {
    await openVsed(page);
    // the result of a real closing: rows in the Close Vessel card show the response in สถานะ
    const n = await clickChip(page, 'Close Vessel');
    expect(n).toBeGreaterThan(0);
    for (const t of await colTexts(page, 'สถานะ')) expect(t, 'สถานะต้องเป็น Close Vessel').toMatch(/Close Vessel/);
    for (const t of await colTexts(page, 'TCD')) expect(t).toMatch(/Sent|Error|Accept/);
    test.skip(true, 'BLOCKED บางส่วน: การกด Closed Vessel จริงต้องใช้เรือ Pre Arrival Accept ของชุดทดสอบเอง (มีแต่ของผู้ทดสอบคนอื่น) และระบบทดสอบส่งต่อ Ezybus ไม่ได้ — ตรวจได้เฉพาะผลของเรือที่ปิดแล้ว (ผ่าน)');
  });

  // @tc_id 69E-VSED-083 @req_code FR-VS-13
  test('69E-VSED-083: ตรวจสอบการกดปุ่ม Closed Vessel พร้อมกันหลายรายการ (Bulk Action)', async ({ page }) => {
    await dueRow(page);
    const boxes = await rows(page).evaluateAll(trs => trs.filter(tr => tr.querySelector('input[type=checkbox]:not([disabled])')).length);
    const bulk = page.getByRole('button', { name: /Closed Vessel|ปิดลำเรือ/ }).filter({ hasNotText: /ต้องปิดลำเรือ/ });
    expect(boxes, 'เรือที่ต้องปิดลำต้องเลือกได้หลายรายการ (มีช่องเลือก)').toBeGreaterThan(1);
    await expect(bulk.first(), 'ต้องมีปุ่ม Closed Vessel สำหรับรายการที่เลือก').toBeVisible();
  });

  // @tc_id 69E-VSED-086 @req_code FR-VS-14
  test('69E-VSED-086: ตรวจสอบการยกเลิกเอกสาร VSED สำหรับเรือปกติและเรือเปล่า', async ({ page }) => {
    test.setTimeout(240_000);
    await openVsed(page);
    await clickChip(page, 'Pre Arrival Accept');
    const cargo = await colTexts(page, 'Cargo');
    const full = cargo.findIndex(c => c.includes('✓')), empty = cargo.findIndex(c => !c.includes('✓'));
    test.skip(full < 0 || empty < 0, 'BLOCKED: ต้องมีทั้งเรือปกติและเรือเปล่าที่สถานะ Pre Arrival Accept');
    const tried = await blockWrites(page);
    for (const i of [full, empty]) {
      const dlg = await openCancel(page, rows(page).nth(i));
      await dlg.getByText('อื่นๆ', { exact: true }).click();
      await dlg.getByRole('button', { name: 'ส่งข้อมูล', exact: true }).click();
      const ok = box(page).filter({ hasText: /ใช่หรือไม่/ });
      if (await ok.count()) await ok.getByRole('button', { name: /^(Confirm|ยืนยัน)$/ }).click();
      await settle(page, 2000);
      await page.keyboard.press('Escape');
      await page.waitForTimeout(600);
    }
    expect(tried.length, 'ทั้งเรือปกติและเรือเปล่าต้องส่งคำขอยกเลิกได้').toBeGreaterThanOrEqual(2);
    test.info().annotations.push({ type: 'evidence', description: `คำขอ (ถูกหยุดไว้): ${tried.join(', ')}` });
  });

  // @tc_id 69E-VSED-087 @req_code FR-VS-14
  test('69E-VSED-087: ตรวจสอบการสร้างเลข Ref และ XML สำหรับการยกเลิก', async ({ page }) => {
    await openVsed(page);
    await clickChip(page, 'Cancel');
    const row = rows(page).first();
    const items = await rowMenuItems(page, row);
    await closeMenu(page);
    expect(items).toContain('XML (CANMAN)');
    const dl = page.waitForEvent('download', { timeout: 30000 });
    await rowItem(page, row, 'XML (CANMAN)');
    const d = await dl;
    const c: Buffer[] = [];
    for await (const x of await d.createReadStream()) c.push(Buffer.from(x));
    const xml = Buffer.concat(c).toString('utf8');
    expect(await xmlProblems(page, xml), 'XML การยกเลิกต้องถูกต้อง').toBe('');
    await rowItem(page, row, 'View');
    await settle(page, 2500);
    const cref = ((await page.locator('body').innerText()).replace(/\s+/g, ' ').match(/Cancel Reference No\.:?\s*([A-Z0-9-]+)/) || ['', ''])[1];
    expect(cref, 'ต้องมีเลข Cancel Reference No.').toMatch(/^[A-Z0-9]{6,}/);
    expect(xml, 'XML การยกเลิกต้องมีเลข Ref ของการยกเลิก').toContain(cref);
  });

  // @tc_id 69E-VSED-088 @req_code FR-VS-14
  test('69E-VSED-088: ตรวจสอบการเปลี่ยนสถานะเป็น Cancel หลังได้รับตอบกลับ', async ({ page }) => {
    await openVsed(page);
    const n = await clickChip(page, 'Cancel');
    expect(n).toBeGreaterThan(0);
    for (const t of await colTexts(page, 'Message Function')) expect(t).toContain('1 - Cancellation');
    for (const t of await colTexts(page, 'TCD')) expect(t, 'เอกสารที่ได้รับตอบกลับแล้วต้องเป็น Cancel').toContain('Cancel');
    const tl = await openRowTimeline(page, rows(page).first(), 0);
    await expect(tl).toContainText('Cancel');
  });
});
