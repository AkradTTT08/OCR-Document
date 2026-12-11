import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-053 @req_code IF-08, FR-CL-09
  test('69E-COMM-053: ทดสอบการดึงข้อมูล Timeline สำหรับ CLIS แบบใบหลัก (Main)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List (CLIS)' }).click();
    await page.getByPlaceholder('Ref-ID').fill('CLIS-2023-001');
    await page.getByRole('button', { name: 'Search' }).click();
    await page.getByRole('button', { name: 'ดู Timeline' }).click();
    await expect(page.getByText('Timeline of Main')).toBeVisible();
  });

  // @tc_id 69E-COMM-054 @req_code IF-08, FR-VS-10
  test('69E-COMM-054: ตรวจสอบการดึงข้อมูล Timeline กรณีส่งค่า send-typ ไม่ถูกต้อง', async ({ page }) => {
    test.fixme(true, 'ต้องใช้การจำลอง API Request ซึ่งไม่สามารถทำผ่าน UI ตรงๆ ได้');
    await page.getByRole('button', { name: 'ดู Timeline' }).click();
    await expect(page.getByText('Invalid send-typ parameter')).toBeVisible();
  });

  // @tc_id 69E-COMM-055 @req_code IF-09, FR-CL-06
  test('69E-COMM-055: ทดสอบการดาวน์โหลดไฟล์ Template สำหรับ Import', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Import ข้อมูล' }).click();
    await page.getByRole('combobox').selectOption('CLIS');
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'ดาวน์โหลด Template' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('TIFFAS-CLIS-Import-Template.xlsx');
  });

  // @tc_id 69E-COMM-057 @req_code IF-09, FR-CL-06
  test('69E-COMM-057: ทดสอบการนำเข้าไฟล์ Excel ที่มีข้อมูลถูกต้องตาม Template', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'TIFFAS-CLIS-Import-Template.xlsx');
    await page.getByRole('button', { name: 'Upload' }).click();
    await expect(page.getByText('imported')).toBeVisible();
  });

  // @tc_id 69E-COMM-058 @req_code IF-09, FR-CL-06
  test('69E-COMM-058: ทดสอบการนำเข้าไฟล์ Excel ที่มีรูปแบบไฟล์ไม่ถูกต้อง', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'Invalid_Format.txt');
    await page.getByRole('button', { name: 'Upload' }).click();
    await expect(page.getByText('Invalid file format')).toBeVisible();
  });

  // @tc_id 69E-COMM-059 @req_code IF-09, FR-CL-06, FR-MM-07
  test('69E-COMM-059: ทดสอบการนำเข้าไฟล์ Excel ที่มีข้อมูลในเซลล์บังคับเป็นค่าว่าง', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'TIFFAS-CLIS-Import-Template_EmptyMandatory.xlsx');
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText(/Error: 'Mandatory field is missing in row \[X\]'/)).toBeVisible();
  });

  // @tc_id 69E-COMM-060 @req_code IF-10, FR-CL-12
  test('69E-COMM-060: ทดสอบการออกรายงาน PDF สำหรับ CLIS', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByPlaceholder('Ref No').fill('CLIS-2026-001');
    await page.getByRole('button', { name: 'Report' }).click();
    await page.getByRole('menuitem', { name: 'PDF' }).click();
    const downloadPromise = page.waitForEvent('download');
    await downloadPromise;
  });

  // @tc_id 69E-COMM-061 @req_code IF-10, FR-MM-13
  test('69E-COMM-061: ทดสอบการออกรายงาน Excel สำหรับ MMAN', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'MMAN' }).click();
    await page.getByPlaceholder('Ref No').fill('MMAN-2026-001');
    await page.getByRole('button', { name: 'Report' }).click();
    await page.getByRole('menuitem', { name: 'Excel' }).click();
    const downloadPromise = page.waitForEvent('download');
    await downloadPromise;
  });
});
