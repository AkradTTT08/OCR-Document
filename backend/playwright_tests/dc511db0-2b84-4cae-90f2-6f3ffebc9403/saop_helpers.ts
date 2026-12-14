import { test, expect, Page, Locator } from '@playwright/test';
import { login, BASE_URL } from './spectra_auth';
import {
  rows, settle, gotoRetry, rowMenuItems, closeMenu, openMenu, escapeRe, alertBox, readDownload, chipCount, clickChip,
  totalItems, search, selectIn, dismissAlert, headerCell, openColumnFilter, filterColumn, stamp, blockWrites, messages, download,
} from './clis_helpers';

// Shared steps for the Ship Agent Operator (SAOPER) specs, written against the real EzySuite screens
// (Manifest › Sea Manifest › Inbound (VSED) › Ship Agent Operator (Inbound)).
export { rows, settle, gotoRetry, rowMenuItems, closeMenu, openMenu, escapeRe, alertBox, readDownload, login, chipCount, clickChip,
  totalItems, search, selectIn, dismissAlert, headerCell, openColumnFilter, filterColumn, stamp, blockWrites, messages, download };

export const saopUrl = (sub = '') => new URL(`manifest/sea_manifest/inbound/ship_agent_operator${sub}`, BASE_URL).toString();

/** Leaf columns of the list, in td order (0 = checkbox). */
export const COLS = ['', 'ลำดับ', 'Vessel Name / Voyage No. / RCN No.', 'ETA/ATA', 'POD', 'Reference No.', 'Oper.', 'BL', 'Cont.',
  'Gross Weight', 'Package', 'TCD', 'MD', 'Port', 'Created By', 'Action'];
export const col = (name: string) => { const i = COLS.indexOf(name); if (i < 0) throw new Error('ไม่รู้จักคอลัมน์ ' + name); return i; };

/** VSED RCNs (KUO JANE, Accept). The add page accepts an RCN only while no SAOPER uses it ("availableForShipAgentOperator"),
 *  so the suite keeps two Drafts of its own and reuses them: MAIN_RCN (with Container Operators) and EMPTY_RCN (none).
 *  FETCH_RCN is only looked up, never saved. */
export const MAIN_RCN = '23691203100000012';
export const EMPTY_RCN = '23691203100000013';
export const FETCH_RCN = '23691203100000014';
export const RCN = MAIN_RCN;
/** Reference No. of the suite's own SAOPER: DF-SAOPER… before the first send, then its real number. */
export const OWN_REF = /^(DF-SAOPER\d{12}|[A-Z]{4}\d{9})$/;

export async function openSaop(page: Page) {
  await login(page);
  const heading = page.getByRole('heading', { name: 'Ship Agent Operator (Inbound)' });
  await gotoRetry(page, saopUrl());
  if (!(await heading.waitFor({ timeout: 10000 }).then(() => true, () => false)) || !page.url().includes('ship_agent_operator')) {
    await settle(page, 1000);
    await gotoRetry(page, saopUrl());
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

/** Row of a Reference No. (looked up with the Reference No. column filter when not on screen). */
export async function saopRow(page: Page, text: string): Promise<Locator> {
  let r = rows(page).filter({ hasText: text }).first();
  if (!(await r.count())) {
    const dd = await openColumnFilter(page, 'Reference No.');
    await dd.locator('input').first().fill(text);
    await dd.locator('button[id^="button_search_column_"]').or(dd.getByRole('button', { name: 'Search', exact: true })).first().click();
    await settle(page, 1500);
    r = rows(page).filter({ hasText: text }).first();
  }
  await expect(r, `ไม่พบรายการ ${text} ใน Ship Agent Operator`).toBeVisible({ timeout: 15000 });
  return r;
}

/** Click the status shown in the TCD / MD / Port cell: opens the Timeline modal. */
export async function openTimeline(page: Page, row: Locator, unit: 'TCD' | 'MD' | 'Port' = 'TCD'): Promise<Locator> {
  const cell = row.locator(':scope > td').nth(col(unit));
  await cell.locator('span, div, button').filter({ hasText: /^(Draft|Sent|Accept|Partial Accept|Error|Cancel)$/ }).last().click();
  const dlg = page.locator('.ant-modal-content:visible').filter({ hasText: 'Timeline' }).last();
  await expect(dlg, 'คลิกสถานะแล้วต้องเปิด Modal Timeline').toBeVisible({ timeout: 15000 });
  await settle(page, 600);
  return dlg;
}

// ---------------------------------------------------------------------------------------------
// Add / edit page (ข้อมูลเรือ / ตัวแทน → รายการ Container Operator → สรุป)
// ---------------------------------------------------------------------------------------------
export async function openAdd(page: Page) {
  test.info().setTimeout(Math.max(test.info().timeout, 240_000));
  await login(page);
  await gotoRetry(page, saopUrl('/mgt/add'));
  await expect(page.locator('#sao-inbound-rcn-no')).toBeVisible({ timeout: 30000 });
  await settle(page, 800);
}

/** Fill RCN and press ดึงข้อมูล RCN; confirms a "ถูกนำไปใช้งานแล้ว" question. Returns the alert text, if any. */
export async function fetchRcn(page: Page, rcn = RCN): Promise<string> {
  await page.locator('#sao-inbound-rcn-no').fill(rcn);
  await page.getByRole('button', { name: 'ดึงข้อมูล RCN' }).click();
  await settle(page, 2000);
  const shown = (await messages(page).allInnerTexts()).join(' | ').replace(/\s+/g, ' ');
  const confirm = alertBox(page).getByRole('button', { name: 'ยืนยัน' });
  if (await confirm.count()) { await confirm.click(); await settle(page, 2000); }
  return shown;
}

export async function pickShipAgent(page: Page) {
  const sa = page.locator('#sao-inbound-ship-agent-tax-number');
  if ((await sa.isDisabled()) || (await sa.inputValue())) return;
  await sa.click({ force: true });
  const opt = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option').first();
  await expect(opt, 'ต้องมีรายชื่อ Ship Agent ให้เลือก').toBeVisible({ timeout: 15000 });
  await opt.click();
  await page.waitForTimeout(500);
}

export async function saveSaop(page: Page) {
  await dismissAlert(page);
  await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click();
  await settle(page, 2500);
}

export async function refOnPage(page: Page): Promise<string> {
  const t = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
  return (t.match(/Reference No\.:\s*([A-Z]{2}-?[A-Z0-9]+)/) || ['', ''])[1];
}

/** Create and save our own Draft SAOPER. Returns its Reference No. and edit URL. */
export async function createSaopDraft(page: Page, opts: { rcn?: string | null } = {}) {
  await openAdd(page);
  if (opts.rcn !== null) await fetchRcn(page, opts.rcn ?? RCN);
  await pickShipAgent(page);
  await saveSaop(page);
  await expect(page, 'บันทึกแล้วต้องไปหน้าแก้ไข').toHaveURL(/\/mgt\/edit\//, { timeout: 30000 });
  await expect.poll(() => refOnPage(page), { timeout: 15000 }).toMatch(/^DF-SAOPER\d{12}$/);
  const ref = await refOnPage(page);
  test.info().annotations.push({ type: 'data', description: `สร้าง Draft ของชุดทดสอบ ${ref}` });
  return { ref, url: page.url() };
}

export async function goStep(page: Page, name: 'ข้อมูลเรือ / ตัวแทน' | 'รายการ Container Operator' | 'สรุป') {
  await dismissAlert(page);
  await page.getByRole('button', { name, exact: true }).first().click();
  await settle(page, 1500);
}

export const operatorPopup = (page: Page) => page.locator('.ant-modal-content:visible').filter({ hasText: 'รายละเอียด Operator' }).last();

export type Oper = { pick?: number; name?: string; gw?: string; pkg?: string; bl?: string; cont?: string };

async function pickIn(page: Page, id: string, text: string) {
  const input = page.locator('#' + id);
  await input.click({ force: true });
  await input.fill(text);
  const o = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option').filter({ hasText: text });
  await expect(o.first(), `ไม่มีตัวเลือก ${text}`).toBeVisible({ timeout: 15000 });
  await o.first().click();
  await page.waitForTimeout(300);
}

/** Open "เพิ่ม Operator" and fill it (the operator select fills tax / branch / name). Does not press save. */
export async function fillOperator(page: Page, o: Oper = {}) {
  await page.getByRole('button', { name: /เพิ่ม Operator/ }).click();
  await expect(operatorPopup(page)).toBeVisible();
  const opts = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option');
  for (let i = 0; i < 3 && !(await opts.first().isVisible()); i++) {   // the list sometimes opens only on a second click
    await page.locator('#saoper-container-operator').click({ force: true });
    await opts.first().waitFor({ state: 'visible', timeout: 5000 }).catch(() => {});
  }
  await expect(opts.first(), 'ต้องมีรายชื่อ Container Operator ให้เลือก').toBeVisible({ timeout: 10000 });
  await opts.nth(o.pick ?? 0).click();
  await page.waitForTimeout(500);
  if (o.name !== undefined) await page.locator('#input_text_saoper-operatorName').fill(o.name);
  const gw = page.locator('#input_numberformat_saoper-totalGrossWeight');
  await gw.fill('');
  await gw.pressSequentially(o.gw ?? '5000');
  await pickIn(page, 'saoper-weight-unit', 'KGM');
  await page.locator('#input_numberformat_saoper-totalPackageAmount').fill(o.pkg ?? '100');
  await pickIn(page, 'saoper-package-unit', 'PK');
  await page.locator('#input_numberformat_saoper-hblCount').fill(o.bl ?? '1');
  await page.locator('#input_numberformat_saoper-containerCount').fill(o.cont ?? '1');
}

export async function addOperator(page: Page, o: Oper = {}) {
  await fillOperator(page, o);
  await operatorPopup(page).getByRole('button', { name: /^(save )?บันทึก$/ }).click();
  await settle(page, 1500);
}

/** Operator rows of the รายการ Container Operator step, as text. */
export async function operatorRows(page: Page): Promise<string[]> {
  return (await rows(page).allInnerTexts()).map(t => t.replace(/\s+/g, ' ').trim()).filter(t => /^\d+ /.test(t));
}

/**
 * Open the suite's own Draft for an RCN on its edit page (created the first time), with at least `operators` Container
 * Operators saved. Reusing it keeps the suite runnable again and again: each RCN can carry only one SAOPER.
 */
export async function ownDraft(page: Page, rcn = MAIN_RCN, operators = 0) {
  await openSaop(page);
  await search(page, rcn);
  // a Draft keeps DF-SAOPER… until its first send; after a send that did not go through it keeps its real number (HECE…)
  const texts = await rows(page).allInnerTexts();
  const at = texts.findIndex(t => t.includes(rcn) && /DF-SAOPER|\bDraft\b/.test(t));
  const row = rows(page).nth(Math.max(at, 0));
  let created = false;
  if (at >= 0) {
    await rowItem(page, row, 'Edit');
    await expect(page, 'ต้องเปิดหน้าแก้ไข Draft').toHaveURL(/\/mgt\/edit\//, { timeout: 30000 });
    await expect.poll(() => refOnPage(page), { timeout: 20000 }).toMatch(OWN_REF);
  } else {
    await createSaopDraft(page, { rcn });
    created = true;
  }
  const ref = await refOnPage(page);
  const url = page.url();
  test.info().annotations.push({ type: 'data', description: `${created ? 'สร้าง' : 'ใช้'} Draft ของชุดทดสอบ ${ref} (RCN ${rcn})` });
  if (operators > 0) {
    await goStep(page, 'รายการ Container Operator');
    const have = (await operatorRows(page)).length;
    for (let i = have; i < operators; i++) await addOperator(page, { pick: i });
    if (have < operators) { await saveSaop(page); await dismissAlert(page); }
  }
  return { ref, url, created };
}

/** The suite's Draft with Container Operators (RCN MAIN_RCN). */
export async function readySaop(page: Page, operators = 1) { return ownDraft(page, MAIN_RCN, operators); }

/** The suite's Draft without any Container Operator (RCN EMPTY_RCN). */
export async function emptySaop(page: Page) {
  const d = await ownDraft(page, EMPTY_RCN, 0);
  await goStep(page, 'รายการ Container Operator');
  expect(await operatorRows(page), `Draft ${d.ref} ต้องยังไม่มี Container Operator`).toEqual([]);
  await goStep(page, 'ข้อมูลเรือ / ตัวแทน');
  return d;
}

/** Totals of the operator rows: BL, containers, gross weight (KGM) and packages (PK). */
export function operatorTotals(lines: string[]) {
  const t = { n: 0, bl: 0, cont: 0, gw: 0, pkg: 0 };
  for (const l of lines) {
    const m = l.match(/ (\d+) (\d+) (?:\S+ ){3}([\d,]+(?:\.\d+)?) KGM ([\d,]+) PK/);
    if (!m) continue;
    t.n++; t.bl += +m[1]; t.cont += +m[2]; t.gw += +m[3].replace(/,/g, ''); t.pkg += +m[4].replace(/,/g, '');
  }
  return t;
}

/** Press ตรวจสอบความถูกต้อง SAOPER: the result window text, and the panel after it is closed. */
export async function validateSaop(page: Page) {
  await dismissAlert(page);
  await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง SAOPER' }).click();
  await settle(page, 2500);
  const result = (await page.locator('.ant-modal-content:visible, .alert-overlay:visible').allInnerTexts()).join(' ## ').replace(/\s+/g, ' ');
  await page.keyboard.press('Escape');
  await settle(page, 800);
  await dismissAlert(page);
  const panel = ((await page.locator('body').innerText()).replace(/\s+/g, ' ').match(/ตรวจสอบความถูกต้อง SAOPER ตรวจสอบล่าสุด:.*?ผลการตรวจสอบ:\s*\S+/) || [''])[0];
  return { result, panel };
}

export type SaopSend = { confirm: string; answered: boolean; ok: boolean; error: string; recipients: string[]; message: string };

/** Press ส่งข้อมูล on the MGT page or in a list row, confirm, and wait for the e_custom/submit answer. */
export async function sendSaop(page: Page, from: Locator | 'page', waitMs = 120_000): Promise<SaopSend> {
  if (from === 'page') await page.getByRole('button', { name: 'ส่งข้อมูล', exact: true }).first().click();
  else await rowItem(page, from, 'ส่งข้อมูล');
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

export function skipIfNoAnswer(r: SaopSend) {
  const down = !r.answered || /timeout|ECONN|ETIMEDOUT|socket hang up|Network Error|Bad Gateway|503|504/i.test(`${r.error} ${r.message}`);
  test.skip(down, `BLOCKED: ระบบทดสอบส่งต่อ Ezybus ไม่ได้ — ${r.error || r.message} (ส่งไป ${r.recipients.join(', ')})`);
}

/** Dates of a Timeline text, in the order shown. */
export function timelineDates(text: string) {
  return [...text.matchAll(/(\d{2})-(\d{2})-(\d{4}) (\d{2}):(\d{2})/g)].map(m => new Date(+m[3], +m[2] - 1, +m[1], +m[4], +m[5]).getTime());
}
