import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Container List', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-CLIS-065 @req_code FR-CL-12
  test('69E-CLIS-065: ตรวจสอบการจัดกลุ่มรายงาน PDF ในกรณีที่มี Delivery Group ซ้ำกันหลายรายการ', async ({ page }) => {
    test.fixme(true, 'การตรวจสอบเนื้อหาภายในไฟล์ PDF ที่ดาวน์โหลดต้องใช้ library เสริมในการอ่านไฟล์ ซึ่งอยู่นอกเหนือขอบเขตของ Playwright core');

    // 1. เข้าสู่ระบบและไปที่เมนู Container List
    await page.getByRole('menuitem', { name: 'Container List' }).click();

    // 2. เลือกรายการที่มีหลาย Container ภายใต้ Delivery Group เดียวกัน
    // สมมติการเลือกรายการผ่าน checkbox ในตาราง
    await page.getByRole('row').filter({ hasText: 'Delivery Group' }).first().getByRole('checkbox').check();

    // 3. คลิกปุ่มรายงาน PDF
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'รายงาน PDF' }).click();
    const download = await downloadPromise;

    // 4. ตรวจสอบไฟล์ PDF ที่ดาวน์โหลดว่ามีการจัดกลุ่มตาม POD/POL และ Delivery Group อย่างถูกต้อง
    // การตรวจสอบเนื้อหา PDF จะถูกจัดการในส่วน fixme ด้านบน
    expect(download.suggestedFilename()).toContain('.pdf');
  });
});
