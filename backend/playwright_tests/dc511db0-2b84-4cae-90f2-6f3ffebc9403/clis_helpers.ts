import { test, expect, Page, Locator } from '@playwright/test';
import { login, BASE_URL } from './spectra_auth';
import { rows, settle, gotoRetry, rowMenuItems, closeMenu, openMenu, escapeRe, alertBox, readDownload, isoContainer } from './mman_helpers';
import { chipCount, clickChip, totalItems, search, selectIn, dismissAlert, headerCell, openColumnFilter, filterColumn, stamp, blockWrites } from './vsed_helpers';

// Shared steps for the Container List (CLIS) specs, written against the real EzySuite screens
// (Manifest › Sea Manifest › Inbound (VSED) › Container List (Inbound)).
export { rows, settle, gotoRetry, rowMenuItems, closeMenu, openMenu, escapeRe, alertBox, readDownload, login,
  chipCount, clickChip, totalItems, search, selectIn, dismissAlert, headerCell, openColumnFilter, filterColumn, stamp, blockWrites };

export const clisUrl = (sub = '') => new URL(`manifest/sea_manifest/inbound/container_list${sub}`, BASE_URL).toString();

/** Status chips on top of the list ("Draft: 17", "Accept: 14", …). */
export const CHIPS = ['Draft', 'Error', 'Sent', 'Accept', 'Partial Accept', 'Cancel'];
/** Leaf columns of the list, in td order (0 = checkbox). */
export const COLS = ['', 'ลำดับ', 'Vessel Name', 'ETA/ATA', 'POD', 'Reference No.', 'Oper.', 'ตู้ทั้งหมด - ไซต์ตู้ - ประเภทตู้',
  'Gross Weight', 'TCD', 'Port', 'MMAN', 'Create By', 'Action'];
export const col = (name: string) => { const i = COLS.indexOf(name); if (i < 0) throw new Error('ไม่รู้จักคอลัมน์ ' + name); return i; };

export async function openClis(page: Page) {
  await login(page);
  const heading = page.getByRole('heading', { name: 'Container List (Inbound)' });
  await gotoRetry(page, clisUrl());
  if (!(await heading.waitFor({ timeout: 10000 }).then(() => true, () => false)) || !page.url().includes('container_list')) {
    await settle(page, 1000);
    await gotoRetry(page, clisUrl());
  }
  await expect(heading).toBeVisible({ timeout: 30000 });
  await expect(rows(page).first()).toBeVisible({ timeout: 30000 });
  await settle(page, 800);
}

export async function cellTexts(page: Page, name: string): Promise<string[]> {
  const i = col(name);
  return rows(page).evaluateAll((trs, i) => trs.map(tr => (tr.querySelectorAll(':scope > td')[i as number] as HTMLElement | undefined)?.innerText.replace(/\s+/g, ' ').trim() || ''), i);
}

export async function rowItem(page: Page, row: Locator, name: string) {
  await rowMenuItems(page, row);
  await openMenu(page).locator('.ant-dropdown-menu-item').filter({ hasText: new RegExp(`^\\s*${escapeRe(name)}\\s*$`) }).first().click();
  await settle(page, 1500);
}

/** First row whose Reference No. / text matches, searched with the search box when not on screen. */
export async function clisRow(page: Page, text: string): Promise<Locator> {
  let r = rows(page).filter({ hasText: text }).first();
  if (!(await r.count())) {
    // the search box looks at Vessel Name / Callsign / Voyage: use the Reference No. column filter instead
    const dd = await openColumnFilter(page, 'Reference No.');
    await dd.locator('input').first().fill(text);
    await dd.locator('button[id^="button_search_column_"]').or(dd.getByRole('button', { name: 'Search', exact: true })).first().click();
    await settle(page, 1500);
    r = rows(page).filter({ hasText: text }).first();
  }
  await expect(r, `ไม่พบรายการ ${text} ใน Container List`).toBeVisible({ timeout: 15000 });
  return r;
}

/** Click the status (Draft / Accept / …) shown in the TCD or Port cell: opens the Timeline modal. */
export async function openTimeline(page: Page, row: Locator, unit: 'TCD' | 'Port' = 'TCD'): Promise<Locator> {
  const cell = row.locator(':scope > td').nth(col(unit));
  await cell.locator('span, div, button').filter({ hasText: /^(Draft|Sent|Accept|Partial Accept|Error|Cancel)$/ }).last().click();
  const dlg = page.locator('.ant-modal-content:visible').filter({ hasText: 'Timeline' }).last();
  await expect(dlg, 'คลิกสถานะแล้วต้องเปิด Modal Timeline').toBeVisible({ timeout: 15000 });
  await settle(page, 600);
  return dlg;
}

export const modal = (page: Page) => page.locator('.ant-modal-content:visible, .ant-drawer-content:visible').last();
export const messages = (page: Page) => page.locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-form-item-explain-error');

// ---------------------------------------------------------------------------------------------
// Our own Draft CLIS (เพิ่ม Container List → ข้อมูลเรือ / ผู้ส่งข้อมูล → บันทึก)
// ---------------------------------------------------------------------------------------------
/** RCN of an accepted VSED that Container List may use (KUO JANE / THLCH). */
export const RCN = '23691203100000015';

export async function openAdd(page: Page) {
  test.info().setTimeout(Math.max(test.info().timeout, 240_000));
  await login(page);
  await gotoRetry(page, clisUrl('/mgt/add'));
  await expect(page.locator('#clis-inbound-rcn')).toBeVisible({ timeout: 30000 });
  await settle(page, 800);
}

/** Fill RCN and press ดึงข้อมูล RCN; confirms the "RCN นี้ถูกนำไปใช้งานแล้ว" question. */
export async function fetchRcn(page: Page, rcn = RCN) {
  await page.locator('#clis-inbound-rcn').fill(rcn);
  await page.getByRole('button', { name: 'ดึงข้อมูล RCN' }).click();
  await settle(page, 2000);
  const confirm = alertBox(page).getByRole('button', { name: 'ยืนยัน' });
  if (await confirm.count()) { await confirm.click(); await settle(page, 2000); }
}

export async function pickShipAgent(page: Page) {
  const tax = page.locator('#clis-inbound-tax');
  // with an RCN from the system the Ship Agent comes from the VSED and is locked
  if ((await tax.isDisabled()) || (await tax.inputValue())) return;
  const shown = await page.locator('.ant-select').filter({ has: tax }).locator('.ant-select-selection-item').count();
  if (shown) return;
  await tax.click({ force: true });
  const opt = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option').first();
  await expect(opt, 'ต้องมีรายชื่อ Ship Agent ให้เลือก').toBeVisible({ timeout: 15000 });
  await opt.click();
  await page.waitForTimeout(500);
}

export async function saveClis(page: Page) {
  await dismissAlert(page);
  await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click();
  await settle(page, 2500);
}

export async function refOnPage(page: Page): Promise<string> {
  const t = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
  return (t.match(/Reference No\.:\s*([A-Z]{2}-?[A-Z0-9]+)/) || ['', ''])[1];
}

/** Create and save our own Draft CLIS. Returns its Reference No. and edit URL. */
export async function createClisDraft(page: Page, opts: { rcn?: string | null } = {}) {
  await openAdd(page);
  if (opts.rcn !== null) await fetchRcn(page, opts.rcn ?? RCN);
  await pickShipAgent(page);
  await saveClis(page);
  await expect(page, 'บันทึกแล้วต้องไปหน้าแก้ไข').toHaveURL(/\/mgt\/edit\//, { timeout: 30000 });
  await expect.poll(() => refOnPage(page), { timeout: 15000 }).toMatch(/^DF-CLIS\d{12}$/);
  const ref = await refOnPage(page);
  test.info().annotations.push({ type: 'data', description: `สร้าง Draft ของชุดทดสอบ ${ref}` });
  return { ref, url: page.url() };
}

export async function goStep(page: Page, name: 'ข้อมูลเรือ / ผู้ส่งข้อมูล' | 'รายการตู้สินค้า' | 'สรุป') {
  await dismissAlert(page);
  await page.getByRole('button', { name, exact: true }).first().click();
  await settle(page, 1500);
}

/** ISO 6346 container number with a valid check digit (unique per call). */
export const containerNo = (owner = 'SQAU') => isoContainer(owner);

/** The "รายละเอียดตู้ที่ n" popup of the รายการตู้สินค้า step. */
export const containerPopup = (page: Page) => page.locator('.ant-modal-content:visible').filter({ hasText: 'รายละเอียดตู้ที่' }).last();

export type Cont = { no?: string; size?: string; status?: string; gw?: string; pol?: string; origin?: string; pod?: string; shed?: string; stowage?: string; seal?: string };

/** Open "เพิ่มตู้", fill the mandatory fields and press บันทึก in the popup. Returns the number used. */
export async function addContainer(page: Page, c: Cont = {}): Promise<string> {
  const no = c.no ?? containerNo();
  await page.getByRole('button', { name: /เพิ่มตู้$/ }).click();
  await expect(containerPopup(page)).toContainText('Container No.');
  await page.locator('#clis-cli_con_number').fill(no);
  await page.locator('#clis-cli_con_oper_id').click({ force: true });
  await page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option').first().click();
  await selectIn(page, 'clis-cli_con_size_id', c.size ?? '22G1');
  await selectIn(page, 'clis-cli_con_status_id', c.status ?? '8 - FCL');
  await page.locator('#input_numberformat_clis-cli_total_gw').fill(c.gw ?? '5000');
  await selectIn(page, 'clis-cli_total_gw_unit_id', 'KGM - Kilogram');
  await page.locator('#clis-cli_stowage_position').fill(c.stowage ?? '0101012');
  await selectIn(page, 'clis-cli_loading_port_id', c.pol ?? 'HKHKG');
  await selectIn(page, 'clis-cli_origin_port_id', c.origin ?? 'HKHKG');
  await selectIn(page, 'clis-cli_discharge_port_id', c.pod ?? 'THLCH');
  await selectIn(page, 'clis-cli_shed_id', c.shed ?? '0119');
  if (c.seal) await page.locator('#clis-cli_seal_number').fill(c.seal);
  await containerPopup(page).getByRole('button', { name: /^(save )?บันทึก$/ }).click();
  await settle(page, 1500);
  return no;
}

/** Download from a list row menu item or a page button; returns name and text. */
export async function download(page: Page, click: () => Promise<void>, timeout = 30000) {
  const dl = page.waitForEvent('download', { timeout });
  await click();
  const d = await dl;
  return { name: d.suggestedFilename(), body: await readDownload(d) };
}

// ---------------------------------------------------------------------------------------------
// Import Excel wizard (เลือกไฟล์ → จับคู่คอลัมน์ → ตรวจสอบข้อมูล → ผลการนำเข้า)
// ---------------------------------------------------------------------------------------------
export const importDialog = (page: Page) => page.locator('.ant-modal-content:visible').filter({ hasText: 'นำเข้าข้อมูล' }).last();

export type ImportCheck = { total: number; ok: number; warn: number; bad: number; text: string; issues: string };

/** Open Import Excel on the รายการตู้สินค้า step and pick a file (a fresh copy when it was made from a recipe). */
export async function chooseImportFile(page: Page, file: string | { name: string; mimeType: string; buffer: Buffer }) {
  const { freshCopy } = require('./mman_helpers');
  await page.getByRole('button', { name: /Import Excel$/ }).click();
  await expect(importDialog(page)).toBeVisible();
  const path = require('path');
  const f = typeof file === 'string' ? (path.isAbsolute(file) ? file : path.join(__dirname, 'test-files', file)) : file;
  await page.locator('input[type=file]').setInputFiles(typeof f === 'string' ? (freshCopy(f) || f) : f);
  await settle(page, 2000);
}

/** Walk to the ตรวจสอบข้อมูล step and read its counts and every page of issues. */
export async function checkImport(page: Page): Promise<ImportCheck> {
  const dlg = importDialog(page);
  await expect(dlg).toContainText('อ่านไฟล์แล้ว', { timeout: 30000 });
  await dlg.getByRole('button', { name: /ถัดไป/ }).last().click();
  await expect(dlg).toContainText('จับคู่คอลัมน์', { timeout: 30000 });
  await dlg.getByRole('button', { name: /ตรวจสอบข้อมูล/ }).last().click();
  await expect(dlg).toContainText('ผลตรวจจากไฟล์', { timeout: 120000 });
  const text = (await dlg.innerText()).replace(/\s+/g, ' ');
  const m = text.match(/(\d+) ทั้งหมด (\d+) สมบูรณ์ (\d+) คำเตือน (\d+) ไม่สมบูรณ์/) || [];
  let issues = (text.split('รายละเอียด')[1] || '').split('จะทำอย่างไร')[0];
  for (let pg = 2; pg <= 10; pg++) {
    const b = dlg.locator('.ant-pagination-item-' + pg).first();
    if (!(await b.count())) break;
    await b.click();
    await page.waitForTimeout(600);
    issues += ' ' + ((await dlg.innerText()).replace(/\s+/g, ' ').split('รายละเอียด')[1] || '').split('จะทำอย่างไร')[0];
  }
  return { total: Number(m[1] || 0), ok: Number(m[2] || 0), warn: Number(m[3] || 0), bad: Number(m[4] || 0), text, issues };
}

/** Press "นำเข้า N ตู้" and read the result; closes the wizard. Nothing is saved until บันทึก. */
export async function finishImport(page: Page): Promise<string> {
  const dlg = importDialog(page);
  const go = dlg.getByRole('button', { name: /นำเข้า \d+ ตู้/ });
  await expect(go.last(), 'ต้องมีปุ่มนำเข้า').toBeEnabled();
  await go.last().click();
  await expect(dlg).toContainText('สรุปผลการนำเข้า', { timeout: 60000 });
  const text = (await dlg.innerText()).replace(/\s+/g, ' ');
  await dlg.getByRole('button', { name: /ปิด/ }).last().click();
  await settle(page, 1000);
  return text;
}

export async function closeImport(page: Page) {
  const dlg = importDialog(page);
  if (!(await dlg.count())) return;
  const back = dlg.getByRole('button', { name: /ยกเลิก$|ปิด$/ });
  if (await back.count()) await back.last().click().catch(() => {});
  else await page.keyboard.press('Escape');
  await settle(page, 600);
}

/** Container numbers shown in the รายการตู้สินค้า table, with the import result column. */
export async function containerRows(page: Page): Promise<{ no: string; text: string }[]> {
  return (await rows(page).allInnerTexts()).map(t => t.replace(/\s+/g, ' ').trim())
    .map(t => ({ no: (t.match(/\b[A-Z]{4}\d{7}\b/) || [''])[0], text: t }));
}

// ---------------------------------------------------------------------------------------------
// Ticking containers, Batch Update, sending, reading .xlsx
// ---------------------------------------------------------------------------------------------
/** Tick the first `n` containers of the รายการตู้สินค้า table. */
export async function tickContainers(page: Page, n: number) {
  const boxes = page.locator('.ant-table-tbody .ant-checkbox-input');
  for (let i = 0; i < n; i++) await boxes.nth(i).check({ force: true });
}

export const batchDialog = (page: Page) => page.locator('.ant-modal-content:visible').filter({ hasText: 'Batch Update' }).last();

export async function openBatch(page: Page) {
  await page.getByRole('button', { name: /Batch Update$/ }).click();
  await settle(page, 1200);
  return batchDialog(page);
}

/** Tick a Batch Update field by its label and give it a value (text box or select). */
export async function batchField(page: Page, label: string, value: string) {
  const dlg = batchDialog(page);
  const lab = dlg.getByText(label, { exact: true }).first();
  await expect(lab, `ไม่มีฟิลด์ "${label}" ใน Batch Update`).toBeVisible();
  // the field's box: the nearest ancestor holding both a checkbox and an input
  const item = lab.locator('xpath=ancestor::*[.//input[@type="checkbox"] and .//input[not(@type="checkbox")]][1]');
  const cb = item.locator('input[type=checkbox]').first();
  if (!(await cb.isChecked())) await cb.check({ force: true });
  const input = item.locator('input:not([type=checkbox])').first();
  if ((await input.getAttribute('type')) === 'search') {
    await input.click({ force: true });
    await input.fill(value.split(' ')[0]);
    const opt = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option').filter({ hasText: value });
    await expect(opt.first(), `ไม่มีตัวเลือก "${value}"`).toBeVisible();
    await opt.first().click();
  } else {
    await input.fill('');
    await input.pressSequentially(value);
  }
  return input;
}

export type ClisSend = { confirm: string; answered: boolean; ok: boolean; error: string; recipients: string[]; message: string };

/** Press ส่งข้อมูล in a list row, confirm, and wait for the e_custom/submit answer. */
export async function sendClis(page: Page, row: Locator, waitMs = 120_000): Promise<ClisSend> {
  await rowItem(page, row, 'ส่งข้อมูล');
  const box = page.locator('.ant-modal-content:visible, .alert-overlay:visible').filter({ hasText: /ใช่หรือไม่/ }).last();
  await expect(box, 'ต้องถามยืนยันก่อนส่ง').toBeVisible({ timeout: 15000 });
  const confirm = (await box.innerText()).replace(/\s+/g, ' ');
  const reqP = page.waitForRequest(r => /e_custom\/submit/.test(r.url()), { timeout: 30000 }).catch(() => null);
  const respP = page.waitForResponse(r => /e_custom\/submit/.test(r.url()), { timeout: waitMs }).catch(() => null);
  await box.getByRole('button', { name: /^(Confirm|ยืนยัน|ตกลง)$/ }).click();
  const req = await reqP;
  const resp = await respP;
  let body: any = {}, sent: any = {};
  try { body = resp ? await resp.json() : {}; } catch { /* not json */ }
  try { sent = JSON.parse(req?.postData() || '{}'); } catch { /* not json */ }
  await settle(page, 1500);
  const message = (await page.locator('.ant-message, .ant-notification, .alert-overlay:visible').allInnerTexts()).join(' | ').replace(/\s+/g, ' ');
  const d = body?.data || {};
  const err = (d?.data?.results || []).find((x: any) => !x.success)?.error || (d.success === false ? d.message : '');
  return { confirm, answered: !!resp, ok: !!resp && resp.ok() && d.success !== false, error: err || (resp ? '' : `ไม่มีคำตอบจาก e_custom/submit ภายใน ${waitMs / 1000} วินาที`),
           recipients: (sent.recipient || []).map((x: any) => x.name), message };
}

/** The test site's Ezybus hub does not answer: a case that needs the answer is blocked. */
export function skipIfNoAnswer(r: ClisSend) {
  const down = !r.answered || /timeout|ECONN|ETIMEDOUT|socket hang up|Network Error|Bad Gateway|503|504/i.test(`${r.error} ${r.message}`);
  test.skip(down, `BLOCKED: ระบบทดสอบส่งต่อ Ezybus ไม่ได้ — ${r.error || r.message} (ส่งไป ${r.recipients.join(', ')})`);
}

/** Our own Draft with containers, saved; returns its list row text key (Reference No.). */
export async function readyClis(page: Page, containers = 1) {
  const { ref, url } = await createClisDraft(page);
  await goStep(page, 'รายการตู้สินค้า');
  const nos: string[] = [];
  for (let i = 0; i < containers; i++) nos.push(await addContainer(page));
  await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click();
  await settle(page, 2500);
  await dismissAlert(page);
  return { ref, url, nos };
}

/** All cell text of an .xlsx (shared strings and inline values of every sheet). */
export function xlsxText(buf: Buffer): string {
  const zlib = require('zlib');
  const parts: Record<string, string> = {};
  let i = 0;
  while (i + 30 <= buf.length && buf.readUInt32LE(i) === 0x04034b50) {
    const method = buf.readUInt16LE(i + 8), csize = buf.readUInt32LE(i + 18);
    const nlen = buf.readUInt16LE(i + 26), xlen = buf.readUInt16LE(i + 28);
    const name = buf.slice(i + 30, i + 30 + nlen).toString();
    const data = buf.slice(i + 30 + nlen + xlen, i + 30 + nlen + xlen + csize);
    if (/^xl\/(sharedStrings|worksheets\/[^/]+)\.xml$/.test(name)) {
      try { parts[name] = (method === 8 ? zlib.inflateRawSync(data) : data).toString('utf-8'); } catch { /* skip */ }
    }
    i += 30 + nlen + xlen + csize;
  }
  const strip = (x: string) => x.replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/\s+/g, ' ');
  return Object.values(parts).map(strip).join(' ');
}
