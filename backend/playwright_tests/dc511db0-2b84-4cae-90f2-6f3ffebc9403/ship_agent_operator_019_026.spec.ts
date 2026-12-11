import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Ship Agent Operator', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(BASE_URL);
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Ship Agent Operator' }).click();
  });

  // @tc_id 69E-SAOP-019 @req_code FR-SA-03
  test('69E-SAOP-019: ตรวจสอบการบันทึกข้อมูลโดยเว้นช่องบังคับ', async ({ page }) => {
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('กรุณากรอกข้อมูลให้ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-SAOP-020 @req_code FR-SA-03
  test('69E-SAOP-020: ตรวจสอบ Data Integrity ของเลขผู้เสียภาษีที่มีเลข 0 นำหน้า', async ({ page }) => {
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('Tax ID').fill('0105545000000');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByLabel('Tax ID')).toHaveValue('0105545000000');
  });

  // @tc_id 69E-SAOP-021 @req_code FR-SA-04
  test('69E-SAOP-021: ทดสอบการเพิ่มข้อมูล Container Operator ผ่าน Modal', async ({ page }) => {
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('Company Name').fill('ABC Shipping & Logistics');
    await page.getByLabel('Total Gross Weight').fill('12345.678');
    await page.getByRole('button', { name: 'บันทึก & ถัดไป' }).click();
    await expect(page.getByText('บันทึกข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-SAOP-022 @req_code FR-SA-04
  test('69E-SAOP-022: ทดสอบการตรวจสอบขอบเขต (Boundary Value) ของ Total Gross Weight ที่เกิน n..11,3', async ({ page }) => {
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('Total Gross Weight').fill('123456789012.345');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-SAOP-023 @req_code FR-SA-04
  test('69E-SAOP-023: ทดสอบการรองรับอักขระพิเศษใน Company Name ที่อาจส่งผลต่อการ Generate XML', async ({ page }) => {
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('Company Name').fill('A&B <Shipping> "Co.,Ltd"');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    // Verification of XML generation logic would require backend inspection
    await expect(page.getByText('บันทึกข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-SAOP-024 @req_code FR-SA-04
  test('69E-SAOP-024: ทดสอบการบันทึก Total Gross Weight รูปแบบ n..11,3', async ({ page }) => {
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('Total Gross Weight').fill('12345678.123');
    await page.getByRole('button', { name: 'บันทึก & ถัดไป' }).click();
    await expect(page.getByText('12345678.123')).toBeVisible();
  });

  // @tc_id 69E-SAOP-025 @req_code FR-SA-04
  test('69E-SAOP-025: ทดสอบการรองรับอักขระพิเศษใน Company Name', async ({ page }) => {
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('Company Name').fill('ABC-Shipping & Logistics, Co., Ltd.');
    await page.getByRole('button', { name: 'บันทึก & ถัดไป' }).click();
    await expect(page.getByText('ABC-Shipping & Logistics, Co., Ltd.')).toBeVisible();
  });

  // @tc_id 69E-SAOP-026 @req_code FR-SA-05
  test('69E-SAOP-026: ทดสอบการแสดงผลข้อมูลสรุปและสถานะ RCN', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูล VSED ที่สถานะ Accept แล้วในระบบทดสอบ');
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('Accept')).toBeVisible();
  });
});
