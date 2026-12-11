import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-057 @req_code IF-09, FR-CL-06
  test('69E-COMM-057: ทดสอบการนำเข้าไฟล์ Excel ที่มีข้อมูลถูกต้องตาม Template', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByRole('menuitem', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'TIFFAS-CLIS-Import-Template.xlsx');
    await page.getByRole('button', { name: 'Upload' }).click();
    await expect(page.getByText('imported')).toBeVisible();
  });

  // @tc_id 69E-COMM-058 @req_code IF-09, FR-CL-06
  test('69E-COMM-058: ทดสอบการนำเข้าไฟล์ Excel ที่มีรูปแบบไฟล์ไม่ถูกต้อง', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByRole('menuitem', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'invalid_file.txt');
    await page.getByRole('button', { name: 'Upload' }).click();
    await expect(page.getByText('Invalid file format')).toBeVisible();
  });

  // @tc_id 69E-COMM-059 @req_code IF-09, FR-CL-06, FR-MM-07
  test('69E-COMM-059: ทดสอบการนำเข้าไฟล์ Excel ที่มีข้อมูลในเซลล์บังคับเป็นค่าว่าง', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'invalid_template.xlsx');
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText(/Error: 'Mandatory field is missing in row \[X]'/)).toBeVisible();
  });

  // @tc_id 69E-COMM-060 @req_code IF-10, FR-CL-12
  test('69E-COMM-060: ทดสอบการออกรายงาน PDF สำหรับ CLIS', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Report' }).click();
    await page.getByRole('menuitem', { name: 'PDF' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('CLIS_CLIS-2026-001.pdf');
  });

  // @tc_id 69E-COMM-061 @req_code IF-10, FR-MM-13
  test('69E-COMM-061: ทดสอบการออกรายงาน Excel สำหรับ MMAN', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Report' }).click();
    await page.getByRole('menuitem', { name: 'Excel' }).click();
    await downloadPromise;
  });

  // @tc_id 69E-COMM-062 @req_code IF-10, FR-CL-12
  test('69E-COMM-062: ทดสอบการออกรายงานรูปแบบ Excel สำหรับ CLIS', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List (CLIS)' }).click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Report' }).click();
    await page.getByRole('menuitem', { name: 'Excel' }).click();
    await downloadPromise;
  });

  // @tc_id 69E-COMM-063 @req_code IF-10, FR-MM-13
  test('69E-COMM-063: ทดสอบการออกรายงานรูปแบบ PDF สำหรับ MMAN', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest (MMAN)' }).click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Report' }).click();
    await page.getByRole('menuitem', { name: 'PDF' }).click();
    await downloadPromise;
  });

  // @tc_id 69E-COMM-064 @req_code IF-10, FR-CL-12, FR-MM-13
  test('69E-COMM-064: ทดสอบการออกรายงาน PDF ในกรณีที่รายการข้อมูลมีจำนวนมาก', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Report' }).click();
    await page.getByRole('menuitem', { name: 'PDF' }).click();
    await downloadPromise;
  });
});
