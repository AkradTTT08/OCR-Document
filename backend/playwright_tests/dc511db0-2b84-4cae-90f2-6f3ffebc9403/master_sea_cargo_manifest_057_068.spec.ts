import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Master Sea Cargo Manifest', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(BASE_URL);
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Outbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
  });

  // @tc_id 69E-MMAN-057 @req_code FR-MM-11
  test('69E-MMAN-057: ทดสอบการส่งข้อมูล XML ไปยัง TCD และ MD ตามกฎ BR-13', async ({ page }) => {
    test.fixme(true, 'ต้องมีการเชื่อมต่อกับระบบ TCD/MD จริงเพื่อตรวจสอบ Log');
    await page.getByPlaceholder('Search').fill('MMAN-2024-002');
    await page.getByRole('button', { name: 'Send Data' }).click();
    await expect(page.getByText('Success')).toBeVisible();
  });

  // @tc_id 69E-MMAN-058 @req_code FR-MM-11
  test('69E-MMAN-058: ทดสอบการบันทึกสถานะและผลตอบกลับราย Item ลง Timeline', async ({ page }) => {
    test.fixme(true, 'ต้องรอ Response จาก Ezybus เพื่อตรวจสอบ Timeline');
    await page.getByPlaceholder('Search').fill('MMAN-2024-002');
    await page.getByRole('button', { name: 'Timeline' }).click();
    await expect(page.getByText('Success')).toBeVisible();
  });

  // @tc_id 69E-MMAN-060 @req_code FR-MM-11
  test('69E-MMAN-060: ทดสอบการส่งข้อมูล XML ขนาดใหญ่ (Payload Size) เกินขีดจำกัดที่ระบบกำหนด', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('MMAN-2023-9999');
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Payload size exceeds limit')).toBeVisible();
  });

  // @tc_id 69E-MMAN-062 @req_code FR-MM-12
  test('69E-MMAN-062: ทดสอบการยกเลิกข้อมูล (CANMAN) ทั้งใบ', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('MMAN-2024-002');
    await page.getByRole('button', { name: 'Cancel (CANMAN)' }).click();
    await page.getByPlaceholder('Reason').fill('Cancel by Agent');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Ref Cancel')).toBeVisible();
  });

  // @tc_id 69E-MMAN-063 @req_code FR-MM-12
  test('69E-MMAN-063: ทดสอบการยกเลิกข้อมูล (CANMAN) รายรายการ', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('MMAN-2024-002');
    await page.getByRole('button', { name: 'MGT' }).click();
    await page.getByRole('checkbox', { name: 'BL-001' }).check();
    await page.getByRole('button', { name: 'Cancel (CANMAN)' }).click();
    await expect(page.getByText('Cancelled')).toBeVisible();
  });

  // @tc_id 69E-MMAN-064 @req_code FR-MM-12
  test('69E-MMAN-064: ทดสอบการสร้างเลข Ref Cancel และบันทึกสถานะลง Timeline', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('MMAN-2024-003');
    await page.getByRole('button', { name: 'Cancel (CANMAN)' }).click();
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Ref Cancel')).toBeVisible();
    await page.getByRole('button', { name: 'Timeline' }).click();
    await expect(page.getByText('Cancelled')).toBeVisible();
  });

  // @tc_id 69E-MMAN-066 @req_code FR-MM-12
  test('69E-MMAN-066: ทดสอบการยกเลิกรายการโดยไม่ระบุเหตุผล', async ({ page }) => {
    await page.getByRole('button', { name: 'Cancel (CANMAN)' }).first().click();
    await page.getByRole('button', { name: 'Confirm Cancel' }).click();
    await expect(page.getByText('กรุณาระบุเหตุผลการยกเลิก')).toBeVisible();
  });

  // @tc_id 69E-MMAN-068 @req_code FR-MM-13
  test('69E-MMAN-068: ทดสอบการเรียกใช้งานคำสั่งรายงาน MMAN จากหน้าจอ Master Sea Cargo Manifest', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('MMAN-2023-001');
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'MMAN Report' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toContain('MMAN');
  });
});
