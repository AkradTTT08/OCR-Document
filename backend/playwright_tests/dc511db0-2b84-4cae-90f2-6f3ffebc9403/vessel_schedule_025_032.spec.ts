import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-025 @req_code FR-VS-04
  test('69E-VSED-025: ตรวจสอบการแจ้งเตือนเมื่อส่งค่า Filter สถานะผิดพลาด', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองการส่งค่าผ่าน URL หรือ API Request ซึ่งไม่สามารถทำได้ผ่าน UI โดยตรง');
    await page.goto(`${BASE_URL}/vessel-schedule?status=invalid-status`);
    await expect(page.getByText('Invalid status filter')).toBeVisible();
  });

  // @tc_id 69E-VSED-026 @req_code FR-VS-04
  test('69E-VSED-026: ตรวจสอบความถูกต้องของจำนวนรายการในการ์ดสรุปสถานะ', async ({ page }) => {
    const draftCount = await page.locator('.card-draft').innerText(); // สมมติ selector ตามโครงสร้าง UI
    const tableRows = await page.getByRole('row').filter({ hasText: 'Draft' }).count();
    expect(parseInt(draftCount)).toBe(tableRows);
  });

  // @tc_id 69E-VSED-027 @req_code FR-VS-04
  test('69E-VSED-027: ตรวจสอบการแจ้งเตือนเมื่อข้อมูลสถานะการ์ดสรุปผิดพลาด (Negative)', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองข้อมูลในฐานข้อมูล');
    await page.reload();
    await expect(page.getByText('Error Log')).toBeVisible();
  });

  // @tc_id 69E-VSED-028 @req_code FR-VS-04
  test('69E-VSED-028: ตรวจสอบความถูกต้องของจำนวนรายการในการ์ดสรุปสถานะเทียบกับตารางจริง', async ({ page }) => {
    const cardTotal = await page.locator('.summary-card').innerText();
    const tableTotal = await page.getByRole('row').count();
    expect(parseInt(cardTotal)).toBe(tableTotal - 1); // ลบ header row
  });

  // @tc_id 69E-VSED-029 @req_code FR-VS-04
  test('69E-VSED-029: ตรวจสอบการแจ้งเตือนเมื่อข้อมูลสถานะการ์ดสรุปผิดพลาด (Negative Case)', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองสถานการณ์ Data Exception');
    await expect(page.getByText('Unable to load summary data')).toBeVisible();
  });

  // @tc_id 69E-VSED-030 @req_code FR-VS-05
  test('69E-VSED-030: ตรวจสอบปุ่มจัดการสำหรับสถานะ Draft', async ({ page }) => {
    const row = page.getByRole('row').filter({ hasText: 'Draft' }).first();
    await row.getByRole('button', { name: 'Action' }).click();
    await expect(page.getByRole('menuitem', { name: 'View' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'Edit' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'ส่งข้อมูล' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'XML' })).toBeVisible();
  });

  // @tc_id 69E-VSED-031 @req_code FR-VS-05
  test('69E-VSED-031: ตรวจสอบข้อจำกัดการแก้ไขสำหรับสถานะ Original Accept', async ({ page }) => {
    const row = page.getByRole('row').filter({ hasText: 'Original Accept' }).first();
    await row.getByRole('button', { name: 'Action' }).click();
    await expect(page.getByRole('menuitem', { name: 'Edit' })).toBeHidden();
    await expect(page.getByRole('menuitem', { name: 'Cancel' })).toBeHidden();
  });

  // @tc_id 69E-VSED-032 @req_code FR-VS-05
  test('69E-VSED-032: ตรวจสอบปุ่มจัดการสำหรับสถานะ Error', async ({ page }) => {
    const row = page.getByRole('row').filter({ hasText: 'Error' }).first();
    await row.getByRole('button', { name: 'Action' }).click();
    await expect(page.getByRole('menuitem', { name: 'View' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'Edit' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'XML' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'ส่งข้อมูล' })).toBeHidden();
  });
});
