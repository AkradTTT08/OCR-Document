import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'Container List' }).click();
  });

  // @tc_id 69E-CLIS-060 @req_code FR-CL-11
  test('69E-CLIS-060: ทดสอบการส่งข้อมูลซ้ำ (Resend) ในกรณีที่สถานะก่อนหน้าเป็น Error', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลที่มีสถานะ Error จริงในระบบทดสอบ');
    
    await page.getByPlaceholder('Search').fill('CLIS-2023-001');
    await page.getByRole('button', { name: 'Search' }).click();
    
    // ตรวจสอบสถานะ Error
    await expect(page.getByText('Error')).toBeVisible();
    
    // คลิกปุ่มส่งข้อมูล CLIS
    await page.getByRole('button', { name: 'Resend' }).click();
    
    // ตรวจสอบสถานะใน Timeline และ Mailbox
    await expect(page.getByText('HDVJ')).toBeVisible();
  });

  // @tc_id 69E-CLIS-062 @req_code FR-CL-12
  test('69E-CLIS-062: ทดสอบการออกรายงาน Excel จากหน้าตารางและหน้า MGT', async ({ page }) => {
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Excel' }).click();
    const download = await downloadPromise;
    
    expect(download.suggestedFilename()).toContain('.xlsx');
  });

  // @tc_id 69E-CLIS-063 @req_code FR-CL-12
  test('69E-CLIS-063: ทดสอบการออกรายงานเมื่อไม่มีข้อมูล (Negative Case)', async ({ page }) => {
    // กรองข้อมูลให้ว่างเปล่า
    await page.getByPlaceholder('Search').fill('NON-EXISTENT-DATA-12345');
    await page.getByRole('button', { name: 'Search' }).click();
    
    await page.getByRole('button', { name: 'PDF' }).click();
    
    await expect(page.getByText('ไม่พบข้อมูลสำหรับออกรายงาน')).toBeVisible();
  });
});
