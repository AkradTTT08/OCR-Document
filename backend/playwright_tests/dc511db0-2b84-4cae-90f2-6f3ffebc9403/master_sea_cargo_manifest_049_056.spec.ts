import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Master Sea Cargo Manifest', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.goto(BASE_URL);
    await page.getByRole('menuitem', { name: 'E-manifest' }).click();
    await page.getByRole('menuitem', { name: 'Sea Manifest' }).click();
    await page.getByRole('menuitem', { name: 'Inbound' }).click();
    await page.getByRole('menuitem', { name: 'Master Sea Cargo Manifest' }).click();
  });

  // @tc_id 69E-MMAN-049 @req_code FR-MM-10
  test('69E-MMAN-049: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้าตาราง Master Sea Cargo Manifest', async ({ page }) => {
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('row').first().click();
    await page.getByRole('button', { name: 'XML' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toMatch(/xml_mman_refno\.xml/);
  });

  // @tc_id 69E-MMAN-050 @req_code FR-MM-10
  test('69E-MMAN-050: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้า MGT ของ Master Sea Cargo Manifest', async ({ page }) => {
    await page.getByRole('button', { name: 'Edit' }).first().click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'XML' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toMatch(/xml_mman_refno\.xml/);
  });

  // @tc_id 69E-MMAN-051 @req_code FR-MM-10
  test('69E-MMAN-051: ทดสอบความถูกต้องของโครงสร้างไฟล์ XML ตามมาตรฐาน FF', async ({ page }) => {
    test.fixme(true, 'ต้องใช้เครื่องมือตรวจสอบโครงสร้างไฟล์ XML เทียบกับเอกสาร FF ภายนอก');
    await page.getByRole('row').first().click();
    await page.getByRole('button', { name: 'Download XML' }).click();
  });

  // @tc_id 69E-MMAN-052 @req_code FR-MM-10
  test('69E-MMAN-052: ทดสอบการดาวน์โหลดไฟล์ XML ในกรณีที่ไม่มีข้อมูล', async ({ page }) => {
    // Assuming logic to select empty record
    await page.getByText('Empty Record').click();
    await page.getByRole('button', { name: 'Download XML' }).click();
    await expect(page.getByText('ไม่พบข้อมูลสำหรับดาวน์โหลด')).toBeVisible();
  });

  // @tc_id 69E-MMAN-053 @req_code FR-MM-10
  test('69E-MMAN-053: ทดสอบการดาวน์โหลด XML ในสถานะ Draft เพื่อตรวจสอบการแจ้งเตือน', async ({ page }) => {
    await page.getByRole('cell', { name: 'Draft' }).first().click();
    await page.getByRole('button', { name: 'Download XML' }).click();
    await expect(page.getByText('ไม่สามารถดาวน์โหลด XML ได้ เนื่องจากเอกสารยังอยู่ในสถานะ Draft')).toBeVisible();
  });

  // @tc_id 69E-MMAN-054 @req_code FR-MM-11
  test('69E-MMAN-054: ทดสอบการตรวจสอบความถูกต้องของข้อมูล (Validation) ตาม Mandatory Field', async ({ page }) => {
    await page.getByRole('button', { name: 'Edit' }).first().click();
    await page.getByRole('button', { name: 'Validate' }).click();
    await expect(page.getByText(/จำนวน Field ที่ไม่ผ่าน/)).toBeVisible();
    await expect(page.getByText(/วันที่เวลา/)).toBeVisible();
  });

  // @tc_id 69E-MMAN-055 @req_code FR-MM-11
  test('69E-MMAN-055: ทดสอบการส่งข้อมูล XML ขนาดใหญ่ (Payload Size) ไปยัง Ezybus', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลทดสอบขนาดใหญ่ที่เกิน Payload Limit');
    await page.getByRole('button', { name: 'Submit' }).click();
  });

  // @tc_id 69E-MMAN-056 @req_code FR-MM-11
  test('69E-MMAN-056: ทดสอบการจัดการกรณีการเชื่อมต่อ Ezybus ขัดข้อง (Timeout/Retry)', async ({ page }) => {
    test.fixme(true, 'ต้องจำลอง Network Failure หรือปิด Service Ezybus');
    await page.getByRole('button', { name: 'Submit' }).click();
    await expect(page.getByText('ความผิดพลาดในการเชื่อมต่อ')).toBeVisible();
  });
});
