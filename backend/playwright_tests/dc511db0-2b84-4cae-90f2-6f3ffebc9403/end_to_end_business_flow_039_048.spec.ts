import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('End-to-End Business Flow', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-E2E-039 @req_code FR-MM-06, FR-MM-11
  test('69E-E2E-039: [E2E] ทดสอบการตรวจสอบความถูกต้อง (Validation) 4 ข้อก่อนส่งข้อมูล', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่มข้อมูล' }).click();
    // Logic to input RCN-INVALID-001 and CONT-999
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง' }).click();
    await expect(page.getByText('ระบบแสดง Error Message แจ้งเตือนรายการตรวจสอบ 4 ข้อ')).toBeVisible();
  });

  // @tc_id 69E-E2E-041 @req_code FR-MM-02, FR-MM-03, FR-MM-05, FR-MM-10
  test('69E-E2E-041: [E2E] ทดสอบการสร้าง Outbound MMAN', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    await page.getByRole('menuitem', { name: 'Outbound' }).click();
    // Steps to add RCN-OUT-001 and verify calculations
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    // Verification of XML download
  });

  // @tc_id 69E-E2E-042 @req_code FR-MM-09, FR-MM-12
  test('69E-E2E-042: [E2E] ทดสอบการยกเลิกเอกสาร (CANMAN) ทั้งใบ', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูลสถานะ Accepted ในระบบก่อน');
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    await page.getByRole('button', { name: 'ยกเลิกเอกสาร' }).click();
    await page.getByPlaceholder('ระบุเหตุผล').fill('Duplicate Manifest');
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('Cancel')).toBeVisible();
  });

  // @tc_id 69E-E2E-043 @req_code FR-MM-01, FR-MM-02, FR-MM-03, FR-MM-06, FR-MM-11
  test('69E-E2E-043: [E2E] ทดสอบการสร้างและส่งข้อมูล Master Sea Cargo Manifest จนถึงสถานะ Accept', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่มข้อมูล' }).click();
    // Input RCN-2026-001, BL-TEST-001, CONT-001
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('Accept')).toBeVisible();
  });

  // @tc_id 69E-E2E-044 @req_code FR-MM-04, FR-MM-09, FR-MM-11
  test('69E-E2E-044: [E2E] ทดสอบการแก้ไขข้อมูลหลังจากถูก Reject จากหน่วยงาน', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    // Select Reject status
    await page.getByRole('button', { name: 'Edit' }).click();
    // Update weight 1000 to 1200
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-045 @req_code FR-MM-12
  test('69E-E2E-045: [E2E] ทดสอบการยกเลิกเอกสารทั้งใบ (CANMAN)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('ระบุเหตุผล').fill('Duplicate Entry');
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('Cancel')).toBeVisible();
  });

  // @tc_id 69E-E2E-046 @req_code FR-MM-05
  test('69E-E2E-046: [E2E] ทดสอบการลบรายการตู้สินค้าออกจาก B/L', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    // Select Draft
    await page.getByRole('tab', { name: 'ขั้นตอนที่ 3' }).click();
    await page.getByRole('button', { name: 'Delete' }).filter({ hasText: 'CONT-002' }).click();
    await expect(page.getByText('CONT-002')).not.toBeVisible();
  });

  // @tc_id 69E-E2E-048 @req_code FR-MM-14
  test('69E-E2E-048: [E2E] ทดสอบการจำกัดสิทธิ์การใช้งาน (View Only)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    await expect(page.getByRole('button', { name: 'Send' })).toBeHidden();
    await expect(page.getByRole('button', { name: 'Edit' })).toBeHidden();
  });
});
