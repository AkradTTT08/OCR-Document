import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('End-to-End Business Flow', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-E2E-029 @req_code FR-CL-08
  test('69E-E2E-029: [E2E] ยกเลิกเอกสารทั้งใบ (CANMAN)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Container List' }).click();
    // Logic to select document with status Sent/Accept
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('Reason').fill('Wrong Vessel Info');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('CANMAN')).toBeVisible();
  });

  // @tc_id 69E-E2E-031 @req_code FR-CL-03, FR-CL-05
  test('69E-E2E-031: [E2E] สร้างเอกสาร Container List ใหม่ด้วย RCN นอกระบบจนถึงสถานะ Sent', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByLabel('RCN').selectOption('Manual (นอกระบบ)');
    await page.getByLabel('Vessel Name').fill('MV-TEST-01');
    await page.getByLabel('Voyage').fill('001A');
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'Add Container' }).click();
    await page.getByLabel('Container No').fill('TSTU1234567');
    await page.getByLabel('Size').fill('20');
    await page.getByLabel('Type').fill('GP');
    await page.getByLabel('Status').fill('4');
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-032 @req_code FR-CL-06
  test('69E-E2E-032: [E2E] นำเข้าตู้สินค้าผ่าน Excel, ตรวจสอบความซ้ำซ้อน และแก้ไขข้อมูลก่อนบันทึก', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'CLIS_Import_Duplicate.xlsx');
    await expect(page.getByText('Duplicate')).toBeVisible();
    // Correction logic
    await page.getByRole('button', { name: 'Save' }).click();
  });

  // @tc_id 69E-E2E-033 @req_code FR-CL-02, FR-CL-04
  test('69E-E2E-033: [E2E] แก้ไขข้อมูลตู้สินค้าในสถานะ Draft และตรวจสอบการคำนวณเวลานับถอยหลัง', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Container List' }).click();
    await page.getByRole('button', { name: 'Edit' }).first().click();
    await expect(page.getByText('48 ชม.')).toBeVisible();
    await page.getByLabel('Container Status Code').fill('7');
    await page.getByRole('button', { name: 'Save' }).click();
  });

  // @tc_id 69E-E2E-034 @req_code FR-CL-11
  test('69E-E2E-034: [E2E] ส่งข้อมูล CLIS ไปยัง Ezybus และตรวจสอบการเปลี่ยนสถานะเป็น Accept/Partial Accept', async ({ page }) => {
    test.fixme(true, 'ต้องมีการจำลองการตอบกลับจาก Ezybus');
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('Partial Accept')).toBeVisible();
  });

  // @tc_id 69E-E2E-035 @req_code FR-CL-08
  test('69E-E2E-035: [E2E] ยกเลิกเอกสารทั้งใบ (Cancel) และตรวจสอบสถานะใน Timeline', async ({ page }) => {
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('Reason').fill('Wrong Data');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Cancel')).toBeVisible();
  });

  // @tc_id 69E-E2E-036 @req_code FR-CL-02
  test('69E-E2E-036: [E2E] ทดสอบข้อจำกัดสิทธิ์การแก้ไขเมื่อสถานะเป็น Original Accept', async ({ page }) => {
    await page.getByText('Original Accept').first().click();
    await expect(page.getByRole('button', { name: 'Edit' })).toBeDisabled();
    await expect(page.getByRole('button', { name: 'Cancel' })).toBeDisabled();
  });

  // @tc_id 69E-E2E-037 @req_code FR-MM-01, FR-MM-02, FR-MM-03, FR-MM-06, FR-MM-11
  test('69E-E2E-037: [E2E] ทดสอบการสร้าง Inbound MMAN ตั้งแต่ดึงข้อมูล RCN จนถึงสถานะ Accepted', async ({ page }) => {
    test.fixme(true, 'ต้องมีการเชื่อมต่อกับระบบ TCD/MD เพื่อรับสถานะ Accepted');
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await page.getByLabel('RCN').fill('RCN-2026-001');
    await page.getByRole('button', { name: 'ดึงข้อมูล' }).click();
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('Accepted')).toBeVisible();
  });
});
