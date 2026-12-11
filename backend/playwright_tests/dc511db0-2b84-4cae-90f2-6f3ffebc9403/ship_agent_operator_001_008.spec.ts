import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Ship Agent Operator', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByText('E-manifest', { exact: true }).click();
    await page.getByText('Sea Manifest', { exact: true }).click();
    await page.getByText('Inbound', { exact: true }).click();
    await page.getByText('Ship Agent Operator', { exact: true }).click();
  });

  // @tc_id 69E-SAOP-001 @req_code FR-SA-01
  test('69E-SAOP-001: ตรวจสอบการแสดงผลคอลัมน์ในหน้าตารางข้อมูล SAOPER', async ({ page }) => {
    const expectedColumns = [
      'Vessel Name', 'Voyage No.', 'RCN No.', 'Arrival Date', 'Disch. Port', 
      'Berth', 'Reference No.', 'Oper.', 'HBL', 'Cont.', 'Gross Weight', 
      'Package', 'TCD', 'MD', 'Port', 'Response', 'Create By'
    ];
    for (const col of expectedColumns) {
      await expect(page.getByRole('columnheader', { name: col })).toBeVisible();
    }
  });

  // @tc_id 69E-SAOP-002 @req_code FR-SA-01
  test('69E-SAOP-002: ตรวจสอบการแจ้งเตือนเมื่อกรอกข้อมูลค้นหาผิดรูปแบบ', async ({ page }) => {
    await page.getByPlaceholder('Arrival Date').fill('abc-def');
    await page.getByRole('button', { name: 'Search' }).click();
    await expect(page.getByText('Invalid Date Format')).toBeVisible();
  });

  // @tc_id 69E-SAOP-003 @req_code FR-SA-01
  test('69E-SAOP-003: ตรวจสอบการค้นหาและกรองข้อมูลด้วยคำค้นและช่วง Arrival Date', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('OOCL');
    await page.getByPlaceholder('From').fill('01/11/2569');
    await page.getByPlaceholder('To').fill('30/11/2569');
    await page.getByRole('button', { name: 'Search' }).click();
    // Assertion logic depends on table row content
    await expect(page.getByRole('row').nth(1)).toContainText('OOCL');
  });

  // @tc_id 69E-SAOP-004 @req_code FR-SA-01
  test('69E-SAOP-004: ตรวจสอบการกรองข้อมูลด้วย Berth', async ({ page }) => {
    await page.getByLabel('Berth').selectOption('B1');
    await page.getByRole('button', { name: 'Search' }).click();
    const rows = page.getByRole('row');
    for (let i = 1; i < await rows.count(); i++) {
      await expect(rows.nth(i)).toContainText('B1');
    }
  });

  // @tc_id 69E-SAOP-005 @req_code FR-SA-01
  test('69E-SAOP-005: ตรวจสอบการค้นหาข้อมูลที่ไม่มีในระบบ', async ({ page }) => {
    await page.getByPlaceholder('RCN').fill('9999999999');
    await page.getByRole('button', { name: 'Search' }).click();
    await expect(page.getByText('ไม่พบข้อมูลที่ค้นหา')).toBeVisible();
  });

  // @tc_id 69E-SAOP-006 @req_code FR-SA-01
  test('69E-SAOP-006: ตรวจสอบการกรองข้อมูลช่วงวันที่ผิดพลาด', async ({ page }) => {
    await page.getByPlaceholder('From').fill('30/11/2569');
    await page.getByPlaceholder('To').fill('01/11/2569');
    await page.getByRole('button', { name: 'Search' }).click();
    await expect(page.getByText('วันที่เริ่มต้นต้องไม่มากกว่าวันที่สิ้นสุด')).toBeVisible();
  });

  // @tc_id 69E-SAOP-007 @req_code FR-SA-01
  test('69E-SAOP-007: ตรวจสอบการแสดงผล Error เมื่อกรอกข้อมูลผิดรูปแบบ', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('@#$%');
    await page.getByRole('button', { name: 'Search' }).click();
    await expect(page.getByText('Invalid Format')).toBeVisible();
  });

  // @tc_id 69E-SAOP-008 @req_code FR-SA-01
  test('69E-SAOP-008: ตรวจสอบการแสดงผลหน้าตารางข้อมูลเมื่อกรอกข้อมูลค้นหาผิดรูปแบบหรือเว้นว่าง', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('!!!');
    await page.getByRole('button', { name: 'Search' }).click();
    // Verify system handles it gracefully
    await expect(page.getByText('Invalid Search Format').or(page.getByText('ไม่พบข้อมูลที่ค้นหา'))).toBeVisible();
  });
});
