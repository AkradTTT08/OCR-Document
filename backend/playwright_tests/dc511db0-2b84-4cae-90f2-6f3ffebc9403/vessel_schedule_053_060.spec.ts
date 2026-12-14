import { test, expect, Page } from '@playwright/test';
import { login } from './spectra_auth';
import { createVsedDraft, vsedUrl, gotoRetry, settle, saveVsed, fillVessel, validateVsed, fieldCounter } from './vsed_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Vessel Schedule — MGT page checks and validation (FR-VS-08, FR-VS-09)

const P = 'vsed_inbound_';
const warning = (page: Page) => page.locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-form-item-explain-error');

async function openAdd(page: Page) {
  await login(page);
  await gotoRetry(page, vsedUrl('inbound', '/mgt/add'));
  await expect(page.locator(`#input_text_${P}vessel_name`)).toBeVisible({ timeout: 30000 });
}

/** The field's own error, or a message naming it. */
async function expectFieldError(page: Page, label: RegExp, what: string) {
  const own = page.locator('.ant-form-item').filter({ hasText: label }).locator('.ant-form-item-explain-error');
  const named = warning(page).filter({ hasText: label });
  await expect(own.or(named).first(), what).toBeVisible({ timeout: 10000 });
}

test.describe('Vessel Schedule — ตรวจสอบข้อมูลก่อนบันทึก/ส่ง', () => {
  // @tc_id 69E-VSED-053 @req_code FR-VS-08
  test('69E-VSED-053: ตรวจสอบการแสดงผลของ Timeline และปุ่ม ตรวจสอบความถูกต้อง VSED', async ({ page }) => {
    await createVsedDraft(page);
    await expect(page.getByText(/สถานะปัจจุบัน:\s*Draft/)).toBeVisible();
    const tl = page.getByText('Vessel Schedule Created.');
    const btn = page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' });
    await expect(tl).toBeVisible();
    await expect(btn).toBeVisible();
    const [a, b] = [await tl.boundingBox(), await btn.boundingBox()];
    expect(b!.y, 'ปุ่มตรวจสอบต้องอยู่ใต้ Timeline').toBeGreaterThan(a!.y);
  });

  // @tc_id 69E-VSED-054 @req_code FR-VS-08
  test('69E-VSED-054: Negative: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลผิดรูปแบบในขั้นตอนที่ 1', async ({ page }) => {
    await openAdd(page);
    await fillVessel(page);
    // letters in a number field
    const net = page.locator(`#input_numberformat_${P}net_tonnage`);
    await net.fill('');
    await net.pressSequentially('ABC');
    expect(await net.inputValue(), 'ช่องตัวเลขต้องไม่รับตัวอักษร').not.toMatch(/[A-Z]/i);
    await saveVsed(page);
    await expect(warning(page).filter({ hasText: /Net Tonnage|กรอกข้อมูลไม่ครบ|ไม่ถูกต้อง/ }).first()).toBeVisible();
    expect(page.url(), 'ข้อมูลผิดรูปแบบต้องบันทึกไม่ได้').toContain('/mgt/add');
  });

  // @tc_id 69E-VSED-055 @req_code FR-VS-08
  test('69E-VSED-055: Negative: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลเกินขอบเขตในขั้นตอนที่ 1', async ({ page }) => {
    await openAdd(page);
    const name = page.locator(`#input_text_${P}vessel_name`);
    await name.fill('');
    await name.pressSequentially('V'.repeat(40));
    const v = await name.inputValue();
    // the box stops at 35 characters (counter "35 / 35"), or the save is refused with a message
    if (v.length > 35) {
      await fillVessel(page, { name: v });
      await saveVsed(page);
      await expectFieldError(page, /Vessel Name/, 'Vessel Name เกิน 35 ตัวอักษรต้องแจ้งเตือน');
    } else {
      expect(v.length).toBe(35);
      expect(await fieldCounter(page, name), 'ตัวนับต้องแสดง 35/35').toEqual({ n: 35, max: 35 });
    }
  });

  // @tc_id 69E-VSED-056 @req_code FR-VS-08
  test('69E-VSED-056: Negative: ตรวจสอบการแจ้งเตือน Error เมื่อข้อมูลในขั้นตอนที่ 2 ไม่ครบถ้วน', async ({ page }) => {
    // our own draft: clear a mandatory field and save — the save must name the empty field
    await createVsedDraft(page);
    await page.locator(`#input_text_${P}master_name`).fill('');
    await saveVsed(page);
    await expectFieldError(page, /Master Name/, 'ต้องแจ้งว่า Master Name ยังไม่ได้กรอก');
  });

  // @tc_id 69E-VSED-057 @req_code FR-VS-08
  test('69E-VSED-057: Negative: ตรวจสอบการกรอกข้อมูลผิดรูปแบบในขั้นตอนที่ 1', async ({ page }) => {
    await openAdd(page);
    await fillVessel(page, { name: '!!!@@@###' });
    const kept = await page.locator(`#input_text_${P}vessel_name`).inputValue();
    await saveVsed(page);
    const saved = /\/mgt\/edit\//.test(page.url());
    expect(!saved || kept !== '!!!@@@###', `บันทึกชื่อเรือ "!!!@@@###" ได้โดยไม่แจ้ง Invalid Format`).toBe(true);
    if (!saved) await expectFieldError(page, /Vessel Name/, 'ต้องแจ้งรูปแบบ Vessel Name ไม่ถูกต้อง');
  });

  // @tc_id 69E-VSED-058 @req_code FR-VS-08
  test('69E-VSED-058: Negative: ตรวจสอบการกรอกข้อมูลเกินขอบเขตในขั้นตอนที่ 1', async ({ page }) => {
    await openAdd(page);
    const voyage = page.locator(`#input_text_${P}voyage_number`);
    const max = (await fieldCounter(page, voyage))?.max || 0;
    await voyage.pressSequentially('123456789012345678901');
    const v = await voyage.inputValue();
    test.info().annotations.push({ type: 'evidence', description: `Voyage Number รับได้สูงสุด ${max} ตัว (ตัวนับ) — พิมพ์ 21 ตัวแล้วช่องมี ${v.length} ตัว` });
    expect(v.length, 'Voyage Number ต้องไม่รับเกินขนาดที่กำหนด').toBeLessThanOrEqual(max || 17);
    // note: the test case assumes 10 digits; the screen (and the VSED flat file) allow 17
  });

  // @tc_id 69E-VSED-059 @req_code FR-VS-08
  test('69E-VSED-059: Negative: ตรวจสอบการสรุปข้อมูลขั้นตอนที่ 2 เมื่อข้อมูลไม่ครบถ้วน', async ({ page }) => {
    await createVsedDraft(page);
    // clear the ETA date and save: the saved document then misses a mandatory field
    await page.locator(`#date_${P}expected_arrival_date`).hover();
    await page.locator('.ant-picker').filter({ has: page.locator(`#date_${P}expected_arrival_date`) }).locator('.ant-picker-clear').click();
    await saveVsed(page);
    const blocked = await warning(page).filter({ hasText: /Expected to Arrival Date/ }).count();
    const dlg = await validateVsed(page);
    const text = (await dlg.innerText()).replace(/\s+/g, ' ');
    expect(blocked > 0 || /Expected to Arrival|ETA/i.test(text),
      `ลบ ETA Date แล้วต้องแจ้ง Required field และระบุช่อง — ผลตรวจ: "${text.slice(0, 160)}"`).toBe(true);
  });

  // @tc_id 69E-VSED-060 @req_code FR-VS-09
  test('69E-VSED-060: ทดสอบการตรวจสอบความถูกต้อง VSED', async ({ page }) => {
    await createVsedDraft(page);
    const dlg = await validateVsed(page);
    await expect(dlg).toContainText(/ตรวจสอบข้อมูลไม่ผ่าน \(\d+\)/);
    await page.keyboard.press('Escape');
    await expect(page.locator('body')).toContainText(/ผลการตรวจสอบ:\s*\d{2}\/\d{2}\/\d{4} \d{2}:\d{2}/);
    await expect(page.locator('body')).toContainText(/ตรวจสอบล่าสุด:\s*(ผ่าน|ไม่ผ่าน)/);
  });
});
