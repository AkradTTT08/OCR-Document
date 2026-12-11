import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Non-Functional Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-NFR-041 @req_code NFR-09
  test('69E-NFR-041: ทดสอบเวลาตอบสนองในการบันทึกข้อมูลแต่ละขั้นตอน', async ({ page }) => {
    // Navigate to Vessel Schedule (VSED)
    await page.getByRole('link', { name: 'Vessel Schedule (VSED)' }).click();

    // Start Timer
    const startTime = Date.now();

    // Perform data entry (Assuming standard form fields based on typical VSED requirements)
    await page.getByPlaceholder('Enter data').fill('Test Data');
    await page.getByRole('button', { name: 'บันทึก' }).click();

    // Stop Timer when success message appears
    const successMessage = page.getByText('บันทึกสำเร็จ');
    await expect(successMessage).toBeVisible();
    const endTime = Date.now();

    // Calculate duration
    const durationInSeconds = (endTime - startTime) / 1000;

    // Verify Response Time <= 3s
    expect(durationInSeconds, `Response time was ${durationInSeconds}s, which exceeds the 3s limit`).toBeLessThanOrEqual(3);
  });
});
