import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Master Sea Cargo Manifest', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(BASE_URL);
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Outbound' }).click();
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
  });

  // @tc_id 69E-MMAN-057 @req_code FR-MM-11
  test('69E-MMAN-057: ทดสอบการส่งข้อมูล XML ไปยัง TCD และ MD ตามกฎ BR-13', async ({ page }) => {
    test.fixme(true, 'ต้องมีการเชื่อมต่อกับระบบ TCD/MD จริงในการตรวจสอบ Log');
    await page.getByRole('button', { name: 'Send Data' }).click();
    await expect(page.getByText('ระบบส่งข้อมูลไปยัง TCD เป็นหลัก ตามด้วย MD ตามลำดับที่กำหนดใน BR-13')).toBeVisible();
  });

  // @tc_id 69E-MMAN-058 @req_code FR-MM-11
  test('69E-MMAN-058: ทดสอบการบันทึกสถานะและผลตอบกลับราย Item ลง Timeline', async ({ page }) => {
    test.fixme(true, 'ต้องรอ Response จาก Ezybus จริง');
    await page.getByRole('button', { name: 'Send Data' }).click();
    await page.getByRole('button', { name: 'Timeline' }).click();
    await expect(page.getByText('Success')).toBeVisible();
  });

  // @tc_id 69E-MMAN-059 @req_code FR-MM-11
  test('69E-MMAN-059: ทดสอบการจัดการกรณี Payload Size เกินกำหนดหรือการเชื่อมต่อขัดข้อง', async ({ page }) => {
    test.fixme(true, 'ต้องจำลอง Network Timeout และ Payload ขนาดใหญ่');
    await page.getByRole('button', { name: 'Send Data' }).click();
    await expect(page.getByText('การเชื่อมต่อขัดข้อง')).toBeVisible();
  });

  // @tc_id 69E-MMAN-060 @req_code FR-MM-11
  test('69E-MMAN-060: ทดสอบการส่งข้อมูล XML ขนาดใหญ่ (Payload Size) เกินขีดจำกัดที่ระบบกำหนด', async ({ page }) => {
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Payload size exceeds limit')).toBeVisible();
  });

  // @tc_id 69E-MMAN-061 @req_code FR-MM-11
  test('69E-MMAN-061: ทดสอบการจัดการกรณีการเชื่อมต่อ Ezybus ขัดข้องระหว่างการส่งข้อมูล (Timeout/Retry Mechanism)', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองสถานการณ์ Ezybus ปิดการเชื่อมต่อ');
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Connection Timeout, please try again later')).toBeVisible();
  });

  // @tc_id 69E-MMAN-062 @req_code FR-MM-12
  test('69E-MMAN-062: ทดสอบการยกเลิกข้อมูล (CANMAN) ทั้งใบ', async ({ page }) => {
    await page.getByRole('button', { name: 'Cancel (CANMAN)' }).click();
    await page.getByPlaceholder('ระบุเหตุผลการยกเลิก').fill('Test Cancellation');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Ref Cancel')).toBeVisible();
  });

  // @tc_id 69E-MMAN-063 @req_code FR-MM-12
  test('69E-MMAN-063: ทดสอบการยกเลิกข้อมูล (CANMAN) รายรายการ', async ({ page }) => {
    await page.getByRole('link', { name: 'MGT' }).click();
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'Cancel (CANMAN)' }).click();
    await expect(page.getByText('Cancelled')).toBeVisible();
  });

  // @tc_id 69E-MMAN-064 @req_code FR-MM-12
  test('69E-MMAN-064: ทดสอบการสร้างเลข Ref Cancel และบันทึกสถานะลง Timeline', async ({ page }) => {
    await page.getByRole('button', { name: 'Cancel (CANMAN)' }).click();
    await expect(page.getByText('Ref Cancel')).toBeVisible();
    await page.getByRole('button', { name: 'Timeline' }).click();
    await expect(page.getByText('Cancelled')).toBeVisible();
  });
});
