import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-073 @req_code FR-RM-12, FR-SA-06
  test('69E-COMM-073: ตรวจสอบการบังคับกรอก Container Operator Name ใน SAOPER (OI-08)', async ({ page }) => {
    // 1. เข้าสู่เมนู SAOPER ขั้นตอนที่ 2
    await page.getByRole('menuitem', { name: 'SAOPER' }).click();
    await page.getByRole('tab', { name: 'ขั้นตอนที่ 2' }).click();

    // 2. เพิ่มรายการ Container Operator โดยเว้นว่างช่องชื่อไว้
    await page.getByRole('button', { name: 'เพิ่มรายการ' }).click();
    await page.getByLabel('Container Operator Name').fill('');

    // 3. กดปุ่มบันทึกหรือถัดไป
    await page.getByRole('button', { name: 'บันทึก' }).click();

    // 4. ตรวจสอบการแจ้งเตือนของระบบ
    await expect(page.getByText('กรุณาระบุ Container Operator Name', { exact: true })).toBeVisible();
  });

  // @tc_id 69E-COMM-074 @req_code FR-RM-12, FR-CL-04, FR-CL-06
  test('69E-COMM-074: ตรวจสอบ Template Import CLIS และค่า Default ของรหัสท่า (OI-10)', async ({ page }) => {
    test.fixme(true, 'การดาวน์โหลดไฟล์และการตรวจสอบเนื้อหาไฟล์ Excel ต้องใช้การจัดการไฟล์ในระบบไฟล์ซึ่งอยู่นอกเหนือขอบเขตของเบราว์เซอร์');
    
    // 1. ดาวน์โหลด Template สำหรับ Import CLIS
    await page.getByRole('menuitem', { name: 'CLIS' }).click();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'ดาวน์โหลด Template' }).click();
    const download = await downloadPromise;

    // 2. ตรวจสอบรูปแบบไฟล์และค่า Default ในช่อง Port
    // 3. ทำการ Import ไฟล์ที่มีรหัสท่าที่ถูกต้อง
    await page.getByRole('button', { name: 'Import' }).click();
    await page.setInputFiles('input[type="file"]', 'CLIS_Import_Template.xlsx');
    await page.getByRole('button', { name: 'ตกลง' }).click();
  });
});
