import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Login and Authentication', () => {
  test('69E-COMM-041: ทดสอบการดึงข้อมูล CIC Customers และตรวจสอบ Business Type', async ({ page }) => {
    await openApp(page);
    // Steps for negative login scenario
    await page.getByLabel('Email').fill('invalid-email-format@');
    await page.getByLabel('Password').fill('');
    await page.getByRole('button', { name: 'Login' }).click();
    
    await page.getByRole('button', { name: 'รายการสินค้า' }).click();
    await page.getByRole('combobox', { name: 'Business Type' }).selectOption('Transhipment');
    // Asserting notification for missing data
    await expect(page.getByText('ไม่พบข้อมูล Business Type')).toBeVisible();
  });

  test('69E-COMM-044: ทดสอบการตรวจสอบสิทธิ์ก่อนลบข้อมูลผ่าน API', async ({ page }) => {
    await openApp(page);
    await page.getByLabel('Email').fill('invalid-email-format@');
    await page.getByRole('button', { name: 'Login' }).click();
    
    await page.getByRole('row').first().click();
    await page.getByRole('button', { name: 'Delete' }).click();
    await expect(page.getByText('คุณไม่มีสิทธิ์ในการลบข้อมูลนี้')).toBeVisible();
  });
});

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-042 @req_code IF-06
  test('69E-COMM-042: ทดสอบการทำงานของ Lazy Load ในหน้าตารางข้อมูล', async ({ page }) => {
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
    const responsePromise = page.waitForResponse(resp => resp.url().includes('/api/') && resp.status() === 200);
    await page.mouse.wheel(0, 5000);
    await responsePromise;
  });

  // @tc_id 69E-COMM-043 @req_code IF-06
  test('69E-COMM-043: ทดสอบการดึงข้อมูล CIC Customers ตาม Business Type', async ({ page }) => {
    await page.getByRole('button', { name: 'รายการสินค้า' }).click();
    await page.getByRole('combobox', { name: 'Business Type' }).selectOption('Transhipment');
    await expect(page.getByText('Shipper')).toBeVisible();
    await expect(page.getByText('Consignee')).toBeVisible();
    await expect(page.getByText('Notify Party')).toBeVisible();
    await expect(page.getByText('UN No.')).toBeVisible();
  });

  // @tc_id 69E-COMM-045 @req_code IF-07
  test('69E-COMM-045: ทดสอบการบันทึกข้อมูลทีละขั้นตอน (Save Steps)', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูลทดสอบในระบบเพื่อดำเนินการบันทึกทีละขั้นตอน');
    await page.getByRole('button', { name: 'ขั้นตอนที่ 1' }).click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    // Verify API 200 OK
  });

  // @tc_id 69E-COMM-046 @req_code IF-07
  test('69E-COMM-046: ทดสอบการดึงข้อมูลด้วย ID (Get by ID)', async ({ page }) => {
    await page.getByRole('link', { name: 'MGT' }).click();
    const response = await page.waitForResponse(resp => resp.url().includes('/api/get-by-id/'));
    expect(response.status()).toBe(200);
  });

  // @tc_id 69E-COMM-047 @req_code IF-07
  test('69E-COMM-047: ทดสอบฟังก์ชัน Quick Create Vessel/RCN', async ({ page }) => {
    await page.getByRole('button', { name: '+' }).click();
    await page.getByLabel('Vessel Name').fill('Test Vessel');
    await page.getByLabel('RCN').fill('RCN123');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('Test Vessel')).toBeVisible();
  });

  // @tc_id 69E-COMM-048 @req_code IF-07
  test('69E-COMM-048: ทดสอบการ Export รายงาน PDF', async ({ page }) => {
    await page.getByRole('row').first().click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Export รายงาน (ศข.1)' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toContain('.pdf');
  });
});
