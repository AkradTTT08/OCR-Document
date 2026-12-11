import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Ship Agent Operator', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(BASE_URL);
    // Navigate to the menu as per requirements
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
  });

  // @tc_id 69E-SAOP-017 @req_code FR-SA-03
  test('69E-SAOP-017: ตรวจสอบการสร้างเลข Draft', async ({ page }) => {
    await page.getByRole('button', { name: 'Create New' }).click();
    // Fill form logic here
    await page.getByRole('button', { name: 'Save Draft' }).click();
    const docNumber = await page.locator('.document-number-display').innerText();
    expect(docNumber).toMatch(/^DF-SAOPER\d{6}\d{6}$/);
  });

  // @tc_id 69E-SAOP-018 @req_code FR-SA-03
  test('69E-SAOP-018: ตรวจสอบการล็อกช่องข้อมูลที่ดึงมาจาก RCN', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูล RCN ในระบบเพื่อทำการดึงข้อมูล');
    await page.getByRole('button', { name: 'Create New' }).click();
    // Logic to trigger RCN fetch
    await expect(page.getByLabel('Vessel Name')).toBeDisabled();
    await expect(page.getByLabel('Voyage')).toBeDisabled();
  });

  // @tc_id 69E-SAOP-019 @req_code FR-SA-03
  test('69E-SAOP-019: ตรวจสอบการบันทึกข้อมูลโดยเว้นช่องบังคับ', async ({ page }) => {
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('กรุณากรอกข้อมูลให้ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-SAOP-020 @req_code FR-SA-03
  test('69E-SAOP-020: ตรวจสอบ Data Integrity ของเลขผู้เสียภาษีที่มีเลข 0 นำหน้า', async ({ page }) => {
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByLabel('Tax ID').fill('0105512345678');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('0105512345678')).toBeVisible();
  });

  // @tc_id 69E-SAOP-021 @req_code FR-SA-04
  test('69E-SAOP-021: ทดสอบการเพิ่มข้อมูล Container Operator ผ่าน Modal', async ({ page }) => {
    await page.getByRole('button', { name: 'Add' }).first().click();
    await page.getByLabel('Company Name').fill('Test Company');
    await page.getByLabel('Total Gross Weight').fill('100.000');
    await page.getByRole('button', { name: 'บันทึก & ถัดไป' }).click();
    await expect(page.getByText('บันทึกข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-SAOP-022 @req_code FR-SA-04
  test('69E-SAOP-022: ทดสอบการตรวจสอบขอบเขต (Boundary Value) ของ Total Gross Weight ที่เกิน n..11,3', async ({ page }) => {
    await page.getByRole('button', { name: 'Add' }).first().click();
    await page.getByLabel('Total Gross Weight').fill('123456789012.345');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-SAOP-023 @req_code FR-SA-04
  test('69E-SAOP-023: ทดสอบการรองรับอักขระพิเศษใน Company Name ที่อาจส่งผลต่อการ Generate XML', async ({ page }) => {
    await page.getByRole('button', { name: 'Add' }).first().click();
    await page.getByLabel('Company Name').fill('<Test & Company>');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    // Verification of XML generation logic
    await expect(page.getByText('บันทึกข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-SAOP-024 @req_code FR-SA-04
  test('69E-SAOP-024: ทดสอบการบันทึก Total Gross Weight รูปแบบ n..11,3', async ({ page }) => {
    await page.getByRole('button', { name: 'Add' }).first().click();
    await page.getByLabel('Total Gross Weight').fill('12345678.123');
    await page.getByRole('button', { name: 'บันทึก & ถัดไป' }).click();
    await expect(page.getByText('12345678.123')).toBeVisible();
  });
});
