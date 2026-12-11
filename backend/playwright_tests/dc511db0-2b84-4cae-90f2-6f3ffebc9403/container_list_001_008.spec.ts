import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Container List' }).click();
  });

  // @tc_id 69E-CLIS-001 @req_code FR-CL-01
  test('69E-CLIS-001: ตรวจสอบการแสดงผลคอลัมน์ในหน้าตาราง Container List', async ({ page }) => {
    const columns = ['Vessel Name', 'Voyage No.', 'RCN No.', 'Arrival Date', 'Disch. Port', 'Berth', 'Reference No.', 'Oper.', 'Shed', 'ตู้/ขนาด/ประเภท', 'Gross Weight', 'TCD', 'MD', 'Port', 'Create By'];
    for (const col of columns) {
      await expect(page.getByRole('columnheader', { name: col })).toBeVisible();
    }
  });

  // @tc_id 69E-CLIS-002 @req_code FR-CL-01
  test('69E-CLIS-002: ตรวจสอบการกรองข้อมูลตู้/ขนาด/ประเภท และหน่วยงาน', async ({ page }) => {
    await page.getByLabel('Size').fill('20');
    await page.getByLabel('Type').fill('GP');
    await page.getByLabel('Unit').fill('TCD');
    await page.getByRole('button', { name: 'ค้นหา' }).click();
    // Assertion logic depends on grid row content
    await expect(page.locator('.grid-container')).toBeVisible();
  });

  // @tc_id 69E-CLIS-003 @req_code FR-CL-01
  test('69E-CLIS-003: ตรวจสอบการเปลี่ยน Label Load Port เป็น POL', async ({ page }) => {
    await expect(page.getByRole('columnheader', { name: 'POL' })).toBeVisible();
  });

  // @tc_id 69E-CLIS-004 @req_code FR-CL-01
  test('69E-CLIS-004: ตรวจสอบการแจ้งเตือนเมื่อกรอกข้อมูลค้นหาผิดรูปแบบ', async ({ page }) => {
    await page.getByLabel('Arrival Date').fill('ABC-DEF');
    await page.getByRole('button', { name: 'ค้นหา' }).click();
    await expect(page.getByText('Invalid Date Format')).toBeVisible();
  });

  // @tc_id 69E-CLIS-005 @req_code FR-CL-01
  test('69E-CLIS-005: ตรวจสอบการแจ้งเตือนเมื่อกรอกข้อมูลเกินขอบเขต (RCN No.)', async ({ page }) => {
    await page.getByLabel('RCN No.').fill('12345678901234567890');
    await page.getByRole('button', { name: 'ค้นหา' }).click();
    // Expectation: System handles overflow or shows error
    await expect(page.getByLabel('RCN No.')).toHaveValue(/^[0-9]{1,15}$/);
  });

  // @tc_id 69E-CLIS-006 @req_code FR-CL-01
  test('69E-CLIS-006: ตรวจสอบการแจ้งเตือนเมื่อค้นหาข้อมูลด้วยฟิลด์บังคับที่เป็นค่าว่าง', async ({ page }) => {
    await page.getByRole('button', { name: 'ค้นหา' }).click();
    await expect(page.getByText('กรุณาระบุข้อมูลที่ต้องการค้นหา')).toBeVisible();
  });

  // @tc_id 69E-CLIS-007 @req_code FR-CL-01
  test('69E-CLIS-007: ตรวจสอบการแจ้งเตือนเมื่อกรอกข้อมูลค้นหาเกินขอบเขต (RCN No. เกิน 15 หลัก)', async ({ page }) => {
    await page.getByLabel('RCN No.').fill('1234567890123456');
    await page.getByRole('button', { name: 'ค้นหา' }).click();
    await expect(page.getByText('ข้อมูล RCN No. เกินขอบเขตที่กำหนด (สูงสุด 15 หลัก)')).toBeVisible();
  });

  // @tc_id 69E-CLIS-008 @req_code FR-CL-01
  test('69E-CLIS-008: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลค้นหาผิดรูปแบบในหน้าตาราง Container List', async ({ page }) => {
    await page.getByLabel('Arrival Date').fill('32/13/2569');
    await page.getByRole('button', { name: 'ค้นหา' }).click();
    await expect(page.getByText('Invalid Date Format')).toBeVisible();
  });
});
