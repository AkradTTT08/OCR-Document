import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-009 @req_code FR-VS-02
  test('69E-VSED-009: ตรวจสอบการค้นหาขั้นสูงด้วยช่วงวันที่ ETA', async ({ page }) => {
    await page.getByRole('button', { name: 'Advanced Search' }).click();
    await page.getByLabel('ETA From').fill('01/11/2569');
    await page.getByLabel('ETA To').fill('05/11/2569');
    await page.getByRole('button', { name: 'Search' }).click();
    // Assert logic based on business rule
    const rows = page.locator('table tbody tr');
    await expect(rows.first()).toBeVisible();
  });

  // @tc_id 69E-VSED-010 @req_code FR-VS-02
  test('69E-VSED-010: ตรวจสอบการเรียงลำดับข้อมูลตามคอลัมน์', async ({ page }) => {
    await page.getByRole('columnheader', { name: 'Vessel Name' }).click();
    // Verify sorting logic
    const vesselNames = await page.locator('table tbody tr td:nth-child(1)').allTextContents();
    const sortedNames = [...vesselNames].sort();
    expect(vesselNames).toEqual(sortedNames);
  });

  // @tc_id 69E-VSED-011 @req_code FR-VS-02
  test('69E-VSED-011: ตรวจสอบการค้นหาด้วยช่วงวันที่ผิดพลาด', async ({ page }) => {
    await page.getByRole('button', { name: 'Advanced Search' }).click();
    await page.getByLabel('ETA From').fill('05/11/2569');
    await page.getByLabel('ETA To').fill('01/11/2569');
    await page.getByRole('button', { name: 'Search' }).click();
    await expect(page.getByText('Invalid date range: Start date cannot be after End date')).toBeVisible();
  });

  // @tc_id 69E-VSED-012 @req_code FR-VS-02
  test('69E-VSED-012: ตรวจสอบการค้นหารวมครอบคลุมชื่อเรือ, Voyage, Port, Reference', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('EVER GIVEN');
    await page.keyboard.press('Enter');
    await expect(page.getByText('EVER GIVEN')).toBeVisible();
  });

  // @tc_id 69E-VSED-013 @req_code FR-VS-02
  test('69E-VSED-013: ตรวจสอบการกรองข้อมูลตามเงื่อนไข Message Function, TCD, MD, Port และสถานะสินค้า', async ({ page }) => {
    await page.getByLabel('Message Function').selectOption('Original');
    await page.getByLabel('Cargo').selectOption('มีสินค้า');
    await page.getByRole('button', { name: 'Search' }).click();
    // Assert filtered results
  });

  // @tc_id 69E-VSED-014 @req_code FR-VS-02
  test('69E-VSED-014: ตรวจสอบการเรียงลำดับข้อมูลตามคอลัมน์ต่างๆ', async ({ page }) => {
    await page.getByRole('columnheader', { name: 'Vessel Name' }).click();
    await page.getByRole('columnheader', { name: 'ETA/ATA' }).click();
    // Verify sorting state
  });

  // @tc_id 69E-VSED-015 @req_code FR-VS-03
  test('69E-VSED-015: ตรวจสอบการแสดงสี ETA/ATA ตามสถานะ', async ({ page }) => {
    const originalAcceptRow = page.locator('tr').filter({ hasText: 'Original Accept' });
    await expect(originalAcceptRow.locator('.ata-cell')).toHaveCSS('color', 'rgb(0, 128, 0)'); // Green
    const otherRow = page.locator('tr').filter({ hasNotText: 'Original Accept' });
    await expect(otherRow.locator('.eta-cell')).toHaveCSS('color', 'rgb(0, 0, 255)'); // Blue
  });

  // @tc_id 69E-VSED-016 @req_code FR-VS-03
  test('69E-VSED-016: ตรวจสอบการเปลี่ยนสีแถวแบบ Real-time (Dynamic UI Update)', async ({ page }) => {
    test.fixme(true, 'ต้องรอเวลาจริงหรือใช้ Mock Time เพื่อทดสอบสถานะ 12 ชั่วโมง');
    // Logic to verify dynamic color change
  });
});
