import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Ship Agent Operator', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(BASE_URL);
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
  });

  // @tc_id 69E-SAOP-041 @req_code FR-SA-08
  test('69E-SAOP-041: ทดสอบการส่งข้อมูล SAOPER ไปยัง Ezybus', async ({ page }) => {
    await page.getByRole('row', { name: 'Draft' }).first().click();
    await page.getByRole('button', { name: 'Send to Ezybus' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-SAOP-042 @req_code FR-SA-08
  test('69E-SAOP-042: ทดสอบการอัปเดตสถานะเมื่อได้รับผลตอบกลับจาก Ezybus', async ({ page }) => {
    test.fixme(true, 'ต้องมีการจำลองการตอบกลับจากระบบภายนอก (Ezybus)');
    await expect(page.getByText('Accept')).toBeVisible();
    await page.getByRole('button', { name: 'Timeline' }).click();
    await expect(page.getByText('Accept')).toBeVisible();
  });

  // @tc_id 69E-SAOP-043 @req_code FR-SA-08
  test('69E-SAOP-043: ทดสอบการยกเลิกเอกสาร (CANMAN) ทั้งใบ', async ({ page }) => {
    await page.getByRole('row').first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('ระบุเหตุผล').fill('Test Cancellation');
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('Cancelled')).toBeVisible();
  });

  // @tc_id 69E-SAOP-044 @req_code FR-SA-08
  test('69E-SAOP-044: ทดสอบการยกเลิกเอกสาร (CANMAN) กรณีข้อมูลไม่ถูกต้อง (Negative)', async ({ page }) => {
    await page.getByRole('row', { name: 'Cancelled' }).first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await expect(page.getByText('ไม่สามารถยกเลิกเอกสารในสถานะนี้ได้')).toBeVisible();
  });

  // @tc_id 69E-SAOP-045 @req_code FR-SA-08
  test('69E-SAOP-045: ทดสอบการบันทึกผลการตอบกลับจาก Ezybus แยกรายรายการลงใน Timeline', async ({ page }) => {
    test.fixme(true, 'ต้องรอการตอบกลับจาก Ezybus เพื่อตรวจสอบข้อมูลใน Timeline');
    await page.getByRole('row', { name: 'Sent' }).first().click();
    await page.getByRole('button', { name: 'Timeline' }).click();
    await expect(page.getByText('Item-level')).toBeVisible();
  });

  // @tc_id 69E-SAOP-046 @req_code FR-SA-08
  test('69E-SAOP-046: ทดสอบการยกเลิกเอกสาร (CANMAN) เฉพาะรายรายการผ่าน Modal ยกเลิก', async ({ page }) => {
    await page.getByRole('row').first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'ยืนยันการยกเลิก' }).click();
    await expect(page.getByText('Cancelled')).toBeVisible();
  });

  // @tc_id 69E-SAOP-047 @req_code FR-SA-08
  test('69E-SAOP-047: ทดสอบการสร้างเลข Ref ของ Cancel และส่ง XML เข้า Ezybus เมื่อทำรายการยกเลิก', async ({ page }) => {
    await page.getByRole('row').first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText(/Cancel Ref No\./)).toBeVisible();
  });
});

test.describe('Login Screen', () => {
  test('69E-SAOP-044: Login Negative Case', async ({ page }) => {
    await openApp(page);
    await page.getByLabel('Email').fill('invalid-email-format@');
    await page.getByRole('button', { name: 'Login' }).click();
    await expect(page.getByText('Invalid email format')).toBeVisible();
  });
});
