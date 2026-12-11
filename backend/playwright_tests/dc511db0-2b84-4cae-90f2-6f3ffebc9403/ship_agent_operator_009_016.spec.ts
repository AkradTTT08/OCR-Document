import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Ship Agent Operator', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'Ship Agent Operator' }).click();
  });

  // @tc_id 69E-SAOP-009 @req_code FR-SA-02
  test('69E-SAOP-009: ตรวจสอบการแสดงปุ่มจัดการตามสถานะเอกสาร', async ({ page }) => {
    // Draft status check
    await page.getByText('Draft').first().click();
    await expect(page.getByRole('button', { name: 'View' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Edit' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'ส่งข้อมูล' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'XML' })).toBeVisible();

    // Sent status check
    await page.getByRole('link', { name: 'Ship Agent Operator' }).click();
    await page.getByText('Sent').first().click();
    await expect(page.getByRole('button', { name: 'View' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'XML' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Edit' })).not.toBeVisible();
  });

  // @tc_id 69E-SAOP-010 @req_code FR-SA-02
  test('69E-SAOP-010: ตรวจสอบการแก้ไขเอกสารเมื่อตัวนับถอยหลังเหลือ 0.00', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารที่หมดเวลาจริงในระบบ');
    await page.getByText('0.00').first().click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await expect(page.getByText('ระบบแสดงข้อความแจ้งเตือนก่อนแก้ไข')).toBeVisible();
  });

  // @tc_id 69E-SAOP-011 @req_code FR-SA-02
  test('69E-SAOP-011: ตรวจสอบการแสดงการ์ดสรุป 3 ใบ', async ({ page }) => {
    const cards = page.locator('.summary-card'); // Assuming standard layout
    await expect(cards).toHaveCount(3);
    await expect(page.getByText('Total')).toBeVisible();
    await expect(page.getByText('Sent')).toBeVisible();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-SAOP-012 @req_code FR-SA-02
  test('69E-SAOP-012: ตรวจสอบการทำงานของตัวนับถอยหลัง 48 ชั่วโมง', async ({ page }) => {
    test.fixme(true, 'ต้องใช้เอกสารสถานะ Original Accept และรอเวลาจริง');
    await page.getByText('Original Accept').first().click();
    await expect(page.getByText(/(\d+\.\d+)/)).toBeVisible();
  });

  // @tc_id 69E-SAOP-013 @req_code FR-SA-02
  test('69E-SAOP-013: ตรวจสอบการป้องกันการแก้ไขเอกสารสถานะ Original Accept', async ({ page }) => {
    await page.getByText('Original Accept').first().click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await expect(page.getByText('ระบบไม่อนุญาตให้แก้ไข')).toBeVisible();
  });

  // @tc_id 69E-SAOP-014 @req_code FR-SA-03
  test('69E-SAOP-014: ตรวจสอบการเก็บเลขผู้เสียภาษีที่มีเลข 0 นำหน้า', async ({ page }) => {
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByLabel('เลขผู้เสียภาษี').fill('0105550000000');
    await page.getByRole('button', { name: 'บันทึกข้อมูล' }).click();
    await expect(page.getByText('0105550000000')).toBeVisible();
  });

  // @tc_id 69E-SAOP-015 @req_code FR-SA-03
  test('69E-SAOP-015: ตรวจสอบการแจ้งเตือนเมื่อกรอกเลข RCN ซ้ำหรือไม่มีในระบบ', async ({ page }) => {
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByPlaceholder('กรอกเลข RCN').fill('INVALID-RCN-999');
    await page.getByRole('button', { name: 'ดึงข้อมูล' }).click();
    await expect(page.getByText('RCN Not Found')).toBeVisible();
  });

  // @tc_id 69E-SAOP-016 @req_code FR-SA-03
  test('69E-SAOP-016: ตรวจสอบการดึงข้อมูลเรือจาก RCN', async ({ page }) => {
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByPlaceholder('กรอกเลข RCN').fill('VALID-RCN-123');
    await page.getByRole('button', { name: 'ดึงข้อมูล' }).click();
    await expect(page.getByLabel('Vessel Name')).not.toBeEmpty();
    await expect(page.getByLabel('Voyage')).not.toBeEmpty();
  });
});
