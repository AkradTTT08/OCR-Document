import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('End-to-End Business Flow', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-E2E-019 @req_code FR-SA-01, FR-SA-03, FR-SA-04, FR-SA-05, FR-SA-06, FR-SA-08
  test('69E-E2E-019: [E2E] ทดสอบการสร้างและส่งข้อมูล SAOPER จนถึงสถานะ Accept', async ({ page }) => {
    test.fixme(true, 'ต้องรอการตอบกลับจากระบบภายนอกเพื่อเปลี่ยนสถานะเป็น Accept');
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByPlaceholder('RCN').fill('RCN20261101');
    await page.getByRole('button', { name: 'Fetch' }).click();
    await page.getByPlaceholder('Total Gross Weight').fill('1500.500');
    await page.getByRole('button', { name: 'Validate' }).click();
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('DF-SAOPER2611010001')).toBeVisible();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-020 @req_code FR-SA-03, FR-SA-04, FR-SA-06
  test('69E-E2E-020: [E2E] ทดสอบการแจ้งเตือน Validation Error เมื่อกรอกข้อมูลผิดพลาด', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByPlaceholder('RCN').fill('INVALID999');
    await page.getByPlaceholder('Total Gross Weight').fill('1234567890123.4567');
    await page.getByRole('button', { name: 'Validate' }).click();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-E2E-021 @req_code FR-SA-02, FR-SA-08
  test('69E-E2E-021: [E2E] ทดสอบการแก้ไขข้อมูลหลังจากได้รับสถานะ Reject', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByText('DF-SAOPER2611010002').click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-022 @req_code FR-SA-08
  test('69E-E2E-022: [E2E] ทดสอบการยกเลิกเอกสาร (Cancel) ทั้งใบ', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByText('DF-SAOPER2611010003').click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('Reason').fill('Cancel request');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Cancel')).toBeVisible();
  });

  // @tc_id 69E-E2E-024 @req_code FR-SA-02, FR-SA-08
  test('69E-E2E-024: [E2E] ทดสอบการแก้ไขข้อมูล (Amend) หลังจากได้รับสถานะ Partial Accept', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
    await page.getByText('DF-SAOPER2611010004').click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-025 @req_code FR-CL-01, FR-CL-03, FR-CL-04, FR-CL-05, FR-CL-11
  test('69E-E2E-025: [E2E] สร้างเอกสาร CLIS ใหม่ด้วย RCN จากระบบจนถึงสถานะ Accept', async ({ page }) => {
    test.fixme(true, 'ต้องรอการตอบกลับจากระบบภายนอกเพื่อเปลี่ยนสถานะเป็น Accept');
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByPlaceholder('RCN').fill('RCN6911001');
    await page.getByPlaceholder('Container No').fill('TSTU1234567');
    await page.getByPlaceholder('Size/Type').fill('22G1');
    await page.getByPlaceholder('Status').fill('4');
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('Accept')).toBeVisible();
  });

  // @tc_id 69E-E2E-026 @req_code FR-CL-03
  test('69E-E2E-026: [E2E] สร้างเอกสาร CLIS ด้วย RCN นอกระบบ', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByLabel('Manual RCN').check();
    await page.getByPlaceholder('Vessel Name').fill('MV TESTER');
    await page.getByPlaceholder('Voyage').fill('001E');
    await expect(page.getByText('Sender Registration ID')).not.toBeVisible();
    await page.getByRole('button', { name: 'Save' }).click();
  });

  // @tc_id 69E-E2E-027 @req_code FR-CL-04
  test('69E-E2E-027: [E2E] ตรวจสอบการป้องกันเลขตู้ซ้ำ (Duplicate Container Number)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Container List' }).click();
    await page.getByText('Draft').first().click();
    await page.getByPlaceholder('Container No').fill('TSTU1234567');
    await page.getByRole('button', { name: 'Add' }).click();
    await expect(page.getByText('Container Number ห้ามซ้ำ')).toBeVisible();
  });
});
