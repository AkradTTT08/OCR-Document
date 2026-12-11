import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Non-Functional Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-NFR-009 @req_code NFR-03, FR-VS-15
  test('69E-NFR-009: ตรวจสอบการซ่อนปุ่มตามสิทธิ์การใช้งาน', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    await expect(page.getByRole('button', { name: 'Add' })).toBeHidden();
    await expect(page.getByRole('button', { name: 'Edit' })).toBeHidden();
    await expect(page.getByRole('button', { name: 'Delete' })).toBeHidden();
  });

  // @tc_id 69E-NFR-010 @req_code NFR-03
  test('69E-NFR-010: ตรวจสอบระบบป้องกันการเรียกใช้งาน API โดยตรง (Direct API Call) สำหรับผู้ใช้ที่ไม่มีสิทธิ์', async ({ request }) => {
    const response = await request.get(`${BASE_URL}/api/mman/data`);
    expect(response.status()).toBeGreaterThanOrEqual(401);
    expect(response.status()).toBeLessThanOrEqual(403);
  });

  // @tc_id 69E-NFR-011 @req_code NFR-03, FR-MM-14
  test('69E-NFR-011: ตรวจสอบระบบป้องกันการเรียกใช้งาน API โดยตรงสำหรับผู้ใช้ที่ไม่มีสิทธิ์', async ({ request }) => {
    const response = await request.get(`${BASE_URL}/api/mman/list`);
    expect(response.status()).toBeGreaterThanOrEqual(401);
    expect(response.status()).toBeLessThanOrEqual(403);
  });

  // @tc_id 69E-NFR-012 @req_code NFR-04
  test('69E-NFR-012: ตรวจสอบการบันทึก Audit Log เมื่อแก้ไขข้อมูลเกินกรอบเวลา 48 ชั่วโมง', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารที่มีสถานะเกิน 48 ชั่วโมงในระบบ');
    await page.getByRole('menuitem', { name: 'ETA/ATA' }).click();
    // Logic to edit and verify log
  });

  // @tc_id 69E-NFR-013 @req_code NFR-04
  test('69E-NFR-013: ตรวจสอบการแสดงผล Timeline และ Create By', async ({ page }) => {
    await page.getByRole('link', { name: 'Document Details' }).click();
    await expect(page.getByText('Create By')).toBeVisible();
    await expect(page.locator('.timeline-item').first()).toBeVisible();
  });

  // @tc_id 69E-NFR-014 @req_code NFR-04
  test('69E-NFR-014: ตรวจสอบพฤติกรรมระบบที่เวลา 47:59:59 ชั่วโมง (Boundary Value)', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารที่มีเวลาคงเหลือ 47:59:59 ชั่วโมง');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('การแก้ไขนอกกรอบเวลา')).toBeHidden();
  });

  // @tc_id 69E-NFR-015 @req_code NFR-04
  test('69E-NFR-015: ตรวจสอบพฤติกรรมระบบที่เวลา 48:00:01 ชั่วโมง (Boundary Value)', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารที่มีเวลาเกิน 48:00:01 ชั่วโมง');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('การแก้ไขนอกกรอบเวลา')).toBeVisible();
  });

  // @tc_id 69E-NFR-016 @req_code NFR-04
  test('69E-NFR-016: ตรวจสอบพฤติกรรมระบบเมื่อแก้ไขข้อมูลที่เวลา 48:00:00 ชั่วโมงพอดี', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารที่มีเวลาเกิน 48:00:00 ชั่วโมงพอดี');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('การแก้ไขนอกกรอบเวลา')).toBeVisible();
  });
});
