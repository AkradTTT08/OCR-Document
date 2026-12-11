import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-065 @req_code IF-11, FR-SA-03
  test('69E-COMM-065: ทดสอบการดึงข้อมูลเรือจาก RCN ที่สถานะ Accept แล้ว (ไม่ใช่ Original Accept)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    await page.getByRole('link', { name: 'สร้างเอกสารใหม่' }).click();
    await page.getByPlaceholder('ระบุเลข RCN').fill('RCN-ACCEPT-001');
    await page.getByRole('button', { name: 'Fetch Data' }).click();
    await expect(page.locator('.vessel-info-display')).toBeVisible();
  });

  // @tc_id 69E-COMM-066 @req_code IF-11, FR-SA-03
  test('69E-COMM-066: ทดสอบการปฏิเสธการดึงข้อมูลหาก RCN เป็นสถานะ Original Accept', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    await page.getByRole('link', { name: 'สร้างเอกสารใหม่' }).click();
    await page.getByPlaceholder('ระบุเลข RCN').fill('RCN-ORIGINAL-ACCEPT');
    await page.getByRole('button', { name: 'Fetch Data' }).click();
    await expect(page.getByText('ไม่สามารถดึงข้อมูลจาก RCN ที่เป็น Original Accept ได้')).toBeVisible();
  });

  // @tc_id 69E-COMM-067 @req_code IF-11
  test('69E-COMM-067: ทดสอบการตรวจสอบความถูกต้องของข้อมูลเรือเมื่อมีการเปลี่ยน RCN อ้างอิง (Dirty Data Check)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    await page.getByPlaceholder('ระบุเลข RCN').fill('OLD-RCN');
    await page.getByPlaceholder('ข้อมูลเรือ').fill('Some Data');
    await page.getByPlaceholder('ระบุเลข RCN').fill('NEW-RCN');
    await page.getByRole('button', { name: 'Fetch Data' }).click();
    await expect(page.getByPlaceholder('ข้อมูลเรือ')).toHaveValue('');
  });

  // @tc_id 69E-COMM-068 @req_code IF-11, FR-SA-05
  test('69E-COMM-068: ทดสอบการตรวจสอบ RCN อ้างอิง VSED ที่สถานะ Accept ในขั้นตอนสรุป (Summary Step)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    await page.getByRole('link', { name: 'สร้างเอกสารใหม่' }).click();
    await page.getByPlaceholder('ระบุเลข RCN').fill('RCN-ACCEPT-001');
    await page.getByRole('button', { name: 'Fetch Data' }).click();
    await page.getByRole('tab', { name: 'Summary Step' }).click();
    await expect(page.getByText('สถานะ RCN: Accept')).toBeVisible();
  });

  // @tc_id 69E-COMM-069 @req_code FR-RM-12, FR-SA-06
  test('69E-COMM-069: ตรวจสอบความถูกต้องของ Berth Date ใน XML และรูปแบบวันที่', async ({ page }) => {
    test.fixme(true, 'ต้องมีการตรวจสอบไฟล์ XML ภายนอกระบบ');
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    await page.getByRole('tab', { name: 'Summary Step' }).click();
    await page.getByLabel('Berth Date').fill('2023-10-27');
    await page.getByRole('button', { name: 'Submit' }).click();
  });

  // @tc_id 69E-COMM-070 @req_code FR-RM-12, FR-CL-12
  test('69E-COMM-070: ตรวจสอบชื่อไฟล์และรูปแบบรายงาน CLIS', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByRole('link', { name: 'MGT' }).click();
    await page.getByRole('row', { name: 'Document 001' }).getByRole('checkbox').check();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'PDF' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toMatch(/CLIS_.*\.pdf/);
  });

  // @tc_id 69E-COMM-071 @req_code FR-RM-12, FR-MM-08
  test('69E-COMM-071: ตรวจสอบการทำงานของ Batch Update ใน MMAN ขาเข้า', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    await page.getByRole('tab', { name: 'ขั้นตอนที่ 2' }).click();
    await page.getByRole('row', { name: 'B/L 1' }).getByRole('checkbox').check();
    await page.getByRole('row', { name: 'B/L 2' }).getByRole('checkbox').check();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await page.getByPlaceholder('แก้ไขข้อมูล').fill('Updated');
    await page.getByRole('button', { name: 'บันทึก' }).click();
  });

  // @tc_id 69E-COMM-072 @req_code FR-RM-12, FR-SA-05
  test('69E-COMM-072: ตรวจสอบรายการตรวจสอบข้อมูลสรุปของ SAOPER (OI-07) ให้ครบถ้วน 3 ข้อ', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    await page.getByRole('tab', { name: 'Summary' }).click();
    const checklist = page.locator('.checklist-item');
    await expect(checklist).toHaveCount(3);
  });
});
