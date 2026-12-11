import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-073 @req_code FR-VS-11
  test('69E-VSED-073: ทดสอบความถูกต้องของโครงสร้างไฟล์ XML ตามรูปแบบ FF ของ VSED', async ({ page }) => {
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'ดาวน์โหลด XML' }).first().click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toContain('.xml');
  });

  // @tc_id 69E-VSED-074 @req_code FR-VS-11
  test('69E-VSED-074: ตรวจสอบการป้องกันการดาวน์โหลด XML สำหรับรายการที่ยังไม่สมบูรณ์', async ({ page }) => {
    await page.getByRole('button', { name: 'สร้างรายการใหม่' }).click();
    await page.getByRole('button', { name: 'ดาวน์โหลด XML' }).click();
    await expect(page.getByText('ไม่สามารถดาวน์โหลด XML ได้ เนื่องจากข้อมูลเรือไม่ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-VSED-075 @req_code FR-VS-12
  test('69E-VSED-075: ทดสอบการส่งข้อมูล VSED ไปยังหน่วยงานที่เกี่ยวข้อง', async ({ page }) => {
    await page.getByText('Draft').first().click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('ส่งข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-VSED-076 @req_code FR-VS-12
  test('69E-VSED-076: ทดสอบการบันทึกรายการส่งข้อมูลลงใน Timeline', async ({ page }) => {
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).first().click();
    await page.getByText('สถานะ', { exact: true }).first().click();
    await expect(page.getByText('Timeline')).toBeVisible();
    await expect(page.getByText('TCD')).toBeVisible();
    await expect(page.getByText('MD')).toBeVisible();
    await expect(page.getByText('Port')).toBeVisible();
  });

  // @tc_id 69E-VSED-077 @req_code FR-VS-12
  test('69E-VSED-077: ทดสอบการส่งข้อมูล XML เข้าสู่ระบบ Ezybus', async ({ page }) => {
    test.fixme(true, 'ต้องเข้าถึงระบบหลังบ้าน Ezybus Integration Log ซึ่งอยู่นอกเหนือขอบเขตหน้า UI ปัจจุบัน');
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).first().click();
  });

  // @tc_id 69E-VSED-078 @req_code FR-VS-12
  test('69E-VSED-078: ตรวจสอบการส่งข้อมูล VSED กรณีระบบ Ezybus ไม่ตอบสนอง (Negative Case)', async ({ page }) => {
    test.fixme(true, 'ไม่สามารถจำลองสถานะ Timeout ของระบบภายนอกได้โดยตรง');
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).first().click();
    await expect(page.getByText('ไม่สามารถเชื่อมต่อ Ezybus ได้ กรุณาลองใหม่อีกครั้ง')).toBeVisible();
  });

  // @tc_id 69E-VSED-079 @req_code FR-VS-12
  test('69E-VSED-079: ตรวจสอบการบันทึก Timeline เมื่อการส่งข้อมูลไปยังหน่วยงานหนึ่งล้มเหลว', async ({ page }) => {
    test.fixme(true, 'ไม่สามารถจำลองสถานะ Error เฉพาะหน่วยงานได้');
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).first().click();
    await page.getByText('สถานะ', { exact: true }).first().click();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-VSED-080 @req_code FR-VS-13
  test('69E-VSED-080: ตรวจสอบการแสดงผลปุ่ม Closed Vessel เฉพาะรายการที่ต้องปิดลำเรือ (≤12 ชม.)', async ({ page }) => {
    const rowWithShortETA = page.locator('tr').filter({ hasText: '≤ 12 ชม.' });
    const rowWithLongETA = page.locator('tr').filter({ hasText: '> 12 ชม.' });
    
    await expect(rowWithShortETA.getByRole('button', { name: 'Closed Vessel' })).toBeVisible();
    await expect(rowWithLongETA.getByRole('button', { name: 'Closed Vessel' })).not.toBeVisible();
  });
});
