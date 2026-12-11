import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Master Sea Cargo Manifest', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-MMAN-017 @req_code FR-MM-03
  test('69E-MMAN-017: ตรวจสอบการคำนวณยอดรวมเมื่อเพิ่มรายการ B/L ใหม่', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูลเริ่มต้นในหน้าขั้นตอนที่ 2 เพื่อคำนวณยอดรวม');
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    // Logic to capture initial summary card values, add B/L, and verify update
  });

  // @tc_id 69E-MMAN-018 @req_code FR-MM-04
  test('69E-MMAN-018: ทดสอบการเพิ่ม B/L ใหม่โดยไม่กรอกข้อมูลแท็บค่าระวาง', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่ม B/L' }).click();
    await page.getByLabel('B/L No').fill('BL-TEST-001');
    await page.getByLabel('Weight').fill('1000kg');
    // Fill other mandatory fields in B/L and Container tabs
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('บันทึกข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-MMAN-019 @req_code FR-MM-04
  test('69E-MMAN-019: ทดสอบการลบ B/L ที่มีตู้สินค้าผูกอยู่', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByText('BL-EXIST-001').click();
    await page.getByRole('button', { name: 'ลบ B/L' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('ไม่สามารถลบ B/L ได้เนื่องจากมีตู้สินค้าผูกอยู่')).toBeVisible();
  });

  // @tc_id 69E-MMAN-020 @req_code FR-MM-04
  test('69E-MMAN-020: ทดสอบการเพิ่ม B/L ในโหมดขาเข้า (Inbound)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่ม B/L' }).click();
    await page.getByLabel('B/L No').fill('Inbound_BL_001');
    await page.getByLabel('Shipper').fill('ABC Corp');
    await page.getByLabel('Weight').fill('1000kg');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('Inbound_BL_001')).toBeVisible();
  });

  // @tc_id 69E-MMAN-021 @req_code FR-MM-04
  test('69E-MMAN-021: ทดสอบการเพิ่ม B/L ในโหมดขาออก (Outbound)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Outbound' }).click();
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่ม B/L' }).click();
    await page.getByLabel('B/L No').fill('Outbound_BL_001');
    await page.getByLabel('Shipper').fill('XYZ Corp');
    await page.getByLabel('Weight').fill('500kg');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('Outbound_BL_001')).toBeVisible();
  });

  // @tc_id 69E-MMAN-022 @req_code FR-MM-04
  test('69E-MMAN-022: ทดสอบการบันทึก B/L โดยเว้นว่างข้อมูลในแท็บค่าระวาง', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่ม B/L' }).click();
    await page.getByLabel('B/L No').fill('BL-TEST-001');
    await page.getByLabel('น้ำหนัก').fill('1000');
    await page.getByLabel('ตู้สินค้า').fill('TSTU1234567');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('บันทึกข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-MMAN-023 @req_code FR-MM-05
  test('69E-MMAN-023: ทดสอบการพยายามแก้ไขตู้สินค้าที่ดึงมาจาก CLIS', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByText('CONT-CLIS-001').click();
    await page.getByRole('button', { name: 'แก้ไข' }).click();
    await expect(page.getByLabel('Cargo Type')).toBeDisabled();
  });

  // @tc_id 69E-MMAN-025 @req_code FR-MM-05
  test('69E-MMAN-025: ทดสอบการดึงตู้สินค้าจาก CLIS เข้าสู่ B/L', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่ม B/L' }).click();
    await page.getByRole('tab', { name: 'ตู้สินค้า' }).click();
    await page.getByRole('button', { name: 'ดึงจาก CLIS' }).click();
    // Select container from modal
    await page.getByText('CLIS-CONT-001').click();
    await page.getByRole('button', { name: 'ตกลง' }).click();
    await expect(page.getByText('CLIS-CONT-001')).toBeVisible();
  });
});
