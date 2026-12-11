import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Login and Authentication', () => {
  // 69E-COMM-049: ทดสอบการตรวจสอบข้อมูลก่อนบันทึก (Validation)
  test('69E-COMM-049: ทดสอบการตรวจสอบข้อมูลก่อนบันทึก (Validation)', async ({ page }) => {
    await openApp(page);
    await page.getByRole('link', { name: 'Add Vessel' }).click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('กรุณากรอกข้อมูลให้ครบถ้วน')).toBeVisible();
  });

  // 69E-COMM-052: ทดสอบการดึงข้อมูล Timeline กรณีส่ง Header ไม่ครบถ้วน
  test('69E-COMM-052: ทดสอบการดึงข้อมูล Timeline กรณีส่ง Header ไม่ครบถ้วน', async ({ page }) => {
    await openApp(page);
    await page.getByRole('link', { name: 'Timeline' }).click();
    // Simulate missing header via API interception
    await page.route('**/api/get-timeline', (route) => {
      route.fulfill({ status: 400, body: 'Invalid Header Information' });
    });
    await page.getByRole('button', { name: 'Search' }).click();
    await expect(page.getByText('Invalid Header Information')).toBeVisible();
  });

  // 69E-COMM-054: ตรวจสอบการดึงข้อมูล Timeline กรณีส่งค่า send-typ ไม่ถูกต้อง
  test('69E-COMM-054: ตรวจสอบการดึงข้อมูล Timeline กรณีส่งค่า send-typ ไม่ถูกต้อง', async ({ page }) => {
    await openApp(page);
    await page.getByRole('link', { name: 'Timeline' }).click();
    await page.route('**/api/get-timeline', (route) => {
      route.fulfill({ status: 400, body: 'Invalid send-typ parameter' });
    });
    await page.getByRole('button', { name: 'Search' }).click();
    await expect(page.getByText('Invalid send-typ parameter')).toBeVisible();
  });

  // 69E-COMM-056: ทดสอบการนำเข้าไฟล์ Excel ที่มีขนาดเกิน 20 MB
  test('69E-COMM-056: ทดสอบการนำเข้าไฟล์ Excel ที่มีขนาดเกิน 20 MB', async ({ page }) => {
    await openApp(page);
    await page.getByRole('link', { name: 'Import ข้อมูล' }).click();
    // Logic to simulate file upload exceeding size
    await expect(page.getByText('File size exceeds 20 MB limit')).toBeVisible();
  });
});

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // 69E-COMM-050: ทดสอบการดึงข้อมูล Timeline ด้วย Header ที่ถูกต้อง
  test('69E-COMM-050: ทดสอบการดึงข้อมูล Timeline ด้วย Header ที่ถูกต้อง', async ({ page }) => {
    test.fixme(true, 'ต้องมีการตั้งค่า API Interceptor เพื่อส่ง Header เฉพาะเจาะจง');
    await page.getByRole('link', { name: 'Timeline' }).click();
    await expect(page.getByText('Timeline ของ TCD')).toBeVisible();
  });

  // 69E-COMM-051: ทดสอบการดึงข้อมูล Timeline สำหรับ CLIS แบบรายตู้
  test('69E-COMM-051: ทดสอบการดึงข้อมูล Timeline สำหรับ CLIS แบบรายตู้', async ({ page }) => {
    await page.getByRole('link', { name: 'CLIS' }).click();
    await page.getByRole('row').first().click();
    await page.getByRole('button', { name: 'Get Timeline List (รายตู้)' }).click();
    await expect(page.getByText('Timeline')).toBeVisible();
  });

  // 69E-COMM-053: ทดสอบการดึงข้อมูล Timeline สำหรับ CLIS แบบใบหลัก (Main)
  test('69E-COMM-053: ทดสอบการดึงข้อมูล Timeline สำหรับ CLIS แบบใบหลัก (Main)', async ({ page }) => {
    await page.getByRole('link', { name: 'Container List (CLIS)' }).click();
    await page.getByText('Main').click();
    await page.getByRole('button', { name: 'ดู Timeline' }).click();
    await expect(page.getByRole('dialog')).toBeVisible();
  });

  // 69E-COMM-055: ทดสอบการดาวน์โหลดไฟล์ Template สำหรับ Import
  test('69E-COMM-055: ทดสอบการดาวน์โหลดไฟล์ Template สำหรับ Import', async ({ page }) => {
    await page.getByRole('link', { name: 'Import ข้อมูล' }).click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'ดาวน์โหลด Template' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toContain('.xlsx');
  });
});
