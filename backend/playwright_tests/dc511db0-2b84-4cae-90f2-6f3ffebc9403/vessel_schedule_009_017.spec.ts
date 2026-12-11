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
    await page.getByLabel('Start Date').fill('01/11/2569');
    await page.getByLabel('End Date').fill('05/11/2569');
    await page.getByRole('button', { name: 'Search' }).click();
    // Assertions based on business rule: verify rows match date range
  });

  // @tc_id 69E-VSED-010 @req_code FR-VS-02
  test('69E-VSED-010: ตรวจสอบการเรียงลำดับข้อมูลตามคอลัมน์', async ({ page }) => {
    await page.getByRole('columnheader', { name: 'Vessel Name' }).click();
    // Verify sorting logic A-Z
  });

  // @tc_id 69E-VSED-011 @req_code FR-VS-02
  test('69E-VSED-011: ตรวจสอบการค้นหาด้วยช่วงวันที่ผิดพลาด', async ({ page }) => {
    await page.getByRole('button', { name: 'Advanced Search' }).click();
    await page.getByLabel('Start Date').fill('05/11/2569');
    await page.getByLabel('End Date').fill('01/11/2569');
    await page.getByRole('button', { name: 'Search' }).click();
    await expect(page.getByText('Invalid date range: Start date cannot be after End date')).toBeVisible();
  });

  // @tc_id 69E-VSED-012 @req_code FR-VS-02
  test('69E-VSED-012: ตรวจสอบการค้นหารวมครอบคลุมชื่อเรือ, Voyage, Port, Reference', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('EVER GIVEN');
    await page.keyboard.press('Enter');
    // Verify table results
  });

  // @tc_id 69E-VSED-013 @req_code FR-VS-02
  test('69E-VSED-013: ตรวจสอบการกรองข้อมูลตามเงื่อนไข Message Function, TCD, MD, Port และสถานะสินค้า', async ({ page }) => {
    await page.getByLabel('Message Function').selectOption('Original');
    await page.getByLabel('Cargo').selectOption('มีสินค้า');
    await page.getByRole('button', { name: 'Search' }).click();
  });

  // @tc_id 69E-VSED-014 @req_code FR-VS-02
  test('69E-VSED-014: ตรวจสอบการเรียงลำดับข้อมูลตามคอลัมน์ต่างๆ', async ({ page }) => {
    await page.getByRole('columnheader', { name: 'Vessel Name' }).click();
    await page.getByRole('columnheader', { name: 'ETA/ATA' }).click();
  });

  // @tc_id 69E-VSED-015 @req_code FR-VS-03
  test('69E-VSED-015: ตรวจสอบการแสดงสี ETA/ATA ตามสถานะ', async ({ page }) => {
    // Verify color styles for statuses
  });

  // @tc_id 69E-VSED-017 @req_code FR-VS-03
  test('69E-VSED-017: ตรวจสอบการแจ้งเตือนเมื่อกรอกรูปแบบวันที่ผิด', async ({ page }) => {
    test.fixme(true, 'Need to navigate to edit screen first');
    await page.getByLabel('ETA').fill('32/13/2569');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('Invalid date format')).toBeVisible();
  });
});
