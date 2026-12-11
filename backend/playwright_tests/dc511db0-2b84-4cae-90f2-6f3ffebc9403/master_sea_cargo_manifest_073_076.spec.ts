import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Master Sea Cargo Manifest', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
  });

  // @tc_id 69E-MMAN-073 @req_code FR-MM-14
  test('69E-MMAN-073: ทดสอบการแสดงผลคำสั่ง Delete ในระบบ', async ({ page }) => {
    await page.getByRole('button', { name: 'Action' }).first().click();
    const deleteButton = page.getByRole('menuitem', { name: 'Delete' });
    await expect(deleteButton).toHaveText('Delete');
    await expect(deleteButton).not.toHaveText('ลบ');
  });

  // @tc_id 69E-MMAN-074 @req_code FR-MM-14
  test('69E-MMAN-074: ทดสอบการทำงานของปุ่ม Send และ Gen XML ตามสิทธิ์', async ({ page }) => {
    await page.getByRole('button', { name: 'Send' }).first().click();
    await page.getByRole('button', { name: 'Gen XML' }).first().click();
    // Assuming system response triggers a confirmation or state change
    await expect(page.getByText('Success')).toBeVisible();
  });

  // @tc_id 69E-MMAN-075 @req_code FR-MM-14
  test('69E-MMAN-075: ทดสอบการทำงานของปุ่ม Send ตามสิทธิ์การใช้งาน', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูลสถานะพร้อมส่งในระบบก่อนจึงจะสามารถทดสอบการส่งไปยัง Ezybus ได้');
    await page.getByText('Ready to Send').first().click();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Send to Ezybus successfully')).toBeVisible();
  });

  // @tc_id 69E-MMAN-076 @req_code FR-MM-14
  test('69E-MMAN-076: ทดสอบการแสดงผลปุ่ม Delete เป็นคำว่า \'Delete\' แทนคำว่า \'ลบ\' เมื่อผู้ใช้งานมีสิทธิ์ Delete', async ({ page }) => {
    await page.getByRole('button', { name: 'Action' }).first().click();
    const deleteButton = page.getByRole('menuitem', { name: 'Delete' });
    await expect(deleteButton).toHaveText('Delete');
    await expect(page.getByText('ลบ')).toHaveCount(0);
  });
});
