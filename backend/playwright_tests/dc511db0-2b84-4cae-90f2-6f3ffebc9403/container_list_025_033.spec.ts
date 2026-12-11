import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'Container List' }).click();
  });

  // @tc_id 69E-CLIS-025 @req_code FR-CL-05
  test('69E-CLIS-025: ทดสอบการแสดงรายการตรวจสอบ (Checklist) ในหน้าสรุป', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูล RCN: Valid-RCN-001 ในระบบเพื่อเข้าสู่หน้าสรุป');
    // Steps: 1. เข้าสู่หน้าสรุปข้อมูล, 2. ตรวจสอบสถานะ RCN และ Container Number
    await expect(page.getByText('RCN อ้างอิง VSED')).toBeVisible();
    await expect(page.getByText('Container Number ผ่าน Accept')).toBeVisible();
  });

  // @tc_id 69E-CLIS-026 @req_code FR-CL-05
  test('69E-CLIS-026: ทดสอบการแสดงช่องท่าเรือส่งข้อมูลตามชนิด RCN', async ({ page }) => {
    test.fixme(true, 'ต้องมีการเลือกประเภท RCN เพื่อตรวจสอบการแสดงผลของช่องท่าเรือ');
    // Logic: System RCN shows port field, Manual RCN hides it
  });

  // @tc_id 69E-CLIS-027 @req_code FR-CL-05
  test('69E-CLIS-027: ทดสอบ Negative Case การกรอกข้อมูลไม่ครบในหน้าสรุป', async ({ page }) => {
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('กรุณากรอกข้อมูลให้ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-CLIS-028 @req_code FR-CL-05
  test('69E-CLIS-028: ทดสอบ Negative Case การตรวจสอบค่าเกินขอบเขต (Boundary Value) ในหน้าสรุป', async ({ page }) => {
    const longText = 'a'.repeat(256);
    await page.getByPlaceholder('หมายเหตุ').fill(longText);
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('ข้อมูลเกินขอบเขตที่กำหนด')).toBeVisible();
  });

  // @tc_id 69E-CLIS-029 @req_code FR-CL-05
  test('69E-CLIS-029: ทดสอบ Negative Case การกรอกข้อมูลผิดรูปแบบในหน้าสรุป', async ({ page }) => {
    await page.getByLabel('วันที่').fill('32/13/2569');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('รูปแบบข้อมูลไม่ถูกต้อง')).toBeVisible();
  });

  // @tc_id 69E-CLIS-030 @req_code FR-CL-05
  test('69E-CLIS-030: ทดสอบ Negative Case หน้าสรุปข้อมูลเมื่อข้อมูลไม่ครบถ้วนหรือเกินขอบเขต', async ({ page }) => {
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('กรุณากรอกข้อมูลให้ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-CLIS-031 @req_code FR-CL-06
  test('69E-CLIS-031: ทดสอบการนำเข้าไฟล์ Excel ตาม Template', async ({ page }) => {
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'container_template_v1.xlsx');
    // Proceed through 4 steps
    await expect(page.getByText('สมบูรณ์')).toBeVisible();
  });

  // @tc_id 69E-CLIS-033 @req_code FR-CL-06
  test('69E-CLIS-033: ทดสอบ Negative Case ข้อมูลใน Cell ผิดประเภท (Data Type Mismatch)', async ({ page }) => {
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'invalid_data_type.xlsx');
    await expect(page.getByText('ข้อมูลใน Cell ผิดประเภท (Data Type Mismatch)')).toBeVisible();
  });
});
