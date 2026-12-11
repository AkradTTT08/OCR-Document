import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Non-Functional Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-NFR-017 @req_code NFR-04
  test('69E-NFR-017: ตรวจสอบพฤติกรรมระบบที่เวลา 47:59:59 ชั่วโมง (ก่อนครบกำหนด 48 ชม.)', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารที่มีสถานะ Original Accept และต้องมีการจำลองเวลา Countdown');
    await page.getByRole('link', { name: 'เอกสาร' }).click();
    // ขั้นตอนการตรวจสอบเวลาและแก้ไขข้อมูล
  });

  // @tc_id 69E-NFR-018 @req_code NFR-04
  test('69E-NFR-018: ตรวจสอบพฤติกรรมระบบที่เวลา 48:00:01 ชั่วโมง (หลังครบกำหนด 48 ชม.)', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารที่มีสถานะ Original Accept และต้องมีการจำลองเวลาเกิน 48 ชม.');
    await page.getByRole('link', { name: 'เอกสาร' }).click();
  });

  // @tc_id 69E-NFR-019 @req_code NFR-05
  test('69E-NFR-019: ตรวจสอบประสิทธิภาพการโหลดข้อมูลแบบ Lazy Load', async ({ page }) => {
    await page.getByRole('link', { name: 'รายการตู้สินค้า' }).click();
    await page.mouse.wheel(0, 5000);
    await expect(page.getByText('กำลังโหลดข้อมูล')).toBeVisible();
  });

  // @tc_id 69E-NFR-020 @req_code NFR-05, FR-CL-04
  test('69E-NFR-020: ตรวจสอบว่าระบบไม่โหลดข้อมูลทั้งหมดในครั้งเดียวเพื่อเพิ่มประสิทธิภาพ', async ({ page }) => {
    await page.getByRole('link', { name: 'Container List' }).click();
    const response = await page.waitForResponse(resp => resp.url().includes('/api/containers'));
    const data = await response.json();
    expect(data.length).toBeLessThanOrEqual(50);
  });

  // @tc_id 69E-NFR-021 @req_code NFR-05, FR-MM-03
  test('69E-NFR-021: ตรวจสอบการแสดงผลข้อมูลชุดถัดไปเมื่อมีการเลื่อนหน้าจอ', async ({ page }) => {
    await page.getByRole('link', { name: 'Container List' }).click();
    const initialCount = await page.getByRole('row').count();
    await page.mouse.wheel(0, 2000);
    await expect(async () => {
      const newCount = await page.getByRole('row').count();
      expect(newCount).toBeGreaterThan(initialCount);
    }).toPass();
  });

  // @tc_id 69E-NFR-022 @req_code NFR-05
  test('69E-NFR-022: ตรวจสอบว่าระบบไม่โหลดข้อมูลทั้งหมดในครั้งเดียวเพื่อเพิ่มประสิทธิภาพการทำงาน', async ({ page }) => {
    await page.getByRole('link', { name: 'Container List' }).click();
    // ตรวจสอบ Network Tab ผ่านการดักจับ API
    const response = await page.waitForResponse(resp => resp.url().includes('/api/containers'));
    expect(response.status()).toBe(200);
  });

  // @tc_id 69E-NFR-023 @req_code NFR-06
  test('69E-NFR-023: ตรวจสอบความถูกต้องของการ Import Excel (Partial Success)', async ({ page }) => {
    await page.getByRole('button', { name: 'Import Excel' }).click();
    await page.setInputFiles('input[type="file"]', 'invalid_data.xlsx');
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('พบข้อมูลผิดพลาดในบางแถว')).toBeVisible();
  });

  // @tc_id 69E-NFR-024 @req_code NFR-06
  test('69E-NFR-024: ตรวจสอบการป้องกันการส่งข้อมูลซ้ำ', async ({ page }) => {
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('ไม่สามารถทำรายการซ้ำได้')).toBeVisible();
  });
});
