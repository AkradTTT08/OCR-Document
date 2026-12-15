import { test, expect, Page } from '@playwright/test';
import { sendData, skipIfHubDown } from './mman_helpers';
import {
  createVsedDraft, downloadXml, xmlProblems, openVsed, rows, vsedUrl, gotoRetry, openOwnDraft, openRowTimeline, settle, login, search, stamp,
} from './vsed_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Vessel Schedule — XML (FR-VS-11) and sending (FR-VS-12)

async function sendOwnDraft(page: Page) {
  test.setTimeout(420_000);
  const d = await createVsedDraft(page);
  const row = await openOwnDraft(page, d.ref, '');
  const r = await sendData(page, row, 240_000);
  test.info().annotations.push({ type: 'evidence', description: `ส่ง ${d.ref}: ${r.ok ? 'สำเร็จ' : r.error} → ${r.recipients.join(', ')}` });
  return { ...d, r };
}

test.describe('Vessel Schedule — XML และการส่งข้อมูล', () => {
  // @tc_id 69E-VSED-070 @req_code FR-VS-11
  test('69E-VSED-070: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้าตาราง', async ({ page }) => {
    const { ref } = await createVsedDraft(page);
    const row = await openOwnDraft(page, ref, '');
    const { name, xml } = await downloadXml(page, row);
    expect(name).toBe(`xml_vsed_${ref}.xml`);
    expect(await xmlProblems(page, xml), 'ไฟล์ต้องเป็น XML ที่ถูกต้อง').toBe('');
  });

  // @tc_id 69E-VSED-071 @req_code FR-VS-11
  test('69E-VSED-071: ทดสอบการดาวน์โหลด XML สำหรับข้อมูลขาเข้าและขาออก', async ({ page }) => {
    for (const dir of ['inbound', 'outbound'] as const) {
      await openVsed(page, dir);
      const row = rows(page).first();
      const { name, xml } = await downloadXml(page, row);
      expect(name, `${dir}: ชื่อไฟล์`).toMatch(/^xml_vsed_[A-Z0-9-]+\.xml$/);
      expect(await xmlProblems(page, xml), `${dir}: ต้องเป็น XML ที่ถูกต้อง`).toBe('');
      await gotoRetry(page, vsedUrl(dir === 'inbound' ? 'outbound' : 'inbound'));
    }
  });

  // @tc_id 69E-VSED-072 @req_code FR-VS-11
  test('69E-VSED-072: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้า MGT', async ({ page }) => {
    const { ref } = await createVsedDraft(page);
    const { name, xml } = await downloadXml(page, 'page');
    expect(name).toBe(`xml_vsed_${ref}.xml`);
    expect(await xmlProblems(page, xml)).toBe('');
  });

  // @tc_id 69E-VSED-073 @req_code FR-VS-11
  test('69E-VSED-073: ทดสอบความถูกต้องของโครงสร้างไฟล์ XML ตามรูปแบบ FF ของ VSED', async ({ page }) => {
    // unique per run: the system rightly refuses a second vessel with the same Call sign / name / ETA date
    const s = stamp();
    const name = `SPECTRA QA XML ${s}`, callsign = `SQX${s}`;
    const d = await createVsedDraft(page, { name, callsign });
    const { xml } = await downloadXml(page, 'page');
    expect(await xmlProblems(page, xml)).toBe('');
    // the values saved on the screen are in the file
    for (const v of [name, callsign, d.voyage, 'THLCH', 'SGSIN', 'THBKK', 'LCBA0', d.ref]) {
      expect(xml, `XML ต้องมีค่า ${v}`).toContain(v);
    }
    // header first, then the vessel/voyage data
    const order = ['DocumentControl', 'Vessel', 'Voyage'].map(t => xml.search(new RegExp(`<[^/>]*${t}`, 'i')));
    test.info().annotations.push({ type: 'evidence', description: xml.slice(0, 600) });
    expect(order.every(i => i >= 0), `XML ต้องมีส่วน DocumentControl / Vessel / Voyage (${order.join(',')})`).toBe(true);
  });

  // @tc_id 69E-VSED-074 @req_code FR-VS-11
  test('69E-VSED-074: ตรวจสอบการป้องกันการดาวน์โหลด XML สำหรับรายการที่ยังไม่สมบูรณ์', async ({ page }) => {
    await login(page);
    await gotoRetry(page, vsedUrl('inbound', '/mgt/add'));
    await expect(page.locator('#input_text_vsed_inbound_vessel_name')).toBeVisible({ timeout: 30000 });
    const xmlBtn = page.getByRole('button', { name: 'XML', exact: true });
    if (await xmlBtn.isDisabled()) {
      // the screen prevents the download by disabling the button until the vessel is saved
      test.info().annotations.push({ type: 'evidence', description: 'ปุ่ม XML ถูกปิด (disabled) ขณะข้อมูลเรือยังไม่ครบ/ยังไม่บันทึก — ดาวน์โหลดไม่ได้' });
      return;
    }
    const dl = page.waitForEvent('download', { timeout: 8000 }).catch(() => null);
    await xmlBtn.click();
    const file = await dl;
    await settle(page, 800);
    const msg = await page.locator('.ant-message, .ant-notification, .alert-overlay:visible').allInnerTexts();
    expect(file, `ข้อมูลเรือยังไม่ครบแต่ดาวน์โหลด XML ได้ (${file?.suggestedFilename()})`).toBeNull();
    expect(msg.join(' '), 'ต้องแจ้งว่าดาวน์โหลด XML ไม่ได้เพราะข้อมูลไม่ครบ').toMatch(/ไม่สามารถดาวน์โหลด|ไม่ครบ|บันทึก/);
  });

  // @tc_id 69E-VSED-075 @req_code FR-VS-12
  test('69E-VSED-075: ทดสอบการส่งข้อมูล VSED ไปยังหน่วยงานที่เกี่ยวข้อง', async ({ page }) => {
    const { r } = await sendOwnDraft(page);
    expect(r.recipients, 'ต้องส่งไปกรมศุลฯ (CUSTOMS)').toContain('CUSTOMS');
    expect(r.recipients, 'ต้องส่งไปกรมเจ้าท่า (MD)').toContain('MD');
    expect(r.recipients.some(x => /^THPAT/.test(x)), 'ต้องส่งไปการท่าเรือของ Berth ที่เลือก').toBe(true);
    skipIfHubDown(r);
    expect(r.ok, r.error).toBe(true);
  });

  // @tc_id 69E-VSED-076 @req_code FR-VS-12
  test('69E-VSED-076: ทดสอบการบันทึกรายการส่งข้อมูลลงใน Timeline', async ({ page }) => {
    const { ref, voyage, r } = await sendOwnDraft(page);
    await gotoRetry(page, vsedUrl());
    await search(page, voyage);
    // the list shows the RCN (not the DF- draft number): our voyage number is unique
    const target = rows(page).filter({ hasText: voyage }).first();
    await expect(target, `ไม่พบ ${ref} (Voyage ${voyage}) หลังส่ง`).toBeVisible({ timeout: 30000 });
    const logged: string[] = [];
    for (const i of [0, 1, 2]) {
      const dlg = await openRowTimeline(page, target, i);
      logged.push((await dlg.innerText()).replace(/\s+/g, ' '));
      await page.keyboard.press('Escape');
      await page.waitForTimeout(400);
    }
    for (const [i, who] of ['TCD', 'MD', 'Port'].entries()) {
      expect(logged[i], `Timeline ${who} ต้องบันทึกการส่ง (${r.ok ? 'Sent' : r.error})`).toMatch(/Sent|Error|Fail|ไม่สำเร็จ|timeout/i);
    }
  });

  // @tc_id 69E-VSED-077 @req_code FR-VS-12
  test('69E-VSED-077: ทดสอบการส่งข้อมูล XML เข้าสู่ระบบ Ezybus', async ({ page }) => {
    const { r } = await sendOwnDraft(page);
    expect(r.attempts, 'ต้องเรียกส่งข้อมูลเข้า Ezybus').toBeGreaterThan(0);
    skipIfHubDown(r);
    expect(r.ok, r.error).toBe(true);
  });
});
