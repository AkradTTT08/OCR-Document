import { test, expect } from '@playwright/test';

test.describe('Container List Management Tests', () => {
  test('69E-CLIS-011: ตรวจสอบปุ่มจัดการตามสถานะ Draft', async ({ page }) => {
    await page.goto('https://ezysuite-test.tiffaedi.com/container-list');
    // สมมติการเลือกแถวที่มีสถานะ Draft
    await expect(page.getByRole('button', { name: 'Edit' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'Send' })).toBeVisible();
  });

  test('69E-CLIS-013: ตรวจสอบการ์ดสรุป 3 ใบในสถานะ Sent', async ({ page }) => {
    await page.goto('https://ezysuite-test.tiffaedi.com/container-list');
    await expect(page.locator('.summary-card')).toHaveCount(3);
    await expect(page.locator('.summary-card').first()).toContainText('Sent');
  });
});