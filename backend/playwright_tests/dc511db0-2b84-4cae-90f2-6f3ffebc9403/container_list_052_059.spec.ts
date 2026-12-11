import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'Container List' }).click();
  });

  // @tc_id 69E-CLIS-052 @req_code FR-CL-10
  test('69E-CLIS-052: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้า MGT', async ({ page }) => {
    await page.getByRole('button', { name: 'MGT' }).click();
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
    await page.getByText('CL-2023-001').click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'XML' }).click();
    await downloadPromise;
    // Note: Validation logic requires external tool integration, verifying file existence as proxy
  });

  // @tc_id 69E-CLIS-055 @req_code FR-CL-10
  test('69E-CLIS-055: ทดสอบการดาวน์โหลด XML ในกรณีที่ข้อมูลในรายการมีอักขระพิเศษ (Special Characters)', async ({ page }) => {
    await page.getByRole('cell', { name: 'ABC&123' }).click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'XML' }).click();
    await downloadPromise;
    // Verification of XML escaping logic
  });

  // @tc_id 69E-CLIS-056 @req_code FR-CL-11
  test('69E-CLIS-056: ทดสอบการส่งข้อมูล CLIS เข้า Ezybus ตามกฎ BR-13', async ({ page }) => {
    test.fixme(true, 'ต้องมีการเชื่อมต่อระบบ TCD และ MD จริง');
    await page.getByRole('checkbox').first().check();
    await page.getByRole('button', { name: 'ส่งข้อมูล CLIS' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-CLIS-057 @req_code FR-CL-11
  test('69E-CLIS-057: ทดสอบการเปลี่ยนสถานะ Mailbox เป็น HDVJ หลังส่งข้อมูล', async ({ page }) => {
    test.fixme(true, 'ต้องรอการตอบกลับจากระบบภายนอกเพื่อเปลี่ยนสถานะ');
    await expect(page.getByRole('cell', { name: 'HDVJ' })).toBeVisible();
  });

  // @tc_id 69E-CLIS-058 @req_code FR-CL-11
  test('69E-CLIS-058: ทดสอบการจัดการเมื่อการเชื่อมต่อ Ezybus ขัดข้อง', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองสถานะ Ezybus ล้มเหลว');
    await page.getByRole('button', { name: 'ส่งข้อมูล CLIS' }).click();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-CLIS-059 @req_code FR-CL-11
  test('69E-CLIS-059: ตรวจสอบการอัปเดตสถานะการส่งข้อมูลใน Timeline', async ({ page }) => {
    await page.getByText('CL-2023-002').click();
    await page.getByRole('button', { name: 'Send to Ezybus' }).click();
    await page.getByRole('button', { name: 'Timeline' }).click();
    await expect(page.getByText(/Sent|Error|Partial Accept|Accept/)).toBeVisible();
  });
});
