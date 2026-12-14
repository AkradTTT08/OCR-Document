import { test, expect, Page, Request } from '@playwright/test';
import { td } from './spectra_auth';
import { reportFrom } from './e2e_helpers';
import {
  openClis, clickChip, rows, settle, createClisDraft, readyClis, goStep, chooseImportFile, checkImport, finishImport, closeImport, importDialog,
  containerRows, download, messages, xlsxText,
} from './clis_helpers';
import { openList as openMman, findRow, rowDownload, readDownload, rowMenuItems as mmanMenu, closeMenu as mmanClose } from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Common requirements — Timeline API (IF-08), Excel import (IF-09) and reports (IF-10), on the real Sea screens

async function clisTimelineRequest(page: Page): Promise<{ req: Request; modal: string; ref: string }> {
  await openClis(page);
  await clickChip(page, 'Accept');
  const row = rows(page).first();
  const ref = ((await row.innerText()).match(/\b(HDVJ|HECE)\d+\b|DF-CLIS\d+/) || [''])[0];
  const reqP = page.waitForRequest(r => /get-timeline/.test(r.url()), { timeout: 15000 });
  await row.getByRole('button', { name: /Draft|Accept|Sent|Error|Cancel/ }).first().click();
  const req = await reqP;
  const dlg = page.locator('.ant-modal-content:visible').last();
  await expect(dlg).toBeVisible({ timeout: 15000 });
  await settle(page, 800);
  const modal = (await dlg.innerText()).replace(/\s+/g, ' ');
  await page.keyboard.press('Escape');
  return { req, modal, ref };
}

async function replay(page: Page, req: Request, change: (h: Record<string, string>) => void) {
  const h = { ...(await req.allHeaders()) };
  for (const k of Object.keys(h)) if (/^(:|host$|content-length$|connection$|accept-encoding$)/i.test(k)) delete h[k];
  change(h);
  const r = await page.request.get(req.url(), { headers: h, failOnStatusCode: false });
  return { status: r.status(), body: (await r.text()).slice(0, 300) };
}

/** The import wizard of our own CLIS Draft (รายการตู้สินค้า step). */
async function clisImport(page: Page) {
  test.info().setTimeout(300_000);
  await createClisDraft(page);
  await goStep(page, 'รายการตู้สินค้า');
}

test.describe('Common Requirements — Timeline API, นำเข้า Excel และรายงาน', () => {
  test.beforeEach(() => test.setTimeout(240_000));

  // @tc_id 69E-COMM-053 @req_code IF-08, FR-CL-09
  test('69E-COMM-053: ทดสอบการดึงข้อมูล Timeline สำหรับ CLIS แบบใบหลัก (Main)', async ({ page }) => {
    const { req, modal, ref } = await clisTimelineRequest(page);
    const h = await req.allHeaders();
    test.info().annotations.push({ type: 'evidence', description: `${ref}: send-typ=${h['send-typ']} · ${modal.slice(0, 240)}` });
    expect(h['send-typ']).toBe('TCD');
    expect(modal, 'ต้องเป็น Timeline ของใบหลัก').toMatch(/Container List/);
    expect(modal).toMatch(/Accept \d{2}-\d{2}-\d{4}/);
  });

  // @tc_id 69E-COMM-054 @req_code IF-08, FR-VS-10
  test('69E-COMM-054: ตรวจสอบการดึงข้อมูล Timeline กรณีส่งค่า send-typ ไม่ถูกต้อง', async ({ page }) => {
    const { req } = await clisTimelineRequest(page);
    const bad = await replay(page, req, h => { h['send-typ'] = 'INVALID_TYPE'; });
    test.info().annotations.push({ type: 'evidence', description: `send-typ=INVALID_TYPE → ${bad.status} ${bad.body}` });
    expect(bad.status, 'ต้องตอบ 400 Bad Request').toBe(400);
    expect(bad.body, "ต้องแจ้ง 'Invalid send-typ parameter'").toMatch(/Invalid send-typ|send-typ/i);
  });

  // @tc_id 69E-COMM-055 @req_code IF-09, FR-CL-06
  test('69E-COMM-055: ทดสอบการดาวน์โหลดไฟล์ Template สำหรับ Import', async ({ page }) => {
    await clisImport(page);
    await page.getByRole('button', { name: /Import Excel$/ }).click();
    const dlg = importDialog(page);
    await expect(dlg).toBeVisible();
    const tpl = dlg.getByRole('button', { name: /Template|แม่แบบ|ตัวอย่าง/ }).or(dlg.getByRole('link', { name: /Template|แม่แบบ|ตัวอย่าง/ }));
    const n = await tpl.count();
    test.info().annotations.push({ type: 'evidence', description: `หน้าต่างนำเข้า: ${(await dlg.innerText()).replace(/\s+/g, ' ').slice(0, 200)} · ปุ่มดาวน์โหลด Template ${n}` });
    expect(n, 'ต้องมีปุ่มดาวน์โหลด Template').toBeGreaterThan(0);
    const f = await download(page, () => tpl.first().click());
    const text = xlsxText(f.body);
    test.info().annotations.push({ type: 'evidence', description: `${f.name}: ${text.slice(0, 200)}` });
    expect(f.name).toMatch(/\.xlsx$/);
    expect(text).toMatch(/Container No/);
  });

  // @tc_id 69E-COMM-057 @req_code IF-09, FR-CL-06
  test('69E-COMM-057: ทดสอบการนำเข้าไฟล์ Excel ที่มีข้อมูลถูกต้องตาม Template', async ({ page }) => {
    await clisImport(page);
    await chooseImportFile(page, 'CLIS-Import-Valid.xlsx');
    const c = await checkImport(page);
    const res = await finishImport(page);
    const nos = (await containerRows(page)).map(r => r.no).filter(n => /^SQCU/.test(n));
    test.info().annotations.push({ type: 'evidence', description: `ผลตรวจ ${c.total}/${c.ok}/${c.warn}/${c.bad} · ${res.slice(0, 160)} · ตู้ที่เข้า ${nos.join(', ')}` });
    expect(nos.length, 'ตู้จากไฟล์ต้องปรากฏในระบบ').toBeGreaterThanOrEqual(2);
    expect(c.bad, `ไฟล์ตาม Template ต้องนำเข้าได้ครบ (${c.issues.slice(0, 200)})`).toBe(0);
  });

  // @tc_id 69E-COMM-058 @req_code IF-09, FR-CL-06
  test('69E-COMM-058: ทดสอบการนำเข้าไฟล์ Excel ที่มีรูปแบบไฟล์ไม่ถูกต้อง', async ({ page }) => {
    await clisImport(page);
    await chooseImportFile(page, { name: 'Invalid_Format.txt', mimeType: 'text/plain', buffer: Buffer.from('this is not an excel file') });
    const dlg = importDialog(page);
    const t = (await dlg.innerText()).replace(/\s+/g, ' ');
    const msg = (await messages(page).allInnerTexts()).join(' | ');
    test.info().annotations.push({ type: 'evidence', description: `ไฟล์ .txt: ${msg || t.slice(0, 200)}` });
    expect(t + ' ' + msg, "ต้องแจ้ง 'Invalid file format'").toMatch(/Invalid file|รูปแบบไฟล์|ไม่รองรับ|\.xlsx/i);
    expect(t, 'ต้องไม่อ่านไฟล์ต่อ').not.toContain('อ่านไฟล์แล้ว');
  });

  // @tc_id 69E-COMM-059 @req_code IF-09, FR-CL-06, FR-MM-07
  test('69E-COMM-059: ทดสอบการนำเข้าไฟล์ Excel ที่มีข้อมูลในเซลล์บังคับเป็นค่าว่าง', async ({ page }) => {
    await clisImport(page);
    await chooseImportFile(page, 'CLIS-Import-Missing-Size.xlsx');   // Container Size and Type Code left empty
    const c = await checkImport(page);
    const hit = c.issues.match(/(\d+) (SQFU\d{7}) [^|]*?(Size|cli_con_size_id)[^|]{0,80}/);
    test.info().annotations.push({ type: 'evidence', description: `ไม่สมบูรณ์ ${c.bad} แถว · ${hit ? hit[0] : c.issues.slice(0, 200)}` });
    await closeImport(page);
    expect(c.bad, 'แถวที่ช่องบังคับว่างต้องถูกนับว่าไม่สมบูรณ์').toBeGreaterThan(0);
    expect(hit, "ต้องระบุแถวและช่องบังคับที่ว่าง ('Mandatory field is missing in row [X]')").toBeTruthy();
  });

  // @tc_id 69E-COMM-060 @req_code IF-10, FR-CL-12
  test('69E-COMM-060: ทดสอบการออกรายงาน PDF สำหรับ CLIS', async ({ page }) => {
    const { ref } = await readyClis(page, 1);
    const pdf = page.getByRole('button', { name: /PDF|พิมพ์/ }).filter({ visible: true });
    const n = await pdf.count();
    test.info().annotations.push({ type: 'evidence', description: `ปุ่มบนหน้า ${ref}: ${(await page.getByRole('button').allInnerTexts()).map(s => s.trim()).filter(Boolean).slice(0, 12).join(', ')}` });
    expect(n, `ต้องมีรายงาน PDF ของ CLIS (CLIS_${ref}.pdf)`).toBeGreaterThan(0);
    const f = await reportFrom(page, () => pdf.first().click());
    test.info().annotations.push({ type: 'evidence', description: `กดพิมพ์ → ${f.how} ${f.name} (${f.body.length} bytes)` });
    expect(f.body.subarray(0, 5).toString(), 'ต้องได้ไฟล์ PDF').toBe('%PDF-');
    expect(f.name, `ชื่อไฟล์ต้องเป็น CLIS_${ref}.pdf`).toContain(ref);
  });

  // @tc_id 69E-COMM-061 @req_code IF-10, FR-MM-13
  test('69E-COMM-061: ทดสอบการออกรายงาน Excel สำหรับ MMAN', async ({ page }) => {
    const ref = td('69E-MMAN-067', 'Reference No');
    await openMman(page, 'inbound');
    const row = await findRow(page, ref, td('69E-MMAN-067', 'Voyage'));
    const menu = await mmanMenu(page, row);
    await mmanClose(page);
    const excel = menu.find(i => /Excel/i.test(i));
    test.info().annotations.push({ type: 'evidence', description: `เมนูของ ${ref}: ${menu.join(', ')}` });
    expect(excel, 'ต้องมีรายงาน Excel ของ MMAN').toBeTruthy();
    const dl = await rowDownload(page, row, excel!);
    const buf = await readDownload(dl);
    expect(dl.suggestedFilename()).toMatch(/\.xlsx?$/);
    expect(buf.length).toBeGreaterThan(1000);
  });
});
