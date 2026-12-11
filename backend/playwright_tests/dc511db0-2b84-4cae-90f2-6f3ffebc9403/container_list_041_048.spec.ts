import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'Container List' }).click();
  });

  // @tc_id 69E-CLIS-041 @req_code FR-CL-08
  test('69E-CLIS-041: ทดสอบการยกเลิกข้อมูลแบบทั้งใบ (Full Cancel)', async ({ page }) => {
    test.fixme(true, 'ต้องการข้อมูลทดสอบที่มีอยู่จริงในระบบเพื่อทำการยกเลิก');
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByText('Full Cancel').click();
    await page.getByPlaceholder('ระบุเหตุผล').fill('Test Full Cancel');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('ระบบสร้างเลข Ref Cancel')).toBeVisible();
  });

  // @tc_id 69E-CLIS-042 @req_code FR-CL-08
  test('69E-CLIS-042: ทดสอบการยกเลิกข้อมูลแบบรายตู้ (Item Cancel)', async ({ page }) => {
    test.fixme(true, 'ต้องการข้อมูลทดสอบที่มีอยู่จริงในระบบเพื่อทำการยกเลิก');
    await page.getByRole('checkbox').nth(1).check();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByText('Item Cancel').click();
    await page.getByPlaceholder('ระบุเหตุผล').fill('Test Item Cancel');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('ระบบสร้างเลข Ref Cancel สำหรับตู้ที่เลือก')).toBeVisible();
  });

  // @tc_id 69E-CLIS-043 @req_code FR-CL-08
  test('69E-CLIS-043: ทดสอบการตรวจสอบความถูกต้องเมื่อไม่ระบุเหตุผลการยกเลิก', async ({ page }) => {
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('กรุณาระบุเหตุผลการยกเลิก')).toBeVisible();
  });

  // @tc_id 69E-CLIS-044 @req_code FR-CL-08
  test('69E-CLIS-044: ตรวจสอบการยกเลิกรายการที่สถานะปัจจุบันไม่อนุญาตให้ยกเลิก (เช่น สถานะ Cancelled แล้ว)', async ({ page }) => {
    await page.getByText('Cancelled').first().click();
    const cancelButton = page.getByRole('button', { name: 'Cancel' });
    await expect(cancelButton).toBeDisabled();
  });

  // @tc_id 69E-CLIS-045 @req_code FR-CL-08
  test('69E-CLIS-045: ตรวจสอบการยกเลิกโดยระบุเหตุผลที่มีอักขระพิเศษหรือเกินจำนวนตัวอักษรที่กำหนด', async ({ page }) => {
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('ระบุเหตุผล').fill('A'.repeat(256));
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('เหตุผลการยกเลิกไม่ถูกต้องหรือยาวเกินกำหนด')).toBeVisible();
  });

  // @tc_id 69E-CLIS-046 @req_code FR-CL-09
  test('69E-CLIS-046: ทดสอบการแสดงผล Modal Timeline สำหรับสถานะต่างๆ', async ({ page }) => {
    await page.getByText('Draft').first().click();
    await expect(page.getByText('Timeline')).toBeVisible();
    await expect(page.getByText('Draft')).toBeVisible();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-CLIS-047 @req_code FR-CL-09
  test('69E-CLIS-047: ทดสอบการแสดงผล Modal Timeline จากหน้า MGT', async ({ page }) => {
    await page.getByRole('link', { name: 'MGT' }).click();
    await page.getByText('Status').first().click();
    await expect(page.getByText('Timeline')).toBeVisible();
  });

  // @tc_id 69E-CLIS-048 @req_code FR-CL-09
  test('69E-CLIS-048: ทดสอบ Negative Case ของ Modal Timeline (ข้อมูลผิดรูปแบบ/เกินขอบเขต)', async ({ page }) => {
    await page.getByText('Status').first().click();
    await page.getByPlaceholder('ค้นหา').fill('!!!');
    await expect(page.getByText('Data not found')).toBeVisible();
  });
});
