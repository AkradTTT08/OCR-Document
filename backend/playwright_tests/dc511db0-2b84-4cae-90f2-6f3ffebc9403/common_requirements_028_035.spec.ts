import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-028 @req_code IF-03
  test('69E-COMM-028: ทดสอบการสร้างและส่ง XML การยกเลิกไปยัง Ezybus', async ({ page }) => {
    test.fixme(true, 'ต้องมีเอกสารสถานะ Draft และการเชื่อมต่อกับ Ezybus จริง');
    await page.getByRole('link', { name: 'VSED' }).click();
    await page.getByText('Draft', { exact: true }).first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await expect(page.getByText(/AMCXVS/)).toBeVisible();
  });

  // @tc_id 69E-COMM-029 @req_code IF-03, FR-VS-14
  test('69E-COMM-029: ตรวจสอบการปฏิเสธการยกเลิกเอกสาร (CANAMAN) หากเอกสารมีสถานะ \'Sent\' หรือ \'Accept\'', async ({ page }) => {
    await page.getByRole('link', { name: 'VSED' }).click();
    await page.getByText('Sent', { exact: true }).first().click();
    const cancelButton = page.getByRole('button', { name: 'Cancel' });
    await expect(cancelButton).toBeDisabled();
    await expect(page.getByText('Cannot cancel document in current status')).toBeVisible();
  });

  // @tc_id 69E-COMM-030 @req_code IF-04, FR-VS-11
  test('69E-COMM-030: ทดสอบการดาวน์โหลดไฟล์ XML ตามรูปแบบมาตรฐาน', async ({ page }) => {
    await page.getByRole('link', { name: 'VSED' }).click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Download XML' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toContain('xml_vsed-ref.xml');
  });

  // @tc_id 69E-COMM-031 @req_code IF-04
  test('69E-COMM-031: ทดสอบการแจ้งเตือน Error เมื่อสร้างไฟล์ XML ด้วยข้อมูลที่ไม่ถูกต้อง', async ({ page }) => {
    await page.getByRole('link', { name: 'VSED' }).click();
    await page.getByPlaceholder('Vessel Code').fill('@@@');
    await page.getByRole('button', { name: 'Download XML' }).click();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-COMM-032 @req_code IF-04
  test('69E-COMM-032: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้าตารางและหน้า MGT', async ({ page }) => {
    await page.getByRole('link', { name: 'VSED' }).click();
    await page.getByRole('button', { name: 'Download XML' }).first().click();
    await page.getByRole('link', { name: 'MGT' }).click();
    await page.getByRole('button', { name: 'Download XML' }).click();
  });

  // @tc_id 69E-COMM-033 @req_code IF-04
  test('69E-COMM-033: ทดสอบ Negative Case การสร้างไฟล์ XML ด้วยข้อมูลไม่ครบถ้วน', async ({ page }) => {
    await page.getByRole('link', { name: 'MGT' }).click();
    await page.getByPlaceholder('Vessel Name').clear();
    await page.getByRole('button', { name: 'Download XML' }).click();
    await expect(page.getByText('ข้อมูลไม่ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-COMM-034 @req_code IF-04, FR-VS-11
  test('69E-COMM-034: ตรวจสอบการแจ้งเตือน Error เมื่อสร้างไฟล์ XML ด้วยข้อมูลที่ผิดรูปแบบ (Invalid Format)', async ({ page }) => {
    await page.getByRole('link', { name: 'MGT' }).click();
    await page.getByPlaceholder('Vessel Name').fill('A'.repeat(51));
    await page.getByPlaceholder('ETA').fill('invalid-date');
    await page.getByRole('button', { name: 'Download XML' }).click();
    await expect(page.getByText(/Invalid data format|Validation Error/)).toBeVisible();
  });

  // @tc_id 69E-COMM-035 @req_code IF-05
  test('69E-COMM-035: ทดสอบการดึงข้อมูล Master Data ผ่าน API', async ({ page }) => {
    const responsePromise = page.waitForResponse(resp => resp.url().includes('/api/master-data/all') && resp.status() === 200);
    await page.getByRole('link', { name: 'VSED' }).click();
    await page.getByRole('button', { name: 'Add' }).click();
    await responsePromise;
    await expect(page.getByRole('combobox').first()).toBeVisible();
  });
});
