import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-026 @req_code FR-VS-04
  test('69E-VSED-026: ตรวจสอบความถูกต้องของจำนวนรายการในการ์ดสรุปสถานะ', async ({ page }) => {
    // Logic to compare card numbers with table rows
    const draftCount = await page.getByText('Draft').locator('..').locator('.count').innerText();
    const tableDraftRows = await page.getByRole('row').filter({ hasText: 'Draft' }).count();
    expect(parseInt(draftCount)).toBe(tableDraftRows);
  });

  // @tc_id 69E-VSED-028 @req_code FR-VS-04
  test('69E-VSED-028: ตรวจสอบความถูกต้องของจำนวนรายการในการ์ดสรุปสถานะเทียบกับตารางจริง', async ({ page }) => {
    // Implementation of sum validation logic
    const cardTotal = await page.locator('.summary-card').innerText();
    const tableTotal = await page.getByRole('row').count();
    expect(cardTotal).toContain(tableTotal.toString());
  });

  // @tc_id 69E-VSED-030 @req_code FR-VS-05
  test('69E-VSED-030: ตรวจสอบปุ่มจัดการสำหรับสถานะ Draft', async ({ page }) => {
    const row = page.getByRole('row').filter({ hasText: 'Draft' }).first();
    await row.getByRole('button', { name: 'Action' }).click();
    await expect(page.getByRole('menuitem', { name: 'View' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'Edit' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'ส่งข้อมูล' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'XML' })).toBeVisible();
  });

  // @tc_id 69E-VSED-031 @req_code FR-VS-05
  test('69E-VSED-031: ตรวจสอบข้อจำกัดการแก้ไขสำหรับสถานะ Original Accept', async ({ page }) => {
    const row = page.getByRole('row').filter({ hasText: 'Original Accept' }).first();
    await row.getByRole('button', { name: 'Action' }).click();
    await expect(page.getByRole('menuitem', { name: 'Edit' })).toBeHidden();
    await expect(page.getByRole('menuitem', { name: 'Cancel' })).toBeHidden();
  });

  // @tc_id 69E-VSED-032 @req_code FR-VS-05
  test('69E-VSED-032: ตรวจสอบปุ่มจัดการสำหรับสถานะ Error', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('V-ERR-001');
    await page.getByRole('row', { name: 'V-ERR-001' }).getByRole('button', { name: 'Action' }).click();
    await expect(page.getByRole('menuitem', { name: 'View' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'Edit' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'XML' })).toBeVisible();
  });

  // @tc_id 69E-VSED-033 @req_code FR-VS-05
  test('69E-VSED-033: ตรวจสอบปุ่มจัดการสำหรับสถานะ Sent', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('V-SENT-001');
    await page.getByRole('row', { name: 'V-SENT-001' }).getByRole('button', { name: 'Action' }).click();
    await expect(page.getByRole('menuitem', { name: 'View' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'XML' })).toBeVisible();
  });

  // @tc_id 69E-VSED-034 @req_code FR-VS-05
  test('69E-VSED-034: ตรวจสอบปุ่มจัดการสำหรับสถานะ Partial Accept', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('V-PART-001');
    await page.getByRole('row', { name: 'V-PART-001' }).getByRole('button', { name: 'Action' }).click();
    await expect(page.getByRole('menuitem', { name: 'View' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'Edit' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'XML' })).toBeVisible();
  });

  // @tc_id 69E-VSED-035 @req_code FR-VS-05
  test('69E-VSED-035: ตรวจสอบปุ่มจัดการสำหรับสถานะ Pre Arrival Accept', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('V-PRE-001');
    await page.getByRole('row', { name: 'V-PRE-001' }).getByRole('button', { name: 'Action' }).click();
    await expect(page.getByRole('menuitem', { name: 'View' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'Edit' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'Close Vessel' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'XML' })).toBeVisible();
    await expect(page.getByRole('menuitem', { name: 'Cancel' })).toBeVisible();
  });
});
