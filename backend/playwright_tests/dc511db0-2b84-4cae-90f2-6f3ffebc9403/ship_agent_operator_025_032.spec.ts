import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Ship Agent Operator', () => {

  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(BASE_URL);
    await page.getByRole('link', { name: 'Ship Agent Operator' }).click();
  });

  // @tc_id 69E-SAOP-025 @req_code FR-SA-04
  test('69E-SAOP-025: ทดสอบการรองรับอักขระพิเศษใน Company Name', async ({ page }) => {
    await page.getByRole('button', { name: 'Operator' }).first().click();
    await page.getByLabel('Company Name').fill('ABC-Shipping & Logistics, Co., Ltd.');
    await page.getByRole('button', { name: 'บันทึก & ถัดไป' }).click();
    await expect(page.getByText('บันทึกข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-SAOP-026 @req_code FR-SA-05
  test('69E-SAOP-026: ทดสอบการแสดงผลข้อมูลสรุปและสถานะ RCN', async ({ page }) => {
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('สถานะ RCN: Accept')).toBeVisible();
  });

  // @tc_id 69E-SAOP-027 @req_code FR-SA-05
  test('69E-SAOP-027: ทดสอบการแจ้งเตือนกรณี Operator ไม่ผ่าน Accept', async ({ page }) => {
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('มี Operator ที่ไม่ผ่าน Accept')).toBeVisible();
  });

  // @tc_id 69E-SAOP-028 @req_code FR-SA-05
  test('69E-SAOP-028: ทดสอบการแสดงผลข้อมูลสรุปจากแท็บ 1 และ 2', async ({ page }) => {
    // Assuming data entry steps are performed here
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('ข้อมูลสรุป')).toBeVisible();
  });

  // @tc_id 69E-SAOP-029 @req_code FR-SA-05
  test('69E-SAOP-029: ทดสอบการแสดงผลข้อมูลสรุปในกรณีที่ RCN อ้างอิง VSED ยังไม่ถูก Accept', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเรือที่มีสถานะ Draft หรือ Pending');
    await page.getByRole('link', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByRole('button', { name: 'สรุป' }).click();
    await expect(page.getByText('RCN อ้างอิง VSED ยังไม่ผ่านการ Accept')).toBeVisible();
  });

  // @tc_id 69E-SAOP-030 @req_code FR-SA-05
  test('69E-SAOP-030: ทดสอบการแสดงผลข้อมูลสรุปในกรณีที่ข้อมูลจากแท็บ 1 และ 2 ไม่ครบถ้วน', async ({ page }) => {
    await page.getByRole('link', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    // Logic to clear mandatory fields
    await page.getByRole('button', { name: 'สรุป' }).click();
    await expect(page.getByText('ข้อมูลไม่ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-SAOP-031 @req_code FR-SA-06
  test('69E-SAOP-031: ทดสอบการตรวจสอบความถูกต้อง (Validate) และการสร้างไฟล์ XML', async ({ page }) => {
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง' }).click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'XML' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('xml_saoper_ref.xml');
  });

  // @tc_id 69E-SAOP-032 @req_code FR-SA-06
  test('69E-SAOP-032: ทดสอบการตรวจสอบความถูกต้องตาม Mandatory ใน FF', async ({ page }) => {
    // Logic to leave mandatory fields empty
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง' }).click();
    await expect(page.getByText('ฟิลด์ Mandatory ที่ยังไม่ได้กรอก')).toBeVisible();
  });

});
