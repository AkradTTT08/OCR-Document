import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Master Sea Cargo Manifest', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    // Navigate to the menu as per requirements
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
  });

  // @tc_id 69E-MMAN-070 @req_code FR-MM-13
  test('69E-MMAN-070: ทดสอบการออกรายงาน MMAN ในกรณีที่ไม่มีข้อมูลในระบบ (Empty Data Set)', async ({ page }) => {
    await page.getByLabel('Date From').fill('01/01/2000');
    await page.getByLabel('Date To').fill('01/01/2000');
    await page.getByRole('button', { name: 'Report MMAN' }).click();
    await expect(page.getByText('No data found')).toBeVisible();
  });

  // @tc_id 69E-MMAN-071 @req_code FR-MM-13
  test('69E-MMAN-071: ทดสอบการออกรายงาน MMAN โดยเลือกช่วงวันที่ (Date Range) ที่ไม่มีข้อมูลเอกสาร', async ({ page }) => {
    await page.getByLabel('Date From').fill('31/12/2099');
    await page.getByLabel('Date To').fill('31/12/2099');
    await page.getByRole('button', { name: 'Report MMAN' }).click();
    await expect(page.getByText('No records found for the selected date range')).toBeVisible();
  });

  // @tc_id 69E-MMAN-072 @req_code FR-MM-14
  test('69E-MMAN-072: ทดสอบการแสดงผลคอลัมน์ Action เมื่อถอนสิทธิ์การใช้งานทั้งหมด', async ({ page }) => {
    // Assuming user is already logged in with restricted permissions
    const actionColumn = page.getByRole('columnheader', { name: 'Action' });
    await expect(page.locator('table')).toContainText('Action');
    await expect(page.getByRole('button', { name: '...' })).toHaveCount(0);
  });

  // @tc_id 69E-MMAN-073 @req_code FR-MM-14
  test('69E-MMAN-073: ทดสอบการแสดงผลคำสั่ง Delete ในระบบ', async ({ page }) => {
    await page.getByRole('button', { name: '...' }).first().click();
    await expect(page.getByRole('menuitem', { name: 'Delete' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'ลบ' })).toHaveCount(0);
  });

  // @tc_id 69E-MMAN-074 @req_code FR-MM-14
  test('69E-MMAN-074: ทดสอบการทำงานของปุ่ม Send และ Gen XML ตามสิทธิ์', async ({ page }) => {
    await page.getByRole('button', { name: 'Send' }).first().click();
    await page.getByRole('button', { name: 'Gen XML' }).first().click();
    // Verification of response depends on UI feedback
    await expect(page.getByText('Success')).toBeVisible();
  });

  // @tc_id 69E-MMAN-075 @req_code FR-MM-14
  test('69E-MMAN-075: ทดสอบการทำงานของปุ่ม Send ตามสิทธิ์การใช้งาน', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูล Manifest ID: MMAN-2023-003 ในระบบทดสอบ');
    await page.getByRole('row', { name: /MMAN-2023-003/ }).getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Data sent to Ezybus successfully')).toBeVisible();
  });

  // @tc_id 69E-MMAN-076 @req_code FR-MM-14
  test('69E-MMAN-076: ทดสอบการแสดงผลปุ่ม Delete เป็นคำว่า \'Delete\' แทนคำว่า \'ลบ\' เมื่อผู้ใช้งานมีสิทธิ์ Delete', async ({ page }) => {
    await page.getByRole('button', { name: '...' }).first().click();
    await expect(page.getByRole('menuitem', { name: 'Delete' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'ลบ' })).toHaveCount(0);
  });
});
