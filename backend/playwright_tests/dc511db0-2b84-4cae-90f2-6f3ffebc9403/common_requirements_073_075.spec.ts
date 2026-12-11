import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-073 @req_code FR-RM-12, FR-SA-06
  test('69E-COMM-073: ตรวจสอบการบังคับกรอก Container Operator Name ใน SAOPER (OI-08)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    // Assuming navigation to step 2 happens after initial entry
    await page.getByRole('tab', { name: 'ขั้นตอนที่ 2' }).click();
    await page.getByRole('button', { name: 'เพิ่มรายการ' }).click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    
    const alert = page.getByText('กรุณาระบุ Container Operator Name');
    await expect(alert).toBeVisible();
  });

  // @tc_id 69E-COMM-074 @req_code FR-RM-12, FR-CL-04, FR-CL-06
  test('69E-COMM-074: ตรวจสอบ Template Import CLIS และค่า Default ของรหัสท่า (OI-10)', async ({ page }) => {
    test.fixme(true, 'การดาวน์โหลดไฟล์และการตรวจสอบเนื้อหาไฟล์ภายนอกต้องใช้การจัดการ Download API และ File System');
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByRole('button', { name: 'ดาวน์โหลด Template' }).click();
    // Logic to verify file content and default port value
  });

  // @tc_id 69E-COMM-075 @req_code FR-RM-12, FR-MM-13
  test('69E-COMM-075: ตรวจสอบรายละเอียดรูปแบบรายงาน MMAN (OI-11)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    await page.getByRole('cell', { name: 'สมบูรณ์' }).first().click();
    await page.getByRole('button', { name: 'พิมพ์รายงาน' }).click();
    
    // Asserting report elements
    await expect(page.getByText('Header')).toBeVisible();
    await expect(page.getByText('B/L List')).toBeVisible();
    await expect(page.getByText('Container Details')).toBeVisible();
  });
});
