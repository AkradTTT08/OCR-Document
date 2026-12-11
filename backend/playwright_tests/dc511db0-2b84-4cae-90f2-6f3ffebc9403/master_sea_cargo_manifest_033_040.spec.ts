import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Master Sea Cargo Manifest', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-MMAN-033 @req_code FR-MM-06
  test('69E-MMAN-033: ทดสอบการตรวจสอบเงื่อนไขกรอบเวลา 48 ชม. ในหน้าสรุป', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูล B/L ที่มีเงื่อนไขเวลาเกิน 48 ชม. ซึ่งต้องมีในระบบก่อน');
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    // Navigate to summary page (step 4)
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('ไม่ผ่าน')).toBeVisible();
    await expect(page.getByRole('button', { name: 'ส่งข้อมูล' })).toBeDisabled();
  });

  // @tc_id 69E-MMAN-034 @req_code FR-MM-07
  test('69E-MMAN-034: ทดสอบการนำเข้าข้อมูล B/L ขาเข้าด้วย Template ที่ถูกต้อง', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'TIFFA-MMAN-Import-Template.xlsx');
    await page.getByRole('button', { name: 'Upload' }).click();
    await expect(page.getByText('สมบูรณ์')).toBeVisible();
  });

  // @tc_id 69E-MMAN-035 @req_code FR-MM-07
  test('69E-MMAN-035: ทดสอบการตรวจสอบเลขตู้ซ้ำภายใน B/L เดียวกันตามกฎ BR-06', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'duplicate_container_template.xlsx');
    await page.getByRole('button', { name: 'Upload' }).click();
    await expect(page.getByText('เลขตู้ซ้ำภายในใบเดียวกัน')).toBeVisible();
  });

  // @tc_id 69E-MMAN-036 @req_code FR-MM-07
  test('69E-MMAN-036: ทดสอบการนำเข้าข้อมูล B/L ขาออกด้วย Template ที่ถูกต้อง', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Outbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'TIFFA-MMAN-Export-Template.xlsx');
    await page.getByRole('button', { name: 'Upload' }).click();
    await expect(page.getByText('สมบูรณ์')).toBeVisible();
  });

  // @tc_id 69E-MMAN-037 @req_code FR-MM-07
  test('69E-MMAN-037: ทดสอบการแก้ไขรายการที่ไม่สมบูรณ์หลังจาก Import', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await expect(page.getByText('ไม่สมบูรณ์')).toBeVisible();
    await page.getByRole('button', { name: 'Edit' }).first().click();
    // Fill missing data
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('สมบูรณ์')).toBeVisible();
  });

  // @tc_id 69E-MMAN-038 @req_code FR-MM-07
  test('69E-MMAN-038: ทดสอบการลบรายการที่ไม่สมบูรณ์หลังจาก Import', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'Delete' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('ไม่สมบูรณ์')).not.toBeVisible();
  });

  // @tc_id 69E-MMAN-039 @req_code FR-MM-08
  test('69E-MMAN-039: ทดสอบการ Batch Update รายการที่มีสถานะผสมกัน', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('ไม่สามารถแก้ไขรายการที่สถานะ Accept ได้')).toBeVisible();
  });

  // @tc_id 69E-MMAN-040 @req_code FR-MM-08
  test('69E-MMAN-040: ทดสอบการ Batch Update ข้อมูล B/L ในขั้นตอนที่ 2 และ 3', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Outbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('checkbox').check();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await page.getByLabel('Port of Discharge').fill('THBKK');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('THBKK')).toBeVisible();
  });
});

test.describe('Login Screen', () => {
  test('Login to system', async ({ page }) => {
    await openApp(page);
    // Logic for login screen tests
  });
});
