import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Vessel Schedule', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(BASE_URL);
    await page.getByRole('menuitem', { name: 'e-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
  });

  // @tc_id 69E-VSED-065 @req_code FR-VS-10
  test('69E-VSED-065: ทดสอบการแสดง Modal Timeline เมื่อคลิกสถานะ TCD/MD/Port', async ({ page }) => {
    await page.getByText('TCD', { exact: true }).first().click();
    await expect(page.getByText('Timeline', { exact: true })).toBeVisible();
    await expect(page.getByText('ประวัติสถานะ')).toBeVisible();
  });

  // @tc_id 69E-VSED-066 @req_code FR-VS-10
  test('69E-VSED-066: ทดสอบการเรียงลำดับสถานะใน Modal Timeline', async ({ page }) => {
    await page.getByText('TCD', { exact: true }).first().click();
    const timelineItems = page.locator('.timeline-item'); // Assuming standard class structure
    await expect(timelineItems.first()).toContainText('Latest Status');
  });

  // @tc_id 69E-VSED-067 @req_code FR-VS-10
  test('69E-VSED-067: ทดสอบการแสดงสถานะ Draft สีแดงใน Modal Timeline', async ({ page }) => {
    await page.getByText('Draft', { exact: true }).first().click();
    const draftStatus = page.getByText('Draft', { exact: true });
    await expect(draftStatus).toHaveCSS('color', 'rgb(255, 0, 0)');
  });

  // @tc_id 69E-VSED-068 @req_code FR-VS-10
  test('69E-VSED-068: ทดสอบการแสดงผล Modal Timeline ให้มีรูปแบบตรงกับใบขน (Declaration)', async ({ page }) => {
    await page.getByText('TCD', { exact: true }).first().click();
    await expect(page.getByRole('heading', { name: 'Header' })).toBeVisible();
    await expect(page.getByText('Status List')).toBeVisible();
    await expect(page.getByText('Timestamp')).toBeVisible();
  });

  // @tc_id 69E-VSED-069 @req_code FR-VS-10
  test('69E-VSED-069: ตรวจสอบการแสดง Modal Timeline สำหรับรายการใหม่ (New Draft)', async ({ page }) => {
    test.fixme(true, 'ต้องมีการสร้างข้อมูลใหม่ผ่าน UI ก่อนจึงจะตรวจสอบได้');
    await page.getByRole('button', { name: 'New' }).click();
    await page.getByText('Draft').click();
    await expect(page.getByText('Draft')).toHaveCount(1);
  });

  // @tc_id 69E-VSED-070 @req_code FR-VS-11
  test('69E-VSED-070: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้าตาราง', async ({ page }) => {
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Download XML' }).first().click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('xml_vsed_ref.xml');
  });

  // @tc_id 69E-VSED-071 @req_code FR-VS-11
  test('69E-VSED-071: ทดสอบการดาวน์โหลด XML สำหรับข้อมูลขาเข้าและขาออก', async ({ page }) => {
    // Inbound
    await page.getByRole('button', { name: 'Download XML' }).first().click();
    // Outbound
    await page.getByRole('tab', { name: 'Outbound' }).click();
    await page.getByRole('button', { name: 'Download XML' }).first().click();
  });

  // @tc_id 69E-VSED-072 @req_code FR-VS-11
  test('69E-VSED-072: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้า MGT', async ({ page }) => {
    await page.getByRole('link', { name: 'Vessel Schedule MGT' }).click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Download XML' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('xml_vsed_ref.xml');
  });
});
