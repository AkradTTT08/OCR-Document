import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Non-Functional Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-NFR-001 @req_code NFR-01
  test('69E-NFR-001: ตรวจสอบการแสดงผลตารางข้อมูลแบบ Lazy Load', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule (VSED)' }).click();
    const table = page.getByRole('table');
    const initialRowCount = await table.locator('tbody tr').count();
    await page.mouse.wheel(0, 5000);
    await expect(async () => {
      const newRowCount = await table.locator('tbody tr').count();
      expect(newRowCount).toBeGreaterThan(initialRowCount);
    }).toPass();
  });

  // @tc_id 69E-NFR-002 @req_code NFR-01
  test('69E-NFR-002: ตรวจสอบความถูกต้องของชื่อ Label บนหัวตาราง', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule (VSED)' }).click();
    const headers = ['VESSEL INFORMATION', 'POD/POL', 'ETA/ATA', 'ETD/ATD', 'Cont.'];
    for (const header of headers) {
      await expect(page.getByRole('columnheader', { name: header, exact: true })).toBeVisible();
    }
  });

  // @tc_id 69E-NFR-003 @req_code NFR-01
  test('69E-NFR-003: ตรวจสอบการแสดงผล Label หัวตารางในหน้าจอ Master Sea Cargo Manifest (MMAN) ให้ตรงตามมาตรฐาน', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest (MMAN)' }).click();
    const headers = ['VESSEL INFORMATION', 'POD/POL', 'ETA/ATA', 'ETD/ATD', 'Cont.'];
    for (const header of headers) {
      await expect(page.getByRole('columnheader', { name: header, exact: true })).toBeVisible();
    }
  });

  // @tc_id 69E-NFR-004 @req_code NFR-02, FR-VS-09, FR-SA-06
  test.fixme(true, 'ต้องการการเข้าถึงไฟล์ระบบดาวน์โหลดภายนอกและตรวจสอบเนื้อหาไฟล์ XML')
  test('69E-NFR-004: ตรวจสอบรูปแบบวันที่และเวลาในไฟล์ XML', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule (VSED)' }).click();
    await page.getByRole('button', { name: 'ดาวน์โหลด XML' }).click();
  });

  // @tc_id 69E-NFR-005 @req_code NFR-02, FR-VS-09
  test('69E-NFR-005: ตรวจสอบการแสดงผลชื่อ Port แทนรหัสภายใน', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule (VSED)' }).click();
    const portCell = page.getByRole('cell').filter({ hasText: 'Bangkok Port' }).first();
    await expect(portCell).toBeVisible();
    await expect(page.getByText('THBKK')).toHaveCount(0);
  });

  // @tc_id 69E-NFR-006 @req_code NFR-02
  test('69E-NFR-006: ตรวจสอบรูปแบบการแสดงผลตัวเลขจำนวนเงินหรือปริมาณในหน้าจอให้เป็นไปตามรูปแบบ ก..11,3', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule (VSED)' }).click();
    await expect(page.getByText('123,456.789')).toBeVisible();
  });

  // @tc_id 69E-NFR-007 @req_code NFR-02, FR-VS-09
  test('69E-NFR-007: ตรวจสอบการแสดงผลตัวเลขจำนวนเงินหรือปริมาณให้เป็นไปตามรูปแบบ ก..11,3', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List (CLIS)' }).click();
    await expect(page.getByText('12,345,678.123')).toBeVisible();
  });

  // @tc_id 69E-NFR-008 @req_code NFR-03, FR-MM-14
  test('69E-NFR-008: ตรวจสอบการจำกัดสิทธิ์การเข้าถึงหน้าจอผ่าน URL', async ({ page }) => {
    await page.goto(`${BASE_URL}/mman`);
    await expect(page).not.toHaveURL(/.*mman/);
  });
});
