import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-078 @req_code FR-VS-12
  test('69E-VSED-078: ตรวจสอบการส่งข้อมูล VSED กรณีระบบ Ezybus ไม่ตอบสนอง (Negative Case)', async ({ page }) => {
    test.fixme(true, 'ต้องการการจำลองระบบ Ezybus Timeout');
    await page.getByText('VS-2023-001').click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('ไม่สามารถเชื่อมต่อ Ezybus ได้ กรุณาลองใหม่อีกครั้ง')).toBeVisible();
  });

  // @tc_id 69E-VSED-080 @req_code FR-VS-13
  test('69E-VSED-080: ตรวจสอบการแสดงผลปุ่ม Closed Vessel เฉพาะรายการที่ต้องปิดลำเรือ (≤12 ชม.)', async ({ page }) => {
    // Assuming table rows contain ETA information
    await expect(page.locator('tr:has-text("10 ชม.")').getByRole('button', { name: 'Closed Vessel' })).toBeVisible();
    await expect(page.locator('tr:has-text("15 ชม.")').getByRole('button', { name: 'Closed Vessel' })).not.toBeVisible();
  });

  // @tc_id 69E-VSED-081 @req_code FR-VS-13
  test('69E-VSED-081: ตรวจสอบการทำงานของ Modal ยืนยันก่อนส่งข้อมูล Closed Vessel', async ({ page }) => {
    await page.locator('tr:has-text("V-001")').getByRole('button', { name: 'Closed Vessel' }).click();
    await expect(page.getByText('ยืนยันการส่งข้อมูล')).toBeVisible();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
  });

  // @tc_id 69E-VSED-082 @req_code FR-VS-13
  test('69E-VSED-082: ตรวจสอบการอัปเดตสถานะในคอลัมน์ Closed Vessel', async ({ page }) => {
    test.fixme(true, 'ต้องการการจำลอง Response จาก Ezybus');
    await page.locator('tr:has-text("V-002")').getByRole('button', { name: 'Closed Vessel' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.locator('tr:has-text("V-002")').getByText(/Sent|Error|Accept/)).toBeVisible();
  });

  // @tc_id 69E-VSED-083 @req_code FR-VS-13
  test('69E-VSED-083: ตรวจสอบการกดปุ่ม Closed Vessel พร้อมกันหลายรายการ (Bulk Action)', async ({ page }) => {
    await page.locator('tr:has-text("V-003")').getByRole('checkbox').check();
    await page.locator('tr:has-text("V-004")').getByRole('checkbox').check();
    await page.getByRole('button', { name: 'Closed Vessel' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
  });

  // @tc_id 69E-VSED-086 @req_code FR-VS-14
  test('69E-VSED-086: ตรวจสอบการยกเลิกเอกสาร VSED สำหรับเรือปกติและเรือเปล่า', async ({ page }) => {
    await page.locator('tr:has-text("V-006")').getByRole('checkbox').check();
    await page.locator('tr:has-text("V-007")').getByRole('checkbox').check();
    await page.getByRole('button', { name: 'Cancel (CANMAN)' }).click();
    await page.getByPlaceholder('ระบุเหตุผล').fill('Test Cancellation');
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
  });

  // @tc_id 69E-VSED-087 @req_code FR-VS-14
  test('69E-VSED-087: ตรวจสอบการสร้างเลข Ref และ XML สำหรับการยกเลิก', async ({ page }) => {
    await page.locator('tr:has-text("V-008")').getByRole('checkbox').check();
    await page.getByRole('button', { name: 'Cancel (CANMAN)' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await page.getByRole('button', { name: 'Log' }).click();
    await expect(page.getByText('Ref')).toBeVisible();
  });

  // @tc_id 69E-VSED-088 @req_code FR-VS-14
  test('69E-VSED-088: ตรวจสอบการเปลี่ยนสถานะเป็น Cancel หลังได้รับตอบกลับ', async ({ page }) => {
    test.fixme(true, 'ต้องการการจำลอง Response จาก Ezybus');
    await page.locator('tr:has-text("V-009")').getByRole('checkbox').check();
    await page.getByRole('button', { name: 'Cancel (CANMAN)' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.locator('tr:has-text("V-009")').getByText('Cancel')).toBeVisible();
  });
});
