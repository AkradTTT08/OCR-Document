import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'Container List' }).click();
  });

  // @tc_id 69E-CLIS-025 @req_code FR-CL-05
  test('69E-CLIS-025: ทดสอบการแสดงรายการตรวจสอบ (Checklist) ในหน้าสรุป', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูลขั้นตอนที่ 3 ที่มีสถานะ RCN และ Container Number ที่ผ่านการ Accept แล้ว');
    await page.getByRole('button', { name: 'สรุปข้อมูล' }).click();
    await expect(page.getByText('RCN อ้างอิง VSED')).toBeVisible();
    await expect(page.getByText('Container Number ผ่าน Accept')).toBeVisible();
  });

  // @tc_id 69E-CLIS-026 @req_code FR-CL-05
  test('69E-CLIS-026: ทดสอบการแสดงช่องท่าเรือส่งข้อมูลตามชนิด RCN', async ({ page }) => {
    test.fixme(true, 'ต้องมีการเลือกประเภท RCN เพื่อตรวจสอบการแสดงผลของช่องท่าเรือ');
    await page.getByRole('button', { name: 'สรุปข้อมูล' }).click();
    // Logic for System RCN
    await expect(page.getByLabel('ท่าเรือส่งข้อมูล')).toBeVisible();
    // Logic for Manual RCN
    await expect(page.getByLabel('ท่าเรือส่งข้อมูล')).toBeHidden();
  });

  // @tc_id 69E-CLIS-027 @req_code FR-CL-05
  test('69E-CLIS-027: ทดสอบ Negative Case การกรอกข้อมูลไม่ครบในหน้าสรุป', async ({ page }) => {
    await page.getByRole('button', { name: 'สรุปข้อมูล' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('กรุณากรอกข้อมูลให้ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-CLIS-028 @req_code FR-CL-05
  test('69E-CLIS-028: ทดสอบ Negative Case การตรวจสอบค่าเกินขอบเขต (Boundary Value) ในหน้าสรุป', async ({ page }) => {
    await page.getByRole('button', { name: 'สรุปข้อมูล' }).click();
    await page.getByLabel('หมายเหตุ').fill('a'.repeat(256));
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('ข้อมูลเกินขอบเขตที่กำหนด')).toBeVisible();
  });

  // @tc_id 69E-CLIS-029 @req_code FR-CL-05
  test('69E-CLIS-029: ทดสอบ Negative Case การกรอกข้อมูลผิดรูปแบบในหน้าสรุป', async ({ page }) => {
    await page.getByRole('button', { name: 'สรุปข้อมูล' }).click();
    await page.getByLabel('วันที่').fill('invalid-date');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('รูปแบบข้อมูลไม่ถูกต้อง')).toBeVisible();
  });

  // @tc_id 69E-CLIS-030 @req_code FR-CL-05
  test('69E-CLIS-030: ทดสอบ Negative Case หน้าสรุปข้อมูลเมื่อข้อมูลไม่ครบถ้วนหรือเกินขอบเขต', async ({ page }) => {
    await page.getByRole('button', { name: 'สรุปข้อมูล' }).click();
    await page.getByLabel('ข้อมูลผู้ส่งข้อมูล').clear();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('กรุณากรอกข้อมูลให้ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-CLIS-031 @req_code FR-CL-06
  test('69E-CLIS-031: ทดสอบการนำเข้าไฟล์ Excel ตาม Template', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'path/to/valid_template.xlsx');
    // Assuming 4 steps modal flow
    await expect(page.getByText('สมบูรณ์')).toBeVisible();
  });

  // @tc_id 69E-CLIS-032 @req_code FR-CL-06
  test('69E-CLIS-032: ทดสอบ Negative Case ไฟล์ Excel ขนาดใหญ่เกินกำหนด', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Import Excel' }).click();
    // Mocking a large file upload
    await page.setInputFiles('input[type="file"]', {
      name: 'large_file.xlsx',
      mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      buffer: Buffer.alloc(21 * 1024 * 1024)
    });
    await expect(page.getByText('ไฟล์มีขนาดใหญ่เกินกว่าที่ระบบรองรับ')).toBeVisible();
  });
});
