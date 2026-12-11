import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Master Sea Cargo Manifest', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-MMAN-042 @req_code FR-MM-08
  test('69E-MMAN-042: ทดสอบการ Batch Update ข้อมูล B/L ขาออกในขั้นตอนที่ 3', async ({ page }) => {
    await page.getByText('Sea Manifest').click();
    await page.getByText('Outbound').click();
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    // Assuming navigation to step 3 and selection logic
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await page.getByPlaceholder('Consignee Name').fill('TTT Logistics Co., Ltd.');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('TTT Logistics Co., Ltd.')).toBeVisible();
  });

  // @tc_id 69E-MMAN-043 @req_code FR-MM-08
  test('69E-MMAN-043: ทดสอบ Negative Case: การ Batch Update โดยไม่เลือกรายการ', async ({ page }) => {
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'Batch Update' }).click();
    await expect(page.getByText('กรุณาเลือกรายการที่ต้องการปรับปรุงอย่างน้อย 1 รายการ')).toBeVisible();
  });

  // @tc_id 69E-MMAN-045 @req_code FR-MM-09
  test('69E-MMAN-045: ทดสอบการแสดง Modal Timeline จากตาราง MMAN และ B/L ราย Item', async ({ page }) => {
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByText('TCD').first().click();
    await expect(page.getByRole('dialog')).toBeVisible();
  });

  // @tc_id 69E-MMAN-049 @req_code FR-MM-10
  test('69E-MMAN-049: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้าตาราง Master Sea Cargo Manifest', async ({ page }) => {
    await page.getByText('E-manifest').click();
    await page.getByText('Sea Manifest').click();
    await page.getByText('Inbound').click();
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByText('MMAN-2023-001').click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'XML' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('xml_mman_refno.xml');
  });

  // @tc_id 69E-MMAN-050 @req_code FR-MM-10
  test('69E-MMAN-050: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้า MGT ของ Master Sea Cargo Manifest', async ({ page }) => {
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'Edit' }).click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'XML' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe('xml_mman_refno.xml');
  });

  // @tc_id 69E-MMAN-051 @req_code FR-MM-10
  test('69E-MMAN-051: ทดสอบความถูกต้องของโครงสร้างไฟล์ XML ตามมาตรฐาน FF', async ({ page }) => {
    test.fixme(true, 'ต้องใช้การตรวจสอบไฟล์ XML เทียบกับ Schema ภายนอก');
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByText('MMAN-2024-001').click();
    await page.getByRole('button', { name: 'Download XML' }).click();
  });

  // @tc_id 69E-MMAN-053 @req_code FR-MM-10
  test('69E-MMAN-053: ทดสอบการดาวน์โหลด XML ในสถานะ Draft เพื่อตรวจสอบการแจ้งเตือน', async ({ page }) => {
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByText('DRAFT-001').click();
    await page.getByRole('button', { name: 'Download XML' }).click();
    await expect(page.getByText('ไม่สามารถดาวน์โหลด XML ได้ เนื่องจากเอกสารยังอยู่ในสถานะ Draft')).toBeVisible();
  });

  // @tc_id 69E-MMAN-054 @req_code FR-MM-11
  test('69E-MMAN-054: ทดสอบการตรวจสอบความถูกต้องของข้อมูล (Validation) ตาม Mandatory Field', async ({ page }) => {
    await page.getByRole('link', { name: 'Master Sea Cargo Manifest' }).click();
    await page.getByRole('button', { name: 'Edit' }).first().click();
    await page.getByRole('button', { name: 'Validate' }).click();
    await expect(page.getByText(/จำนวน Field ที่ไม่ผ่าน/)).toBeVisible();
  });
});
