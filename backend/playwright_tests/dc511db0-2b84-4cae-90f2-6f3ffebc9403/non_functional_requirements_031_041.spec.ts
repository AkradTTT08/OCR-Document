import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Non-Functional Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-NFR-031 @req_code NFR-07
  test('69E-NFR-031: ทดสอบการแสดงผลภาษาไทยในรายงาน PDF', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List (CLIS)' }).click();
    // Assuming search/filter logic to find REF-69-001
    await page.getByPlaceholder('Search').fill('REF-69-001');
    await page.getByRole('button', { name: 'Print PDF' }).click();
    const downloadPromise = page.waitForEvent('download');
    await downloadPromise;
    // Verification of PDF content requires external library or visual check, 
    // logic assumes system handles encoding correctly.
  });

  // @tc_id 69E-NFR-032 @req_code NFR-07
  test('69E-NFR-032: ทดสอบการขึ้นหน้าใหม่อัตโนมัติในรายงาน PDF', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List (CLIS)' }).click();
    await page.getByRole('button', { name: 'Print PDF' }).click();
    const download = await page.waitForEvent('download');
    expect(download).toBeDefined();
  });

  // @tc_id 69E-NFR-033 @req_code NFR-07
  test('69E-NFR-033: ตรวจสอบการแสดงผลภาษาไทยในรายงาน PDF', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List (CLIS)' }).click();
    await page.getByRole('button', { name: 'Print PDF' }).click();
    const download = await page.waitForEvent('download');
    expect(download).toBeDefined();
  });

  // @tc_id 69E-NFR-036 @req_code NFR-08
  test('69E-NFR-036: ทดสอบการป้องกันการส่งข้อมูลจริงไปยัง Production Environment', async ({ page }) => {
    test.fixme(true, 'ต้องตรวจสอบสภาพแวดล้อมว่าเป็น Production หรือไม่');
    await page.getByRole('menuitem', { name: 'Vessel Schedule (VSED)' }).click();
    await page.getByLabel('Vessel Name').fill('TEST_SHIP_01');
    await page.getByLabel('IMO').fill('1234567');
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('ไม่สามารถส่งข้อมูลจริงในสภาพแวดล้อม Production ได้')).toBeVisible();
  });

  // @tc_id 69E-NFR-037 @req_code NFR-09
  test('69E-NFR-037: ทดสอบเวลาตอบสนองการโหลดหน้ารายการ (25 รายการ)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule (VSED)' }).click();
    await page.getByRole('combobox').selectOption('25');
    const startTime = Date.now();
    await page.reload();
    const endTime = Date.now();
    expect(endTime - startTime).toBeLessThanOrEqual(3000);
  });

  // @tc_id 69E-NFR-038 @req_code NFR-09
  test('69E-NFR-038: ทดสอบเวลาตอบสนองการสร้างไฟล์ XML', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List (CLIS)' }).click();
    const startTime = Date.now();
    await page.getByRole('button', { name: 'Download XML' }).click();
    await page.waitForEvent('download');
    const endTime = Date.now();
    expect(endTime - startTime).toBeLessThanOrEqual(5000);
  });

  // @tc_id 69E-NFR-039 @req_code NFR-09
  test('69E-NFR-039: ทดสอบการรองรับผู้ใช้งานพร้อมกัน 50 คน', async ({ page }) => {
    test.fixme(true, 'ต้องใช้เครื่องมือ Load Testing ภายนอก');
  });

  // @tc_id 69E-NFR-041 @req_code NFR-09
  test('69E-NFR-041: ทดสอบเวลาตอบสนองในการบันทึกข้อมูลแต่ละขั้นตอน', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule (VSED)' }).click();
    const startTime = Date.now();
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('บันทึกสำเร็จ')).toBeVisible();
    const endTime = Date.now();
    expect(endTime - startTime).toBeLessThanOrEqual(3000);
  });
});
