import { test, expect, Page } from '@playwright/test';
import { login } from './spectra_auth';
import {
  readyDraft, sendData, skipIfHubDown, listRowOfRef, goStep, settle, rows, btn, sendByRef, gotoRetry,
} from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

const RCN_IN = '23691203100000015';
const toast = (page: Page) => page.locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-modal-content:visible');

/** Fake the hub's answer to e_custom/submit (nothing reaches Ezybus). */
async function fakeSubmit(page: Page, status: number, body: unknown) {
  await page.route('**/e_custom/submit', route => route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) }));
}

test.describe('Master Sea Cargo Manifest', () => {
  // @tc_id 69E-MMAN-057 @req_code FR-MM-11
  test('69E-MMAN-057: ทดสอบการส่งข้อมูล XML ไปยัง TCD และ MD ตามกฎ BR-13', async ({ page }) => {
    test.setTimeout(300_000);
    await login(page);
    const ref = await readyDraft(page, RCN_IN);
    const r = await sendByRef(page, ref);
    // BR-13: Customs (TCD) first, then MD
    const tcd = r.recipients.indexOf('CUSTOMS'), md = r.recipients.indexOf('MD');
    expect(tcd, `ผู้รับต้องมี TCD (CUSTOMS): ${r.recipients.join(', ')}`).toBeGreaterThanOrEqual(0);
    expect(md, `ผู้รับต้องมี MD: ${r.recipients.join(', ')}`).toBeGreaterThan(tcd);
    skipIfHubDown(r);
    expect(r.ok, r.error).toBe(true);
  });

  // @tc_id 69E-MMAN-058 @req_code FR-MM-11
  test('69E-MMAN-058: ทดสอบการบันทึกสถานะและผลตอบกลับราย Item ลง Timeline', async ({ page }) => {
    test.setTimeout(300_000);
    await login(page);
    const ref = await readyDraft(page, RCN_IN);
    const mgtUrl = page.url();
    const r = await sendByRef(page, ref);
    // whatever the answer (Success or Fail), each B/L's timeline must record it
    await gotoRetry(page, mgtUrl);
    await settle(page, 1500);
    await goStep(page, 'รายการ B/L');
    await rows(page).first().getByRole('button', { name: /Draft|Sent|Accept|Error|Reject/ }).first().click();
    const tl = page.locator('.ant-modal-content:visible').last();
    await expect(tl).toContainText('สถานะ B/L');
    await settle(page, 1500);
    const text = (await tl.innerText()).replace(/\s+/g, ' ');
    expect(text, `Timeline ของ B/L ใน ${ref} ต้องบันทึกผลการส่ง (${r.ok ? 'สำเร็จ' : r.error}) — แสดงเพียง: "${text.slice(0, 200)}"`)
      .toMatch(/Sent|Error|Fail|ไม่สำเร็จ|timeout|Accept|Reject/i);
  });

  // @tc_id 69E-MMAN-059 @req_code FR-MM-11
  test('69E-MMAN-059: ทดสอบการจัดการกรณี Payload Size เกินกำหนดหรือการเชื่อมต่อขัดข้อง', async ({ page }) => {
    test.setTimeout(180_000);
    await login(page);
    const ref = await readyDraft(page, RCN_IN);
    await page.route('**/e_custom/submit', route => route.abort('timedout'));
    const r = await sendByRef(page, ref, 30_000);
    expect(r.ok).toBe(false);
    await expect(toast(page).filter({ hasText: /เชื่อมต่อ|ขัดข้อง|ไม่สำเร็จ|timeout|Payload/i }).first(),
      'ต้องแจ้ง "การเชื่อมต่อขัดข้อง" เมื่อ Network Timeout').toBeVisible({ timeout: 15000 });
    expect(r.attempts, `ต้องมีการ Retry — เรียก e_custom/submit ${r.attempts} ครั้ง`).toBeGreaterThan(1);
  });

  // @tc_id 69E-MMAN-060 @req_code FR-MM-11
  test('69E-MMAN-060: ทดสอบการส่งข้อมูล XML ขนาดใหญ่ (Payload Size) เกินขีดจำกัดที่ระบบกำหนด', async ({ page }) => {
    test.setTimeout(180_000);
    await login(page);
    const ref = await readyDraft(page, RCN_IN);
    await fakeSubmit(page, 413, { status_code: 413, message: 'Payload size exceeds limit' });
    const r = await sendByRef(page, ref, 30_000);
    expect(r.ok).toBe(false);
    await expect(toast(page).filter({ hasText: /Payload size exceeds limit|ขนาด.*เกิน/i }).first(),
      'ต้องแสดง "Payload size exceeds limit"').toBeVisible({ timeout: 15000 });
  });

  // @tc_id 69E-MMAN-061 @req_code FR-MM-11
  test('69E-MMAN-061: ทดสอบการจัดการกรณีการเชื่อมต่อ Ezybus ขัดข้องระหว่างการส่งข้อมูล (Timeout/Retry Mechanism)', async ({ page }) => {
    test.setTimeout(180_000);
    await login(page);
    const ref = await readyDraft(page, RCN_IN);
    await page.route('**/e_custom/submit', route => route.abort('timedout'));
    const r = await sendByRef(page, ref, 30_000);
    await expect(toast(page).filter({ hasText: /Connection Timeout|try again later|ลองใหม่/i }).first(),
      'ต้องแสดง "Connection Timeout, please try again later"').toBeVisible({ timeout: 15000 });
    expect(r.attempts, `ต้องส่งซ้ำตามจำนวนครั้งที่กำหนด — เรียก ${r.attempts} ครั้ง`).toBeGreaterThan(1);
  });

  // CANMAN works on an MMAN that Customs accepted. Ours never get there: the test site cannot
  // send to Ezybus (timeout 30 s). The Accept records on the site belong to other testers' work.
  const CANMAN_BLOCKED = 'BLOCKED: ต้องมี MMAN สถานะ Accept ของเราเอง — ระบบทดสอบส่งไป Ezybus ไม่ได้ (timeout 30000ms) จึงไม่มีรายการ Accept ที่ยกเลิกได้โดยไม่กระทบข้อมูลของผู้อื่น';

  // @tc_id 69E-MMAN-062 @req_code FR-MM-12
  test('69E-MMAN-062: ทดสอบการยกเลิกข้อมูล (CANMAN) ทั้งใบ', async () => {
    test.skip(true, CANMAN_BLOCKED);
  });

  // @tc_id 69E-MMAN-063 @req_code FR-MM-12
  test('69E-MMAN-063: ทดสอบการยกเลิกข้อมูล (CANMAN) รายรายการ', async () => {
    test.skip(true, CANMAN_BLOCKED);
  });

  // @tc_id 69E-MMAN-064 @req_code FR-MM-12
  test('69E-MMAN-064: ทดสอบการสร้างเลข Ref Cancel และบันทึกสถานะลง Timeline', async () => {
    test.skip(true, CANMAN_BLOCKED);
  });
});
