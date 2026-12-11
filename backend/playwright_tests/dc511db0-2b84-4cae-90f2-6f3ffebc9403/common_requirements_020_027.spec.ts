import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-020 @req_code IF-01
  test('69E-COMM-020: ตรวจสอบว่า Mailbox ต้องไม่เปลี่ยนเป็น HDVJ หากการส่งข้อมูลไปยัง Ezybus ล้มเหลว', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองสถานการณ์ Ezybus ปฏิเสธการรับข้อมูล (Reject) หรือเกิด Error');
    await page.getByRole('link', { name: 'CLIS' }).click();
    await page.getByText('CLIS-FAIL-001').click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('ระบบต้องแสดงข้อความแจ้งเตือนการส่งข้อมูลล้มเหลว')).toBeVisible();
    await expect(page.getByText('Mailbox')).not.toHaveText('HDVJ');
  });

  // @tc_id 69E-COMM-021 @req_code IF-02
  test('69E-COMM-021: ทดสอบการรับผลตอบกลับสถานะ Accept จาก Ezybus และการบันทึกข้อมูล', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองการรับ Message Response จากภายนอก');
    await page.getByRole('link', { name: 'MGT' }).click();
    await expect(page.getByText('Accept')).toBeVisible();
    await expect(page.getByText('RCN123456789')).toBeVisible();
  });

  // @tc_id 69E-COMM-022 @req_code IF-02
  test('69E-COMM-022: ทดสอบการรับผลตอบกลับสถานะ Error จาก Ezybus และการบันทึก Error Log', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองการรับ Message Response สถานะ Error');
    await page.getByRole('link', { name: 'MGT' }).click();
    await expect(page.getByText('Error')).toBeVisible();
    await expect(page.getByText('E001')).toBeVisible();
    await expect(page.getByText('Invalid Vessel Name')).toBeVisible();
  });

  // @tc_id 69E-COMM-023 @req_code IF-02
  test('69E-COMM-023: ทดสอบการรับผลตอบกลับสถานะต่างๆ จาก Ezybus', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองการรับ Message Response ผ่าน API');
    await page.getByRole('link', { name: 'Vessel Schedule (VSED)' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
    await expect(page.getByText('Error')).toBeVisible();
    await expect(page.getByText('Partial Accept')).toBeVisible();
    await expect(page.getByText('Accept')).toBeVisible();
  });

  // @tc_id 69E-COMM-024 @req_code IF-02
  test('69E-COMM-024: ทดสอบการอัปเดตสถานะเอกสารและราย Item ตามผลตอบกลับ', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองการรับ Response สถานะราย Item');
    await page.getByRole('link', { name: 'MGT' }).click();
    await expect(page.getByText('ITM001')).toBeVisible();
    await expect(page.getByText('Partial Accept')).toBeVisible();
  });

  // @tc_id 69E-COMM-025 @req_code IF-02
  test('69E-COMM-025: ทดสอบการรับผลตอบกลับที่ TCD', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองการรับ Response เข้าสู่ TCD');
    await page.getByRole('link', { name: 'TCD' }).click();
    await expect(page.getByText('TCD-2026-001')).toBeVisible();
  });

  // @tc_id 69E-COMM-026 @req_code IF-03, FR-VS-14
  test('69E-COMM-026: ทดสอบการสร้างเลข Ref และส่ง XML ยกเลิกเอกสาร (CANAMAN)', async ({ page }) => {
    await page.getByRole('link', { name: 'VSED' }).click();
    await page.getByText('Draft').first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await expect(page.getByText(/AMCXVS/)).toBeVisible();
  });

  // @tc_id 69E-COMM-027 @req_code IF-03
  test('69E-COMM-027: ทดสอบการปฏิเสธการยกเลิกเอกสารที่อยู่ในสถานะ Sent หรือ Accept', async ({ page }) => {
    await page.getByRole('link', { name: 'VSED' }).click();
    await page.getByText('Sent').first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await expect(page.getByText('ไม่สามารถยกเลิกเอกสารในสถานะนี้ได้')).toBeVisible();
  });
});
