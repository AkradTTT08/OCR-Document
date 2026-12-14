import { test, expect, Page } from '@playwright/test';
import { login } from './spectra_auth';
import {
  openVsed, clickChip, rows, settle, rowMenuItems, closeMenu, openMenu, blockWrites, createVsedDraft, openOwnDraft, downloadXml, xmlProblems,
  gotoRetry, vsedUrl,
} from './vsed_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Common requirements — cancelling (IF-03), XML files (IF-04) and Master Data (IF-05), on the real VSED screens

/** Press XML on the MGT page while the screen holds unsaved, invalid values: is a file made, and what is said? */
async function xmlWithBadValues(page: Page, fill: (page: Page) => Promise<void>) {
  const { ref } = await createVsedDraft(page);                     // our own Draft; the bad values are never saved
  await fill(page);
  const dl = page.waitForEvent('download', { timeout: 10000 }).catch(() => null);
  await page.getByRole('button', { name: 'XML', exact: true }).first().click();
  const file = await dl;
  await settle(page, 1000);
  const msg = (await page.locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-form-item-explain-error').allInnerTexts()).join(' | ').replace(/\s+/g, ' ');
  let xml = '';
  if (file) { const chunks: Buffer[] = []; for await (const c of await file.createReadStream()) chunks.push(Buffer.from(c)); xml = Buffer.concat(chunks).toString('utf8'); }
  return { ref, file: file?.suggestedFilename() || '', xml, msg };
}

/** Option labels of a dropdown on the VSED add page, and every JSON answer the page received. */
async function dropdownAndApi(page: Page, id: string) {
  const bodies: string[] = [];
  page.on('response', async r => {
    if (/json/.test(r.headers()['content-type'] || '')) { try { bodies.push(await r.text()); } catch { /* gone */ } }
  });
  await login(page);
  await gotoRetry(page, vsedUrl('inbound', '/mgt/add'));
  await expect(page.locator('#input_text_vsed_inbound_vessel_name')).toBeVisible({ timeout: 30000 });
  await page.locator('#' + id).click({ force: true });
  const opts = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option');
  await expect(opts.first(), 'Dropdown ต้องมีรายการ').toBeVisible({ timeout: 15000 });
  await settle(page, 1000);
  const labels = (await opts.allInnerTexts()).map(s => s.trim()).filter(Boolean);
  await page.keyboard.press('Escape');
  return { labels, api: bodies.join('\n') };
}

test.describe('Common Requirements — ยกเลิก, XML และ Master Data', () => {
  test.beforeEach(() => test.setTimeout(240_000));

  // @tc_id 69E-COMM-028 @req_code IF-03
  test('69E-COMM-028: ทดสอบการสร้างและส่ง XML การยกเลิกไปยัง Ezybus', async ({ page }) => {
    const { ref } = await createVsedDraft(page);
    await openVsed(page);
    const items = await rowMenuItems(page, await openOwnDraft(page, ref, ''));
    await closeMenu(page);
    test.info().annotations.push({ type: 'evidence', description: `เมนูของ Draft ${ref}: ${items.join(', ')}` });
    expect(items, 'เอกสาร Draft ต้องมีคำสั่ง Cancel (CANAMAN) เพื่อสร้างเลข AMCXVS และส่ง XML ยกเลิก').toContain('Cancel');
  });

  // @tc_id 69E-COMM-029 @req_code IF-03, FR-VS-14
  test("69E-COMM-029: ตรวจสอบการปฏิเสธการยกเลิกเอกสาร (CANAMAN) หากเอกสารมีสถานะ 'Sent' หรือ 'Accept'", async ({ page }) => {
    const seen: string[] = [];
    for (const chip of ['Sent', 'Pre Arrival Accept']) {
      await openVsed(page);
      if (!(await clickChip(page, chip))) { seen.push(`${chip}: ไม่มีเอกสาร`); continue; }
      const items = await rowMenuItems(page, rows(page).first());
      if (!items.includes('Cancel')) { await closeMenu(page); seen.push(`${chip}: ไม่มีคำสั่ง Cancel`); continue; }
      const tried = await blockWrites(page);                         // someone else's document: nothing may be sent
      await openMenu(page).locator('.ant-dropdown-menu-item').filter({ hasText: /^\s*Cancel\s*$/ }).first().click();
      await settle(page, 1500);
      const dlg = page.locator('.ant-modal-content:visible').last();
      const t = (await dlg.innerText().catch(() => '')).replace(/\s+/g, ' ');
      const confirm = dlg.getByRole('button', { name: /ยืนยัน|Confirm|ส่ง/ }).last();
      const enabled = (await confirm.count()) ? await confirm.isEnabled() : false;
      seen.push(`${chip}: เปิด "${t.slice(0, 80)}" ปุ่มยืนยัน${enabled ? 'กดได้' : 'ปิด'} (ไม่ยืนยัน ${tried.length})`);
      await page.keyboard.press('Escape');
      await page.unroute('**/api/**');
      expect(/Cannot cancel|ไม่สามารถยกเลิก/i.test(t) && !enabled,
        `${chip}: ต้องแจ้ง 'Cannot cancel document in current status' และปิดปุ่มยืนยัน`).toBe(true);
    }
    test.info().annotations.push({ type: 'evidence', description: seen.join(' · ') });
  });

  // @tc_id 69E-COMM-030 @req_code IF-04, FR-VS-11
  test('69E-COMM-030: ทดสอบการดาวน์โหลดไฟล์ XML ตามรูปแบบมาตรฐาน', async ({ page }) => {
    const { ref } = await createVsedDraft(page);
    const { name, xml } = await downloadXml(page, await openOwnDraft(page, ref, ''));
    test.info().annotations.push({ type: 'evidence', description: `${name}: ${xml.slice(0, 160)}` });
    expect(name).toBe(`xml_vsed_${ref}.xml`);
    expect(await xmlProblems(page, xml), 'XML ต้องมีโครงสร้างถูกต้อง').toBe('');
    expect(xml).toContain(ref);
  });

  // @tc_id 69E-COMM-031 @req_code IF-04
  test('69E-COMM-031: ทดสอบการแจ้งเตือน Error เมื่อสร้างไฟล์ XML ด้วยข้อมูลที่ไม่ถูกต้อง', async ({ page }) => {
    const r = await xmlWithBadValues(page, async p => { await p.locator('#input_text_vsed_inbound_callsign').fill('@@@'); });
    test.info().annotations.push({ type: 'evidence', description: `Callsign "@@@" (ยังไม่บันทึก) → ไฟล์ ${r.file || '-'} ${r.xml.includes('@@@') ? '(มี @@@)' : ''} · ข้อความ: ${r.msg || '-'}` });
    expect(r.msg, 'ต้องแจ้ง Error ตาม SRS').toMatch(/ไม่ถูกต้อง|Invalid|Error|รูปแบบ|บันทึก/i);
    expect(r.xml, 'ต้องไม่สร้างไฟล์ XML ที่มีค่าผิด').not.toContain('@@@');
  });

  // @tc_id 69E-COMM-032 @req_code IF-04
  test('69E-COMM-032: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้าตารางและหน้า MGT', async ({ page }) => {
    const { ref } = await createVsedDraft(page);
    const mgt = await downloadXml(page, 'page');
    const list = await downloadXml(page, await openOwnDraft(page, ref, ''));
    await openVsed(page, 'outbound');
    const out = await downloadXml(page, rows(page).first());
    test.info().annotations.push({ type: 'evidence', description: `MGT ${mgt.name} · ตาราง ${list.name} · ขาออก ${out.name}` });
    expect(mgt.name).toBe(`xml_vsed_${ref}.xml`);
    expect(list.name).toBe(mgt.name);
    expect(out.name).toMatch(/^xml_vsed_[A-Z0-9-]+\.xml$/);
    for (const x of [mgt.xml, list.xml, out.xml]) expect(await xmlProblems(page, x)).toBe('');
  });

  // @tc_id 69E-COMM-033 @req_code IF-04
  test('69E-COMM-033: ทดสอบ Negative Case การสร้างไฟล์ XML ด้วยข้อมูลไม่ครบถ้วน', async ({ page }) => {
    const r = await xmlWithBadValues(page, async p => { await p.locator('#input_text_vsed_inbound_vessel_name').fill(''); });
    const name = (r.xml.match(/<VesselName>([^<]*)<\/VesselName>/) || [])[1];
    test.info().annotations.push({ type: 'evidence', description: `ลบ Vessel Name (ยังไม่บันทึก) → ไฟล์ ${r.file || '-'} VesselName="${name ?? '-'}" · ข้อความ: ${r.msg || '-'}` });
    expect(r.msg, "ต้องแจ้ง Error 'ข้อมูลไม่ครบถ้วน'").toMatch(/ไม่ครบ|กรุณา|required|บันทึก/i);
    expect(r.file, 'ต้องไม่สร้างไฟล์ XML ขณะข้อมูลบนหน้าจอไม่ครบ').toBe('');
  });

  // @tc_id 69E-COMM-034 @req_code IF-04, FR-VS-11
  test('69E-COMM-034: ตรวจสอบการแจ้งเตือน Error เมื่อสร้างไฟล์ XML ด้วยข้อมูลที่ผิดรูปแบบ (Invalid Format)', async ({ page }) => {
    const long = 'V'.repeat(60);
    const r = await xmlWithBadValues(page, async p => {
      await p.locator('#input_text_vsed_inbound_vessel_name').fill(long);
      const eta = p.locator('#date_vsed_inbound_expected_arrival_date');
      await eta.click(); await eta.fill('99/99/9999'); await p.keyboard.press('Escape');
    });
    const kept = await page.locator('#input_text_vsed_inbound_vessel_name').inputValue();
    test.info().annotations.push({ type: 'evidence', description: `ชื่อเรือ 60 ตัว (ช่องเก็บ ${kept.length}) + ETA 99/99/9999 → ไฟล์ ${r.file || '-'} · ข้อความ: ${r.msg || '-'}` });
    expect(r.msg || (kept.length <= 50 && !r.file ? 'prevented' : ''), "ต้องแจ้ง 'Invalid data format' หรือป้องกันไม่ให้สร้าง XML").not.toBe('');
    expect(r.xml, 'ต้องไม่สร้าง XML ที่มีชื่อเรือเกินกำหนด').not.toContain(long);
  });

  // @tc_id 69E-COMM-035 @req_code IF-05
  test('69E-COMM-035: ทดสอบการดึงข้อมูล Master Data ผ่าน API', async ({ page }) => {
    const { labels, api } = await dropdownAndApi(page, 'vsed_inbound_nationality_flag');
    const codes = labels.map(l => l.split(' - ')[0].trim());
    const missing = codes.filter(c => !api.includes(`"${c}"`));
    test.info().annotations.push({ type: 'evidence', description: `Nationality Flag ${labels.length} รายการ เช่น ${labels.slice(0, 4).join(', ')} · ไม่พบใน API: ${missing.join(', ') || '-'}` });
    expect(labels.length).toBeGreaterThan(0);
    expect(missing, 'ทุกรายการใน Dropdown ต้องมาจาก API Master Data').toEqual([]);
  });
});
