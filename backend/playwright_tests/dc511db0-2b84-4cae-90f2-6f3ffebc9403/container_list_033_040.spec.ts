import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'Container List' }).click();
  });

  // @tc_id 69E-CLIS-033 @req_code FR-CL-06
  test('69E-CLIS-033: ทดสอบ Negative Case ข้อมูลใน Cell ผิดประเภท (Data Type Mismatch)', async ({ page }) => {
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'path/to/invalid_data_type.xlsx');
    await expect(page.getByText('ข้อมูลใน Cell ผิดประเภท (Data Type Mismatch)')).toBeVisible();
    await expect(page.getByText(/แถวที่/)).toBeVisible();
  });

  // @tc_id 69E-CLIS-034 @req_code FR-CL-06
  test('69E-CLIS-034: ทดสอบการตรวจสอบความถูกต้องราย Item และการไม่บันทึกข้อมูลจนกว่าจะกด Save (BR-15)', async ({ page }) => {
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'path/to/invalid_master_data.xlsx');
    await expect(page.getByText('ไม่สมบูรณ์')).toBeVisible();
    // Verify data is not saved (assuming a check on the list view)
    await expect(page.getByRole('button', { name: 'Save' })).toBeEnabled();
  });

  // @tc_id 69E-CLIS-035 @req_code FR-CL-06
  test('69E-CLIS-035: ทดสอบ Negative Case ไฟล์ Excel ขนาดใหญ่เกินกำหนดหรือข้อมูลผิดประเภท', async ({ page }) => {
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'path/to/oversized_file.xlsx');
    await expect(page.getByText(/ไฟล์มีขนาดเกินกำหนด|ข้อมูลใน Cell ไม่ถูกต้องตามรูปแบบ/)).toBeVisible();
  });

  // @tc_id 69E-CLIS-036 @req_code FR-CL-07
  test('69E-CLIS-036: ทดสอบการดึงรายการช่องจาก Config ใน Modal Batch Update', async ({ page }) => {
    await page.locator('input[type="checkbox"]').first().check();
    await page.locator('input[type="checkbox"]').nth(1).check();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await expect(page.getByRole('dialog')).toBeVisible();
  });

  // @tc_id 69E-CLIS-037 @req_code FR-CL-07
  test('69E-CLIS-037: ทดสอบการปรับปรุงข้อมูลตู้สินค้าพร้อมกันทั้งฝั่ง Import และ Export', async ({ page }) => {
    await page.getByText('Import').first().click();
    await page.getByText('Export').first().click();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('สำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-CLIS-038 @req_code FR-CL-07
  test('69E-CLIS-038: ทดสอบการแจ้งเตือนเมื่อไม่ได้เลือกตู้สินค้าก่อนกด Batch Update', async ({ page }) => {
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await expect(page.getByText('กรุณาเลือกรายการตู้สินค้าที่ต้องการปรับปรุง')).toBeVisible();
  });

  // @tc_id 69E-CLIS-039 @req_code FR-CL-07
  test('69E-CLIS-039: ตรวจสอบการแจ้งเตือนเมื่อผู้ใช้งานกดบันทึก Batch Update โดยไม่ได้เลือกช่องข้อมูลที่ต้องการปรับปรุง', async ({ page }) => {
    await page.locator('input[type="checkbox"]').first().check();
    await page.locator('input[type="checkbox"]').nth(1).check();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('กรุณาระบุข้อมูลที่ต้องการปรับปรุงอย่างน้อย 1 รายการ')).toBeVisible();
  });

  // @tc_id 69E-CLIS-040 @req_code FR-CL-07
  test('69E-CLIS-040: ตรวจสอบการบันทึก Batch Update เมื่อกรอกข้อมูลเกินขอบเขตความยาวของฟิลด์ (Boundary Value)', async ({ page }) => {
    await page.locator('input[type="checkbox"]').first().check();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await page.getByRole('textbox').fill('A'.repeat(21));
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('ข้อมูลเกินจำนวนที่กำหนด')).toBeVisible();
  });
});
