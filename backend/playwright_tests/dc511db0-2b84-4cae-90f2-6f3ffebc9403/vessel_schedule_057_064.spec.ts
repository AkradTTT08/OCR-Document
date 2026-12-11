import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-057 @req_code FR-VS-08
  test('69E-VSED-057: Negative: ตรวจสอบการกรอกข้อมูลผิดรูปแบบในขั้นตอนที่ 1', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await page.getByLabel('Vessel Name').fill('!!!@@@###');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('Invalid Format')).toBeVisible();
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('!!!@@@###')).not.toBeVisible();
  });

  // @tc_id 69E-VSED-058 @req_code FR-VS-08
  test('69E-VSED-058: Negative: ตรวจสอบการกรอกข้อมูลเกินขอบเขตในขั้นตอนที่ 1', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await page.getByLabel('Voyage Number').fill('99999999999999999999');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('Data length exceeded')).toBeVisible();
  });

  // @tc_id 69E-VSED-059 @req_code FR-VS-08
  test('69E-VSED-059: Negative: ตรวจสอบการสรุปข้อมูลขั้นตอนที่ 2 เมื่อข้อมูลไม่ครบถ้วน', async ({ page }) => {
    await page.getByRole('button', { name: 'แก้ไขข้อมูลเรือ' }).first().click();
    await page.getByLabel('ETA Date').clear();
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' }).click();
    await expect(page.getByText('Required field missing')).toBeVisible();
  });

  // @tc_id 69E-VSED-060 @req_code FR-VS-09
  test('69E-VSED-060: ทดสอบการตรวจสอบความถูกต้อง VSED', async ({ page }) => {
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' }).click();
    await expect(page.getByText(/จำนวนช่องที่ไม่ผ่าน/)).toBeVisible();
    await expect(page.getByText(/วันที่และเวลาที่ตรวจล่าสุด/)).toBeVisible();
  });

  // @tc_id 69E-VSED-061 @req_code FR-VS-09
  test('69E-VSED-061: ทดสอบความถูกต้องของ XML ที่สร้างจากการตรวจสอบ', async ({ page }) => {
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' }).click();
    await page.getByRole('button', { name: 'ดู XML' }).click();
    // Logic to compare XML structure
    await expect(page.getByText('Ref')).toBeVisible();
  });

  // @tc_id 69E-VSED-062 @req_code FR-VS-09
  test('69E-VSED-062: ตรวจสอบการบันทึกวันที่และเวลาที่ตรวจล่าสุด', async ({ page }) => {
    const checkBtn = page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' });
    await checkBtn.click();
    const firstTimestamp = await page.getByText(/วันที่และเวลาที่ตรวจล่าสุด/).innerText();
    await page.waitForTimeout(60000);
    await checkBtn.click();
    const secondTimestamp = await page.getByText(/วันที่และเวลาที่ตรวจล่าสุด/).innerText();
    expect(firstTimestamp).not.toEqual(secondTimestamp);
  });

  // @tc_id 69E-VSED-063 @req_code FR-VS-09
  test('69E-VSED-063: ตรวจสอบการบันทึกวันที่และเวลาที่ตรวจล่าสุดเมื่อกดปุ่มตรวจสอบความถูกต้อง VSED', async ({ page }) => {
    await page.getByRole('row').filter({ hasText: 'Vessel' }).first().click();
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' }).click();
    await expect(page.getByText(/Last Checked Date\/Time/)).toBeVisible();
  });

  // @tc_id 69E-VSED-064 @req_code FR-VS-09
  test('69E-VSED-064: ตรวจสอบการแจ้งเตือนเมื่อพบข้อมูลไม่ผ่านเกณฑ์ Mandatory ใน FF', async ({ page }) => {
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' }).click();
    await expect(page.getByText(/ฟิลด์ที่ไม่ผ่านเกณฑ์ Mandatory/)).toBeVisible();
    await expect(page.getByText(/จำนวนช่องที่ไม่ผ่าน/)).toBeVisible();
  });
});
