import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Master Sea Cargo Manifest', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(BASE_URL);
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
  });

  // @tc_id 69E-MMAN-026 @req_code FR-MM-05
  test('69E-MMAN-026: ทดสอบการแก้ไขตู้สินค้าที่เพิ่มเองใน B/L', async ({ page }) => {
    await page.getByRole('button', { name: 'เปิด Modal B/L' }).click();
    await page.getByRole('tab', { name: 'ตู้สินค้า' }).click();
    await page.getByRole('button', { name: 'เพิ่มตู้' }).click();
    // Fill data logic here
    await page.getByLabel('Weight').fill('2000kg');
    await page.getByRole('button', { name: 'แก้ไข' }).first().click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('ระบบอนุญาตให้แก้ไขข้อมูลตู้ที่เพิ่มเองได้สำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-MMAN-027 @req_code FR-MM-05
  test('69E-MMAN-027: ทดสอบการลบตู้สินค้าออกจาก B/L', async ({ page }) => {
    await page.getByRole('button', { name: 'เปิด Modal B/L' }).click();
    await page.getByRole('tab', { name: 'ตู้สินค้า' }).click();
    await page.getByText('CLIS-CONT-001').click();
    await page.getByRole('button', { name: 'ลบ' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('CLIS-CONT-001')).not.toBeVisible();
  });

  // @tc_id 69E-MMAN-028 @req_code FR-MM-05
  test('69E-MMAN-028: ทดสอบการป้องกันการแก้ไขข้อมูลตู้สินค้าที่ดึงมาจาก CLIS', async ({ page }) => {
    await page.getByRole('button', { name: 'เปิด Modal B/L' }).click();
    await page.getByRole('tab', { name: 'ตู้สินค้า' }).click();
    const container = page.getByText('CLIS-CONT-99');
    await container.click();
    await expect(page.getByLabel('Container No')).toBeDisabled();
    await expect(page.getByLabel('Cargo Type')).toBeDisabled();
  });

  // @tc_id 69E-MMAN-029 @req_code FR-MM-06
  test('69E-MMAN-029: ทดสอบการตรวจสอบเงื่อนไขกรอบเวลา 48 ชม. หลังเรือเข้า', async ({ page }) => {
    test.fixme(true, 'ต้องมีการจำลองเวลาของระบบ (System Time) ให้เกิน 48 ชม. หลัง ATA');
    await page.getByRole('link', { name: 'สรุป MMAN' }).click();
    await page.getByRole('button', { name: 'สรุปข้อมูล' }).click();
    await expect(page.getByText('กรอบเวลา 48 ชม.')).toContainText('Fail');
  });

  // @tc_id 69E-MMAN-030 @req_code FR-MM-06
  test('69E-MMAN-030: ทดสอบการแสดงรายการตรวจสอบ 4 ข้อในหน้าสรุป', async ({ page }) => {
    await page.getByRole('link', { name: 'สรุป MMAN' }).click();
    await expect(page.getByText('RCN')).toBeVisible();
    await expect(page.getByText('Container Operator')).toBeVisible();
    await expect(page.getByText('Container in CLIS')).toBeVisible();
    await expect(page.getByText('กรอบเวลา 48 ชม.')).toBeVisible();
  });

  // @tc_id 69E-MMAN-031 @req_code FR-MM-06
  test('69E-MMAN-031: ทดสอบฟังก์ชัน ตัดบัญชี ในโหมดขาเข้า', async ({ page }) => {
    await page.getByRole('link', { name: 'สรุป MMAN' }).click();
    const btn = page.getByRole('button', { name: 'ตัดบัญชี' });
    await expect(btn).toBeVisible();
    await btn.click();
    await expect(page.getByText('ระบบดำเนินการตัดบัญชีสินค้าสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-MMAN-032 @req_code FR-MM-06
  test('69E-MMAN-032: ทดสอบฟังก์ชัน ใบขนฯถ่ายลำ ในโหมดขาออก', async ({ page }) => {
    await page.getByRole('link', { name: 'สรุป MMAN' }).click();
    const btn = page.getByRole('button', { name: 'ใบขนฯถ่ายลำ' });
    await expect(btn).toBeVisible();
    await btn.click();
    await expect(page.getByText('ระบบดำเนินการสร้างใบขนฯถ่ายลำสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-MMAN-033 @req_code FR-MM-06
  test('69E-MMAN-033: ทดสอบการตรวจสอบเงื่อนไขกรอบเวลา 48 ชม. ในหน้าสรุป', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูล B/L ที่มี ATA เกิน 72 ชม.');
    await page.getByRole('link', { name: 'สรุป MMAN' }).click();
    await expect(page.getByText('กรอบเวลา 48 ชม.')).toContainText('Fail');
    await expect(page.getByRole('button', { name: 'ส่งข้อมูล' })).toBeDisabled();
  });
});
