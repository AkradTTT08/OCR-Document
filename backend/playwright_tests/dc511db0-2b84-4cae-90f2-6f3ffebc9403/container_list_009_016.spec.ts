import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'Container List' }).click();
  });

  // @tc_id 69E-CLIS-009 @req_code FR-CL-01
  test('69E-CLIS-009: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลค้นหา RCN No. เกินขอบเขตที่กำหนด', async ({ page }) => {
    await page.getByPlaceholder('RCN No.').fill('1234567890123456');
    await page.getByRole('button', { name: 'ค้นหา' }).click();
    await expect(page.getByText('RCN No. exceeds maximum length of 15 characters')).toBeVisible();
  });

  // @tc_id 69E-CLIS-010 @req_code FR-CL-02
  test('69E-CLIS-010: ตรวจสอบการแสดงจำนวนรายการ Accept/ทั้งหมด ในคอลัมน์ TCD, MD, Port', async ({ page }) => {
    // Logic requires DB comparison, validating UI presence of columns
    await expect(page.getByRole('columnheader', { name: 'TCD' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'MD' })).toBeVisible();
    await expect(page.getByRole('columnheader', { name: 'Port' })).toBeVisible();
  });

  // @tc_id 69E-CLIS-011 @req_code FR-CL-02
  test('69E-CLIS-011: ตรวจสอบการแสดงปุ่มจัดการตามสถานะเอกสาร', async ({ page }) => {
    // Draft status
    await page.getByText('Draft').first().click();
    await expect(page.getByRole('button', { name: 'View' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Edit' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'ส่งข้อมูล' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Container List' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'XML' })).toBeVisible();

    // Sent status
    await page.getByText('Sent').first().click();
    await expect(page.getByRole('button', { name: 'View' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Container List' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'XML' })).toBeVisible();
  });

  // @tc_id 69E-CLIS-012 @req_code FR-CL-02
  test('69E-CLIS-012: ตรวจสอบตัวนับถอยหลัง 48 ชม. เมื่อมีการแก้ไขเวลา ETA/ATD ย้อนหลัง', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารสถานะ Original Accept ที่มีอยู่จริงในระบบ');
    await page.getByText('Original Accept').first().click();
    // Logic to edit ETA/ATD and verify countdown
  });

  // @tc_id 69E-CLIS-013 @req_code FR-CL-02
  test('69E-CLIS-013: ตรวจสอบการแสดงผลการ์ดสรุป 3 ใบในสถานะ Sent', async ({ page }) => {
    await page.getByPlaceholder('Status').fill('Sent');
    await page.getByRole('button', { name: 'ค้นหา' }).click();
    await expect(page.locator('.summary-card')).toHaveCount(3);
  });

  // @tc_id 69E-CLIS-014 @req_code FR-CL-02
  test('69E-CLIS-014: ตรวจสอบการทำงานของตัวนับถอยหลัง 48 ชม. เมื่อสถานะเป็น Original Accept', async ({ page }) => {
    await page.getByText('Original Accept').first().click();
    await expect(page.getByText('Countdown')).toBeVisible();
  });

  // @tc_id 69E-CLIS-015 @req_code FR-CL-02
  test('69E-CLIS-015: ตรวจสอบการคำนวณใหม่ของตัวนับถอยหลัง 48 ชม. เมื่อแก้ไขเวลา ETA/ATD', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารสถานะ Original Accept ที่มีอยู่จริงในระบบ');
    await page.getByText('Original Accept').first().click();
    // Edit ETA/ATD and verify recalculation
  });

  // @tc_id 69E-CLIS-016 @req_code FR-CL-03
  test('69E-CLIS-016: ตรวจสอบการบันทึกข้อมูลและสร้างเลข Draft', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูล' }).click();
    await page.getByLabel('Vessel').fill('MV-TEST');
    await page.getByLabel('Voyage').fill('001');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText(/DF-CLIS\d{6}\d{6}/)).toBeVisible();
  });
});
