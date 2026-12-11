import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('End-to-End Business Flow', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-E2E-057 @req_code FR-CL-06, FR-CL-08, FR-CL-11, IF-03, IF-09
  test('69E-E2E-057: [E2E] ทดสอบการนำเข้า CLIS ด้วย Excel และการยกเลิกเอกสาร (CANMAN)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'TIFFAS-CLIS-Import-Template.xlsx');
    await expect(page.getByText('TSTU1234567')).toBeVisible();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Partial Accept')).toBeVisible();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await expect(page.getByText('Cancelled')).toBeVisible();
    await expect(page.getByText(/AMCXVS/)).toBeVisible();
  });

  // @tc_id 69E-E2E-058 @req_code FR-MM-03, FR-MM-07, FR-MM-08, FR-MM-10, IF-07
  test('69E-E2E-058: [E2E] ทดสอบ MMAN การสร้าง B/L และการใช้ Batch Update', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    await page.getByRole('button', { name: 'Create' }).click();
    await page.getByLabel('RCN').fill('VSED-REF-001');
    await page.getByRole('button', { name: 'Add B/L' }).click();
    await page.getByLabel('B/L No').fill('BL-TEST-999');
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await page.getByLabel('Weight').fill('5000');
    await page.getByRole('button', { name: 'Apply' }).click();
    await page.getByRole('button', { name: 'Download XML' }).click();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Success')).toBeVisible();
  });

  // @tc_id 69E-E2E-059 @req_code FR-SA-03, FR-CL-03, FR-MM-02, IF-11
  test('69E-E2E-059: [E2E] ทดสอบการดึงข้อมูล RCN จาก VSED ไปยังโมดูลอื่น', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'VSED' }).click();
    await expect(page.getByText('Accept')).toBeVisible();
    
    const modules = ['SAOPER', 'CLIS', 'MMAN'];
    for (const mod of modules) {
      await page.getByRole('menuitem', { name: mod }).click();
      await page.getByRole('button', { name: 'Create' }).click();
      await page.getByLabel('RCN').click();
      await page.getByText('2026-001').click();
      await expect(page.getByLabel('Vessel Name')).not.toBeEmpty();
    }
  });

  // @tc_id 69E-E2E-060 @req_code FR-VS-14, FR-SA-08, FR-CL-08, FR-MM-12, IF-03
  test('69E-E2E-060: [E2E] ทดสอบการยกเลิกเอกสาร (CANMAN) ในทุกโมดูล', async ({ page }) => {
    const modules = ['VSED', 'SAOPER', 'CLIS', 'MMAN'];
    for (const mod of modules) {
      await page.getByRole('menuitem', { name: mod }).click();
      await page.getByText('Sent').first().click();
      await page.getByRole('button', { name: 'Cancel' }).click();
      await expect(page.getByText(/AMCXVS-2026-001/)).toBeVisible();
    }
    await page.getByRole('menuitem', { name: 'MGT' }).click();
    await expect(page.getByText('Cancelled')).toBeVisible();
  });
});

test.describe('Authentication', () => {
  test('Login Page Access', async ({ page }) => {
    await openApp(page);
    await expect(page).toHaveURL(new RegExp(BASE_URL));
  });
});
