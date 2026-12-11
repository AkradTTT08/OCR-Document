import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('End-to-End Business Flow', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-E2E-033 @req_code FR-CL-02, FR-CL-04
  test('69E-E2E-033: [E2E] แก้ไขข้อมูลตู้สินค้าในสถานะ Draft และตรวจสอบการคำนวณเวลานับถอยหลัง', async ({ page }) => {
    await page.getByRole('link', { name: 'Draft' }).first().click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await expect(page.getByText('Countdown 48 ชม.')).toBeVisible();
    await page.getByLabel('Container Status Code').fill('7');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('Success')).toBeVisible();
  });

  // @tc_id 69E-E2E-034 @req_code FR-CL-11
  test.fixme(true, 'ต้องมีการจำลองการตอบกลับจาก Ezybus ภายนอก')
  test('69E-E2E-034: [E2E] ส่งข้อมูล CLIS ไปยัง Ezybus และตรวจสอบการเปลี่ยนสถานะเป็น Accept/Partial Accept', async ({ page }) => {
    await page.getByRole('link', { name: 'Draft' }).first().click();
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('Partial Accept')).toBeVisible();
    await expect(page.getByText('HDVJ')).toBeVisible();
  });

  // @tc_id 69E-E2E-035 @req_code FR-CL-08
  test('69E-E2E-035: [E2E] ยกเลิกเอกสารทั้งใบ (Cancel) และตรวจสอบสถานะใน Timeline', async ({ page }) => {
    await page.getByRole('link', { name: 'Sent' }).first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('ระบุเหตุผล').fill('Test Cancel');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Cancel')).toBeVisible();
    await expect(page.getByText('Ref Cancel')).toBeVisible();
  });

  // @tc_id 69E-E2E-036 @req_code FR-CL-02
  test('69E-E2E-036: [E2E] ทดสอบข้อจำกัดสิทธิ์การแก้ไขเมื่อสถานะเป็น Original Accept', async ({ page }) => {
    await page.getByText('Original Accept').first().click();
    await expect(page.getByRole('button', { name: 'Edit' })).toBeDisabled();
    await expect(page.getByRole('button', { name: 'Cancel' })).toBeDisabled();
  });

  // @tc_id 69E-E2E-037 @req_code FR-MM-01, FR-MM-02, FR-MM-03, FR-MM-06, FR-MM-11
  test('69E-E2E-037: [E2E] ทดสอบการสร้าง Inbound MMAN ตั้งแต่ดึงข้อมูล RCN จนถึงสถานะ Accepted', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await page.getByPlaceholder('RCN').fill('RCN-2026-001');
    await page.getByRole('button', { name: 'ดึงข้อมูล' }).click();
    await page.getByLabel('Expected Arrival Date').fill('2026-01-01');
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('Accepted')).toBeVisible();
  });

  // @tc_id 69E-E2E-038 @req_code FR-MM-07
  test('69E-E2E-038: [E2E] ทดสอบการนำเข้าข้อมูล B/L ผ่าน Excel Template', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    await page.getByRole('link', { name: 'Import Excel' }).click();
    await page.getByLabel('Upload').setInputFiles('TIFFA-MMAN-Import-Template.xlsx');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('บันทึกข้อมูลลงตาราง B/L ได้สำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-E2E-039 @req_code FR-MM-06, FR-MM-11
  test('69E-E2E-039: [E2E] ทดสอบการตรวจสอบความถูกต้อง (Validation) 4 ข้อก่อนส่งข้อมูล', async ({ page }) => {
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง' }).click();
    await expect(page.getByText('RCN ไม่ Accept')).toBeVisible();
    await expect(page.getByText('ตู้ไม่มีใน CLIS')).toBeVisible();
  });

  // @tc_id 69E-E2E-040 @req_code FR-MM-04, FR-MM-11
  test.fixme(true, 'ต้องมีการจำลองสถานะ Rejected จากหน่วยงานภายนอก')
  test('69E-E2E-040: [E2E] ทดสอบ Workflow การแก้ไขเอกสารหลังถูกปฏิเสธ (Reject)', async ({ page }) => {
    await page.getByText('Rejected').first().click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });
});
