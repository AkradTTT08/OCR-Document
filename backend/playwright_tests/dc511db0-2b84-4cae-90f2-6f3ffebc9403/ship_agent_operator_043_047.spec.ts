import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Ship Agent Operator', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
  });

  // @tc_id 69E-SAOP-043 @req_code FR-SA-08
  test('69E-SAOP-043: ทดสอบการยกเลิกเอกสาร (CANMAN) ทั้งใบ', async ({ page }) => {
    test.fixme(true, 'ต้องมีเอกสารสถานะพร้อมยกเลิกในระบบทดสอบ');
    await page.getByRole('cell', { name: 'SA-2023-003' }).click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('ระบุเหตุผล').fill('Incorrect Data');
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('Cancel Ref')).toBeVisible();
    await expect(page.getByText('Cancelled', { exact: true })).toBeVisible();
  });

  // @tc_id 69E-SAOP-045 @req_code FR-SA-08
  test('69E-SAOP-045: ทดสอบการบันทึกผลการตอบกลับจาก Ezybus แยกรายรายการลงใน Timeline', async ({ page }) => {
    test.fixme(true, 'ต้องรอการตอบกลับจาก Ezybus จริงในระบบ');
    await page.getByRole('cell', { name: 'SA-20231110-002' }).click();
    await page.getByRole('button', { name: 'Timeline' }).click();
    await expect(page.getByText('Accept')).toBeVisible();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-SAOP-046 @req_code FR-SA-08
  test('69E-SAOP-046: ทดสอบการยกเลิกเอกสาร (CANMAN) เฉพาะรายรายการผ่าน Modal ยกเลิก', async ({ page }) => {
    test.fixme(true, 'ต้องมีเอกสารที่มีรายการตู้สินค้า C-001');
    await page.getByRole('cell', { name: 'SA-20231110-003' }).click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByRole('checkbox', { name: 'C-001' }).check();
    await page.getByRole('button', { name: 'ยืนยันการยกเลิก' }).click();
    await expect(page.getByText('Cancelled')).toBeVisible();
  });

  // @tc_id 69E-SAOP-047 @req_code FR-SA-08
  test('69E-SAOP-047: ทดสอบการสร้างเลข Ref ของ Cancel และส่ง XML เข้า Ezybus เมื่อทำรายการยกเลิก', async ({ page }) => {
    test.fixme(true, 'ต้องตรวจสอบ Log การส่งข้อมูล XML ในระบบหลังบ้าน');
    await page.getByRole('cell', { name: 'SA-20231110-004' }).click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText(/Cancel Ref No\.: [A-Z0-9-]+/)).toBeVisible();
  });
});
