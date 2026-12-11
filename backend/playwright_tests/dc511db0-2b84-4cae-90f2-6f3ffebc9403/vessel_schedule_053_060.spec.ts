import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    // Assuming navigation to Vessel Schedule menu
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-053 @req_code FR-VS-08
  test('69E-VSED-053: ตรวจสอบการแสดงผลของ Timeline และปุ่ม ตรวจสอบความถูกต้อง VSED', async ({ page }) => {
    await page.getByText('Draft ID: DF-VS251110000001').click();
    await expect(page.getByText('Timeline')).toBeVisible();
    await expect(page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' })).toBeVisible();
  });

  // @tc_id 69E-VSED-054 @req_code FR-VS-08
  test('69E-VSED-054: Negative: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลผิดรูปแบบในขั้นตอนที่ 1', async ({ page }) => {
    await page.getByRole('button', { name: 'แก้ไขข้อมูลเรือ' }).click();
    await page.getByLabel('Vessel Name').fill('12345');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-VSED-055 @req_code FR-VS-08
  test('69E-VSED-055: Negative: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลเกินขอบเขตในขั้นตอนที่ 1', async ({ page }) => {
    await page.getByRole('button', { name: 'แก้ไขข้อมูลเรือ' }).click();
    await page.getByLabel('Vessel Name').fill('A'.repeat(36));
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('ข้อมูลเกินขอบเขตที่กำหนด')).toBeVisible();
  });

  // @tc_id 69E-VSED-056 @req_code FR-VS-08
  test('69E-VSED-056: Negative: ตรวจสอบการแจ้งเตือน Error เมื่อข้อมูลในขั้นตอนที่ 2 ไม่ครบถ้วน', async ({ page }) => {
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('ระบุช่องที่ข้อมูลไม่ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-VSED-057 @req_code FR-VS-08
  test('69E-VSED-057: Negative: ตรวจสอบการกรอกข้อมูลผิดรูปแบบในขั้นตอนที่ 1', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await page.getByLabel('Vessel Name').fill('!!!@@@###');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('Invalid Format')).toBeVisible();
  });

  // @tc_id 69E-VSED-058 @req_code FR-VS-08
  test('69E-VSED-058: Negative: ตรวจสอบการกรอกข้อมูลเกินขอบเขตในขั้นตอนที่ 1', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await page.getByLabel('Voyage Number').fill('123456789012345');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('Data length exceeded')).toBeVisible();
  });

  // @tc_id 69E-VSED-059 @req_code FR-VS-08
  test('69E-VSED-059: Negative: ตรวจสอบการสรุปข้อมูลขั้นตอนที่ 2 เมื่อข้อมูลไม่ครบถ้วน', async ({ page }) => {
    await page.getByRole('button', { name: 'แก้ไขข้อมูลเรือ' }).click();
    await page.getByLabel('ETA Date').clear();
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' }).click();
    await expect(page.getByText('Required field missing')).toBeVisible();
  });

  // @tc_id 69E-VSED-060 @req_code FR-VS-09
  test('69E-VSED-060: ทดสอบการตรวจสอบความถูกต้อง VSED', async ({ page }) => {
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' }).click();
    await expect(page.getByText('จำนวนช่องที่ไม่ผ่าน')).toBeVisible();
    await expect(page.getByText('วันที่และเวลาที่ตรวจล่าสุด')).toBeVisible();
  });
});
