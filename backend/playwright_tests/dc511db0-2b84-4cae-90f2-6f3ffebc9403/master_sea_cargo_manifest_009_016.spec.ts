import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Master Sea Cargo Manifest', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่มข้อมูล' }).click();
  });

  // @tc_id 69E-MMAN-009 @req_code FR-MM-02
  test('69E-MMAN-009: ตรวจสอบการสร้างเลข Draft DF-MMANYYMMDDXXXXXX เมื่อบันทึกข้อมูลขั้นตอนที่ 1', async ({ page }) => {
    await page.getByLabel('RCN').fill('RCN2026111001');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    const docNumber = await page.locator('.document-number-display').innerText();
    expect(docNumber).toMatch(/^DF-MMAN\d{10}$/);
  });

  // @tc_id 69E-MMAN-010 @req_code FR-MM-02
  test('69E-MMAN-010: ตรวจสอบการป้องกันการดึงข้อมูล RCN ที่มีสถานะเป็น Original Accept', async ({ page }) => {
    await page.getByLabel('RCN').fill('RCN-ACCEPTED-001');
    await page.getByRole('button', { name: 'ดึงข้อมูล RCN' }).click();
    await expect(page.getByText('ไม่สามารถดึงข้อมูล RCN ที่มีสถานะเป็น Original Accept ได้')).toBeVisible();
  });

  // @tc_id 69E-MMAN-011 @req_code FR-MM-02
  test('69E-MMAN-011: ตรวจสอบการแจ้งเตือนเมื่อดึงข้อมูล RCN ที่ไม่ถูกต้อง', async ({ page }) => {
    await page.getByLabel('RCN').fill('INVALID999');
    await page.getByRole('button', { name: 'ดึงข้อมูล RCN' }).click();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-MMAN-012 @req_code FR-MM-02
  test('69E-MMAN-012: ตรวจสอบการล้างค่าข้อมูลเมื่อแก้ไขเลข RCN', async ({ page }) => {
    await page.getByLabel('RCN').fill('RCN-001');
    await page.getByRole('button', { name: 'ดึงข้อมูล RCN' }).click();
    await page.getByLabel('RCN').fill('RCN-002');
    await expect(page.getByLabel('Vessel Name')).toHaveValue('');
  });

  // @tc_id 69E-MMAN-013 @req_code FR-MM-03
  test('69E-MMAN-013: ตรวจสอบความถูกต้องของการ์ดสรุปยอดรวม', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูลทดสอบในระบบเพื่อดำเนินการขั้นตอนที่ 2');
    await page.getByRole('tab', { name: 'รายการ B/L' }).click();
    // Assertions for summary card vs table
  });

  // @tc_id 69E-MMAN-014 @req_code FR-MM-03
  test('69E-MMAN-014: ตรวจสอบการสลับโหมดการแสดงผลตาราง', async ({ page }) => {
    await page.getByRole('tab', { name: 'รายการ B/L' }).click();
    await page.getByRole('button', { name: 'กระชับ' }).click();
    await expect(page.locator('.table-compact')).toBeVisible();
    await page.getByRole('button', { name: 'เต็ม' }).click();
    await expect(page.locator('.table-full')).toBeVisible();
  });

  // @tc_id 69E-MMAN-015 @req_code FR-MM-03
  test('69E-MMAN-015: ตรวจสอบการคำนวณยอดรวมในการ์ดสรุปเมื่อมีการลบรายการ B/L ออกจากตาราง', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูลทดสอบในระบบเพื่อดำเนินการลบรายการ');
    await page.getByRole('tab', { name: 'รายการ B/L' }).click();
    // Logic to capture values, delete, and compare
  });

  // @tc_id 69E-MMAN-016 @req_code FR-MM-03
  test('69E-MMAN-016: ตรวจสอบการแสดงผล Port of Discharge เมื่อข้อมูลจาก VSED เป็นค่าว่าง', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลจำลองที่ VSED ส่งค่า Port เป็น null');
    await page.getByRole('tab', { name: 'รายการ B/L' }).click();
    await expect(page.getByText('Port of Discharge')).toContainText('-');
  });
});
