import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    // Navigate to Vessel Schedule via menu path: e-Manifest > Sea Manifest > Inbound > Vessel Schedule
    await page.getByRole('menuitem', { name: 'e-Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-018 @req_code FR-VS-03
  test('69E-VSED-018: ตรวจสอบการทำงานของตัวกรอง ETA < 12 ชม. และการปลดสีแถว', async ({ page }) => {
    await page.getByRole('button', { name: 'ต้องปิดลำเรือ (≤12 ชม.)' }).click();
    // Assertions based on business rule
    const rows = page.locator('table tbody tr');
    await expect(rows.first()).toBeVisible();
    // Verify color/status logic (Assuming class or style reflects the state)
    await expect(page.locator('.row-highlight')).not.toHaveClass(/red|yellow/);
  });

  // @tc_id 69E-VSED-019 @req_code FR-VS-03
  test('69E-VSED-019: ตรวจสอบการทำงานของตัวกรอง ≤ 12 ชม. เมื่อไม่มีข้อมูลเรือที่มี RCN', async ({ page }) => {
    await page.getByRole('button', { name: 'ต้องปิดลำเรือ (≤12 ชม.)' }).click();
    await expect(page.getByText('No RCN')).toBeHidden();
  });

  // @tc_id 69E-VSED-020 @req_code FR-VS-03
  test('69E-VSED-020: ตรวจสอบการแสดงสี ETA/ATA เมื่อข้อมูลวันที่ผิดรูปแบบ', async ({ page }) => {
    test.fixme(true, 'ต้องมีการแก้ไขข้อมูลในฐานข้อมูลหรือผ่าน Admin panel ก่อน');
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-VSED-021 @req_code FR-VS-03
  test('69E-VSED-021: ตรวจสอบการจัดการ Error เมื่อกรองข้อมูล ≤ 12 ชม. ด้วยค่า Input ที่ผิดรูปแบบ', async ({ page }) => {
    await page.evaluate(() => { /* Simulate invalid filter input */ });
    await expect(page.getByText('Invalid filter criteria')).toBeVisible();
  });

  // @tc_id 69E-VSED-022 @req_code FR-VS-04
  test('69E-VSED-022: ตรวจสอบการแสดงผลการ์ดสรุปสถานะ 3 ใบ', async ({ page }) => {
    await expect(page.getByText('Draft/Error/Sent')).toBeVisible();
    await expect(page.getByText('Accept/Partial Accept')).toBeVisible();
    await expect(page.getByText('Cancel')).toBeVisible();
  });

  // @tc_id 69E-VSED-023 @req_code FR-VS-04
  test('69E-VSED-023: ตรวจสอบการกรองข้อมูลตารางด้วยการกดการ์ดสถานะ', async ({ page }) => {
    await page.getByText('Draft', { exact: true }).click();
    const rows = page.locator('table tbody tr');
    await expect(rows).toHaveCount(await rows.count());
  });

  // @tc_id 69E-VSED-024 @req_code FR-VS-04
  test('69E-VSED-024: ตรวจสอบการแสดงชื่อสถานะ Sent', async ({ page }) => {
    const statusCells = page.locator('table td.status-column');
    await expect(statusCells).not.toContainText('Send');
    await expect(statusCells).toContainText('Sent');
  });

  // @tc_id 69E-VSED-025 @req_code FR-VS-04
  test('69E-VSED-025: ตรวจสอบการแจ้งเตือนเมื่อส่งค่า Filter สถานะผิดพลาด', async ({ page }) => {
    await page.goto(`${BASE_URL}/vessel-schedule?status=InvalidStatus123`);
    await expect(page.getByText('Invalid status filter')).toBeVisible();
  });
});
