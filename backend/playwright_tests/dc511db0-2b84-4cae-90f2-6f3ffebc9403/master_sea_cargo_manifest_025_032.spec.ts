import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Master Sea Cargo Manifest', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(BASE_URL);
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
  });

  // @tc_id 69E-MMAN-025 @req_code FR-MM-05
  test('69E-MMAN-025: ทดสอบการดึงตู้สินค้าจาก CLIS เข้าสู่ B/L', async ({ page }) => {
    await page.getByRole('button', { name: 'เปิด Modal B/L' }).click();
    await page.getByRole('tab', { name: 'ตู้สินค้า' }).click();
    await page.getByRole('button', { name: 'ดึงจาก CLIS' }).click();
    // Assuming selection logic
    await page.getByRole('button', { name: 'ตกลง' }).click();
    await expect(page.getByText('Cargo Type')).toBeVisible();
    await expect(page.getByText('IMO/UN')).toBeVisible();
  });

  // @tc_id 69E-MMAN-026 @req_code FR-MM-05
  test('69E-MMAN-026: ทดสอบการแก้ไขตู้สินค้าที่เพิ่มเองใน B/L', async ({ page }) => {
    await page.getByRole('button', { name: 'เปิด Modal B/L' }).click();
    await page.getByRole('tab', { name: 'ตู้สินค้า' }).click();
    await page.getByRole('button', { name: 'เพิ่มตู้' }).click();
    // Fill form logic here
    await page.getByRole('button', { name: 'แก้ไข' }).click();
    await page.getByLabel('น้ำหนักตู้').fill('2000');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('ระบบอนุญาตให้แก้ไขข้อมูลตู้ที่เพิ่มเองได้สำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-MMAN-027 @req_code FR-MM-05
  test('69E-MMAN-027: ทดสอบการลบตู้สินค้าออกจาก B/L', async ({ page }) => {
    await page.getByRole('button', { name: 'เปิด Modal B/L' }).click();
    await page.getByRole('tab', { name: 'ตู้สินค้า' }).click();
    await page.getByRole('button', { name: 'ลบ' }).first().click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('ตู้สินค้าถูกถอดออกจาก B/L')).toBeVisible();
  });

  // @tc_id 69E-MMAN-028 @req_code FR-MM-05
  test('69E-MMAN-028: ทดสอบการป้องกันการแก้ไขข้อมูลตู้สินค้าที่ดึงมาจาก CLIS', async ({ page }) => {
    await page.getByRole('button', { name: 'เปิด Modal B/L' }).click();
    await page.getByRole('tab', { name: 'ตู้สินค้า' }).click();
    const containerField = page.getByPlaceholder('Container No');
    await expect(containerField).toBeDisabled();
  });

  // @tc_id 69E-MMAN-029 @req_code FR-MM-06
  test('69E-MMAN-029: ทดสอบการตรวจสอบเงื่อนไขกรอบเวลา 48 ชม. หลังเรือเข้า', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองสถานการณ์เวลาในระบบ');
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
    await page.getByRole('button', { name: 'ตัดบัญชี' }).click();
    await expect(page.getByText('ตัดบัญชีสินค้าสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-MMAN-032 @req_code FR-MM-06
  test('69E-MMAN-032: ทดสอบฟังก์ชัน ใบขนฯถ่ายลำ ในโหมดขาออก', async ({ page }) => {
    await page.getByRole('link', { name: 'สรุป MMAN' }).click();
    await page.getByRole('button', { name: 'ใบขนฯถ่ายลำ' }).click();
    await expect(page.getByText('สร้างใบขนฯถ่ายลำสำเร็จ')).toBeVisible();
  });
});
