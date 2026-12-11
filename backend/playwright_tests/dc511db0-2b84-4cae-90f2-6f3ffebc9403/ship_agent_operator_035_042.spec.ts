import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Ship Agent Operator', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Ship Agent Operator' }).click();
  });

  // @tc_id 69E-SAOP-035 @req_code FR-SA-06
  test('69E-SAOP-035: ทดสอบการตรวจสอบความถูกต้องตาม Mandatory ใน FF เมื่อมีฟิลด์บังคับว่างเปล่า', async ({ page }) => {
    await page.getByLabel('Vessel Name').fill('');
    await page.getByLabel('IMO Number').fill('');
    await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง' }).click();
    await expect(page.getByText('ข้อมูลไม่ครบถ้วนตามเงื่อนไข Mandatory')).toBeVisible();
  });

  // @tc_id 69E-SAOP-036 @req_code FR-SA-07
  test('69E-SAOP-036: ทดสอบการเปิด Modal Timeline จากสถานะ TCD, MD หรือ Port', async ({ page }) => {
    await page.getByRole('cell', { name: 'SA-2023-001' }).click();
    await page.getByText('TCD', { exact: true }).click();
    await expect(page.getByRole('dialog')).toBeVisible();
  });

  // @tc_id 69E-SAOP-037 @req_code FR-SA-07
  test('69E-SAOP-037: ทดสอบการเรียงลำดับรายการล่าสุดบน Modal Timeline', async ({ page }) => {
    await page.getByRole('cell', { name: 'SA-2023-001' }).click();
    await page.getByText('TCD', { exact: true }).click();
    const timelineItems = page.locator('.timeline-item'); // Assuming standard class structure for timeline
    await expect(timelineItems.first()).toContainText('Latest Status');
  });

  // @tc_id 69E-SAOP-038 @req_code FR-SA-07
  test('69E-SAOP-038: ทดสอบการแสดงผล Modal Timeline ให้เป็นไปตามรูปแบบมาตรฐานเดียวกับใบขน', async ({ page }) => {
    await page.getByRole('cell', { name: 'SA-20231110-001' }).click();
    await page.getByText('TCD', { exact: true }).click();
    const modal = page.getByRole('dialog');
    await expect(modal).toContainText('Header');
    await expect(modal).toContainText('Status');
    await expect(modal).toContainText('Timestamp');
    await expect(modal).toContainText('User');
  });

  // @tc_id 69E-SAOP-039 @req_code FR-SA-07
  test('69E-SAOP-039: ทดสอบการแสดงผล Modal Timeline เมื่อไม่มีประวัติสถานะ', async ({ page }) => {
    await page.getByRole('cell', { name: 'New/Draft' }).first().click();
    await page.getByText('TCD').first().click();
    await expect(page.getByText('ไม่พบประวัติสถานะ')).toBeVisible();
  });

  // @tc_id 69E-SAOP-040 @req_code FR-SA-07
  test('69E-SAOP-040: ทดสอบการแสดงผล Modal Timeline เมื่อคลิกสถานะในโหมด Read-only', async ({ page }) => {
    await page.getByRole('cell', { name: 'Closed' }).first().click();
    await page.getByText('TCD').first().click();
    await expect(page.getByRole('dialog')).toBeVisible();
  });

  // @tc_id 69E-SAOP-041 @req_code FR-SA-08
  test('69E-SAOP-041: ทดสอบการส่งข้อมูล SAOPER ไปยัง Ezybus', async ({ page }) => {
    test.fixme(true, 'ต้องมีการเชื่อมต่อกับระบบ Ezybus ภายนอก');
    await page.getByRole('row', { name: 'SA-2023-002' }).getByRole('checkbox').check();
    await page.getByRole('button', { name: 'Send to Ezybus' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-SAOP-042 @req_code FR-SA-08
  test('69E-SAOP-042: ทดสอบการอัปเดตสถานะเมื่อได้รับผลตอบกลับจาก Ezybus', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองการตอบกลับจาก Ezybus');
    await expect(page.getByText('Accept')).toBeVisible();
  });
});
