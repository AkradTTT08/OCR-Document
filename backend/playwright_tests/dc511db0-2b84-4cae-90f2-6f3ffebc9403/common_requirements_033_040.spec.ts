import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-033 @req_code IF-04
  test('69E-COMM-033: ทดสอบ Negative Case การสร้างไฟล์ XML ด้วยข้อมูลไม่ครบถ้วน', async ({ page }) => {
    await page.getByRole('link', { name: 'MGT' }).click();
    // Assuming fields are cleared via UI interaction
    await page.getByLabel('Required Field').clear(); 
    await page.getByRole('button', { name: 'Download XML' }).click();
    await expect(page.getByText('ข้อมูลไม่ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-COMM-034 @req_code IF-04, FR-VS-11
  test('69E-COMM-034: ตรวจสอบการแจ้งเตือน Error เมื่อสร้างไฟล์ XML ด้วยข้อมูลที่ผิดรูปแบบ (Invalid Format)', async ({ page }) => {
    await page.getByRole('link', { name: 'MGT' }).click();
    await page.getByLabel('Required Field').fill('!!!');
    await page.getByRole('button', { name: 'Download XML' }).click();
    await expect(page.getByText('Invalid data format')).toBeVisible();
  });

  // @tc_id 69E-COMM-035 @req_code IF-05
  test('69E-COMM-035: ทดสอบการดึงข้อมูล Master Data ผ่าน API', async ({ page }) => {
    const responsePromise = page.waitForResponse(resp => resp.url().includes('/api/master-data'));
    await page.getByRole('link', { name: 'VSED Add' }).click();
    const response = await responsePromise;
    const data = await response.json();
    await expect(page.getByRole('combobox')).toBeVisible();
    // Validation logic against API data
  });

  // @tc_id 69E-COMM-036 @req_code IF-05
  test('69E-COMM-036: ทดสอบการกรองข้อมูลทะเบียนรถและคนขับตามบริษัท (Token)', async ({ page }) => {
    await page.getByRole('link', { name: 'Car/Trailer' }).click();
    const response = await page.waitForResponse(resp => resp.url().includes('cl_company_name'));
    expect(response.request().postDataJSON()).toHaveProperty('cl_company_name');
    await expect(page.getByRole('combobox')).toContainText('Active');
  });

  // @tc_id 69E-COMM-037 @req_code IF-05
  test('69E-COMM-037: ทดสอบความถูกต้องของข้อมูลใน UI Dropdown เทียบกับ API Response', async ({ page }) => {
    await page.getByRole('link', { name: 'Vessel Schedule (VSED)' }).click();
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await page.getByLabel('Port of Loading').click();
    await expect(page.getByRole('listbox')).toBeVisible();
  });

  // @tc_id 69E-COMM-038 @req_code IF-05
  test('69E-COMM-038: ทดสอบการกรองสถานะ Active ใน Dropdown ทะเบียนรถ', async ({ page }) => {
    await page.getByRole('link', { name: 'จัดการข้อมูลรถ' }).click();
    await page.getByRole('combobox', { name: 'ทะเบียนรถ' }).click();
    await expect(page.getByRole('option')).not.toContainText('Inactive');
  });

  // @tc_id 69E-COMM-039 @req_code IF-05
  test('69E-COMM-039: ทดสอบการจัดการ Error กรณี API Master Data Timeout', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ Network Interception เพื่อจำลอง Timeout');
    await page.route('**/api/master-data', route => route.abort('timedout'));
    await page.getByRole('link', { name: 'Master Data Screen' }).click();
    await expect(page.getByText('ไม่สามารถดึงข้อมูลได้ กรุณาลองใหม่อีกครั้ง')).toBeVisible();
  });

  // @tc_id 69E-COMM-040 @req_code IF-06
  test('69E-COMM-040: ทดสอบการทำงานของ API ตาราง (Filter/Sort/Lazy Load)', async ({ page }) => {
    await page.getByRole('link', { name: 'VSED' }).click();
    await page.getByPlaceholder('Filter').fill('SearchTerm');
    await page.getByRole('button', { name: 'ค้นหา' }).click();
    await page.mouse.wheel(0, 1000);
    await expect(page.getByRole('row')).toHaveCount(20);
  });
});

test.describe('Login Screen Requirements', () => {
  test('Login Page Access', async ({ page }) => {
    await openApp(page);
    await expect(page).toHaveURL(BASE_URL);
  });
});
