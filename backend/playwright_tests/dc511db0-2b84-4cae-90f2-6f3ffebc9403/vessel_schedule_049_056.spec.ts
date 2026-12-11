import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(BASE_URL);
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-049 @req_code FR-VS-08
  test('69E-VSED-049: ทดสอบแท็บสรุปข้อมูลแบบอ่านอย่างเดียว', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    // Fill step 1...
    await page.getByRole('tab', { name: 'สรุป' }).click();
    const inputs = page.locator('input:not([type="hidden"]), textarea');
    const count = await inputs.count();
    for (let i = 0; i < count; i++) {
      await expect(inputs.nth(i)).toBeDisabled();
    }
  });

  // @tc_id 69E-VSED-050 @req_code FR-VS-08
  test('69E-VSED-050: ทดสอบการแสดงผลประเภทข้อความตอบกลับสำหรับ Draft ที่ยังไม่ส่ง', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    // Create Draft...
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('TCD', { exact: true }).locator('..')).not.toContainText('ประเภทข้อความตอบกลับ');
    await expect(page.getByText('MD', { exact: true }).locator('..')).not.toContainText('ประเภทข้อความตอบกลับ');
    await expect(page.getByText('Port', { exact: true }).locator('..')).not.toContainText('ประเภทข้อความตอบกลับ');
  });

  // @tc_id 69E-VSED-051 @req_code FR-VS-08
  test('69E-VSED-051: ทดสอบการแจ้งเตือน Error เมื่อข้อมูลขั้นตอนที่ 1 ไม่ครบถ้วน', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('กรุณากรอกข้อมูลให้ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-VSED-052 @req_code FR-VS-08
  test('69E-VSED-052: ตรวจสอบการแสดงสถานะ มีสินค้า/ไม่มีสินค้า ในแท็บสรุป', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await page.getByLabel('มีสินค้า').check();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('มีสินค้า')).toBeVisible();
  });

  // @tc_id 69E-VSED-053 @req_code FR-VS-08
  test('69E-VSED-053: ตรวจสอบการแสดงผลของ Timeline และปุ่ม ตรวจสอบความถูกต้อง VSED', async ({ page }) => {
    await page.getByRole('link', { name: 'Draft' }).first().click();
    await expect(page.getByText('Timeline')).toBeVisible();
    await expect(page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' })).toBeVisible();
  });

  // @tc_id 69E-VSED-054 @req_code FR-VS-08
  test('69E-VSED-054: Negative: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลผิดรูปแบบในขั้นตอนที่ 1', async ({ page }) => {
    await page.getByRole('button', { name: 'แก้ไข' }).first().click();
    await page.getByLabel('ช่องตัวเลข').fill('ABC');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-VSED-055 @req_code FR-VS-08
  test('69E-VSED-055: Negative: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลเกินขอบเขตในขั้นตอนที่ 1', async ({ page }) => {
    await page.getByRole('button', { name: 'แก้ไข' }).first().click();
    await page.getByLabel('ข้อมูลเรือ').fill('A'.repeat(500));
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('ข้อมูลเกินขอบเขตที่กำหนด')).toBeVisible();
  });

  // @tc_id 69E-VSED-056 @req_code FR-VS-08
  test('69E-VSED-056: Negative: ตรวจสอบการแจ้งเตือน Error เมื่อข้อมูลในขั้นตอนที่ 2 ไม่ครบถ้วน', async ({ page }) => {
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('กรุณากรอกข้อมูลให้ครบถ้วน')).toBeVisible();
  });
});
