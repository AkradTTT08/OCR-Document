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

  // @tc_id 69E-MMAN-001 @req_code FR-MM-01
  test('69E-MMAN-001: ตรวจสอบการแสดงผลตารางและปุ่มจัดการตามสถานะเอกสาร', async ({ page }) => {
    const draftRow = page.getByRole('row').filter({ hasText: 'Draft' });
    await expect(draftRow.getByRole('button', { name: 'View' })).toBeVisible();
    await expect(draftRow.getByRole('button', { name: 'Edit' })).toBeVisible();
    await expect(draftRow.getByRole('button', { name: 'ส่งข้อมูล' })).toBeVisible();
    await expect(draftRow.getByRole('button', { name: 'Cargo Manifest' })).toBeVisible();
    await expect(draftRow.getByRole('button', { name: 'XML' })).toBeVisible();

    const sentRow = page.getByRole('row').filter({ hasText: 'Sent' });
    await expect(sentRow.getByRole('button', { name: 'View' })).toBeVisible();
    await expect(sentRow.getByRole('button', { name: 'Cargo Manifest' })).toBeVisible();
    await expect(sentRow.getByRole('button', { name: 'XML' })).toBeVisible();
  });

  // @tc_id 69E-MMAN-002 @req_code FR-MM-01
  test('69E-MMAN-002: ตรวจสอบการจำกัดสิทธิ์แก้ไขเมื่อสถานะเป็น Original Accept', async ({ page }) => {
    const row = page.getByRole('row').filter({ hasText: 'Original Accept' });
    await expect(row.getByRole('button', { name: 'Edit' })).toHaveCount(0);
  });

  // @tc_id 69E-MMAN-003 @req_code FR-MM-01
  test('69E-MMAN-003: ตรวจสอบการแสดงผลตารางข้อมูลแบบ Lazy Load และคอลัมน์ตามทิศทางขาเข้า/ขาออก', async ({ page }) => {
    const columns = ['Vessel Name', 'Voyage No.', 'RCN No.', 'ETA/ATA', 'Disch. Port', 'Reference No.', 'B/L', 'Cont.', 'Gross Weight', 'TCD', 'MD', 'Port', 'Create By'];
    for (const col of columns) {
      await expect(page.getByRole('columnheader', { name: col })).toBeVisible();
    }
    await page.getByRole('tab', { name: 'Outbound' }).click();
    await expect(page.getByRole('columnheader', { name: 'ETD/ATD' })).toBeVisible();
    // Lazy load check
    const initialCount = await page.getByRole('row').count();
    await page.mouse.wheel(0, 2000);
    await expect(page.getByRole('row').count()).toBeGreaterThan(initialCount);
  });

  // @tc_id 69E-MMAN-004 @req_code FR-MM-01
  test('69E-MMAN-004: ตรวจสอบการแสดงผลการ์ดสรุป 3 ใบ และตัวนับถอยหลัง 48 ชม. ตามกฎ BR-10', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูลทดสอบที่ตรงเงื่อนไขเวลา 48 ชม. ในระบบ');
    await expect(page.locator('.summary-card')).toHaveCount(3);
    await expect(page.getByText('48 ชม.')).toBeVisible();
  });

  // @tc_id 69E-MMAN-005 @req_code FR-MM-01
  test('69E-MMAN-005: ตรวจสอบการแสดงผลปุ่มจัดการสำหรับสถานะ Error', async ({ page }) => {
    const row = page.getByRole('row').filter({ hasText: 'Error' });
    await expect(row.getByRole('button', { name: 'View' })).toBeVisible();
    await expect(row.getByRole('button', { name: 'Edit' })).toBeVisible();
    await expect(row.getByRole('button', { name: 'Cargo Manifest' })).toBeVisible();
    await expect(row.getByRole('button', { name: 'XML' })).toBeVisible();
  });

  // @tc_id 69E-MMAN-006 @req_code FR-MM-01
  test('69E-MMAN-006: ตรวจสอบการจำกัดปุ่มจัดการสำหรับสถานะ Sent', async ({ page }) => {
    const row = page.getByRole('row').filter({ hasText: 'Sent' });
    await expect(row.getByRole('button', { name: 'Edit' })).toHaveCount(0);
  });

  // @tc_id 69E-MMAN-007 @req_code FR-MM-02
  test('69E-MMAN-007: ตรวจสอบการดึงข้อมูล RCN และการล็อกช่องข้อมูล', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูล' }).click();
    await page.getByPlaceholder('ระบุเลข RCN').fill('RCN20261110001');
    await page.getByRole('button', { name: 'ดึงข้อมูล' }).click();
    await expect(page.getByLabel('Vessel Name')).toBeDisabled();
  });

  // @tc_id 69E-MMAN-008 @req_code FR-MM-02
  test('69E-MMAN-008: ตรวจสอบการตัดช่องข้อมูลตามทิศทางขาเข้า/ขาออก', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูล' }).click();
    await page.getByText('Inbound').click();
    await expect(page.getByLabel('Shed No.')).toHaveCount(0);
    await page.getByText('Outbound').click();
    await expect(page.getByLabel('Cargo Movement')).toHaveCount(0);
  });
});
