import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-045 @req_code IF-07
  test('69E-COMM-045: ทดสอบการบันทึกข้อมูลทีละขั้นตอน (Save Steps)', async ({ page }) => {
    test.fixme(true, 'ต้องการข้อมูลในฐานข้อมูลที่ต้องเตรียมไว้ล่วงหน้าและสิทธิ์การเข้าถึงขั้นตอนที่ 2');
    await page.getByRole('link', { name: 'Common Requirements' }).click();
    await page.getByPlaceholder('Vessel Name').fill('TIFFA-SHIP');
    await page.getByPlaceholder('ETA').fill('2026-12-01');
    const responsePromise = page.waitForResponse(resp => resp.status() === 200);
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await responsePromise;
  });

  // @tc_id 69E-COMM-046 @req_code IF-07
  test('69E-COMM-046: ทดสอบการดึงข้อมูลด้วย ID (Get by ID)', async ({ page }) => {
    await page.getByRole('link', { name: 'Common Requirements' }).click();
    const responsePromise = page.waitForResponse(resp => resp.url().includes('/api/get-by-id/VSED-2026-001'));
    await page.getByText('VSED-2026-001').click();
    await responsePromise;
    await expect(page.getByText('VSED-2026-001')).toBeVisible();
  });

  // @tc_id 69E-COMM-047 @req_code IF-07
  test('69E-COMM-047: ทดสอบฟังก์ชัน Quick Create Vessel/RCN', async ({ page }) => {
    await page.getByRole('button', { name: '+' }).click();
    await page.getByPlaceholder('Vessel Name').fill('TIFFA_TEST_01');
    await page.getByPlaceholder('RCN').fill('123456');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('TIFFA_TEST_01')).toBeVisible();
  });

  // @tc_id 69E-COMM-048 @req_code IF-07
  test('69E-COMM-048: ทดสอบการ Export รายงาน PDF', async ({ page }) => {
    await page.getByRole('checkbox', { name: 'RPT-001' }).check();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Export รายงาน (ศข.1)' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toContain('.pdf');
  });

  // @tc_id 69E-COMM-049 @req_code IF-07
  test('69E-COMM-049: ทดสอบการตรวจสอบข้อมูลก่อนบันทึก (Validation)', async ({ page }) => {
    await page.getByRole('link', { name: 'Add Vessel' }).click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('กรุณากรอกข้อมูลให้ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-COMM-050 @req_code IF-08, FR-VS-10
  test('69E-COMM-050: ทดสอบการดึงข้อมูล Timeline ด้วย Header ที่ถูกต้อง', async ({ page }) => {
    test.fixme(true, 'การส่ง Custom Header ผ่าน Browser UI ต้องใช้การทำ Mock API หรือ Intercept');
    await page.getByRole('link', { name: 'Timeline' }).click();
  });

  // @tc_id 69E-COMM-051 @req_code IF-08, FR-CL-09
  test('69E-COMM-051: ทดสอบการดึงข้อมูล Timeline สำหรับ CLIS แบบรายตู้', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByText('CONT1234567').click();
    await page.getByRole('button', { name: 'Get Timeline List (รายตู้)' }).click();
    await expect(page.getByText('Timeline')).toBeVisible();
  });

  // @tc_id 69E-COMM-052 @req_code IF-08
  test('69E-COMM-052: ทดสอบการดึงข้อมูล Timeline กรณีส่ง Header ไม่ครบถ้วน', async ({ page }) => {
    test.fixme(true, 'การจำลองการส่ง Request ที่ขาด Header ต้องใช้การ Intercept Network');
    await page.getByRole('link', { name: 'Timeline' }).click();
    await expect(page.getByText('Invalid Header Information')).toBeVisible();
  });
});
