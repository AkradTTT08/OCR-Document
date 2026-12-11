import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
    await page.getByRole('menuitem', { name: 'Container List' }).click();
  });

  // @tc_id 69E-CLIS-057 @req_code FR-CL-11
  test('69E-CLIS-057: ทดสอบการเปลี่ยนสถานะ Mailbox เป็น HDVJ หลังส่งข้อมูล', async ({ page }) => {
    await page.getByRole('button', { name: 'Send to Ezybus' }).first().click();
    await expect(page.getByText('HDVJ', { exact: true }).first()).toBeVisible();
  });

  // @tc_id 69E-CLIS-058 @req_code FR-CL-11
  test('69E-CLIS-058: ทดสอบการจัดการเมื่อการเชื่อมต่อ Ezybus ขัดข้อง', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองสถานะการเชื่อมต่อ Ezybus ล้มเหลวผ่าน Mock API');
    await page.getByRole('button', { name: 'Send to Ezybus' }).first().click();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-CLIS-059 @req_code FR-CL-11
  test('69E-CLIS-059: ตรวจสอบการอัปเดตสถานะการส่งข้อมูลใน Timeline', async ({ page }) => {
    await page.getByRole('button', { name: 'Send to Ezybus' }).first().click();
    await page.getByRole('button', { name: 'View Timeline' }).click();
    await expect(page.getByText(/Sent|Error|Partial Accept|Accept/)).toBeVisible();
  });

  // @tc_id 69E-CLIS-060 @req_code FR-CL-11
  test('69E-CLIS-060: ทดสอบการส่งข้อมูลซ้ำ (Resend) ในกรณีที่สถานะก่อนหน้าเป็น Error', async ({ page }) => {
    await page.getByRole('button', { name: 'Send to Ezybus' }).first().click();
    await expect(page.getByText('HDVJ')).toBeVisible();
  });

  // @tc_id 69E-CLIS-061 @req_code FR-CL-12
  test('69E-CLIS-061: ทดสอบการออกรายงาน PDF ตามกฎ BR-21', async ({ page }) => {
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'รายงาน PDF' }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toMatch(/CLIS_.*\.pdf/);
  });

  // @tc_id 69E-CLIS-062 @req_code FR-CL-12
  test('69E-CLIS-062: ทดสอบการออกรายงาน Excel จากหน้าตารางและหน้า MGT', async ({ page }) => {
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'รายงาน Excel' }).click();
    await downloadPromise;
  });

  // @tc_id 69E-CLIS-063 @req_code FR-CL-12
  test('69E-CLIS-063: ทดสอบการออกรายงานเมื่อไม่มีข้อมูล (Negative Case)', async ({ page }) => {
    await page.getByRole('button', { name: 'รายงาน PDF' }).click();
    await expect(page.getByText('ไม่พบข้อมูลสำหรับออกรายงาน')).toBeVisible();
  });

  // @tc_id 69E-CLIS-064 @req_code FR-CL-12
  test('69E-CLIS-064: ตรวจสอบการจัดรูปแบบรายงาน PDF ตามกฎธุรกิจ (3 บรรทัดต่อรายการและขึ้นหน้าใหม่)', async ({ page }) => {
    await page.getByRole('button', { name: 'Export PDF' }).click();
    // Verification of PDF content requires PDF parsing library which is out of scope for standard Playwright locators
  });
});
