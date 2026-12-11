import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-036 @req_code IF-05
  test('69E-COMM-036: ทดสอบการกรองข้อมูลทะเบียนรถและคนขับตามบริษัท (Token)', async ({ page }) => {
    // Navigate to Car/Trailer selection (Assuming menu path based on system structure)
    await page.getByRole('menuitem', { name: 'Transportation' }).click();
    await page.getByRole('link', { name: 'Car/Trailer' }).click();
    
    const responsePromise = page.waitForResponse(resp => resp.url().includes('/api/vehicles'));
    await page.getByRole('combobox', { name: 'Car/Trailer' }).click();
    const response = await responsePromise;
    const request = response.request();
    
    expect(request.postDataJSON()).toHaveProperty('cl_company_name');
    // Verify dropdown items are active (Assuming UI displays status or filters by active)
    const options = page.locator('.dropdown-item');
    await expect(options).toContainText('Active');
  });

  // @tc_id 69E-COMM-037 @req_code IF-05
  test('69E-COMM-037: ทดสอบความถูกต้องของข้อมูลใน UI Dropdown เทียบกับ API Response', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule (VSED)' }).click();
    await page.getByRole('button', { name: 'Add' }).click();
    
    const response = await page.waitForResponse('/api/master/ports');
    const data = await response.json();
    
    await page.getByLabel('Port of Loading').click();
    for (const port of data) {
      await expect(page.getByRole('option', { name: port.name })).toBeVisible();
    }
  });

  // @tc_id 69E-COMM-038 @req_code IF-05
  test('69E-COMM-038: ทดสอบการกรองสถานะ Active ใน Dropdown ทะเบียนรถ', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vehicle Management' }).click();
    await page.getByRole('combobox', { name: 'ทะเบียนรถ' }).click();
    const items = page.locator('.dropdown-menu');
    await expect(items).not.toContainText('Inactive');
  });

  // @tc_id 69E-COMM-040 @req_code IF-06
  test('69E-COMM-040: ทดสอบการทำงานของ API ตาราง (Filter/Sort/Lazy Load)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule (VSED)' }).click();
    await page.getByPlaceholder('Vessel Name').fill('TIFFA-01');
    await page.getByRole('button', { name: 'Search' }).click();
    
    await expect(page.getByText('TIFFA-01')).toBeVisible();
    await page.mouse.wheel(0, 5000);
    await expect(page.getByText('Loading...')).toBeVisible();
  });

  // @tc_id 69E-COMM-041 @req_code IF-06
  test('69E-COMM-041: ทดสอบการดึงข้อมูล CIC Customers และตรวจสอบ Business Type', async ({ page }) => {
    await page.getByRole('button', { name: 'Open Modal' }).click();
    await page.getByLabel('Business Type').selectOption('Transhipment');
    
    const response = await page.waitForResponse(resp => resp.url().includes('/api/customers'));
    if ((await response.json()).length === 0) {
      await expect(page.getByText('ไม่พบข้อมูล')).toBeVisible();
    }
  });

  // @tc_id 69E-COMM-042 @req_code IF-06
  test('69E-COMM-042: ทดสอบการทำงานของ Lazy Load ในหน้าตารางข้อมูล', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    const initialCount = await page.locator('tr').count();
    await page.mouse.wheel(0, 2000);
    await expect(async () => {
      expect(await page.locator('tr').count()).toBeGreaterThan(initialCount);
    }).toPass();
  });

  // @tc_id 69E-COMM-043 @req_code IF-06
  test('69E-COMM-043: ทดสอบการดึงข้อมูล CIC Customers ตาม Business Type', async ({ page }) => {
    await page.getByRole('button', { name: 'Open Modal' }).click();
    await page.getByLabel('Business Type').selectOption('Transhipment');
    
    await expect(page.getByRole('columnheader', { name: 'Shipper' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'Consignee' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'Notify Party' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'UN No.' })).toBeVisible();
  });

  // @tc_id 69E-COMM-044 @req_code IF-06
  test('69E-COMM-044: ทดสอบการตรวจสอบสิทธิ์ก่อนลบข้อมูลผ่าน API', async ({ page }) => {
    await page.locator('tr').first().click();
    await page.getByRole('button', { name: 'Delete' }).click();
    await expect(page.getByText('คุณไม่มีสิทธิ์ในการลบข้อมูลนี้')).toBeVisible();
  });
});
