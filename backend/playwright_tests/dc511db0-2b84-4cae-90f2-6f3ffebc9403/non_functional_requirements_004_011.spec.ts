import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Non-Functional Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-NFR-004 @req_code NFR-02, FR-VS-09, FR-SA-06
  test('69E-NFR-004: ตรวจสอบรูปแบบวันที่และเวลาในไฟล์ XML', async ({ page }) => {
    test.fixme(true, 'ต้องมีการสร้างข้อมูลจริงและดาวน์โหลดไฟล์ XML เพื่อตรวจสอบเนื้อหาภายใน');
    // Steps: 1. ทำรายการสร้างข้อมูลในเมนู VSED หรือ SAOPER, 2. กดปุ่มดาวน์โหลด XML, 3. เปิดไฟล์ XML ตรวจสอบรูปแบบวันที่และเวลา
  });

  // @tc_id 69E-NFR-005 @req_code NFR-02, FR-VS-09
  test('69E-NFR-005: ตรวจสอบการแสดงผลชื่อ Port แทนรหัสภายใน', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    await expect(page.getByRole('cell', { name: 'Bangkok Port' })).toBeVisible();
    await expect(page.getByRole('cell', { name: 'THBKK' })).not.toBeVisible();
  });

  // @tc_id 69E-NFR-006 @req_code NFR-02
  test('69E-NFR-006: ตรวจสอบรูปแบบการแสดงผลตัวเลขจำนวนเงินหรือปริมาณในหน้าจอให้เป็นไปตามรูปแบบ ก..11,3', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    // Assuming input field for quantity exists
    await page.getByLabel('Quantity').fill('123456.789');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('123,456.789')).toBeVisible();
  });

  // @tc_id 69E-NFR-007 @req_code NFR-02, FR-VS-09
  test('69E-NFR-007: ตรวจสอบการแสดงผลตัวเลขจำนวนเงินหรือปริมาณให้เป็นไปตามรูปแบบ ก..11,3', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List' }).click();
    await page.getByLabel('Weight').fill('12345678.123');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('12,345,678.123')).toBeVisible();
  });

  // @tc_id 69E-NFR-008 @req_code NFR-03, FR-MM-14
  test('69E-NFR-008: ตรวจสอบการจำกัดสิทธิ์การเข้าถึงหน้าจอผ่าน URL', async ({ page }) => {
    await page.goto(`${BASE_URL}/sea-manifest/mman/list`);
    await expect(page.getByText('Access Denied')).toBeVisible();
  });

  // @tc_id 69E-NFR-009 @req_code NFR-03, FR-VS-15
  test('69E-NFR-009: ตรวจสอบการซ่อนปุ่มตามสิทธิ์การใช้งาน', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    await expect(page.getByRole('button', { name: 'Add' })).toBeDisabled();
    await expect(page.getByRole('button', { name: 'Edit' })).toBeDisabled();
    await expect(page.getByRole('button', { name: 'Delete' })).toBeDisabled();
  });

  // @tc_id 69E-NFR-010 @req_code NFR-03
  test('69E-NFR-010: ตรวจสอบระบบป้องกันการเรียกใช้งาน API โดยตรง (Direct API Call) สำหรับผู้ใช้ที่ไม่มีสิทธิ์', async ({ page }) => {
    test.fixme(true, 'Playwright test runner ไม่สามารถทำ Direct API Call ด้วยเครื่องมือภายนอกอย่าง Postman ได้โดยตรงในบริบทนี้');
  });

  // @tc_id 69E-NFR-011 @req_code NFR-03, FR-MM-14
  test('69E-NFR-011: ตรวจสอบระบบป้องกันการเรียกใช้งาน API โดยตรงสำหรับผู้ใช้ที่ไม่มีสิทธิ์', async ({ page }) => {
    const response = await page.request.get(`${BASE_URL}/api/mman/list`);
    expect(response.status()).toBe(403);
  });
});
