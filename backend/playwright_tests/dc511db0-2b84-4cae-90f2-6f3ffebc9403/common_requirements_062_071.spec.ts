import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-062 @req_code IF-10, FR-CL-12
  test('69E-COMM-062: ทดสอบการออกรายงานรูปแบบ Excel สำหรับ CLIS', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List (CLIS)' }).click();
    await page.getByPlaceholder('Search').fill('CLIS-999');
    await page.getByRole('button', { name: 'Search' }).click();
    await page.getByRole('button', { name: 'Report' }).click();
    await page.getByLabel('File Format').selectOption('Excel');
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Download' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toContain('.xlsx');
  });

  // @tc_id 69E-COMM-063 @req_code IF-10, FR-MM-13
  test('69E-COMM-063: ทดสอบการออกรายงานรูปแบบ PDF สำหรับ MMAN', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest (MMAN)' }).click();
    await page.getByPlaceholder('Search').fill('MMAN-888');
    await page.getByRole('button', { name: 'Search' }).click();
    await page.getByRole('button', { name: 'Report' }).click();
    await page.getByLabel('File Format').selectOption('PDF');
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Download' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toContain('.pdf');
  });

  // @tc_id 69E-COMM-065 @req_code IF-11, FR-SA-03
  test('69E-COMM-065: ทดสอบการดึงข้อมูลเรือจาก RCN ที่สถานะ Accept แล้ว (ไม่ใช่ Original Accept)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByLabel('RCN').fill('VSED-2024-001');
    await page.getByRole('button', { name: 'Fetch Data' }).click();
    await expect(page.getByText('Vessel Information')).toBeVisible();
  });

  // @tc_id 69E-COMM-066 @req_code IF-11, FR-SA-03
  test('69E-COMM-066: ทดสอบการปฏิเสธการดึงข้อมูลหาก RCN เป็นสถานะ Original Accept', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByLabel('RCN').fill('VSED-2024-002');
    await page.getByRole('button', { name: 'Fetch Data' }).click();
    await expect(page.getByText('ไม่สามารถดึงข้อมูลจาก RCN ที่เป็น Original Accept ได้')).toBeVisible();
  });

  // @tc_id 69E-COMM-067 @req_code IF-11
  test('69E-COMM-067: ทดสอบการตรวจสอบความถูกต้องของข้อมูลเรือเมื่อมีการเปลี่ยน RCN อ้างอิง (Dirty Data Check)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByLabel('RCN').fill('VSED-001');
    await page.getByRole('button', { name: 'Fetch Data' }).click();
    await page.getByLabel('RCN').fill('VSED-002');
    await page.getByRole('button', { name: 'Fetch Data' }).click();
    // Verification logic: check if old data is cleared
    await expect(page.getByLabel('Vessel Name')).toHaveValue('');
  });

  // @tc_id 69E-COMM-068 @req_code IF-11, FR-SA-05
  test('69E-COMM-068: ทดสอบการตรวจสอบ RCN อ้างอิง VSED ที่สถานะ Accept ในขั้นตอนสรุป (Summary Step)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByLabel('RCN').fill('VSED-2023-001');
    await page.getByRole('button', { name: 'Fetch Data' }).click();
    await page.getByRole('tab', { name: 'Summary' }).click();
    await expect(page.getByText('Status: Accept')).toBeVisible();
  });

  // @tc_id 69E-COMM-069 @req_code FR-RM-12, FR-SA-06
  test('69E-COMM-069: ตรวจสอบความถูกต้องของ Berth Date ใน XML และรูปแบบวันที่', async ({ page }) => {
    test.fixme(true, 'ต้องมีการดักจับไฟล์ XML จาก Network Request');
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    await page.getByRole('tab', { name: 'Summary' }).click();
    await page.getByLabel('Berth Date').fill('2024-11-15 10:00:00');
    await page.getByRole('button', { name: 'Submit' }).click();
  });

  // @tc_id 69E-COMM-071 @req_code FR-RM-12, FR-MM-08
  test('69E-COMM-071: ตรวจสอบการทำงานของ Batch Update ใน MMAN ขาเข้า', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest (MMAN)' }).click();
    await page.getByRole('tab', { name: 'Step 2' }).click();
    await page.getByRole('checkbox', { name: 'BL001' }).check();
    await page.getByRole('checkbox', { name: 'BL002' }).check();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await page.getByLabel('Update Value').fill('New Data');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('Success')).toBeVisible();
  });
});
