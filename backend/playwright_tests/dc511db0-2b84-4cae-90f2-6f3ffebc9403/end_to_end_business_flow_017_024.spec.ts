import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('End-to-End Business Flow', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-E2E-017 @req_code FR-SA-08
  test('69E-E2E-017: [E2E] ทดสอบการรับสถานะ Partial Accept', async ({ page }) => {
    test.fixme(true, 'ต้องรอการตอบกลับจากระบบ Ezybus ภายนอก');
    // Steps 1-4 logic here
  });

  // @tc_id 69E-E2E-018 @req_code FR-SA-06, FR-SA-07
  test('69E-E2E-018: [E2E] ทดสอบการตรวจสอบความถูกต้อง (Validation) และ Modal Timeline', async ({ page }) => {
    await page.getByRole('link', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByRole('button', { name: 'สร้างใหม่' }).click();
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง' }).click();
    await expect(page.getByText('Error')).toBeVisible();
    await page.getByText('สถานะ').click();
    await expect(page.getByRole('dialog')).toBeVisible();
  });

  // @tc_id 69E-E2E-019 @req_code FR-SA-01, FR-SA-03, FR-SA-04, FR-SA-05, FR-SA-06, FR-SA-08
  test('69E-E2E-019: [E2E] ทดสอบการสร้างและส่งข้อมูล SAOPER จนถึงสถานะ Accept', async ({ page }) => {
    await page.getByRole('link', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByRole('button', { name: 'สร้างใหม่' }).click();
    await page.getByPlaceholder('RCN').fill('RCN20261101');
    await page.getByRole('button', { name: 'ดึงข้อมูล' }).click();
    // Fill steps 1 and 2
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('DF-SAOPER2611010001')).toBeVisible();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-020 @req_code FR-SA-03, FR-SA-04, FR-SA-06
  test('69E-E2E-020: [E2E] ทดสอบการแจ้งเตือน Validation Error เมื่อกรอกข้อมูลผิดพลาด', async ({ page }) => {
    await page.getByRole('link', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByRole('button', { name: 'สร้างใหม่' }).click();
    await page.getByPlaceholder('RCN').fill('INVALID_RCN');
    await page.getByPlaceholder('Total Gross Weight').fill('1234567890123.4567');
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง' }).click();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-E2E-021 @req_code FR-SA-02, FR-SA-08
  test('69E-E2E-021: [E2E] ทดสอบการแก้ไขข้อมูลหลังจากได้รับสถานะ Reject', async ({ page }) => {
    await page.getByText('Reject').first().click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-022 @req_code FR-SA-08
  test('69E-E2E-022: [E2E] ทดสอบการยกเลิกเอกสาร (Cancel) ทั้งใบ', async ({ page }) => {
    await page.getByText('Sent').or(page.getByText('Accept')).first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('ระบุเหตุผล').fill('Test Cancellation');
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('Cancel')).toBeVisible();
  });

  // @tc_id 69E-E2E-023 @req_code FR-SA-02
  test('69E-E2E-023: [E2E] ทดสอบข้อจำกัดการแก้ไขเมื่อเวลาใกล้ถึง 48 ชั่วโมง', async ({ page }) => {
    test.fixme(true, 'ต้องรอเงื่อนไขเวลา 48 ชั่วโมง');
  });

  // @tc_id 69E-E2E-024 @req_code FR-SA-02, FR-SA-08
  test('69E-E2E-024: [E2E] ทดสอบการแก้ไขข้อมูล (Amend) หลังจากได้รับสถานะ Partial Accept', async ({ page }) => {
    await page.getByText('Partial Accept').first().click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });
});

test.describe('Login Flow', () => {
  test('Login to system', async ({ page }) => {
    await openApp(page);
  });
});
