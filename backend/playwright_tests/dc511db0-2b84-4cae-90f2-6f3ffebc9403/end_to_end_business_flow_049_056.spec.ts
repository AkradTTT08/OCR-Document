import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('End-to-End Business Flow', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-E2E-049 @req_code FR-VS-07, FR-VS-12, IF-01, IF-04, IF-07
  test('69E-E2E-049: [E2E] ทดสอบการสร้างและส่งข้อมูล Vessel Schedule (VSED) ขาเข้า', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule (VSED)' }).click();
    await page.getByRole('button', { name: 'Add New' }).click();
    await page.getByLabel('RCN').fill('VSED2026001');
    await page.getByLabel('ETA').fill('2026-11-20');
    await page.getByRole('button', { name: 'Validate' }).click();
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-050 @req_code FR-SA-03, FR-SA-08, IF-01, IF-08, IF-11
  test('69E-E2E-050: [E2E] ทดสอบการสร้าง SAOPER อ้างอิงข้อมูลจาก VSED', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Ship Agent Operator (SAOPER)' }).click();
    await page.getByRole('button', { name: 'Add New' }).click();
    await page.getByLabel('RCN').fill('VSED2026001');
    await page.getByLabel('Container Operator').fill('TTT Logistics');
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('Timeline')).toBeVisible();
  });

  // @tc_id 69E-E2E-051 @req_code FR-CL-03, FR-CL-06, IF-09, IF-11
  test('69E-E2E-051: [E2E] ทดสอบการนำเข้าข้อมูลตู้สินค้า (CLIS) ผ่าน Excel Template', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List (CLIS)' }).click();
    await page.getByRole('button', { name: 'Add New' }).click();
    await page.getByLabel('RCN').fill('VSED2026001');
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'CLIS_Import_Test.xlsx');
    await expect(page.getByRole('table')).toContainText('TCNU1234567');
    await page.getByRole('button', { name: 'Submit' }).click();
  });

  // @tc_id 69E-E2E-052 @req_code FR-MM-02, FR-MM-03, FR-MM-11, IF-01, IF-02
  test('69E-E2E-052: [E2E] ทดสอบการสร้าง Master Sea Cargo Manifest (MMAN) และส่งข้อมูล', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    await page.getByRole('button', { name: 'Add New' }).click();
    await page.getByLabel('RCN').fill('VSED2026001');
    await page.getByLabel('B/L No').fill('BL001');
    await page.getByLabel('Container').fill('TCNU1234567');
    await page.getByRole('button', { name: 'Validate' }).click();
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('Accept')).toBeVisible();
  });

  // @tc_id 69E-E2E-053 @req_code FR-MM-12, IF-03, IF-04
  test('69E-E2E-053: [E2E] ทดสอบการยกเลิกเอกสาร (CANMAN) และการสร้าง XML', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByLabel('Reason').fill('Error in B/L data');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('AMCXMM')).toBeVisible();
    await expect(page.getByText('Cancelled')).toBeVisible();
  });

  // @tc_id 69E-E2E-054 @req_code FR-CL-01, FR-CL-12, IF-06, IF-10
  test('69E-E2E-054: [E2E] ทดสอบการค้นหา กรอง และส่งออกรายงาน CLIS', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List (CLIS)' }).click();
    await page.getByPlaceholder('Search').fill('VSED2026001');
    await page.getByLabel('Status').selectOption('Accept');
    await page.getByRole('button', { name: 'Export Report' }).click();
    const downloadPromise = page.waitForEvent('download');
    await downloadPromise;
  });

  // @tc_id 69E-E2E-055 @req_code FR-X-01, FR-X-02, FR-VS-07, FR-VS-12, IF-01, IF-04
  test('69E-E2E-055: [E2E] ทดสอบการสร้าง VSED จนถึงการส่งข้อมูลไปยัง TCD และ MD', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule (VSED)' }).click();
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('Vessel Name').fill('MV-TEST-01');
    await page.getByLabel('RCN').fill('2026-001');
    await page.getByLabel('ETA').fill('2026-12-01');
    await page.getByRole('button', { name: 'Save Draft' }).click();
    await expect(page.getByText('Draft')).toBeVisible();
    await page.getByRole('button', { name: 'Send' }).click();
    await page.getByLabel('Destination').selectOption(['TCD', 'MD']);
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-056 @req_code FR-SA-03, FR-SA-06, FR-SA-08, IF-02, IF-11
  test('69E-E2E-056: [E2E] ทดสอบ SAOPER กรณีส่งข้อมูลแล้วถูกปฏิเสธ (Reject) จากนั้นแก้ไขและส่งใหม่', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองการตอบกลับ Reject จากระบบภายนอก');
    await page.getByRole('menuitem', { name: 'Ship Agent Operator (SAOPER)' }).click();
    await page.getByRole('button', { name: 'Add New' }).click();
    await page.getByLabel('RCN').fill('2026-001');
    await page.getByLabel('Operator').fill('ABC-Shipping');
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('Rejected')).toBeVisible();
    await page.getByRole('button', { name: 'Edit' }).click();
    await page.getByLabel('Berth Date').fill('2026-12-02');
    await page.getByRole('button', { name: 'Resend' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });
});
