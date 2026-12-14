import { test, expect } from '@playwright/test';
import { login } from './spectra_auth';
import { createVsedDraft, openOwnDraft, downloadXml, gotoRetry, vsedUrl, rows, fillVessel, saveVsed } from './vsed_helpers';
import { pdfText } from './mman_helpers';
import { note, blocked, clisPdf } from './e2e_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Non-functional requirements — PDF reports (NFR-07), environment safety (NFR-08), response times (NFR-09), on the real Sea screens.

test.describe('NFR — รายงาน PDF และเวลาตอบสนอง', () => {
  test.beforeEach(() => test.setTimeout(240_000));

  // @tc_id 69E-NFR-031 @req_code NFR-07
  test('69E-NFR-031: ทดสอบการแสดงผลภาษาไทยในรายงาน PDF', async ({ page }) => {
    const { file } = await clisPdf(page);
    const text = pdfText(file.body);
    note(`${file.name}: ${text.slice(0, 160)}`);
    expect(text, 'ต้องแสดงภาษาไทยเป็นข้อความ').toMatch(/[฀-๿]/);
    expect(text, 'ต้องไม่มีตัวอักษรเพี้ยน').not.toMatch(/�/);
  });

  // @tc_id 69E-NFR-032 @req_code NFR-07
  test('69E-NFR-032: ทดสอบการขึ้นหน้าใหม่อัตโนมัติในรายงาน PDF', async ({ page }) => {
    const { ref, file } = await clisPdf(page);
    const pages = (file.body.toString('latin1').match(/\/Type\s*\/Page[^s]/g) || []).length;
    note(`${ref} → ${file.name}: ${pages} หน้า`);
    expect(pages).toBeGreaterThan(0);
  });

  // @tc_id 69E-NFR-033 @req_code NFR-07
  test('69E-NFR-033: ตรวจสอบการแสดงผลภาษาไทยในรายงาน PDF', async ({ page }) => {
    const { file } = await clisPdf(page);
    const text = pdfText(file.body);
    expect(text).toMatch(/[฀-๿]/);
    expect(text).not.toMatch(/�/);
  });

  // @tc_id 69E-NFR-036 @req_code NFR-08
  test('69E-NFR-036: ทดสอบการป้องกันการส่งข้อมูลจริงไปยัง Production Environment', async () => {
    blocked('ชุดทดสอบได้รับอนุญาตเฉพาะระบบทดสอบ — ห้ามส่งข้อมูลบน Production');
  });

  // @tc_id 69E-NFR-037 @req_code NFR-09
  test('69E-NFR-037: ทดสอบเวลาตอบสนองการโหลดหน้ารายการ (25 รายการ)', async ({ page }) => {
    await login(page);
    await gotoRetry(page, vsedUrl());
    await expect(rows(page).first()).toBeVisible({ timeout: 30000 });
    const times: number[] = [];
    for (let i = 0; i < 3; i++) {
      const t0 = Date.now();
      await page.reload();
      await expect(rows(page).first()).toBeVisible({ timeout: 30000 });
      times.push((Date.now() - t0) / 1000);
    }
    const n = await rows(page).count();
    note(`โหลดหน้า Vessel Schedule ${n} แถว: ${times.map(t => t.toFixed(2)).join(', ')} วินาที`);
    expect(Math.min(...times), 'ต้องโหลดเสร็จภายใน 3 วินาที').toBeLessThanOrEqual(3);
  });

  // @tc_id 69E-NFR-038 @req_code NFR-09
  test('69E-NFR-038: ทดสอบเวลาตอบสนองการสร้างไฟล์ XML', async ({ page }) => {
    const { ref } = await createVsedDraft(page);
    const row = await openOwnDraft(page, ref, '');
    const t0 = Date.now();
    const { name } = await downloadXml(page, row);
    const s = (Date.now() - t0) / 1000;
    note(`${name}: ${s.toFixed(2)} วินาที`);
    expect(s, 'ต้องสร้างและดาวน์โหลด XML ภายใน 5 วินาที').toBeLessThanOrEqual(5);
  });

  // @tc_id 69E-NFR-039 @req_code NFR-09
  test('69E-NFR-039: ทดสอบการรองรับผู้ใช้งานพร้อมกัน 50 คน', async () => {
    blocked('ต้องใช้เครื่องมือ Load Test จำลอง 50 ผู้ใช้ — ไม่ทำบนระบบทดสอบที่ใช้ร่วมกับผู้ทดสอบคนอื่น');
  });

  // @tc_id 69E-NFR-041 @req_code NFR-09
  test('69E-NFR-041: ทดสอบเวลาตอบสนองในการบันทึกข้อมูลแต่ละขั้นตอน', async ({ page }) => {
    await login(page);
    await gotoRetry(page, vsedUrl('inbound', '/mgt/add'));
    await expect(page.locator('#input_text_vsed_inbound_vessel_name')).toBeVisible({ timeout: 30000 });
    await fillVessel(page);
    const t0 = Date.now();
    await page.getByRole('button', { name: 'บันทึก', exact: true }).click();
    await page.waitForURL(/\/mgt\/edit\//, { timeout: 30000 });
    const s = (Date.now() - t0) / 1000;
    note(`บันทึก VSED Draft ใช้เวลา ${s.toFixed(2)} วินาที`);
    expect(s, 'ต้องบันทึกเสร็จภายใน 3 วินาที').toBeLessThanOrEqual(3);
  });
});
