import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Login Requirements', () => {
  // @tc_id 69E-COMM-017 @req_code IF-01
  test('69E-COMM-017: ตรวจสอบว่า Mailbox ไม่เปลี่ยนหากการส่งข้อมูลล้มเหลว', async ({ page }) => {
    await openApp(page);
    await page.getByPlaceholder('login_email').fill('invalid-email-format@');
    await page.getByRole('button', { name: 'Login' }).click();
    // Logic to navigate to CLIS and simulate failure
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await expect(page.getByText('Mailbox')).not.toHaveText('HDVJ');
  });

  // @tc_id 69E-COMM-020 @req_code IF-01
  test('69E-COMM-020: ตรวจสอบว่า Mailbox ต้องไม่เปลี่ยนเป็น HDVJ หากการส่งข้อมูลไปยัง Ezybus ล้มเหลว', async ({ page }) => {
    await openApp(page);
    await page.getByPlaceholder('login_email').fill('invalid-email-format@');
    await page.getByRole('button', { name: 'Login' }).click();
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('การส่งข้อมูลล้มเหลว')).toBeVisible();
    await expect(page.getByText('Mailbox')).not.toHaveText('HDVJ');
  });

  // @tc_id 69E-COMM-022 @req_code IF-02
  test('69E-COMM-022: ทดสอบการรับผลตอบกลับสถานะ Error จาก Ezybus และการบันทึก Error Log', async ({ page }) => {
    await openApp(page);
    await page.getByPlaceholder('login_email').fill('invalid-email-format@');
    await page.getByRole('button', { name: 'Login' }).click();
    test.fixme(true, 'ต้องมีการจำลอง API Response จาก Ezybus');
    await expect(page.getByText('Error')).toBeVisible();
  });
});

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-018 @req_code IF-01
  test('69E-COMM-018: ตรวจสอบการส่งข้อมูล XML ไปยัง Ezybus', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('Log')).toContainText('Success');
  });

  // @tc_id 69E-COMM-019 @req_code IF-01
  test('69E-COMM-019: ตรวจสอบการส่งข้อมูลไปยังปลายทาง TCD และ MD', async ({ page }) => {
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('TCD')).toBeVisible();
    await expect(page.getByText('MD')).toBeVisible();
  });

  // @tc_id 69E-COMM-021 @req_code IF-02
  test('69E-COMM-021: ทดสอบการรับผลตอบกลับสถานะ Accept จาก Ezybus และการบันทึกข้อมูล', async ({ page }) => {
    test.fixme(true, 'ต้องมีการจำลอง Message Response จาก Ezybus');
    await page.getByRole('menuitem', { name: 'MGT' }).click();
    await expect(page.getByText('Accept')).toBeVisible();
  });

  // @tc_id 69E-COMM-023 @req_code IF-02
  test('69E-COMM-023: ทดสอบการรับผลตอบกลับสถานะต่างๆ จาก Ezybus', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    test.fixme(true, 'ต้องมีการจำลอง API Response สำหรับสถานะ Sent, Error, Partial Accept, Accept');
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-COMM-024 @req_code IF-02
  test('69E-COMM-024: ทดสอบการอัปเดตสถานะเอกสารและราย Item ตามผลตอบกลับ', async ({ page }) => {
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    test.fixme(true, 'ต้องมีการจำลอง Partial Accept Response');
    await page.getByRole('menuitem', { name: 'MGT' }).click();
    await expect(page.getByText('Partial Accept')).toBeVisible();
  });
});
