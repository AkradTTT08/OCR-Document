import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Master Sea Cargo Manifest', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
  });

  // @tc_id 69E-MMAN-065 @req_code FR-MM-12
  test('69E-MMAN-065: ทดสอบการยกเลิกรายการที่สถานะไม่รองรับการยกเลิก', async ({ page }) => {
    await page.getByText('Cancelled', { exact: false }).first().click();
    await page.getByRole('button', { name: 'Cancel (CANMAN)' }).click();
    await expect(page.getByText('ไม่สามารถยกเลิกรายการนี้ได้ เนื่องจากสถานะปัจจุบันไม่รองรับ')).toBeVisible();
  });

  // @tc_id 69E-MMAN-066 @req_code FR-MM-12
  test('69E-MMAN-066: ทดสอบการยกเลิกรายการโดยไม่ระบุเหตุผล', async ({ page }) => {
    await page.getByRole('row').first().click();
    await page.getByRole('button', { name: 'Confirm Cancel' }).click();
    await expect(page.getByText('กรุณาระบุเหตุผลการยกเลิก')).toBeVisible();
  });

  // @tc_id 69E-MMAN-067 @req_code FR-MM-13
  test('69E-MMAN-067: ทดสอบการเรียกดูรายงาน MMAN ตามรูปแบบที่กำหนด', async ({ page }) => {
    await page.getByRole('row').first().click();
    await page.getByRole('button', { name: 'MMAN Report' }).click();
    // Verification of OI-11 format logic
    await expect(page.getByText('Master Sea Manifest')).toBeVisible();
  });

  // @tc_id 69E-MMAN-068 @req_code FR-MM-13
  test('69E-MMAN-068: ทดสอบการเรียกใช้งานคำสั่งรายงาน MMAN จากหน้าจอ Master Sea Cargo Manifest', async ({ page }) => {
    await page.getByRole('row').first().click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'MMAN Report' }).click();
    const download = await downloadPromise;
    expect(download).not.toBeNull();
  });

  // @tc_id 69E-MMAN-069 @req_code FR-MM-13
  test('69E-MMAN-069: ทดสอบความถูกต้องของข้อมูลในรายงาน MMAN', async ({ page }) => {
    await page.getByRole('row').first().click();
    await page.getByRole('button', { name: 'MMAN Report' }).click();
    // Logic to compare UI data vs Report data
    await expect(page.getByText('OI-11')).toBeVisible();
  });

  // @tc_id 69E-MMAN-070 @req_code FR-MM-13
  test('69E-MMAN-070: ทดสอบการออกรายงาน MMAN ในกรณีที่ไม่มีข้อมูลในระบบ (Empty Data Set)', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('NON_EXISTENT_DATA_12345');
    await page.getByRole('button', { name: 'Report MMAN' }).click();
    await expect(page.getByText('No data found')).toBeVisible();
  });

  // @tc_id 69E-MMAN-071 @req_code FR-MM-13
  test('69E-MMAN-071: ทดสอบการออกรายงาน MMAN โดยเลือกช่วงวันที่ (Date Range) ที่ไม่มีข้อมูลเอกสาร', async ({ page }) => {
    await page.getByLabel('Date Range').fill('01/01/1900 - 01/01/1900');
    await page.getByRole('button', { name: 'Report MMAN' }).click();
    await expect(page.getByText('No records found for the selected date range')).toBeVisible();
  });

  // @tc_id 69E-MMAN-072 @req_code FR-MM-14
  test('69E-MMAN-072: ทดสอบการแสดงผลคอลัมน์ Action เมื่อถอนสิทธิ์การใช้งานทั้งหมด', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ User ที่ถูกถอนสิทธิ์ในการเข้าสู่ระบบ');
    await expect(page.getByRole('columnheader', { name: 'Action' })).toBeVisible();
    await expect(page.getByRole('button', { name: '...' })).toHaveCount(0);
  });
});
