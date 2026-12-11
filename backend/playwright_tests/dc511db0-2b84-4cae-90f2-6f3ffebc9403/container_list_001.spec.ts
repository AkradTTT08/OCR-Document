import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-CLIS-001 @req_code FR-CL-01
  test('69E-CLIS-001: ตรวจสอบการแสดงผลคอลัมน์ในหน้าตาราง Container List', async ({ page }) => {
    // 2. ไปที่เมนู E-manifest > Sea Manifest > Inbound > Container List
    await page.getByText('E-manifest').click();
    await page.getByText('Sea Manifest').click();
    await page.getByText('Inbound').click();
    await page.getByRole('menuitem', { name: 'Container List' }).click();

    // 3 & 4. ตรวจสอบหัวตารางและคอลัมน์ที่กำหนด
    const expectedColumns = [
      'Vessel Name',
      'Voyage No.',
      'RCN No.',
      'Arrival Date',
      'Disch. Port',
      'Berth',
      'Reference No.',
      'Oper.',
      'Shed',
      'ตู้/ขนาด/ประเภท',
      'Gross Weight',
      'TCD',
      'MD',
      'Port',
      'Create By'
    ];

    const tableHeader = page.locator('thead');
    for (const columnName of expectedColumns) {
      await expect(tableHeader.getByText(columnName, { exact: true })).toBeVisible();
    }
  });
});
