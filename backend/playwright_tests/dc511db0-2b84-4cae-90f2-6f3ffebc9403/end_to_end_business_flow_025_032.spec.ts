import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('End-to-End Business Flow', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-E2E-025 @req_code FR-CL-01, FR-CL-03, FR-CL-04, FR-CL-05, FR-CL-11
  test('69E-E2E-025: [E2E] สร้างเอกสาร CLIS ใหม่ด้วย RCN จากระบบจนถึงสถานะ Accept', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูล RCN สถานะ Accept ในระบบ VSED จริง');
    await page.getByText('E-manifest').click();
    await page.getByText('Sea Manifest').click();
    await page.getByText('Inbound').click();
    await page.getByRole('link', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    // ... steps to select RCN and save
  });

  // @tc_id 69E-E2E-026 @req_code FR-CL-03
  test('69E-E2E-026: [E2E] สร้างเอกสาร CLIS ด้วย RCN นอกระบบ', async ({ page }) => {
    await page.getByText('E-manifest').click();
    await page.getByText('Sea Manifest').click();
    await page.getByText('Inbound').click();
    await page.getByRole('link', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByText('Manual RCN').click();
    await page.getByLabel('Vessel Name').fill('MV-TEST-01');
    await page.getByLabel('Voyage').fill('001A');
    await expect(page.getByText('Sender Registration ID')).toBeHidden();
    await page.getByRole('button', { name: 'Save' }).click();
  });

  // @tc_id 69E-E2E-027 @req_code FR-CL-04
  test('69E-E2E-027: [E2E] ตรวจสอบการป้องกันเลขตู้ซ้ำ (Duplicate Container Number)', async ({ page }) => {
    await page.getByRole('link', { name: 'Container List' }).click();
    // Select Draft document
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('Container Number').fill('DUPLICATE123');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('Container Number ห้ามซ้ำ')).toBeVisible();
  });

  // @tc_id 69E-E2E-028 @req_code FR-CL-06
  test('69E-E2E-028: [E2E] นำเข้าข้อมูลตู้ผ่าน Excel Template', async ({ page }) => {
    await page.getByRole('link', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.locator('input[type="file"]').setInputFiles('TIFFAS-CLIS-Import-Template.xlsx');
    await expect(page.getByText('สมบูรณ์')).toBeVisible();
    await page.getByRole('button', { name: 'Save' }).click();
  });

  // @tc_id 69E-E2E-029 @req_code FR-CL-08
  test('69E-E2E-029: [E2E] ยกเลิกเอกสารทั้งใบ (CANMAN)', async ({ page }) => {
    await page.getByRole('link', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('ระบุเหตุผล').fill('Test Cancel');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('CANMAN')).toBeVisible();
  });

  // @tc_id 69E-E2E-030 @req_code FR-CL-12
  test('69E-E2E-030: [E2E] ตรวจสอบการสร้างรายงาน PDF', async ({ page }) => {
    await page.getByRole('link', { name: 'Container List' }).click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Export PDF' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toContain('CLIS_CLIS6911001.pdf');
  });

  // @tc_id 69E-E2E-031 @req_code FR-CL-03, FR-CL-05
  test('69E-E2E-031: [E2E] สร้างเอกสาร Container List ใหม่ด้วย RCN นอกระบบจนถึงสถานะ Sent', async ({ page }) => {
    await page.getByText('Sea Manifest').click();
    await page.getByText('Inbound').click();
    await page.getByRole('link', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByText('Manual (นอกระบบ)').click();
    await page.getByLabel('Vessel Name').fill('MV-TEST-01');
    await page.getByLabel('Voyage').fill('001A');
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-032 @req_code FR-CL-06
  test('69E-E2E-032: [E2E] นำเข้าตู้สินค้าผ่าน Excel, ตรวจสอบความซ้ำซ้อน และแก้ไขข้อมูลก่อนบันทึก', async ({ page }) => {
    await page.getByRole('link', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.locator('input[type="file"]').setInputFiles('TIFFAS-CLIS-Import-Template.xlsx');
    await expect(page.getByText('พบรายการซ้ำ')).toBeVisible();
    // Edit logic
    await page.getByRole('button', { name: 'Save' }).click();
  });
});
