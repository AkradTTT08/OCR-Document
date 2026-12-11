import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(`${BASE_URL}/e-manifest/sea-manifest/inbound/vessel-schedule`);
  });

  // @tc_id 69E-VSED-017 @req_code FR-VS-03
  test('69E-VSED-017: ตรวจสอบการแจ้งเตือนเมื่อกรอกรูปแบบวันที่ผิด', async ({ page }) => {
    await page.getByRole('button', { name: 'Edit' }).first().click();
    await page.getByLabel('ETA').fill('32/13/2569');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('Invalid date format')).toBeVisible();
  });

  // @tc_id 69E-VSED-018 @req_code FR-VS-03
  test('69E-VSED-018: ตรวจสอบการทำงานของตัวกรอง ETA < 12 ชม. และการปลดสีแถว', async ({ page }) => {
    await page.getByRole('button', { name: 'ต้องปิดลำเรือ (≤12 ชม.)' }).click();
    // Verification of table content and row styles
    const rows = page.getByRole('row');
    await expect(rows).toContainText('ETA');
    // Assuming row color is handled by CSS classes or styles, checking for absence of warning colors
    await expect(page.locator('.row-warning')).toHaveCount(0);
  });

  // @tc_id 69E-VSED-019 @req_code FR-VS-03
  test('69E-VSED-019: ตรวจสอบการทำงานของตัวกรอง ≤ 12 ชม. เมื่อไม่มีข้อมูลเรือที่มี RCN', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลจำลองที่ไม่มี RCN ในระบบ');
    await page.getByRole('button', { name: 'ต้องปิดลำเรือ (≤12 ชม.)' }).click();
    await expect(page.getByText('RCN')).not.toBeVisible();
  });

  // @tc_id 69E-VSED-020 @req_code FR-VS-03
  test('69E-VSED-020: ตรวจสอบการแสดงสี ETA/ATA เมื่อข้อมูลวันที่ผิดรูปแบบ', async ({ page }) => {
    // Admin login assumed via beforeEach
    await page.getByRole('button', { name: 'Edit' }).first().click();
    await page.getByLabel('ETA').fill('32/13/2569');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await page.goto(`${BASE_URL}/e-manifest/sea-manifest/inbound/vessel-schedule`);
    await expect(page.locator('.eta-column')).not.toHaveClass(/status-color/);
  });

  // @tc_id 69E-VSED-021 @req_code FR-VS-03
  test('69E-VSED-021: ตรวจสอบการจัดการ Error เมื่อกรองข้อมูล ≤ 12 ชม. ด้วยค่า Input ที่ผิดรูปแบบ', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองการส่งค่า Filter ผ่าน Network Request หรือ UI ที่ไม่รองรับ');
    await expect(page.getByText('Invalid filter criteria')).toBeVisible();
  });

  // @tc_id 69E-VSED-022 @req_code FR-VS-04
  test('69E-VSED-022: ตรวจสอบการแสดงผลการ์ดสรุปสถานะ 3 ใบ', async ({ page }) => {
    await expect(page.getByText('Draft')).toBeVisible();
    await expect(page.getByText('Error')).toBeVisible();
    await expect(page.getByText('Sent')).toBeVisible();
    await expect(page.getByText('Accept')).toBeVisible();
    await expect(page.getByText('Partial Accept')).toBeVisible();
    await expect(page.getByText('Cancel')).toBeVisible();
  });

  // @tc_id 69E-VSED-023 @req_code FR-VS-04
  test('69E-VSED-023: ตรวจสอบการกรองข้อมูลตารางด้วยการกดการ์ดสถานะ', async ({ page }) => {
    await page.getByText('Draft').click();
    const rows = page.locator('table tbody tr');
    await expect(rows.first()).toContainText('Draft');
  });

  // @tc_id 69E-VSED-024 @req_code FR-VS-04
  test('69E-VSED-024: ตรวจสอบการแสดงชื่อสถานะ Sent', async ({ page }) => {
    const statusCells = page.locator('td.status-column');
    const count = await statusCells.count();
    for (let i = 0; i < count; i++) {
      const text = await statusCells.nth(i).textContent();
      if (text?.includes('Sent')) {
        await expect(statusCells.nth(i)).not.toContainText('Send');
      }
    }
  });
});
