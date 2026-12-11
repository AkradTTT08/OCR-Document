import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-033 @req_code FR-VS-05
  test('69E-VSED-033: ตรวจสอบปุ่มจัดการสำหรับสถานะ Sent', async ({ page }) => {
    // Logic to filter by status 'Sent' and click action
    await page.getByPlaceholder('Search').fill('Sent');
    await page.getByRole('button', { name: 'Action' }).first().click();
    const menu = page.getByRole('menu');
    await expect(menu.getByRole('menuitem', { name: 'View' })).toBeVisible();
    await expect(menu.getByRole('menuitem', { name: 'XML' })).toBeVisible();
    await expect(menu.getByRole('menuitem')).toHaveCount(2);
  });

  // @tc_id 69E-VSED-034 @req_code FR-VS-05
  test('69E-VSED-034: ตรวจสอบปุ่มจัดการสำหรับสถานะ Partial Accept', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('Partial Accept');
    await page.getByRole('button', { name: 'Action' }).first().click();
    const menu = page.getByRole('menu');
    await expect(menu.getByRole('menuitem', { name: 'View' })).toBeVisible();
    await expect(menu.getByRole('menuitem', { name: 'Edit' })).toBeVisible();
    await expect(menu.getByRole('menuitem', { name: 'XML' })).toBeVisible();
    await expect(menu.getByRole('menuitem')).toHaveCount(3);
  });

  // @tc_id 69E-VSED-035 @req_code FR-VS-05
  test('69E-VSED-035: ตรวจสอบปุ่มจัดการสำหรับสถานะ Pre Arrival Accept', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('Pre Arrival Accept');
    await page.getByRole('button', { name: 'Action' }).first().click();
    const menu = page.getByRole('menu');
    await expect(menu.getByRole('menuitem', { name: 'View' })).toBeVisible();
    await expect(menu.getByRole('menuitem', { name: 'Edit' })).toBeVisible();
    await expect(menu.getByRole('menuitem', { name: 'Close Vessel' })).toBeVisible();
    await expect(menu.getByRole('menuitem', { name: 'XML' })).toBeVisible();
    await expect(menu.getByRole('menuitem', { name: 'Cancel' })).toBeVisible();
  });

  // @tc_id 69E-VSED-036 @req_code FR-VS-05
  test('69E-VSED-036: ตรวจสอบปุ่มจัดการสำหรับสถานะ Close Vessel', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('Close Vessel');
    await page.getByRole('button', { name: 'Action' }).first().click();
    const menu = page.getByRole('menu');
    await expect(menu.getByRole('menuitem', { name: 'View' })).toBeVisible();
    await expect(menu.getByRole('menuitem', { name: 'XML' })).toBeVisible();
    await expect(menu.getByRole('menuitem')).toHaveCount(2);
  });

  // @tc_id 69E-VSED-037 @req_code FR-VS-05
  test('69E-VSED-037: ตรวจสอบปุ่มจัดการสำหรับสถานะ Cancel', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('Cancel');
    await page.getByRole('button', { name: 'Action' }).first().click();
    const menu = page.getByRole('menu');
    await expect(menu.getByRole('menuitem', { name: 'View' })).toBeVisible();
    await expect(menu.getByRole('menuitem', { name: 'XML' })).toBeVisible();
    await expect(menu.getByRole('menuitem')).toHaveCount(2);
  });

  // @tc_id 69E-VSED-038 @req_code FR-VS-06
  test('69E-VSED-038: ตรวจสอบการสลับมุมมองปฏิทิน', async ({ page }) => {
    await page.getByRole('button', { name: 'Calendar' }).click();
    await expect(page.getByText('Calendar View')).toBeVisible();
  });

  // @tc_id 69E-VSED-039 @req_code FR-VS-06
  test('69E-VSED-039: ตรวจสอบสีของ Popup ข้อมูลเรือในปฏิทิน', async ({ page }) => {
    await page.getByRole('button', { name: 'Calendar' }).click();
    const vesselItem = page.locator('.vessel-calendar-item').first();
    const color = await vesselItem.evaluate((el) => getComputedStyle(el).backgroundColor);
    await vesselItem.click();
    const popup = page.locator('.vessel-popup');
    await expect(popup).toBeVisible();
    const popupColor = await popup.evaluate((el) => getComputedStyle(el).borderColor);
    expect(color).toBe(popupColor);
  });

  // @tc_id 69E-VSED-040 @req_code FR-VS-06
  test('69E-VSED-040: ตรวจสอบการทำงานของตัวกรองในมุมมองปฏิทิน', async ({ page }) => {
    await page.getByRole('button', { name: 'Calendar' }).click();
    await page.getByLabel('Port').selectOption('Bangkok');
    await page.getByRole('button', { name: 'Search' }).click();
    const items = page.locator('.vessel-calendar-item');
    const count = await items.count();
    for (let i = 0; i < count; i++) {
      await expect(items.nth(i)).toContainText('Bangkok');
    }
  });
});
