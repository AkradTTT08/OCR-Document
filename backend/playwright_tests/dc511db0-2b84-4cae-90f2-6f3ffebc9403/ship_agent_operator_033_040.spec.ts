import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Ship Agent Operator', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(BASE_URL);
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
  });

  // @tc_id 69E-SAOP-033 @req_code FR-SA-06
  test('69E-SAOP-033: ทดสอบการบันทึกจำนวนที่ไม่ผ่านและวันที่เวลาที่ตรวจ', async ({ page }) => {
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง' }).click();
    await expect(page.getByText(/จำนวนรายการที่ไม่ผ่าน/)).toBeVisible();
    await expect(page.getByText(/วันที่เวลาที่ตรวจ/)).toBeVisible();
  });

  // @tc_id 69E-SAOP-034 @req_code FR-SA-06
  test('69E-SAOP-034: ทดสอบการสร้างไฟล์ xml_saoper_ref.xml', async ({ page }) => {
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'XML' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('xml_saoper_ref.xml');
  });

  // @tc_id 69E-SAOP-035 @req_code FR-SA-06
  test('69E-SAOP-035: ทดสอบการตรวจสอบความถูกต้องตาม Mandatory ใน FF เมื่อมีฟิลด์บังคับว่างเปล่า', async ({ page }) => {
    // Note: Assuming UI allows clearing fields to trigger validation
    await page.getByRole('textbox').first().clear(); 
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง' }).click();
    await expect(page.getByText('ข้อมูลไม่ครบถ้วนตามเงื่อนไข Mandatory')).toBeVisible();
  });

  // @tc_id 69E-SAOP-036 @req_code FR-SA-07
  test('69E-SAOP-036: ทดสอบการเปิด Modal Timeline จากสถานะ TCD, MD หรือ Port', async ({ page }) => {
    await page.getByText('TCD').first().click();
    await expect(page.getByRole('dialog')).toBeVisible();
  });

  // @tc_id 69E-SAOP-037 @req_code FR-SA-07
  test('69E-SAOP-037: ทดสอบการเรียงลำดับรายการล่าสุดบน Modal Timeline', async ({ page }) => {
    await page.getByText('TCD').first().click();
    const timelineItems = page.locator('.timeline-item'); // Assuming standard class structure
    await expect(timelineItems.first()).toContainText('Latest Status');
  });

  // @tc_id 69E-SAOP-038 @req_code FR-SA-07
  test('69E-SAOP-038: ทดสอบการแสดงผล Modal Timeline ให้เป็นไปตามรูปแบบมาตรฐานเดียวกับใบขน', async ({ page }) => {
    await page.getByText('TCD').first().click();
    await expect(page.getByText('Header')).toBeVisible();
    await expect(page.getByText('Status')).toBeVisible();
    await expect(page.getByText('Timestamp')).toBeVisible();
    await expect(page.getByText('User')).toBeVisible();
  });

  // @tc_id 69E-SAOP-039 @req_code FR-SA-07
  test('69E-SAOP-039: ทดสอบการแสดงผล Modal Timeline เมื่อไม่มีประวัติสถานะ', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเรือที่เพิ่งสร้างใหม่ในระบบ');
    await page.getByText('TCD').first().click();
    await expect(page.getByText('ไม่พบประวัติสถานะ')).toBeVisible();
  });

  // @tc_id 69E-SAOP-040 @req_code FR-SA-07
  test('69E-SAOP-040: ทดสอบการแสดงผล Modal Timeline เมื่อคลิกสถานะในโหมด Read-only', async ({ page }) => {
    await page.getByText('Closed').first().click();
    await page.getByText('TCD').first().click();
    await expect(page.getByRole('dialog')).toBeVisible();
  });
});
