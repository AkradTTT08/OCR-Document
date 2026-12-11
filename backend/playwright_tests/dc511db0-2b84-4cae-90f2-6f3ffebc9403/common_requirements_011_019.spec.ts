import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-011 @req_code FR-X-02
  test('69E-COMM-011: ตรวจสอบความสอดคล้องของ Flow การทำงานในแต่ละเมนู', async ({ page }) => {
    const menus = ['Vessel Schedule', 'SAOPER', 'CLIS', 'MMAN'];
    for (const menu of menus) {
      await page.getByRole('menuitem', { name: menu }).click();
      await page.getByRole('button', { name: 'Timeline' }).click();
      await expect(page.getByText('VS69-001')).toBeVisible();
      await page.getByRole('button', { name: 'Close' }).click();
    }
  });

  // @tc_id 69E-COMM-013 @req_code FR-X-02
  test('69E-COMM-013: ตรวจสอบการบันทึกข้อมูลในหน้าจอตาม Flow', async ({ page }) => {
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('Vessel Name').fill('TEST-SHIP');
    await page.getByLabel('ETA').fill('2026-12-01');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('TEST-SHIP')).toBeVisible();
  });

  // @tc_id 69E-COMM-014 @req_code FR-X-02
  test('69E-COMM-014: ตรวจสอบความสอดคล้องของสถานะเอกสาร (Status Transition) ระหว่างการทำงานในแต่ละโมดูล', async ({ page }) => {
    test.fixme(true, 'ต้องมีข้อมูล VSL-001 ในสถานะ Sent อยู่ในระบบก่อนเริ่มทดสอบ');
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    await expect(page.getByText('VSL-001')).toBeVisible();
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await expect(page.getByText('VSL-001')).toBeVisible();
  });

  // @tc_id 69E-COMM-015 @req_code FR-X-02
  test('69E-COMM-015: ตรวจสอบการทำงานของ Modal ยกเลิกเอกสาร (Cancel Modal) ในทุกโมดูล', async ({ page }) => {
    await page.getByText('CAN-999').click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await expect(page.getByText('Confirm Cancellation')).toBeVisible();
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Cancelled')).toBeVisible();
  });

  // @tc_id 69E-COMM-016 @req_code IF-01
  test('69E-COMM-016: ตรวจสอบการเปลี่ยน Mailbox เป็น HDVJ เมื่อส่งข้อมูล CLIS สำเร็จ', async ({ page }) => {
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByText('CLIS-999').click();
    await page.getByRole('button', { name: 'Send to Ezybus' }).click();
    await expect(page.getByText('HDVJ')).toBeVisible();
  });

  // @tc_id 69E-COMM-017 @req_code IF-01
  test('69E-COMM-017: ตรวจสอบว่า Mailbox ไม่เปลี่ยนหากการส่งข้อมูลล้มเหลว', async ({ page }) => {
    test.fixme(true, 'ต้องจำลองสถานการณ์ Connection Timeout จากระบบภายนอก');
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    await page.getByText('CLIS-999').click();
    await page.getByRole('button', { name: 'Send to Ezybus' }).click();
    await expect(page.getByText('HDVJ')).not.toBeVisible();
  });

  // @tc_id 69E-COMM-018 @req_code IF-01
  test('69E-COMM-018: ตรวจสอบการส่งข้อมูล XML ไปยัง Ezybus', async ({ page }) => {
    await page.getByText('VSED-001').click();
    await page.getByRole('button', { name: 'Send' }).click();
    await page.getByRole('tab', { name: 'Log' }).click();
    await expect(page.getByText('Success')).toBeVisible();
  });

  // @tc_id 69E-COMM-019 @req_code IF-01
  test('69E-COMM-019: ตรวจสอบการส่งข้อมูลไปยังปลายทาง TCD และ MD', async ({ page }) => {
    test.fixme(true, 'ต้องตรวจสอบ Log ปลายทางในระบบ Ezybus หรือ Database');
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('TCD')).toBeVisible();
    await expect(page.getByText('MD')).toBeVisible();
  });
});
