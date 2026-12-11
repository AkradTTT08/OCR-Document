import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Ship Agent Operator', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'Ship Agent Operator' }).click();
  });

  // @tc_id 69E-SAOP-009 @req_code FR-SA-02
  test('69E-SAOP-009: ตรวจสอบการแสดงปุ่มจัดการตามสถานะเอกสาร', async ({ page }) => {
    // Check Draft
    await page.getByText('Draft').first().click();
    await expect(page.getByRole('button', { name: 'View' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Edit' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'ส่งข้อมูล' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'XML' })).toBeVisible();

    // Check Sent
    await page.getByText('Sent').first().click();
    await expect(page.getByRole('button', { name: 'View' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'XML' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Edit' })).not.toBeVisible();
  });

  // @tc_id 69E-SAOP-011 @req_code FR-SA-02
  test('69E-SAOP-011: ตรวจสอบการแสดงการ์ดสรุป 3 ใบ', async ({ page }) => {
    const cards = page.locator('.summary-card'); // Assuming class based on standard UI patterns
    await expect(cards).toHaveCount(3);
    await expect(page.getByText('Total')).toBeVisible();
    await expect(page.getByText('Sent')).toBeVisible();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-SAOP-013 @req_code FR-SA-02
  test('69E-SAOP-013: ตรวจสอบการป้องกันการแก้ไขเอกสารสถานะ Original Accept', async ({ page }) => {
    await page.getByText('Original Accept').first().click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await expect(page.getByText('BR-03')).toBeVisible(); // Assuming BR-03 is the error message content
  });

  // @tc_id 69E-SAOP-014 @req_code FR-SA-03
  test('69E-SAOP-014: ตรวจสอบการเก็บเลขผู้เสียภาษีที่มีเลข 0 นำหน้า', async ({ page }) => {
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByLabel('Tax ID').fill('0105551234567');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('0105551234567')).toBeVisible();
  });

  // @tc_id 69E-SAOP-015 @req_code FR-SA-03
  test('69E-SAOP-015: ตรวจสอบการแจ้งเตือนเมื่อกรอกเลข RCN ซ้ำหรือไม่มีในระบบ', async ({ page }) => {
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByPlaceholder('Enter RCN').fill('9999999999');
    await page.getByRole('button', { name: 'Fetch' }).click();
    await expect(page.getByText(/RCN Not Found|Invalid RCN/)).toBeVisible();
  });

  // @tc_id 69E-SAOP-016 @req_code FR-SA-03
  test('69E-SAOP-016: ตรวจสอบการดึงข้อมูลเรือจาก RCN', async ({ page }) => {
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByPlaceholder('Enter RCN').fill('1234567890');
    await page.getByRole('button', { name: 'Fetch' }).click();
    await expect(page.getByLabel('Vessel Name')).not.toBeEmpty();
    await expect(page.getByLabel('Voyage')).not.toBeEmpty();
  });

  // @tc_id 69E-SAOP-017 @req_code FR-SA-03
  test('69E-SAOP-017: ตรวจสอบการสร้างเลข Draft', async ({ page }) => {
    await page.getByRole('button', { name: 'Create New' }).click();
    // Fill required fields...
    await page.getByRole('button', { name: 'Save Draft' }).click();
    const draftNumber = await page.locator('.draft-number-display').innerText();
    expect(draftNumber).toMatch(/^DF-SAOPER\d{6}\d{6}$/);
  });

  // @tc_id 69E-SAOP-018 @req_code FR-SA-03
  test('69E-SAOP-018: ตรวจสอบการล็อกช่องข้อมูลที่ดึงมาจาก RCN', async ({ page }) => {
    await page.getByRole('button', { name: 'Create New' }).click();
    await page.getByPlaceholder('Enter RCN').fill('1234567890');
    await page.getByRole('button', { name: 'Fetch' }).click();
    await expect(page.getByLabel('Vessel Name')).toBeDisabled();
    await expect(page.getByLabel('Voyage')).toBeDisabled();
  });
});
