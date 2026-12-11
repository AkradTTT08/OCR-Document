import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('End-to-End Business Flow', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-E2E-041 @req_code FR-MM-02, FR-MM-03, FR-MM-05, FR-MM-10
  test('69E-E2E-041: [E2E] ทดสอบการสร้าง Outbound MMAN', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    await page.getByRole('menuitem', { name: 'Outbound' }).click();
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    // Logic for selecting RCN and adding B/L/Containers
    await expect(page.getByText('ยอดรวม')).toBeVisible();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    const downloadPromise = page.waitForEvent('download');
    await downloadPromise;
  });

  // @tc_id 69E-E2E-042 @req_code FR-MM-09, FR-MM-12
  test('69E-E2E-042: [E2E] ทดสอบการยกเลิกเอกสาร (CANMAN) ทั้งใบ', async ({ page }) => {
    await page.getByRole('cell', { name: 'Accepted' }).first().click();
    await page.getByRole('button', { name: 'ยกเลิกเอกสาร' }).click();
    await page.getByPlaceholder('ระบุเหตุผล').fill('Test Cancel');
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('Ref Cancel')).toBeVisible();
  });

  // @tc_id 69E-E2E-043 @req_code FR-MM-01, FR-MM-02, FR-MM-03, FR-MM-06, FR-MM-11
  test('69E-E2E-043: [E2E] ทดสอบการสร้างและส่งข้อมูล Master Sea Cargo Manifest จนถึงสถานะ Accept', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่มข้อมูล' }).click();
    await page.getByLabel('RCN').fill('RCN-2026-001');
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('Accept')).toBeVisible();
  });

  // @tc_id 69E-E2E-044 @req_code FR-MM-04, FR-MM-09, FR-MM-11
  test('69E-E2E-044: [E2E] ทดสอบการแก้ไขข้อมูลหลังจากถูก Reject จากหน่วยงาน', async ({ page }) => {
    await page.getByText('Reject').first().click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-045 @req_code FR-MM-12
  test('69E-E2E-045: [E2E] ทดสอบการยกเลิกเอกสารทั้งใบ (CANMAN)', async ({ page }) => {
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByPlaceholder('ระบุเหตุผล').fill('Duplicate Entry');
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('Cancel')).toBeVisible();
  });

  // @tc_id 69E-E2E-046 @req_code FR-MM-05
  test('69E-E2E-046: [E2E] ทดสอบการลบรายการตู้สินค้าออกจาก B/L', async ({ page }) => {
    await page.getByText('Draft').first().click();
    await page.getByRole('tab', { name: 'ตู้สินค้าใน B/L' }).click();
    await page.getByRole('button', { name: 'Delete' }).first().click();
    await expect(page.getByText('ตู้ถูกลบ')).toBeVisible();
  });

  // @tc_id 69E-E2E-047 @req_code FR-MM-07
  test('69E-E2E-047: [E2E] ทดสอบการนำเข้าข้อมูล B/L ผ่าน Excel ที่มีข้อมูลผิดพลาด', async ({ page }) => {
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'TIFFA-MMAN-Import-Template.xlsx');
    await expect(page.getByText('ไม่สมบูรณ์')).toBeVisible();
  });

  // @tc_id 69E-E2E-048 @req_code FR-MM-14
  test('69E-E2E-048: [E2E] ทดสอบการจำกัดสิทธิ์การใช้งาน (View Only)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    await expect(page.getByRole('columnheader', { name: 'Action' })).not.toBeVisible();
    await expect(page.getByRole('button', { name: 'Send' })).toHaveCount(0);
  });
});
