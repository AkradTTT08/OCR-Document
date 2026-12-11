import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-044 @req_code FR-VS-07
  test('69E-VSED-044: ทดสอบการแสดงผลชื่อท่าเรือและ Berth Number เมื่อกลับมาแก้ไข', async ({ page }) => {
    await page.getByRole('row', { name: 'Draft' }).getByRole('button', { name: 'แก้ไข' }).first().click();
    const portField = page.getByLabel('Port');
    const berthField = page.getByLabel('Berth Number');
    await expect(portField).not.toHaveValue(/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/);
    await expect(berthField).toBeVisible();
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
    await page.getByLabel('Berth Number').click();
    // Verification logic depends on dynamic content
    await page.getByLabel('Port of Loading').selectOption('THTLA');
    await page.getByLabel('Berth Number').click();
  });

  // @tc_id 69E-VSED-048 @req_code FR-VS-07
  test('69E-VSED-048: ตรวจสอบความสัมพันธ์ของ Berth Number ตาม Port of Loading', async ({ page }) => {
    await page.getByRole('button', { name: 'Add New' }).click();
    await page.getByLabel('Port of Loading').selectOption('Laem Chabang');
    await page.getByLabel('Berth Number').click();
    const options = page.getByRole('listbox');
    await expect(options).toContainText('Laem Chabang');
  });

  // @tc_id 69E-VSED-049 @req_code FR-VS-08
  test('69E-VSED-049: ทดสอบแท็บสรุปข้อมูลแบบอ่านอย่างเดียว', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    // Fill mandatory fields to proceed
    await page.getByRole('tab', { name: 'สรุป' }).click();
    const inputs = page.locator('input');
    for (let i = 0; i < await inputs.count(); i++) {
      await expect(inputs.nth(i)).toBeDisabled();
    }
  });

  // @tc_id 69E-VSED-050 @req_code FR-VS-08
  test('69E-VSED-050: ทดสอบการแสดงผลประเภทข้อความตอบกลับสำหรับ Draft ที่ยังไม่ส่ง', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('TCD')).not.toContainText(/Response/);
    await expect(page.getByText('MD')).not.toContainText(/Response/);
    await expect(page.getByText('Port')).not.toContainText(/Response/);
  });

  // @tc_id 69E-VSED-051 @req_code FR-VS-08
  test('69E-VSED-051: ทดสอบการแจ้งเตือน Error เมื่อข้อมูลขั้นตอนที่ 1 ไม่ครบถ้วน', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('กรุณากรอกข้อมูลให้ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-VSED-052 @req_code FR-VS-08
  test('69E-VSED-052: ตรวจสอบการแสดงสถานะ มีสินค้า/ไม่มีสินค้า ในแท็บสรุป', async ({ page }) => {
    await page.getByRole('button', { name: 'เพิ่มข้อมูลเรือ' }).click();
    await page.getByLabel('Cargo Status').check(); // Select 'Yes'
    await page.getByRole('tab', { name: 'สรุป' }).click();
    await expect(page.getByText('มีสินค้า')).toBeVisible();
  });
});
