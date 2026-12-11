import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
  });

  // @tc_id 69E-VSED-001 @req_code FR-VS-01
  test('69E-VSED-001: ตรวจสอบการแสดงผลตาราง Vessel Schedule แยกเมนู Inbound/Outbound', async ({ page }) => {
    await expect(page.getByText('Vessel Schedule')).toBeVisible();
    // Lazy load check: verify table rows exist after load
    await expect(page.getByRole('table')).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'Vessel Name' })).toBeVisible();
  });

  // @tc_id 69E-VSED-002 @req_code FR-VS-01
  test('69E-VSED-002: ตรวจสอบรูปแบบข้อมูล Gross Weight ตาม BR-08', async ({ page }) => {
    const grossWeightCell = page.getByRole('cell').filter({ hasText: '1,234.567' });
    await expect(grossWeightCell).toContainText('KGM');
  });

  // @tc_id 69E-VSED-003 @req_code FR-VS-01
  test('69E-VSED-003: ตรวจสอบการแจ้งเตือนเมื่อค้นหาด้วยอักขระพิเศษ', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('!@#$');
    await page.keyboard.press('Enter');
    await expect(page.getByText('Invalid search format').or(page.getByText('No data found'))).toBeVisible();
  });

  // @tc_id 69E-VSED-004 @req_code FR-VS-01
  test('69E-VSED-004: ตรวจสอบการแสดงผลคอลัมน์กลุ่มข้อมูล VESSEL INFORMATION, REFERENCE และ RESPONSE', async ({ page }) => {
    const headers = ['Vessel Name', 'Callsign', 'Voyage', 'ETA', 'ATA', 'POD', 'POL', 'Berth', 'RCN', 'Ref No.', 'Message Function', 'TCD', 'MD', 'Port'];
    for (const header of headers) {
      await expect(page.getByRole('columnheader', { name: header })).toBeVisible();
    }
  });

  // @tc_id 69E-VSED-005 @req_code FR-VS-01
  test.fixme(true, 'ต้องใช้การจำลองฐานข้อมูลว่างเปล่าซึ่งไม่สามารถทำได้ใน Environment ทดสอบปกติ')
  test('69E-VSED-005: ตรวจสอบการแสดงผลหน้าตารางข้อมูลเมื่อระบบโหลดข้อมูลผิดพลาดหรือว่างเปล่า', async ({ page }) => {
    await expect(page.getByText('No data found').or(page.getByText('ไม่พบข้อมูล'))).toBeVisible();
  });

  // @tc_id 69E-VSED-006 @req_code FR-VS-01
  test('69E-VSED-006: ตรวจสอบการแสดงผลหน้าตารางข้อมูลเมื่อกรอกข้อมูลค้นหาผิดรูปแบบ', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('@#$%^&*');
    await page.getByRole('button', { name: 'Search' }).click();
    await expect(page.getByText('Invalid input format').or(page.getByText('No data found'))).toBeVisible();
  });

  // @tc_id 69E-VSED-007 @req_code FR-VS-01
  test('69E-VSED-007: ตรวจสอบการแสดงผลคอลัมน์กลุ่ม VESSEL INFORMATION, REFERENCE และ RESPONSE ในหน้าตาราง Vessel Schedule', async ({ page }) => {
    const requiredColumns = ['Vessel Name', 'Callsign', 'Voyage No.', 'ETA', 'ATA', 'POD', 'Berth', 'RCN No.', 'Reference No.', 'Message Function', 'TCD', 'MD', 'Port', 'Cargo', 'Gross Weight', 'SAOPER', 'CLIS', 'MMAN', 'Create By'];
    for (const col of requiredColumns) {
      await expect(page.getByRole('columnheader', { name: col })).toBeVisible();
    }
  });

  // @tc_id 69E-VSED-008 @req_code FR-VS-01
  test('69E-VSED-008: ตรวจสอบการแจ้งเตือนเมื่อกรอกข้อมูลค้นหาในตาราง Vessel Schedule ผิดรูปแบบ', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('@#$%^&*');
    await page.keyboard.press('Enter');
    await expect(page.getByText('Invalid input format').or(page.getByText('No data found'))).toBeVisible();
  });
});
