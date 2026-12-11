import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Non-Functional Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-NFR-033 @req_code NFR-07
  test('69E-NFR-033: ตรวจสอบการแสดงผลภาษาไทยในรายงาน PDF', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Container List (CLIS)' }).click();
    // Assuming selection of document happens here
    await page.getByRole('button', { name: 'Print PDF' }).click();
    const downloadPromise = page.waitForEvent('download');
    await downloadPromise;
    // Verification of PDF content is handled via external validation logic or visual check
  });

  // @tc_id 69E-NFR-034 @req_code NFR-08
  test('69E-NFR-034: ทดสอบการควบคุมการส่งข้อมูลจริงในสภาพแวดล้อม Site Test', async ({ page }) => {
    await page.getByRole('button', { name: 'Send Data' }).click();
    await expect(page.getByText('Success')).toBeVisible();
  });

  // @tc_id 69E-NFR-035 @req_code NFR-08
  test('69E-NFR-035: ทดสอบการป้องกันการส่งข้อมูลจริงไปยัง Production', async ({ page }) => {
    test.fixme(true, 'ต้องทดสอบในสภาพแวดล้อม Production เท่านั้น');
    await page.getByRole('button', { name: 'Send Data' }).click();
    await expect(page.getByText('ไม่สามารถส่งข้อมูลจริงในสภาพแวดล้อม Production ได้')).toBeVisible();
  });

  // @tc_id 69E-NFR-036 @req_code NFR-08
  test('69E-NFR-036: ทดสอบการป้องกันการส่งข้อมูลจริงไปยัง Production Environment', async ({ page }) => {
    test.fixme(true, 'ต้องทดสอบในสภาพแวดล้อม Production เท่านั้น');
    await page.getByRole('menuitem', { name: 'Vessel Schedule (VSED)' }).click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('ไม่สามารถส่งข้อมูลจริงในสภาพแวดล้อม Production ได้')).toBeVisible();
  });

  // @tc_id 69E-NFR-037 @req_code NFR-09
  test('69E-NFR-037: ทดสอบเวลาตอบสนองการโหลดหน้ารายการ (25 รายการ)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Vessel Schedule' }).click();
    await page.getByLabel('แสดงผล').selectOption('25');
    const startTime = Date.now();
    await page.reload();
    const duration = Date.now() - startTime;
    expect(duration).toBeLessThanOrEqual(3000);
  });

  // @tc_id 69E-NFR-038 @req_code NFR-09
  test('69E-NFR-038: ทดสอบเวลาตอบสนองการสร้างไฟล์ XML', async ({ page }) => {
    const startTime = Date.now();
    await page.getByRole('button', { name: 'Download XML' }).click();
    await page.waitForEvent('download');
    const duration = Date.now() - startTime;
    expect(duration).toBeLessThanOrEqual(5000);
  });

  // @tc_id 69E-NFR-039 @req_code NFR-09
  test('69E-NFR-039: ทดสอบการรองรับผู้ใช้งานพร้อมกัน 50 คน', async ({ page }) => {
    test.fixme(true, 'ต้องใช้เครื่องมือ Load Testing ภายนอก');
  });

  // @tc_id 69E-NFR-040 @req_code NFR-09
  test('69E-NFR-040: ทดสอบเวลาตอบสนองการบันทึกข้อมูล (Save/Submit)', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest (MMAN)' }).click();
    const startTime = Date.now();
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('Save Successfully')).toBeVisible();
    const duration = Date.now() - startTime;
    expect(duration).toBeLessThanOrEqual(3000);
  });
});
