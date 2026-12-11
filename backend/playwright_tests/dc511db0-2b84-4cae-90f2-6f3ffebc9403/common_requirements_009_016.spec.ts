import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Login Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await openApp(page);
  });

  // @tc_id 69E-COMM-009 @req_code FR-X-01
  test('69E-COMM-009: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลหน้า MGT ผิดรูปแบบ', async ({ page }) => {
    await page.getByPlaceholder('Email').fill('invalid-email-format@');
    await page.getByPlaceholder('Password').fill('');
    await page.getByRole('button', { name: 'Login' }).click();
    await expect(page.getByText('Invalid Format')).toBeVisible();
  });

  // @tc_id 69E-COMM-010 @req_code FR-X-01
  test('69E-COMM-010: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลในหน้า MGT ด้วยรูปแบบที่ไม่ถูกต้องหรือค่าเกินขอบเขต', async ({ page }) => {
    await login(page);
    await page.getByRole('link', { name: 'MGT' }).click();
    await page.getByRole('textbox', { name: 'Date' }).fill('99/99/9999');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByText('Value out of range')).toBeVisible();
  });
});

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-011 @req_code FR-X-02
  test('69E-COMM-011: ตรวจสอบความสอดคล้องของ Flow การทำงานในแต่ละเมนู', async ({ page }) => {
    const menus = ['Vessel Schedule', 'SAOPER', 'CLIS', 'MMAN'];
    for (const menu of menus) {
      await page.getByRole('link', { name: menu }).click();
      await page.getByRole('button', { name: 'Timeline' }).click();
      await expect(page.getByRole('dialog')).toBeVisible();
    }
  });

  // @tc_id 69E-COMM-012 @req_code FR-X-02
  test('69E-COMM-012: ตรวจสอบการแสดงผล Layout ของเมนูหลัก', async ({ page }) => {
    const menus = ['Vessel Schedule', 'SAOPER', 'CLIS', 'MMAN'];
    for (const menu of menus) {
      await page.getByRole('link', { name: menu }).click();
      await expect(page.getByRole('main')).toBeVisible();
    }
  });

  // @tc_id 69E-COMM-013 @req_code FR-X-02
  test('69E-COMM-013: ตรวจสอบการบันทึกข้อมูลในหน้าจอตาม Flow', async ({ page }) => {
    await page.getByRole('link', { name: 'Add' }).click();
    await page.getByRole('textbox', { name: 'Data' }).fill('Test Data');
    await page.getByRole('button', { name: 'Save' }).click();
    await expect(page.getByRole('table')).toContainText('Test Data');
  });

  // @tc_id 69E-COMM-014 @req_code FR-X-02
  test('69E-COMM-014: ตรวจสอบความสอดคล้องของสถานะเอกสาร (Status Transition) ระหว่างการทำงานในแต่ละโมดูล', async ({ page }) => {
    test.fixme(true, 'ต้องใช้ข้อมูลเอกสารที่สร้างขึ้นจริงในระบบ');
    await page.getByRole('link', { name: 'VSED' }).click();
    // Flow steps...
  });

  // @tc_id 69E-COMM-015 @req_code FR-X-02
  test('69E-COMM-015: ตรวจสอบการทำงานของ Modal ยกเลิกเอกสาร (Cancel Modal) ในทุกโมดูล', async ({ page }) => {
    await page.getByRole('link', { name: 'MGT' }).click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await expect(page.getByRole('dialog')).toContainText('Confirm');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Cancelled')).toBeVisible();
  });

  // @tc_id 69E-COMM-016 @req_code IF-01
  test('69E-COMM-016: ตรวจสอบการเปลี่ยน Mailbox เป็น HDVJ เมื่อส่งข้อมูล CLIS สำเร็จ', async ({ page }) => {
    test.fixme(true, 'ต้องมีการเชื่อมต่อกับระบบ Ezybus ภายนอก');
    await page.getByRole('link', { name: 'CLIS' }).click();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('HDVJ')).toBeVisible();
  });
});
