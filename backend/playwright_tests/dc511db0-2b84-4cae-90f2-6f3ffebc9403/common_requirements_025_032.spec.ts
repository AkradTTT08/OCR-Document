import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-025 @req_code IF-02
  test('69E-COMM-025: ทดสอบการรับผลตอบกลับที่ TCD', async ({ page }) => {
    test.fixme(true, 'ต้องมีการจำลองการรับ Response จาก Ezybus ซึ่งเป็นระบบภายนอก');
    await page.getByRole('menuitem', { name: 'TCD' }).click();
    await expect(page.getByText('TCD (Terminal Control Data)')).toBeVisible();
  });

  // @tc_id 69E-COMM-026 @req_code IF-03, FR-VS-14
  test('69E-COMM-026: ทดสอบการสร้างเลข Ref และส่ง XML ยกเลิกเอกสาร (CANAMAN)', async ({ page }) => {
    await page.getByRole('link', { name: 'VSED' }).click();
    await page.getByRole('row', { name: 'Draft' }).first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await expect(page.getByText(/AMCXVS/)).toBeVisible();
  });

  // @tc_id 69E-COMM-027 @req_code IF-03
  test('69E-COMM-027: ทดสอบการปฏิเสธการยกเลิกเอกสารที่อยู่ในสถานะ Sent หรือ Accept', async ({ page }) => {
    await page.getByRole('link', { name: 'VSED' }).click();
    await page.getByRole('row', { name: /Sent|Accept/ }).first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await expect(page.getByText('ไม่สามารถยกเลิกเอกสารในสถานะนี้ได้')).toBeVisible();
  });

  // @tc_id 69E-COMM-028 @req_code IF-03
  test('69E-COMM-028: ทดสอบการสร้างและส่ง XML การยกเลิกไปยัง Ezybus', async ({ page }) => {
    await page.getByRole('link', { name: 'VSED' }).click();
    await page.getByRole('row', { name: 'Draft' }).first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await expect(page.getByText(/AMCXVS/)).toBeVisible();
  });

  // @tc_id 69E-COMM-029 @req_code IF-03, FR-VS-14
  test('69E-COMM-029: ตรวจสอบการปฏิเสธการยกเลิกเอกสาร (CANAMAN) หากเอกสารมีสถานะ Sent หรือ Accept', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'VSED' }).click();
    await page.getByRole('row', { name: /Sent|Accept/ }).first().click();
    const cancelButton = page.getByRole('button', { name: 'Cancel' });
    await expect(cancelButton).toBeDisabled();
    await expect(page.getByText('Cannot cancel document in current status')).toBeVisible();
  });

  // @tc_id 69E-COMM-030 @req_code IF-04, FR-VS-11
  test('69E-COMM-030: ทดสอบการดาวน์โหลดไฟล์ XML ตามรูปแบบมาตรฐาน', async ({ page }) => {
    await page.getByRole('row').first().click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Download XML' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toMatch(/xml_vsed-ref\.xml/);
  });

  // @tc_id 69E-COMM-031 @req_code IF-04
  test('69E-COMM-031: ทดสอบการแจ้งเตือน Error เมื่อสร้างไฟล์ XML ด้วยข้อมูลที่ไม่ถูกต้อง', async ({ page }) => {
    await page.getByRole('textbox').first().fill('InvalidData');
    await page.getByRole('button', { name: 'Download XML' }).click();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-COMM-032 @req_code IF-04
  test('69E-COMM-032: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้าตารางและหน้า MGT', async ({ page }) => {
    await page.getByRole('link', { name: 'VSED' }).click();
    await page.getByRole('button', { name: 'Download XML' }).click();
    await page.getByRole('link', { name: 'MGT' }).click();
    await page.getByRole('button', { name: 'Download XML' }).click();
  });
});
