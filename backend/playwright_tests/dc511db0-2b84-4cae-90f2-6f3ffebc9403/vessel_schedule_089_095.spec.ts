import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-089 @req_code FR-VS-14
  test('69E-VSED-089: ตรวจสอบการยกเลิกเอกสาร VSED สำหรับเรือเปล่า (Empty Vessel)', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูลเรือประเภท Empty Vessel ในระบบเพื่อทำการทดสอบ');
    await page.getByPlaceholder('Search').fill('Empty');
    await page.getByRole('row').filter({ hasText: 'Empty' }).getByRole('button', { name: 'Cancel' }).click();
    await page.getByLabel('เหตุผลการยกเลิก').fill('Test Cancel');
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('ระบบสร้างเลข Ref ของ Cancel และส่ง XML เข้า Ezybus ได้สำเร็จสำหรับเรือเปล่า')).toBeVisible();
  });

  // @tc_id 69E-VSED-090 @req_code FR-VS-14
  test('69E-VSED-090: ตรวจสอบการแจ้งเตือนเมื่อไม่ระบุเหตุผลการยกเลิกเอกสาร', async ({ page }) => {
    await page.getByRole('button', { name: 'Cancel' }).first().click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('กรุณาระบุเหตุผลการยกเลิก')).toBeVisible();
  });

  // @tc_id 69E-VSED-093 @req_code FR-VS-15
  test('69E-VSED-093: ตรวจสอบการแสดงผลเครื่องหมายถูกในคอลัมน์ Cargo', async ({ page }) => {
    const cargoColumn = page.getByRole('columnheader', { name: 'Cargo' });
    await expect(cargoColumn).toBeVisible();
    await expect(page.locator('.cargo-check-icon')).toBeVisible(); // Assuming standard icon class or role
  });
});

test.describe('Vessel Schedule Access Control', () => {
  test.beforeEach(async ({ page }) => {
    await openApp(page);
  });

  // @tc_id 69E-VSED-091 @req_code FR-VS-15
  test('69E-VSED-091: ตรวจสอบการควบคุมการแสดงผลปุ่มตามสิทธิ์ผู้ใช้งาน', async ({ page }) => {
    await login(page, 'Viewer_01');
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    await expect(page.getByRole('button', { name: 'Add' })).not.toBeVisible();
    await expect(page.getByRole('button', { name: 'Edit' })).not.toBeVisible();
    await expect(page.getByRole('button', { name: 'Sign & Send' })).not.toBeVisible();
  });

  // @tc_id 69E-VSED-092 @req_code FR-VS-15
  test('69E-VSED-092: ตรวจสอบการป้องกันการเข้าถึง URL โดยตรง', async ({ page }) => {
    await login(page, 'Viewer_01');
    await page.goto(`${BASE_URL}/vessel-schedule/edit/123`);
    await expect(page.getByText('ระบบปฏิเสธการเข้าถึงและแสดงข้อความแจ้งเตือน')).toBeVisible();
  });

  // @tc_id 69E-VSED-094 @req_code FR-VS-15
  test('69E-VSED-094: ตรวจสอบการจำกัดสิทธิ์ปุ่ม Sign & Send สำหรับผู้ใช้งานระดับ View', async ({ page }) => {
    await login(page, 'Viewer');
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    await expect(page.getByRole('button', { name: 'Sign & Send' })).not.toBeVisible();
  });

  // @tc_id 69E-VSED-095 @req_code FR-VS-15
  test('69E-VSED-095: ตรวจสอบการจำกัดสิทธิ์ปุ่ม Export สำหรับผู้ใช้งานที่ไม่มีสิทธิ์', async ({ page }) => {
    await login(page, 'Editor_No_Export');
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    const exportBtn = page.getByRole('button', { name: 'Export' });
    const isVisible = await exportBtn.isVisible();
    if (isVisible) {
      await expect(exportBtn).toBeDisabled();
    } else {
      await expect(exportBtn).not.toBeVisible();
    }
  });
});
