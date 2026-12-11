import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(`${BASE_URL}/vessel-schedule`);
  });

  // @tc_id 69E-VSED-041 @req_code FR-VS-06
  test('69E-VSED-041: ตรวจสอบการทำงานของตัวกรอง (Filter) ในมุมมองปฏิทิน', async ({ page }) => {
    await page.getByRole('button', { name: 'Calendar View' }).click();
    await page.getByLabel('Port').click();
    await page.getByText('THBKK', { exact: true }).click();
    await page.getByRole('button', { name: 'Search' }).click();
    await expect(page.locator('.calendar-event')).toContainText('THBKK');
  });

  // @tc_id 69E-VSED-042 @req_code FR-VS-07
  test('69E-VSED-042: ทดสอบการบันทึกข้อมูลเรือและสร้างเลข Draft ตามรูปแบบที่กำหนด', async ({ page }) => {
    await page.getByRole('link', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    // Fill form logic here...
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText(/DF-VS\d{6}\d{6}/)).toBeVisible();
  });

  // @tc_id 69E-VSED-043 @req_code FR-VS-07
  test('69E-VSED-043: ทดสอบค่าเริ่มต้น Message Function และการซ่อน Sender Registration ID', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    const msgFunc = page.getByLabel('Message Function');
    await expect(msgFunc).toHaveValue('Pre Arrival');
    await expect(msgFunc).toBeDisabled();
    await expect(page.getByLabel('Sender Registration ID')).not.toBeVisible();
  });

  // @tc_id 69E-VSED-044 @req_code FR-VS-07
  test('69E-VSED-044: ทดสอบการแสดงผลชื่อท่าเรือและ Berth Number เมื่อกลับมาแก้ไข', async ({ page }) => {
    await page.getByText('Draft', { exact: true }).first().click();
    await page.getByRole('button', { name: 'แก้ไข' }).click();
    await expect(page.getByLabel('Port')).not.toHaveValue(/[0-9a-fA-F-]{36}/);
    await expect(page.getByLabel('Berth Number')).toBeVisible();
  });

  // @tc_id 69E-VSED-045 @req_code FR-VS-07
  test('69E-VSED-045: ทดสอบการจัดการข้อมูล Orphan Data จาก Master Data', async ({ page }) => {
    test.fixme(true, 'ต้องมีการจำลองการลบข้อมูลจาก Master Data ในระบบหลังบ้าน');
    await page.getByText('Draft', { exact: true }).first().click();
    await page.getByRole('button', { name: 'แก้ไข' }).click();
    await expect(page.getByText('ข้อมูล Port ไม่ถูกต้อง')).toBeVisible();
  });

  // @tc_id 69E-VSED-046 @req_code FR-VS-07
  test('69E-VSED-046: ตรวจสอบว่าระบบไม่แสดง Sender Registration ID ในหน้าจอการเพิ่ม/แก้ไขข้อมูลเรือ', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await expect(page.getByText('Sender Registration ID')).not.toBeVisible();
  });

  // @tc_id 69E-VSED-047 @req_code FR-VS-07
  test('69E-VSED-047: ตรวจสอบว่า Berth Number แสดงข้อมูลอิงตาม Port of Loading ที่เลือก', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await page.getByLabel('Port of Loading').selectOption('THBKK');
    await expect(page.getByLabel('Berth Number')).toContainText('BKK-Berth');
    await page.getByLabel('Port of Loading').selectOption('THTLA');
    await expect(page.getByLabel('Berth Number')).toContainText('TLA-Berth');
  });

  // @tc_id 69E-VSED-048 @req_code FR-VS-07
  test('69E-VSED-048: ตรวจสอบความสัมพันธ์ของ Berth Number ตาม Port of Loading', async ({ page }) => {
    await page.getByRole('button', { name: 'Add New' }).click();
    await page.getByLabel('Port of Loading').selectOption('Laem Chabang');
    await page.getByLabel('Berth Number').click();
    await expect(page.getByRole('listbox')).toContainText('Laem Chabang Berth');
  });
});
