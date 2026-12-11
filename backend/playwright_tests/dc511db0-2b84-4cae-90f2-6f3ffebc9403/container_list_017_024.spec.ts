import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'Container List' }).click();
  });

  // @tc_id 69E-CLIS-017 @req_code FR-CL-03
  test('69E-CLIS-017: ตรวจสอบการบันทึกข้อมูล RCN นอกระบบ', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูล' }).click();
    await page.getByLabel('RCN นอกระบบ').check();
    // Fields left empty as per test steps
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('บันทึกข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-CLIS-018 @req_code FR-CL-03
  test('69E-CLIS-018: ตรวจสอบการไม่แสดง Sender Registration ID', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูล' }).click();
    await expect(page.getByLabel('Sender Registration ID')).not.toBeVisible();
  });

  // @tc_id 69E-CLIS-019 @req_code FR-CL-03
  test('69E-CLIS-019: ตรวจสอบการไม่แสดงช่องท่าเรือส่งข้อมูลเมื่อเลือก RCN นอกระบบ', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูล' }).click();
    await page.getByLabel('RCN นอกระบบ').check();
    await expect(page.getByLabel('Disch. Port')).not.toBeVisible();
  });

  // @tc_id 69E-CLIS-020 @req_code FR-CL-03
  test('69E-CLIS-020: ตรวจสอบการซ่อนช่องท่าเรือส่งข้อมูลเมื่อเลือก RCN นอกระบบ', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูล' }).click();
    await page.getByLabel('RCN นอกระบบ').check();
    await expect(page.getByText('Disch. Port', { exact: true })).not.toBeVisible();
  });

  // @tc_id 69E-CLIS-021 @req_code FR-CL-04
  test('69E-CLIS-021: ทดสอบการเพิ่มตู้สินค้าด้วยข้อมูลที่ถูกต้อง', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มตู้สินค้า' }).click();
    await page.getByLabel('Container No').fill('TSTU1234567');
    await page.getByLabel('Size/Type').selectOption('20GP');
    await page.getByLabel('Container Status Code').selectOption('4');
    await page.getByLabel('Rack').fill('A1');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('TSTU1234567')).toBeVisible();
  });

  // @tc_id 69E-CLIS-022 @req_code FR-CL-04
  test('69E-CLIS-022: ทดสอบการตรวจสอบเลขตู้ซ้ำในใบเดียวกัน', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มตู้สินค้า' }).click();
    await page.getByLabel('Container No').fill('TSTU1234567');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await page.getByRole('button', { name: 'เพิ่มตู้สินค้า' }).click();
    await page.getByLabel('Container No').fill('TSTU1234567');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('เลขตู้ซ้ำภายในใบเดียวกัน')).toBeVisible();
  });

  // @tc_id 69E-CLIS-023 @req_code FR-CL-04
  test('69E-CLIS-023: ทดสอบการเลือก Container Status Code ที่ไม่อยู่ในเงื่อนไข', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มตู้สินค้า' }).click();
    const dropdown = page.getByLabel('Container Status Code');
    const options = await dropdown.locator('option').allTextContents();
    const allowed = ['4', '7', '8', '9'];
    for (const opt of ['1', '2', '3', '5', '6']) {
      expect(options).not.toContain(opt);
    }
  });

  // @tc_id 69E-CLIS-024 @req_code FR-CL-04
  test('69E-CLIS-024: ทดสอบการแสดงผลตารางตู้สินค้าแบบ Lazy Load', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลทดสอบจำนวนมากเกิน 50 รายการในระบบ');
    await page.getByRole('tab', { name: 'รายการตู้สินค้า' }).click();
    await page.mouse.wheel(0, 5000);
    // Assertion logic for lazy load trigger
  });
});
