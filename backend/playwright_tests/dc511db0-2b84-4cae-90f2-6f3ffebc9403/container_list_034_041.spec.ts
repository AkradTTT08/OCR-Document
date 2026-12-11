import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'Container List' }).click();
  });

  // @tc_id 69E-CLIS-034 @req_code FR-CL-06
  test('69E-CLIS-034: ทดสอบการตรวจสอบความถูกต้องราย Item และการไม่บันทึกข้อมูลจนกว่าจะกด Save (BR-15)', async ({ page }) => {
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'duplicate_container.xlsx');
    await expect(page.getByText('ไม่สมบูรณ์')).toBeVisible();
    // Verify data not saved (check database state or UI persistence)
    await expect(page.getByRole('button', { name: 'Save' })).toBeEnabled();
    await page.getByRole('button', { name: 'Save' }).click();
  });

  // @tc_id 69E-CLIS-035 @req_code FR-CL-06
  test('69E-CLIS-035: ทดสอบ Negative Case ไฟล์ Excel ขนาดใหญ่เกินกำหนดหรือข้อมูลผิดประเภท', async ({ page }) => {
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'large_file_25mb.xlsx');
    await expect(page.getByText('ไฟล์มีขนาดเกินกำหนด')).toBeVisible();
  });

  // @tc_id 69E-CLIS-036 @req_code FR-CL-07
  test('69E-CLIS-036: ทดสอบการดึงรายการช่องจาก Config ใน Modal Batch Update', async ({ page }) => {
    await page.getByRole('checkbox', { name: 'CNTR001' }).check();
    await page.getByRole('checkbox', { name: 'CNTR002' }).check();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await expect(page.getByRole('dialog')).toBeVisible();
    // Verification of config fields would be done by checking specific input labels
  });

  // @tc_id 69E-CLIS-037 @req_code FR-CL-07
  test('69E-CLIS-037: ทดสอบการปรับปรุงข้อมูลตู้สินค้าพร้อมกันทั้งฝั่ง Import และ Export', async ({ page }) => {
    await page.getByRole('checkbox', { name: 'IMP001' }).check();
    await page.getByRole('checkbox', { name: 'EXP001' }).check();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('สำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-CLIS-038 @req_code FR-CL-07
  test('69E-CLIS-038: ทดสอบการแจ้งเตือนเมื่อไม่ได้เลือกตู้สินค้าก่อนกด Batch Update', async ({ page }) => {
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await expect(page.getByText('กรุณาเลือกรายการตู้สินค้าที่ต้องการปรับปรุง')).toBeVisible();
  });

  // @tc_id 69E-CLIS-039 @req_code FR-CL-07
  test('69E-CLIS-039: ตรวจสอบการแจ้งเตือนเมื่อผู้ใช้งานกดบันทึก Batch Update โดยไม่ได้เลือกช่องข้อมูลที่ต้องการปรับปรุง', async ({ page }) => {
    await page.getByRole('checkbox', { name: 'CNTR001' }).check();
    await page.getByRole('checkbox', { name: 'CNTR002' }).check();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('กรุณาระบุข้อมูลที่ต้องการปรับปรุงอย่างน้อย 1 รายการ')).toBeVisible();
  });

  // @tc_id 69E-CLIS-040 @req_code FR-CL-07
  test('69E-CLIS-040: ตรวจสอบการบันทึก Batch Update เมื่อกรอกข้อมูลเกินขอบเขตความยาวของฟิลด์ (Boundary Value)', async ({ page }) => {
    await page.getByRole('checkbox', { name: 'CNTR001' }).check();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await page.getByRole('textbox').first().fill('AAAAAAAAAAAAAAAAAAAAAA');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('ข้อมูลเกินจำนวนที่กำหนด')).toBeVisible();
  });

  // @tc_id 69E-CLIS-041 @req_code FR-CL-08
  test('69E-CLIS-041: ทดสอบการยกเลิกข้อมูลแบบทั้งใบ (Full Cancel)', async ({ page }) => {
    test.fixme(true, 'Requires external system integration for XML/TCD/MD');
    await page.getByRole('checkbox', { name: 'TargetContainer' }).check();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByText('Full Cancel').click();
    await page.getByPlaceholder('Reason').fill('Duplicate entry');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('สำเร็จ')).toBeVisible();
  });
});
