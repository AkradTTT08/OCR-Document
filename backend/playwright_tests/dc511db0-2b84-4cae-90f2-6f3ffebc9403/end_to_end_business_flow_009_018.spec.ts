import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('End-to-End Business Flow', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-E2E-009 @req_code FR-VS-05, FR-VS-10
  test('69E-E2E-009: [E2E] การแก้ไขข้อมูลหลังจากสถานะ Partial Accept', async ({ page }) => {
    test.fixme(true, 'ต้องการข้อมูลสถานะ Partial Accept ที่มีอยู่จริงในระบบ');
    await page.getByRole('menuitem', { name: 'Vessel' }).click();
    await page.getByRole('row', { name: /Partial Accept/ }).getByRole('button', { name: 'Edit' }).click();
    await page.getByLabel('Voyage No.').fill('V001-Updated');
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-010 @req_code FR-VS-03, FR-VS-13
  test('69E-E2E-010: [E2E] การปิดลำเรือ (Closed Vessel) สำหรับเรือที่ ETA < 12 ชม.', async ({ page }) => {
    test.fixme(true, 'ต้องการข้อมูลเรือที่มี ETA < 12 ชม.');
    await page.getByPlaceholder('Filter ETA').fill('Current + 10 hrs');
    await expect(page.getByRole('button', { name: 'Closed Vessel' })).toBeVisible();
    await page.getByRole('button', { name: 'Closed Vessel' }).click();
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByRole('cell', { name: 'Closed Vessel' })).toBeVisible();
  });

  // @tc_id 69E-E2E-011 @req_code FR-VS-14
  test('69E-E2E-011: [E2E] การยกเลิกเอกสาร (CANMAN) สำหรับเรือที่ส่งไปแล้ว', async ({ page }) => {
    await page.getByRole('row', { name: /Sent|Accept/ }).getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('Reason').fill('Cancel due to schedule change');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Cancel', { exact: true })).toBeVisible();
  });

  // @tc_id 69E-E2E-013 @req_code FR-SA-01, FR-SA-03, FR-SA-04, FR-SA-05, FR-SA-06, FR-SA-08
  test('69E-E2E-013: [E2E] ทดสอบการสร้างและส่งข้อมูล SAOPER จนได้รับสถานะ Accept (Happy Path)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('RCN').fill('RCN20261101001');
    await page.getByRole('button', { name: 'Fetch' }).click();
    await page.getByLabel('Total Gross Weight').fill('1500.500 KGM');
    await page.getByRole('button', { name: 'Validate' }).click();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-014 @req_code FR-SA-02, FR-SA-06, FR-SA-08
  test('69E-E2E-014: [E2E] ทดสอบการแก้ไขข้อมูลหลังจากได้รับสถานะ Error', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByRole('row', { name: /Error/ }).getByRole('button', { name: 'Edit' }).click();
    // Logic to fix data based on error message
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText(/Sent|Accept/)).toBeVisible();
  });

  // @tc_id 69E-E2E-015 @req_code FR-SA-01
  test('69E-E2E-015: [E2E] ทดสอบการค้นหาและกรองข้อมูลในหน้าตาราง SAOPER', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByLabel('Arrival Date').fill('01/11/2569 - 30/11/2569');
    await page.getByPlaceholder('Search RCN').fill('RCN20261101001');
    await expect(page.getByRole('columnheader', { name: 'Vessel Name' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'Voyage' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'RCN' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'Status' })).toBeVisible();
  });

  // @tc_id 69E-E2E-016 @req_code FR-SA-08
  test('69E-E2E-016: [E2E] ทดสอบการยกเลิกเอกสาร (CANMAN)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByRole('row', { name: /Sent|Accept/ }).getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('Reason').fill('Cancelled by User');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Cancel', { exact: true })).toBeVisible();
  });

  // @tc_id 69E-E2E-018 @req_code FR-SA-06, FR-SA-07
  test('69E-E2E-018: [E2E] ทดสอบการตรวจสอบความถูกต้อง (Validation) และ Modal Timeline', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByRole('button', { name: 'Validate' }).click();
    await expect(page.getByText(/Error/)).toBeVisible();
    await page.getByText('Status').click();
    await expect(page.getByRole('dialog')).toBeVisible();
  });
});
