import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(BASE_URL);
    await page.getByRole('link', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-036 @req_code FR-VS-05
  test('69E-VSED-036: ตรวจสอบปุ่มจัดการสำหรับสถานะ Close Vessel', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('V-CLOSE-001');
    await page.getByRole('button', { name: 'Search' }).click();
    await page.getByRole('button', { name: 'Action' }).first().click();
    const actionMenu = page.getByRole('menu');
    await expect(actionMenu.getByText('View')).toBeVisible();
    await expect(actionMenu.getByText('XML')).toBeVisible();
    await expect(actionMenu.getByRole('menuitem')).toHaveCount(2);
  });

  // @tc_id 69E-VSED-037 @req_code FR-VS-05
  test('69E-VSED-037: ตรวจสอบปุ่มจัดการสำหรับสถานะ Cancel', async ({ page }) => {
    await page.getByPlaceholder('Search').fill('V-CAN-001');
    await page.getByRole('button', { name: 'Search' }).click();
    await page.getByRole('button', { name: 'Action' }).first().click();
    const actionMenu = page.getByRole('menu');
    await expect(actionMenu.getByText('View')).toBeVisible();
    await expect(actionMenu.getByText('XML')).toBeVisible();
    await expect(actionMenu.getByRole('menuitem')).toHaveCount(2);
  });

  // @tc_id 69E-VSED-038 @req_code FR-VS-06
  test('69E-VSED-038: ตรวจสอบการสลับมุมมองปฏิทิน', async ({ page }) => {
    await page.getByRole('button', { name: 'Calendar' }).click();
    await expect(page.getByRole('heading', { name: 'Calendar View' })).toBeVisible();
  });

  // @tc_id 69E-VSED-039 @req_code FR-VS-06
  test('69E-VSED-039: ตรวจสอบสีของ Popup ข้อมูลเรือในปฏิทิน', async ({ page }) => {
    await page.getByRole('button', { name: 'Calendar' }).click();
    const vesselEvent = page.getByText('V001');
    const color = await vesselEvent.evaluate((el) => getComputedStyle(el).backgroundColor);
    await vesselEvent.click();
    const popup = page.locator('.popup-container'); // Assuming standard popup class
    const popupColor = await popup.evaluate((el) => getComputedStyle(el).borderColor);
    expect(color).toBe(popupColor);
  });

  // @tc_id 69E-VSED-040 @req_code FR-VS-06
  test('69E-VSED-040: ตรวจสอบการทำงานของตัวกรองในมุมมองปฏิทิน', async ({ page }) => {
    await page.getByRole('button', { name: 'Calendar' }).click();
    await page.getByLabel('Port').selectOption('BKK');
    await page.getByLabel('Date Range').fill('01/11/2569 - 30/11/2569');
    await page.getByRole('button', { name: 'Search' }).click();
    await expect(page.locator('.calendar-event')).not.toContainText(/^(?!.*BKK).*$/);
  });

  // @tc_id 69E-VSED-041 @req_code FR-VS-06
  test('69E-VSED-041: ตรวจสอบการทำงานของตัวกรอง (Filter) ในมุมมองปฏิทิน', async ({ page }) => {
    await page.getByRole('button', { name: 'Calendar' }).click();
    await page.getByLabel('Port').selectOption('Bangkok Port');
    await page.getByLabel('Date Range').fill('01/11/2569 - 30/11/2569');
    await page.getByRole('button', { name: 'Apply' }).click();
    await expect(page.locator('.calendar-event')).toContainText('Bangkok Port');
  });

  // @tc_id 69E-VSED-042 @req_code FR-VS-07
  test('69E-VSED-042: ทดสอบการบันทึกข้อมูลเรือและสร้างเลข Draft ตามรูปแบบที่กำหนด', async ({ page }) => {
    await page.getByRole('button', { name: 'Add Vessel' }).click();
    await page.getByLabel('Vessel Name').fill('TIFFA-01');
    await page.getByLabel('Port').selectOption('Bangkok Port');
    await page.getByLabel('Berth').fill('B1');
    await page.getByRole('button', { name: 'Save' }).click();
    const draftNumber = await page.locator('.draft-number-display').innerText();
    expect(draftNumber).toMatch(/^DF-VS\d{6}\d{6}$/);
  });

  // @tc_id 69E-VSED-043 @req_code FR-VS-07
  test('69E-VSED-043: ทดสอบค่าเริ่มต้น Message Function และการซ่อน Sender Registration ID', async ({ page }) => {
    await page.getByRole('button', { name: 'Add Vessel' }).click();
    const msgFunc = page.getByLabel('Message Function');
    await expect(msgFunc).toHaveValue('Pre Arrival');
    await expect(msgFunc).toBeDisabled();
    await expect(page.getByLabel('Sender Registration ID')).not.toBeVisible();
  });
});
