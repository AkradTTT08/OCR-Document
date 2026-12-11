import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-081 @req_code FR-VS-13
  test('69E-VSED-081: ตรวจสอบการทำงานของ Modal ยืนยันก่อนส่งข้อมูล Closed Vessel', async ({ page }) => {
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'Closed Vessel' }).click();
    await expect(page.getByText('ยืนยันการส่งข้อมูล')).toBeVisible();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('ข้อมูลจะถูกส่งไปยังระบบ')).toBeVisible();
  });

  // @tc_id 69E-VSED-082 @req_code FR-VS-13
  test('69E-VSED-082: ตรวจสอบการอัปเดตสถานะในคอลัมน์ Closed Vessel', async ({ page }) => {
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'Closed Vessel' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByRole('cell', { name: 'Sent' }).or(page.getByRole('cell', { name: 'Error' })).or(page.getByRole('cell', { name: 'Accept' }))).toBeVisible();
  });

  // @tc_id 69E-VSED-083 @req_code FR-VS-13
  test('69E-VSED-083: ตรวจสอบการกดปุ่ม Closed Vessel พร้อมกันหลายรายการ (Bulk Action)', async ({ page }) => {
    await page.getByRole('checkbox').nth(0).check();
    await page.getByRole('checkbox').nth(1).check();
    await page.getByRole('button', { name: 'Closed Vessel' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('ระบบต้องประมวลผลการปิดลำเรือทุกรายการที่เลือกสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-VSED-084 @req_code FR-VS-13
  test('69E-VSED-084: ตรวจสอบการป้องกันการปิดลำเรือหากสถานะเรือเปลี่ยนไป', async ({ page }) => {
    test.fixme(true, 'ต้องมีการจำลองสถานะจากระบบภายนอก');
    await page.getByRole('button', { name: 'Closed Vessel' }).click();
    await expect(page.getByText('ไม่สามารถทำรายการได้เนื่องจากสถานะเรือเปลี่ยนไป')).toBeVisible();
  });

  // @tc_id 69E-VSED-085 @req_code FR-VS-13
  test('69E-VSED-085: ตรวจสอบการทำงานของระบบเมื่อสถานะเรือเปลี่ยนไปในระหว่างที่เปิด Modal Closed Vessel', async ({ page }) => {
    test.fixme(true, 'ต้องมีการจำลองสถานะจากระบบภายนอกในขณะที่ Modal เปิดอยู่');
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'Closed Vessel' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('สถานะเรือมีการเปลี่ยนแปลง ไม่สามารถดำเนินการปิดลำเรือได้')).toBeVisible();
  });

  // @tc_id 69E-VSED-086 @req_code FR-VS-14
  test('69E-VSED-086: ตรวจสอบการยกเลิกเอกสาร VSED สำหรับเรือปกติและเรือเปล่า', async ({ page }) => {
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'Cancel (CANMAN)' }).click();
    await page.getByPlaceholder('ระบุเหตุผลการยกเลิก').fill('Test Cancellation');
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('ระบบสามารถยกเลิกได้ทั้งเรือปกติและเรือเปล่าสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-VSED-087 @req_code FR-VS-14
  test('69E-VSED-087: ตรวจสอบการสร้างเลข Ref และ XML สำหรับการยกเลิก', async ({ page }) => {
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'Cancel (CANMAN)' }).click();
    await page.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(page.getByText('ระบบสร้างเลข Ref ของ Cancel และส่ง XML เข้า Ezybus อย่างถูกต้อง')).toBeVisible();
  });

  // @tc_id 69E-VSED-088 @req_code FR-VS-14
  test('69E-VSED-088: ตรวจสอบการเปลี่ยนสถานะเป็น Cancel หลังได้รับตอบกลับ', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองการได้รับ Response จาก Ezybus');
    await expect(page.getByRole('cell', { name: 'Cancel' })).toBeVisible();
  });
});
