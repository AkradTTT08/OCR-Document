import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    // Navigate to E-manifest > Sea Manifest > Inbound > Container List
    await page.getByText('E-manifest', { exact: true }).click();
    await page.getByText('Sea Manifest', { exact: true }).click();
    await page.getByText('Inbound', { exact: true }).click();
    await page.getByText('Container List', { exact: true }).click();
  });

  // @tc_id 69E-CLIS-001 @req_code FR-CL-01
  test('69E-CLIS-001: ตรวจสอบการแสดงผลคอลัมน์ในหน้าตาราง Container List', async ({ page }) => {
    const expectedColumns = [
      'Vessel Name', 'Voyage No.', 'RCN No.', 'Arrival Date', 'Disch. Port', 
      'Berth', 'Reference No.', 'Oper.', 'Shed', 'ตู้/ขนาด/ประเภท', 
      'Gross Weight', 'TCD', 'MD', 'Port', 'Create By'
    ];

    for (const columnName of expectedColumns) {
      await expect(page.getByRole('columnheader', { name: columnName, exact: true })).toBeVisible();
    }
  });

  // @tc_id 69E-CLIS-002 @req_code FR-CL-01
  test('69E-CLIS-002: ตรวจสอบการกรองข้อมูลตู้/ขนาด/ประเภท และหน่วยงาน', async ({ page }) => {
    // Note: Assuming standard Ant Design select components based on recorded locators
    // Selecting Size: 20, Type: GP, Unit: TCD
    await page.getByLabel('Size').click();
    await page.getByText('20', { exact: true }).click();
    
    await page.getByLabel('Type').click();
    await page.getByText('GP', { exact: true }).click();
    
    await page.getByLabel('Unit').click();
    await page.getByText('TCD', { exact: true }).click();

    await page.getByRole('button', { name: 'ค้นหา' }).click();

    // Verify results (Assuming table rows contain the filtered data)
    const tableRow = page.locator('tbody tr').first();
    await expect(tableRow).toContainText('20');
    await expect(tableRow).toContainText('GP');
    await expect(tableRow).toContainText('TCD');
  });
});
