import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Non-Functional Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-NFR-012 @req_code NFR-04
  test('69E-NFR-012: ตรวจสอบการบันทึก Audit Log เมื่อแก้ไขข้อมูลเกินกรอบเวลา 48 ชั่วโมง', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารที่มีสถานะเกิน 48 ชั่วโมงจริงในระบบ');
    await page.getByRole('link', { name: 'Document List' }).click();
    await page.getByText('SEA-2026-001').click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('แจ้งเตือนการแก้ไขนอกกรอบเวลา')).toBeVisible();
  });

  // @tc_id 69E-NFR-013 @req_code NFR-04
  test('69E-NFR-013: ตรวจสอบการแสดงผล Timeline และ Create By', async ({ page }) => {
    await page.getByRole('link', { name: 'Document List' }).click();
    await page.getByText('SEA-2026-002').click();
    await expect(page.getByText('Create By')).toBeVisible();
    await expect(page.getByText('Timeline')).toBeVisible();
  });

  // @tc_id 69E-NFR-014 @req_code NFR-04
  test('69E-NFR-014: ตรวจสอบพฤติกรรมระบบที่เวลา 47:59:59 ชั่วโมง (Boundary Value)', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารที่มีเวลาคงเหลือ 47:59:59 จริง');
    await page.getByRole('link', { name: 'Document List' }).click();
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('แจ้งเตือนการแก้ไขนอกกรอบเวลา')).not.toBeVisible();
  });

  // @tc_id 69E-NFR-015 @req_code NFR-04
  test('69E-NFR-015: ตรวจสอบพฤติกรรมระบบที่เวลา 48:00:01 ชั่วโมง (Boundary Value)', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารที่มีเวลาเกิน 48:00:01 จริง');
    await page.getByRole('link', { name: 'Document List' }).click();
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('แจ้งเตือนการแก้ไขนอกกรอบเวลา')).toBeVisible();
  });

  // @tc_id 69E-NFR-016 @req_code NFR-04
  test('69E-NFR-016: ตรวจสอบพฤติกรรมระบบเมื่อแก้ไขข้อมูลที่เวลา 48:00:00 ชั่วโมงพอดี', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารที่มีเวลา 48:00:00 พอดี');
    await page.getByRole('link', { name: 'Document List' }).click();
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('แจ้งเตือนการแก้ไขนอกกรอบเวลา')).toBeVisible();
  });

  // @tc_id 69E-NFR-020 @req_code NFR-05, FR-CL-04
  test('69E-NFR-020: ตรวจสอบว่าระบบไม่โหลดข้อมูลทั้งหมดในครั้งเดียวเพื่อเพิ่มประสิทธิภาพ', async ({ page }) => {
    const responsePromise = page.waitForResponse(resp => resp.url().includes('/api/containers'));
    await page.getByRole('link', { name: 'Container List' }).click();
    const response = await responsePromise;
    const data = await response.json();
    expect(data.length).toBeLessThanOrEqual(50);
  });

  // @tc_id 69E-NFR-021 @req_code NFR-05, FR-MM-03
  test('69E-NFR-021: ตรวจสอบการแสดงผลข้อมูลชุดถัดไปเมื่อมีการเลื่อนหน้าจอ', async ({ page }) => {
    await page.getByRole('link', { name: 'Container List' }).click();
    const initialCount = await page.locator('.container-row').count();
    await page.mouse.wheel(0, 5000);
    await expect(async () => {
      const newCount = await page.locator('.container-row').count();
      expect(newCount).toBeGreaterThan(initialCount);
    }).toPass();
  });

  // @tc_id 69E-NFR-022 @req_code NFR-05
  test('69E-NFR-022: ตรวจสอบว่าระบบไม่โหลดข้อมูลทั้งหมดในครั้งเดียวเพื่อเพิ่มประสิทธิภาพการทำงาน', async ({ page }) => {
    await page.getByRole('link', { name: 'Container List' }).click();
    const requests: string[] = [];
    page.on('request', req => { if (req.url().includes('limit=')) requests.push(req.url()); });
    await page.mouse.wheel(0, 2000);
    await expect(requests.length).toBeGreaterThan(1);
  });
});
