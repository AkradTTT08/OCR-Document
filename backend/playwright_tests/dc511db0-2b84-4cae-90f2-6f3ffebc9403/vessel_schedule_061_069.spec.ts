import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'e-manifest' }).click();
    await page.getByRole('link', { name: 'Sea Manifest' }).click();
    await page.getByRole('link', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-061 @req_code FR-VS-09
  test('69E-VSED-061: ทดสอบความถูกต้องของ XML ที่สร้างจากการตรวจสอบ', async ({ page }) => {
    test.fixme(true, 'ต้องการการเปรียบเทียบกับระบบภายนอก/หน้า MGT ซึ่งไม่สามารถเข้าถึงได้ในสภาวะทดสอบอัตโนมัติ');
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' }).click();
    await page.getByRole('button', { name: 'ดู XML' }).click();
  });

  // @tc_id 69E-VSED-062 @req_code FR-VS-09
  test('69E-VSED-062: ตรวจสอบการบันทึกวันที่และเวลาที่ตรวจล่าสุด', async ({ page }) => {
    const checkBtn = page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' });
    await checkBtn.click();
    const firstTime = await page.locator('.last-checked-timestamp').textContent();
    await page.waitForTimeout(60000);
    await checkBtn.click();
    const secondTime = await page.locator('.last-checked-timestamp').textContent();
    expect(secondTime).not.toBe(firstTime);
  });

  // @tc_id 69E-VSED-063 @req_code FR-VS-09
  test('69E-VSED-063: ตรวจสอบการบันทึกวันที่และเวลาที่ตรวจล่าสุดเมื่อกดปุ่มตรวจสอบความถูกต้อง VSED', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('VSED-2023-001');
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' }).click();
    await expect(page.getByText(/Last Checked Date\/Time/)).toBeVisible();
  });

  // @tc_id 69E-VSED-064 @req_code FR-VS-09
  test('69E-VSED-064: ตรวจสอบการแจ้งเตือนเมื่อพบข้อมูลไม่ผ่านเกณฑ์ Mandatory ใน FF', async ({ page }) => {
    await page.getByRole('cell', { name: 'Vessel Name' }).click();
    await page.keyboard.press('Backspace');
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' }).click();
    await expect(page.getByText('Mandatory')).toBeVisible();
  });

  // @tc_id 69E-VSED-065 @req_code FR-VS-10
  test('69E-VSED-065: ทดสอบการแสดง Modal Timeline เมื่อคลิกสถานะ TCD/MD/Port', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('VSED-2026-001');
    await page.getByText('TCD/MD/Port').click();
    await expect(page.getByRole('dialog')).toBeVisible();
  });

  // @tc_id 69E-VSED-066 @req_code FR-VS-10
  test('69E-VSED-066: ทดสอบการเรียงลำดับสถานะใน Modal Timeline', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('VSED-2026-002');
    await page.getByText('Status').click();
    const timelineItems = page.locator('.timeline-item');
    const firstItem = await timelineItems.first().textContent();
    // Logic to verify latest status is at the top
    expect(firstItem).toContain('Latest');
  });

  // @tc_id 69E-VSED-067 @req_code FR-VS-10
  test('69E-VSED-067: ทดสอบการแสดงสถานะ Draft สีแดงใน Modal Timeline', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('VSED-2026-003');
    await page.getByText('Status').click();
    const draftStatus = page.getByText('Draft', { exact: true });
    await expect(draftStatus).toHaveCSS('color', 'rgb(255, 0, 0)');
  });

  // @tc_id 69E-VSED-069 @req_code FR-VS-10
  test('69E-VSED-069: ตรวจสอบการแสดง Modal Timeline สำหรับรายการใหม่ (New Draft)', async ({ page }) => {
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByText('Draft').first().click();
    await expect(page.getByRole('dialog')).toContainText('Draft');
  });
});
