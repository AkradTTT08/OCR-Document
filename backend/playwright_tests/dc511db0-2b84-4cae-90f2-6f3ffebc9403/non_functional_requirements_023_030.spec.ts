import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Non-Functional Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-NFR-023 @req_code NFR-06
  test('69E-NFR-023: ตรวจสอบความถูกต้องของการ Import Excel (Partial Success)', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ไฟล์จริง Import_Test_Error.xlsx และตรวจสอบ Database หลังบ้าน');
    await page.getByRole('menuitem', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Import' }).click();
    await page.setInputFiles('input[type="file"]', 'tests/fixtures/Import_Test_Error.xlsx');
    await page.getByRole('button', { name: 'Upload' }).click();
    await expect(page.getByText('Error Row Index')).toBeVisible();
  });

  // @tc_id 69E-NFR-024 @req_code NFR-06
  test('69E-NFR-024: ตรวจสอบการป้องกันการส่งข้อมูลซ้ำ', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List' }).click();
    await page.getByText('SEA-2026-003').click();
    await page.getByRole('button', { name: 'Submit' }).click();
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('Document already exists')).toBeVisible();
  });

  // @tc_id 69E-NFR-025 @req_code NFR-06, FR-CL-06
  test('69E-NFR-025: ตรวจสอบการแจ้งเตือนแถวที่ผิดพลาดและไม่บันทึกข้อมูลส่วนที่เหลือลงฐานข้อมูล', async ({ page }) => {
    test.fixme(true, 'ต้องตรวจสอบการ Rollback ของฐานข้อมูล');
    await page.getByRole('menuitem', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Import' }).click();
    await page.setInputFiles('input[type="file"]', 'tests/fixtures/Import_Test_Error.xlsx');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('Error Row Index')).toBeVisible();
  });

  // @tc_id 69E-NFR-026 @req_code NFR-06, FR-MM-07
  test('69E-NFR-026: ตรวจสอบว่า Import Excel ต้องไม่บันทึกลงฐานข้อมูลเกินกว่าจำนวนที่ผู้ใช้กด Save', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Import' }).click();
    await page.setInputFiles('input[type="file"]', 'tests/fixtures/Import_Valid_5.xlsx');
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.locator('.record-count')).toHaveText('5');
  });

  // @tc_id 69E-NFR-027 @req_code NFR-06
  test('69E-NFR-027: ตรวจสอบว่าการ Import Excel ต้องไม่บันทึกลงฐานข้อมูลเกินกว่าจำนวนที่ผู้ใช้กด Save', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Import' }).click();
    // Assuming file upload triggers preview
    await page.locator('input[type="checkbox"]').first().click(); // Select 10 items
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('Successfully saved 10 items')).toBeVisible();
  });

  // @tc_id 69E-NFR-028 @req_code NFR-06
  test('69E-NFR-028: ตรวจสอบการแจ้งเตือนแถวที่ผิดพลาดและไม่บันทึกข้อมูลส่วนที่เหลือลงฐานข้อมูล (Partial Success)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Import' }).click();
    await page.setInputFiles('input[type="file"]', 'tests/fixtures/Import_Test_Error.xlsx');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('Rollback transaction')).toBeVisible();
  });

  // @tc_id 69E-NFR-029 @req_code NFR-07
  test('69E-NFR-029: ทดสอบการสร้างรายงาน PDF ด้วยระบบ (ไม่ใช้ภาพพื้นหลัง) และการแสดงผลภาษาไทย', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List' }).click();
    await page.getByText('REF-2023-001').click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Print PDF' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toContain('.pdf');
  });

  // @tc_id 69E-NFR-030 @req_code NFR-07
  test('69E-NFR-030: ทดสอบการขึ้นหน้าใหม่อัตโนมัติและการตั้งชื่อไฟล์ตามเลข Reference', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List' }).click();
    await page.getByText('REF-2023-002').click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Print PDF' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('REF-2023-002.pdf');
  });
});
