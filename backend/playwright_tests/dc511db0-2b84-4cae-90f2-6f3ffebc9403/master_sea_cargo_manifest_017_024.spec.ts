import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Master Sea Cargo Manifest', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-MMAN-017 @req_code FR-MM-03
  test('69E-MMAN-017: ตรวจสอบการคำนวณยอดรวมเมื่อเพิ่มรายการ B/L ใหม่', async ({ page }) => {
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    // Assuming navigation to step 2
    const initialTotal = await page.locator('.summary-card-total').innerText();
    await page.getByRole('button', { name: 'เพิ่ม B/L' }).click();
    // Fill form and save
    await page.getByRole('button', { name: 'บันทึก' }).click();
    const newTotal = await page.locator('.summary-card-total').innerText();
    expect(newTotal).not.toBe(initialTotal);
  });

  // @tc_id 69E-MMAN-018 @req_code FR-MM-04
  test('69E-MMAN-018: ทดสอบการเพิ่ม B/L ใหม่โดยไม่กรอกข้อมูลแท็บค่าระวาง', async ({ page }) => {
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่ม B/L' }).click();
    await page.getByRole('tab', { name: 'B/L' }).click();
    // Fill B/L and Container data
    await page.getByRole('tab', { name: 'ค่าระวาง' }).click();
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('บันทึกข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-MMAN-019 @req_code FR-MM-04
  test('69E-MMAN-019: ทดสอบการลบ B/L ที่มีตู้สินค้าผูกอยู่', async ({ page }) => {
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'ลบ B/L' }).first().click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('ไม่สามารถลบ B/L ได้เนื่องจากมีตู้สินค้าผูกอยู่')).toBeVisible();
  });

  // @tc_id 69E-MMAN-020 @req_code FR-MM-04
  test('69E-MMAN-020: ทดสอบการเพิ่ม B/L ในโหมดขาเข้า (Inbound)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่ม B/L' }).click();
    // Fill data
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('บันทึกข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-MMAN-021 @req_code FR-MM-04
  test('69E-MMAN-021: ทดสอบการเพิ่ม B/L ในโหมดขาออก (Outbound)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Outbound' }).click();
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่ม B/L' }).click();
    // Fill data
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('บันทึกข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-MMAN-022 @req_code FR-MM-04
  test('69E-MMAN-022: ทดสอบการบันทึก B/L โดยเว้นว่างข้อมูลในแท็บค่าระวาง', async ({ page }) => {
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'เพิ่ม B/L' }).click();
    // Fill B/L and Container
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('บันทึกข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-MMAN-023 @req_code FR-MM-05
  test('69E-MMAN-023: ทดสอบการพยายามแก้ไขตู้สินค้าที่ดึงมาจาก CLIS', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูลตู้จาก CLIS ในระบบ');
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    // Select B/L and container
    await expect(page.getByRole('button', { name: 'แก้ไข' })).toBeDisabled();
  });

  // @tc_id 69E-MMAN-024 @req_code FR-MM-05
  test('69E-MMAN-024: ทดสอบการลบตู้สินค้าที่ดึงมาจาก CLIS ออกจาก B/L ในสถานะ Partial Accept', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูล B/L สถานะ Partial Accept');
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'ลบตู้สินค้า' }).click();
    await expect(page.getByText('ปลดล็อกตู้สินค้าสำเร็จ')).toBeVisible();
  });
});
