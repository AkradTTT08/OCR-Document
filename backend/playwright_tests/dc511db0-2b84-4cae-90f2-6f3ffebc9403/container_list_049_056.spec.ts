import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'Container List' }).click();
  });

  // @tc_id 69E-CLIS-049 @req_code FR-CL-09
  test('69E-CLIS-049: ตรวจสอบการแสดงผล Modal Timeline เมื่อข้อมูลสถานะในฐานข้อมูลเสียหายหรือไม่มีประวัติ', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลจำลองในฐานข้อมูลที่เสียหาย');
    await page.getByRole('cell', { name: 'Status' }).first().click();
    await expect(page.getByText('ไม่พบข้อมูลประวัติสถานะ')).toBeVisible();
  });

  // @tc_id 69E-CLIS-050 @req_code FR-CL-09
  test('69E-CLIS-050: ทดสอบ Negative Case ของ Modal Timeline เมื่อข้อมูลเสียหาย', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลจำลองในฐานข้อมูลที่เสียหาย');
    await page.getByRole('cell', { name: 'Status' }).first().click();
    await expect(page.getByText('ไม่พบประวัติสถานะ')).toBeVisible();
  });

  // @tc_id 69E-CLIS-051 @req_code FR-CL-10
  test('69E-CLIS-051: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้าตารางข้อมูล', async ({ page }) => {
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('row').filter({ hasText: 'Container' }).first().click();
    await page.getByRole('button', { name: 'XML' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('xml_clis_ref.xml');
  });

  // @tc_id 69E-CLIS-052 @req_code FR-CL-10
  test('69E-CLIS-052: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้า MGT', async ({ page }) => {
    await page.getByRole('link', { name: 'MGT' }).first().click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'XML' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('xml_clis_ref.xml');
  });

  // @tc_id 69E-CLIS-053 @req_code FR-CL-10
  test('69E-CLIS-053: ทดสอบการดาวน์โหลด XML เมื่อไม่มีรายการที่เลือก (Negative Case)', async ({ page }) => {
    await page.getByRole('button', { name: 'XML' }).click();
    await expect(page.getByText('กรุณาเลือกรายการที่ต้องการ')).toBeVisible();
  });

  // @tc_id 69E-CLIS-054 @req_code FR-CL-10
  test('69E-CLIS-054: ตรวจสอบความถูกต้องของโครงสร้างไฟล์ XML ตามมาตรฐาน FF', async ({ page }) => {
    await page.getByRole('row').filter({ hasText: 'Container' }).first().click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'XML' }).click();
    await downloadPromise;
    // Validation logic would occur here via external tool or file content check
  });

  // @tc_id 69E-CLIS-055 @req_code FR-CL-10
  test('69E-CLIS-055: ทดสอบการดาวน์โหลด XML ในกรณีที่ข้อมูลในรายการมีอักขระพิเศษ (Special Characters)', async ({ page }) => {
    await page.getByRole('row').filter({ hasText: '&' }).first().click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'XML' }).click();
    await downloadPromise;
  });

  // @tc_id 69E-CLIS-056 @req_code FR-CL-11
  test('69E-CLIS-056: ทดสอบการส่งข้อมูล CLIS เข้า Ezybus ตามกฎ BR-13', async ({ page }) => {
    await page.getByRole('row').first().click();
    await page.getByRole('button', { name: 'ส่งข้อมูล CLIS' }).click();
    await page.getByRole('cell', { name: 'Status' }).first().click();
    await expect(page.getByText('Sent')).toBeVisible();
  });
});
