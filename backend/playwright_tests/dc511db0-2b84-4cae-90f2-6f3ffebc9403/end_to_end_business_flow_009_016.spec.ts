import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('End-to-End Business Flow', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-E2E-009 @req_code FR-VS-05, FR-VS-10
  test('69E-E2E-009: [E2E] การแก้ไขข้อมูลหลังจากสถานะ Partial Accept', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    await page.getByText('Partial Accept').first().click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await page.getByLabel('Voyage No.').fill('NEW-VOY-123');
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-010 @req_code FR-VS-03, FR-VS-13
  test('69E-E2E-010: [E2E] การปิดลำเรือ (Closed Vessel) สำหรับเรือที่ ETA < 12 ชม.', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    await page.getByPlaceholder('Search ETA').fill('< 12 hrs');
    await expect(page.getByRole('button', { name: 'Closed Vessel' })).toBeVisible();
    await page.getByRole('button', { name: 'Closed Vessel' }).click();
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByRole('cell', { name: 'Closed Vessel' })).toBeVisible();
  });

  // @tc_id 69E-E2E-011 @req_code FR-VS-14
  test('69E-E2E-011: [E2E] การยกเลิกเอกสาร (CANMAN) สำหรับเรือที่ส่งไปแล้ว', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    await page.getByText('Sent').first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('Reason').fill('Test cancellation');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Cancel')).toBeVisible();
  });

  // @tc_id 69E-E2E-013 @req_code FR-SA-01, FR-SA-03, FR-SA-04, FR-SA-05, FR-SA-06, FR-SA-08
  test('69E-E2E-013: [E2E] ทดสอบการสร้างและส่งข้อมูล SAOPER จนได้รับสถานะ Accept (Happy Path)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('RCN').fill('RCN12345');
    await page.getByRole('button', { name: 'Fetch' }).click();
    await page.getByRole('button', { name: 'Validate' }).click();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Accept')).toBeVisible();
  });

  // @tc_id 69E-E2E-014 @req_code FR-SA-02, FR-SA-06, FR-SA-08
  test('69E-E2E-014: [E2E] ทดสอบการแก้ไขข้อมูลหลังจากได้รับสถานะ Error', async ({ page }) => {
    test.fixme(true, 'ต้องรอให้ระบบจำลองสถานะ Error เกิดขึ้นจริง');
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByText('Error').first().click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-015 @req_code FR-SA-01
  test('69E-E2E-015: [E2E] ทดสอบการค้นหาและกรองข้อมูลในหน้าตาราง SAOPER', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByLabel('Arrival Date').fill('2023-10-01');
    await page.getByPlaceholder('RCN').fill('RCN12345');
    await expect(page.getByRole('columnheader', { name: 'Vessel Name' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'Voyage' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'RCN' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'Status' })).toBeVisible();
  });

  // @tc_id 69E-E2E-016 @req_code FR-SA-08
  test('69E-E2E-016: [E2E] ทดสอบการยกเลิกเอกสาร (CANMAN)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByText('Accept').first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('Reason').fill('Cancel request');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Cancel')).toBeVisible();
  });
});

test.describe('Access Control', () => {
  // @tc_id 69E-E2E-012 @req_code FR-VS-15
  test('69E-E2E-012: [E2E] การจำกัดสิทธิ์การใช้งานตามบทบาทผู้ใช้', async ({ page }) => {
    await openApp(page);
    await page.fill('input[name="email"]', 'invalid-email-format@');
    await page.click('button[type="submit"]');
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    await expect(page.getByRole('button', { name: 'Edit' })).not.toBeVisible();
    await expect(page.getByRole('button', { name: 'Send' })).not.toBeVisible();
  });
});
