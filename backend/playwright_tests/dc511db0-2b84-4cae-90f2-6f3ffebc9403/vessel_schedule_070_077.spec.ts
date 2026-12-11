import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-070 @req_code FR-VS-11
  test('69E-VSED-070: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้าตาราง', async ({ page }) => {
    await page.getByText('VSED-2026-004').click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'ดาวน์โหลด XML' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('xml_vsed_ref.xml');
  });

  // @tc_id 69E-VSED-071 @req_code FR-VS-11
  test('69E-VSED-071: ทดสอบการดาวน์โหลด XML สำหรับข้อมูลขาเข้าและขาออก', async ({ page }) => {
    // Test Inbound
    await page.getByRole('tab', { name: 'Inbound' }).click();
    await page.getByText('IN-001').click();
    let download = await page.waitForEvent('download');
    await page.getByRole('button', { name: 'ดาวน์โหลด XML' }).click();
    await download;

    // Test Outbound
    await page.getByRole('tab', { name: 'Outbound' }).click();
    await page.getByText('OUT-001').click();
    download = await page.waitForEvent('download');
    await page.getByRole('button', { name: 'ดาวน์โหลด XML' }).click();
    await download;
  });

  // @tc_id 69E-VSED-072 @req_code FR-VS-11
  test('69E-VSED-072: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้า MGT', async ({ page }) => {
    await page.getByRole('link', { name: 'Vessel Schedule MGT' }).click();
    await page.getByText('VSL-2023-002').click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Download XML' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('xml_vsed_ref.xml');
  });

  // @tc_id 69E-VSED-073 @req_code FR-VS-11
  test('69E-VSED-073: ทดสอบความถูกต้องของโครงสร้างไฟล์ XML ตามรูปแบบ FF ของ VSED', async ({ page }) => {
    test.fixme(true, 'ต้องใช้การอ่านไฟล์และเปรียบเทียบโครงสร้างกับเอกสาร FF ซึ่งไม่สามารถทำได้ในเบราว์เซอร์โดยตรง');
    await page.getByText('VSL-2023-003').click();
    await page.getByRole('button', { name: 'ดาวน์โหลด XML' }).click();
  });

  // @tc_id 69E-VSED-074 @req_code FR-VS-11
  test('69E-VSED-074: ตรวจสอบการป้องกันการดาวน์โหลด XML สำหรับรายการที่ยังไม่สมบูรณ์', async ({ page }) => {
    await page.getByRole('button', { name: 'สร้างรายการใหม่' }).click();
    await page.getByRole('button', { name: 'ดาวน์โหลด XML' }).click();
    await expect(page.getByText('ไม่สามารถดาวน์โหลด XML ได้ เนื่องจากข้อมูลเรือไม่ครบถ้วน')).toBeVisible();
  });

  // @tc_id 69E-VSED-075 @req_code FR-VS-12
  test('69E-VSED-075: ทดสอบการส่งข้อมูล VSED ไปยังหน่วยงานที่เกี่ยวข้อง', async ({ page }) => {
    await page.getByText('VSED-2026-005').click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await expect(page.getByText('ส่งข้อมูลสำเร็จ')).toBeVisible();
  });

  // @tc_id 69E-VSED-076 @req_code FR-VS-12
  test('69E-VSED-076: ทดสอบการบันทึกรายการส่งข้อมูลลงใน Timeline', async ({ page }) => {
    await page.getByText('VSED-2026-005').click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
    await page.getByText('สถานะ: ส่งแล้ว').click();
    await expect(page.getByText('TCD')).toBeVisible();
    await expect(page.getByText('MD')).toBeVisible();
    await expect(page.getByText('Port')).toBeVisible();
  });

  // @tc_id 69E-VSED-077 @req_code FR-VS-12
  test('69E-VSED-077: ทดสอบการส่งข้อมูล XML เข้าสู่ระบบ Ezybus', async ({ page }) => {
    test.fixme(true, 'ต้องตรวจสอบ Log ในระบบหลังบ้าน Ezybus ซึ่งอยู่นอกเหนือขอบเขตของหน้า UI');
    await page.getByText('VSL-2023-004').click();
    await page.getByRole('button', { name: 'ส่งข้อมูล' }).click();
  });
});
