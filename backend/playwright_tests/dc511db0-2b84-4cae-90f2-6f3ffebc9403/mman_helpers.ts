import { test, expect, Page, Locator, Download } from '@playwright/test';
import { login, BASE_URL } from './spectra_auth';

// Shared steps for the Master Sea Cargo Manifest (MMAN) specs, written against the real
// EzySuite screens (Manifest › Sea Manifest › Inbound/Outbound (VSED) › Master Sea Cargo Manifest).
export type Dir = 'inbound' | 'outbound';

export function listUrl(dir: Dir = 'inbound'): string {
  return new URL(`manifest/sea_manifest/${dir}/master_sea_cargo_manifest`, BASE_URL).toString();
}

export const rows = (page: Page) => page.locator('tbody tr.ant-table-row');
// visible rows only: hidden tables (another step, a closed picker) may hold the same text
export const rowOf = (page: Page, text: string | RegExp) => rows(page).filter({ hasText: text, visible: true }).first();
export const alertBox = (page: Page) => page.locator('.alert-overlay:visible');
export const openMenu = (page: Page) => page.locator('.ant-dropdown:not(.ant-dropdown-hidden) .ant-dropdown-menu');
export const modal = (page: Page) => page.locator('.ant-modal-content:visible, .ant-drawer-content:visible').last();

/** page.goto that retries when a single-page app aborts the navigation (net::ERR_ABORTED). */
export async function gotoRetry(page: Page, url: string) {
  for (let i = 0; i < 4; i++) {
    try { await page.goto(url, { waitUntil: 'domcontentloaded' }); return; }
    catch (e) {
      // right after login the app redirects itself and aborts our navigation
      if (i === 3 || !/ERR_ABORTED|interrupted by another navigation/.test(String(e))) throw e;
      await page.waitForLoadState('domcontentloaded').catch(() => {});
      await page.waitForTimeout(1500);
    }
  }
}

export async function settle(page: Page, ms = 800) {
  await page.waitForLoadState('networkidle', { timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(ms);
}

/** Log in and open the MMAN list of one direction; waits for the first data row. */
export async function openList(page: Page, dir: Dir = 'inbound') {
  await login(page);
  await gotoRetry(page, listUrl(dir));
  await expect(page.getByRole('heading', { name: new RegExp(`Master Sea Cargo Manifest \\(${dir === 'inbound' ? 'Inbound' : 'Outbound'}\\)`) }).first()).toBeVisible({ timeout: 30000 });
  await expect(rows(page).first()).toBeVisible({ timeout: 30000 });
}

/** Click a status chip ("Draft: 14") and return its count. */
export async function filterStatus(page: Page, status: string): Promise<number> {
  const chip = page.getByRole('button', { name: new RegExp(`^${status}: \\d+$`) });
  const count = Number(((await chip.innerText()).match(/(\d+)\s*$/) || ['', '0'])[1]);
  await chip.click();
  await settle(page);
  return count;
}

export async function statusCount(page: Page, status: string): Promise<number> {
  const t = await page.getByRole('button', { name: new RegExp(`^${status}: \\d+$`) }).innerText();
  return Number((t.match(/(\d+)\s*$/) || ['', '0'])[1]);
}

/** Open the "⋮" Action menu of a row and return the item texts. */
export async function rowMenuItems(page: Page, row: Locator): Promise<string[]> {
  await row.locator('td').last().locator('button, [role=button], svg, span').first().click();
  const menu = openMenu(page);
  await expect(menu).toBeVisible();
  return (await menu.locator('.ant-dropdown-menu-item').allInnerTexts()).map(s => s.trim());
}

export async function closeMenu(page: Page) {
  await page.keyboard.press('Escape');
  await page.mouse.click(700, 110);
  await expect(openMenu(page)).toHaveCount(0);
}

export async function rowAction(page: Page, row: Locator, item: string) {
  const items = await rowMenuItems(page, row);
  if (!items.some(t => t === item)) {
    // without this the click waits for the whole test timeout (5 min in E2E) and the run looks stuck
    await closeMenu(page);
    throw new Error(`เมนูของแถวไม่มีคำสั่ง "${item}" (มี: ${items.join(', ') || '-'})`);
  }
  await openMenu(page).locator('.ant-dropdown-menu-item').filter({ hasText: new RegExp(`^\\s*${escapeRe(item)}\\s*$`) }).first().click();
}

/** Row action that downloads a file. */
export async function rowDownload(page: Page, row: Locator, item: string): Promise<Download> {
  const dl = page.waitForEvent('download', { timeout: 30000 });
  await rowAction(page, row, item);
  return dl;
}

/** Steps on the MGT page: ข้อมูล Manifest / รายการ B/L / ตู้สินค้าใน B/L / สรุป / ตัดบัญชี */
export async function goStep(page: Page, name: string) {
  await page.getByRole('button', { name, exact: true }).first().click();
  await settle(page, 1000);
}

export function escapeRe(s: string) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

export async function readDownload(dl: Download): Promise<Buffer> {
  const p = await dl.path();
  const fs = require('fs');
  return fs.readFileSync(p);
}

/** Read the "STATUS RTC" cards on the รายการ B/L step. */
export async function blCards(page: Page) {
  const text = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
  const num = (re: RegExp) => { const m = text.match(re); return m ? Number(m[1].replace(/,/g, '')) : NaN; };
  return {
    totalBL: num(/Total B\/L\s*([\d,]+)/),
    totalContainer: num(/Total Container\s*([\d,]+)/),
    totalPackage: num(/Total Package\s*([\d,.]+)/),
    grossWeight: num(/Gross Weight\s*([\d,.]+)\s*KGM/),
    measurement: num(/Measurement\s*([\d,.]+)\s*MTQ/),
  };
}

/** Fill the RCN on the Add page and fetch it; accepts the "already used" confirmation. */
export async function fetchRcn(page: Page, rcn: string, dir: Dir = 'inbound') {
  const input = page.locator(`#mscm-${dir}-rcn-no`);
  await input.fill(rcn);
  await page.getByRole('button', { name: 'ดึงข้อมูล RCN' }).click();
  const confirm = alertBox(page).getByRole('button', { name: 'ยืนยัน' });
  const vessel = page.locator(`#mscm-${dir}-vessel-name`);
  await expect.poll(async () => (await confirm.count()) > 0 || (await vessel.inputValue()) !== '' ||
    (await alertBox(page).count()) > 0, { timeout: 20000 }).toBeTruthy();
  if (await confirm.count()) await confirm.click();
}

/** The RCN of the first row of a list (real data, so new drafts always use a known VSED). */
/** Outbound VSED still inside the 48-hour window (KUO JANE KM005E, ETD 19-12-2026). */
export const RCN_OUT = '22691203100000011';
/** Outbound B/L defaults: Cargo Movement O needs Shipper Country TH. */
export const OUT_BL = { pol: 'THLCH', pod: 'CNSHA', shipperCountry: 'TH', consigneeCountry: 'CN' };

export async function firstRcn(page: Page): Promise<string> {
  const text = await rows(page).first().innerText();
  const m = text.match(/\b(\d{17})\b/);
  if (!m) throw new Error('ไม่พบเลข RCN ในแถวแรกของตาราง');
  return m[1];
}

/** Create our own Draft MMAN (Save on step 1). Returns its Reference No. and the edit URL. */
export async function createDraft(page: Page, rcn: string, dir: Dir = 'inbound'): Promise<{ ref: string; url: string }> {
  test.info().setTimeout(Math.max(test.info().timeout, 300_000));
  await settle(page, 500);
  await gotoRetry(page, listUrl(dir) + '/mgt/add');
  await expect(page.locator(`#mscm-${dir}-rcn-no`)).toBeVisible({ timeout: 30000 });
  await fetchRcn(page, rcn, dir);
  await expect(page.locator(`#mscm-${dir}-vessel-name`)).not.toHaveValue('', { timeout: 20000 });
  await page.waitForTimeout(1500);
  const late = page.getByText(/เกินกำหนด 48 ชั่วโมง/).first();
  if (await late.isVisible()) throw new Error(`RCN ${rcn} เกินกรอบ 48 ชม. หลัง ETA/ETD แล้ว ระบบไม่ให้บันทึก — ต้องใช้ RCN ที่ยังอยู่ในกรอบเวลา`);
  // The system fills Container Operator Tax Number / Branch (required) from the logged-in company;
  // when it is slow they are still empty, and saving then is refused. Wait for the system to fill
  // them (as a user would see) instead of typing values, so a real gap in the system still fails.
  for (const field of ['container-oper-tax', 'container-oper-branch']) {
    const box = page.locator(`#mscm-${dir}-${field}`);
    if (await box.count()) {
      await expect(box, `ระบบต้องเติม ${field === 'container-oper-tax' ? 'Container Operator Tax Number' : 'Container Operator Branch'} `
        + 'จากบริษัทที่ login อยู่ให้อัตโนมัติก่อนบันทึก').not.toHaveValue('', { timeout: 30000 });
    }
  }
  await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click();
  await page.waitForURL(/\/mgt\/edit\//, { timeout: 30000 }).catch(() => {});
  if (!/\/mgt\/edit\//.test(page.url())) {
    // say why the system refused, so the failure shows whether the system or the input is wrong
    const shown = (await page.locator('.ant-message, .ant-notification, .ant-form-item-explain-error, .alert-overlay:visible, '
      + '[role="alert"], [role="dialog"]:visible, .swal2-popup').allInnerTexts())
      .map(t => t.replace(/\s+/g, ' ').trim()).filter(Boolean);
    test.info().annotations.push({ type: 'evidence', description: `กดบันทึกแล้วยังอยู่ที่ ${page.url()} · ข้อความ: ${shown.join(' / ') || '-'}` });
    expect(page.url(), `บันทึก Draft MMAN แล้วต้องไปหน้า Edit (ข้อความจากระบบ: ${shown.join(' / ') || '-'})`).toMatch(/\/mgt\/edit\//);
  }
  await settle(page, 1200);
  const ref = await fixedRef(page);
  return { ref, url: page.url() };
}

/** "Reference No.:" in the right-hand ข้อมูลคงที่ panel. */
export async function fixedRef(page: Page): Promise<string> {
  let ref = '';
  await expect.poll(async () => {
    const t = await page.locator('body').innerText();
    ref = ((t.match(/Reference No\.:\s*([A-Z0-9-]+)/) || [])[1] || '').trim();
    return ref;
  }, { timeout: 20000 }).toMatch(/^[A-Z]/);
  return ref;
}

/** Pick an option of an Ant Design select by its input id. */
export async function antSelect(page: Page, scope: Locator, id: string, text: string) {
  const input = scope.locator(`#${id}`);
  await input.click({ force: true });
  await input.fill(text);
  const opt = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option:visible');
  await expect(opt.first()).toBeVisible({ timeout: 15000 });
  const exact = opt.filter({ hasText: text });
  await ((await exact.count()) ? exact.first() : opt.first()).click();
  await expect(page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden):visible')).toHaveCount(0, { timeout: 5000 }).catch(() => page.keyboard.press('Escape'));
}

export type BL = { no: string; weight: string; pkg?: string; consignee?: string; pod?: string; pol?: string;
  shipperCountry?: string; consigneeCountry?: string };

/** Fill the B/L tab of the "เพิ่ม Bill of Lading" modal (the freight tab is left empty). */
export async function fillBL(page: Page, bl: BL) {
  const m = modal(page);
  await m.locator('#mscm-bl-billNo').fill(bl.no);
  await antSelect(page, m, 'mscm-bl-loadingPort', bl.pol || 'CNSHA');
  await antSelect(page, m, 'mscm-bl-dischargePort', bl.pod || 'THBKK');
  await antSelect(page, m, 'mscm-bl-cargoMovement', 'O');
  await antSelect(page, m, 'mscm-bl-cargoType', '1');
  await m.locator('#mscm-bl-shipper-name').fill('SPECTRA QA SHIPPER CO., LTD.');
  await antSelect(page, m, 'mscm-bl-shipper-country', bl.shipperCountry || 'CN');
  await m.locator('#mscm-bl-consignee-name').fill(bl.consignee || 'SPECTRA QA CONSIGNEE CO., LTD.');
  await antSelect(page, m, 'mscm-bl-consignee-country', bl.consigneeCountry || 'TH');
  await m.locator('#mscm-bl-grossWeight').fill(bl.weight);
  await antSelect(page, m, 'mscm-bl-weightUnit', 'KGM');
  await m.locator('#mscm-bl-packageAmount').fill(bl.pkg || '10');
  await antSelect(page, m, 'mscm-bl-packageUnit', 'PK');
  await m.locator('#mscm-bl-shippingMarks').fill('SPECTRA/QA');
  await m.locator('#mscm-bl-goodsDescription').fill('SPECTRA QA TEST GOODS');
}

/** Add one B/L on the รายการ B/L step and wait until it shows in the table. */
export async function addBL(page: Page, bl: BL) {
  await page.getByRole('button', { name: 'เพิ่ม B/L' }).first().click();
  await expect(modal(page)).toBeVisible();
  await fillBL(page, bl);
  await modal(page).getByRole('button', { name: 'บันทึก B/L' }).click();
  await expect(rowOf(page, bl.no)).toBeVisible({ timeout: 30000 });
}

/** A B/L number nobody else uses: SQA + time stamp. */
export function uniqueBL(tag = ''): string {
  return ('SQA' + tag + Date.now().toString(36) + Math.floor(Math.random() * 1296).toString(36)).toUpperCase().slice(0, 20);
}

/** Press the page's บันทึก (persists pending B/L / container changes) and accept a confirmation. */
export async function saveMgt(page: Page) {
  await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click();
  await page.waitForTimeout(1500);
  const ok = alertBox(page).getByRole('button', { name: /^(ยืนยัน|ตกลง)$/ });
  if (await ok.count()) await ok.first().click();
  await settle(page, 1500);
  // a rejected save must stop the test here: carrying on, the next step waits for a row that never
  // comes until the test times out (5 min) and the run looks stuck
  const failed = page.locator('.ant-message, .ant-notification').filter({ hasText: /ไม่สำเร็จ/ });
  if (await failed.count()) {
    const msg = (await failed.first().innerText()).replace(/\s+/g, ' ').trim();
    throw new Error(`บันทึก MMAN ไม่สำเร็จ — ระบบแจ้ง: ${msg}`);
  }
}

/** Batch Delete B/L: tick the given B/L in the dialog, press Delete (n), accept any confirmation. */
export async function batchDeleteBL(page: Page, blNos: string[]) {
  await page.getByRole('button', { name: 'Batch Delete' }).first().click();
  const dlg = page.locator('.ant-modal-content:visible').filter({ hasText: 'Batch Delete' }).last();
  await expect(dlg).toBeVisible();
  for (const no of blNos) {
    await dlg.locator('tbody tr.ant-table-row').filter({ hasText: no }).first().locator('.ant-checkbox').first().click();
  }
  await dlg.getByRole('button', { name: new RegExp(`Delete \\(${blNos.length}\\)$`) }).click();
  await page.waitForTimeout(1200);
  const ok = page.locator('.alert-overlay:visible, .ant-modal-content:visible, .ant-popconfirm:visible')
    .getByRole('button', { name: /^(ยืนยัน|ตกลง|ลบ|Delete|Confirm|OK)$/ });
  if (await ok.count()) await ok.first().click();
  await settle(page, 1500);
}

/** A container number with a valid ISO 6346 check digit, e.g. SQAU1234565. */
let lastSerial = 0;
export function isoContainer(owner = 'SQAU'): string {
  const n = Math.max(Date.now() % 1000000, (lastSerial + 1) % 1000000);   // never twice in a row
  lastSerial = n;
  const serial = String(n).padStart(6, '0');
  return owner + serial + isoCheckDigit(owner + serial);
}

function isoCheckDigit(s: string): string {
  const val = (c: string) => {
    if (/\d/.test(c)) return Number(c);
    const v = c.charCodeAt(0) - 55;              // A=10 … Z=35, skipping multiples of 11
    return v + Math.floor((v - 1) / 10);
  };
  let sum = 0;
  for (let i = 0; i < 10; i++) sum += val(s[i]) * Math.pow(2, i);
  return String((sum % 11) % 10);
}

/** True when a container number's last digit is its ISO 6346 check digit (the MMAN save checks it). */
export function isoValid(no: string): boolean {
  return /^[A-Z]{4}\d{7}$/.test(no) && isoCheckDigit(no.slice(0, 10)) === no[10];
}

/** In the B/L dialog's ตู้สินค้า tab: pull CLIS containers and move the first `n` into this B/L. */
export async function pullFromClis(page: Page, n = 1): Promise<string[]> {
  const m = modal(page);
  await m.getByRole('tab', { name: /ตู้สินค้า/ }).click();
  await m.getByRole('button', { name: 'ดึงจาก CLIS' }).click();
  const cards = m.getByRole('button', { name: /^[A-Z]{4}\d{7}\s/ });
  await expect(cards.first()).toBeVisible({ timeout: 20000 });
  // CLIS may hold numbers with a wrong check digit (other testers' data): the MMAN save rejects them
  // ("Invalid Container Number"), so take valid ones only
  const picked: string[] = [];
  const total = await cards.count();
  for (let i = 0; i < total && picked.length < n; i++) {
    const card = cards.nth(i);
    const no = ((await card.innerText()).match(/^[A-Z]{4}\d{7}/) || [''])[0];
    if (!isoValid(no)) continue;
    picked.push(no);
    await card.click();
  }
  if (picked.length < n) throw new Error(`ตู้ใน CLIS ที่เลขถูกต้องตาม ISO 6346 มีไม่พอ (ต้องการ ${n}, พบ ${picked.length} จาก ${total})`);
  // the ← button moves the selected cards into "ตู้สินค้าของ B/L นี้"
  await m.locator('button').filter({ hasText: new RegExp(`^\\s*${n}\\s*$`) }).first().click();
  await expect(m.getByRole('tab', { name: new RegExp(`ตู้สินค้า\\s*${n}`) })).toBeVisible({ timeout: 10000 });
  return picked;
}

/** Step ตู้สินค้าใน B/L lists every CLIS container of the RCN, 10 a page: page through it to the container's row. */
export async function containerRow(page: Page, no: string, maxPages = 30): Promise<Locator> {
  const row = rowOf(page, no);
  await expect(rows(page).filter({ visible: true }).first()).toBeVisible({ timeout: 30000 });
  for (let i = 0; i < maxPages; i++) {
    if (await row.isVisible()) return row;
    const next = page.locator('.ant-pagination:visible .ant-pagination-next').last();
    if (!(await next.count()) || (await next.getAttribute('class'))?.includes('disabled')) break;
    await next.click();
    await settle(page, 800);
  }
  await expect(row, `ไม่พบตู้ ${no} ในขั้นตู้สินค้าใน B/L`).toBeVisible();
  return row;
}

/** In the B/L dialog's ตู้สินค้า tab: add a container by hand. */
export async function addManualContainer(page: Page, no: string) {
  const m = modal(page);
  await m.getByRole('tab', { name: /ตู้สินค้า/ }).click();
  await m.getByRole('button', { name: 'เพิ่มตู้' }).click();
  const c = page.locator('.ant-modal-content:visible').filter({ hasText: /เพิ่มตู้สินค้าที่/ }).last();
  await expect(c).toBeVisible();
  await c.locator('#mscm-bl-container-containerNumber').fill(no);
  await antSelect(page, c, 'mscm-bl-container-status', '8');
  await antSelect(page, c, 'mscm-bl-container-cargoType', '1');
  await c.getByRole('button', { name: /^(save\s*)?บันทึก$/ }).click();
  await expect(c).toBeHidden({ timeout: 10000 });
}

/** Open "เพิ่ม B/L", fill the B/L tab, optionally add containers, then บันทึก B/L. */
export async function addBLWith(page: Page, bl: BL, opts: { clis?: number; manual?: string[] } = {}) {
  await page.getByRole('button', { name: 'เพิ่ม B/L' }).first().click();
  await expect(modal(page)).toBeVisible();
  await fillBL(page, bl);
  let clis: string[] = [];
  if (opts.clis) clis = await pullFromClis(page, opts.clis);
  for (const no of opts.manual || []) await addManualContainer(page, no);
  await modal(page).getByRole('button', { name: 'บันทึก B/L' }).click();
  await expect(rowOf(page, bl.no)).toBeVisible({ timeout: 30000 });
  return clis;
}

/** Row of our Reference No. in the list (searching by vessel would return many). */
export async function listRowOfRef(page: Page, ref: string, dir: Dir = 'inbound') {
  await settle(page, 1000);
  await gotoRetry(page, listUrl(dir));
  return findRow(page, ref);
}

/** A row of the list. Tries the loaded rows (scrolling for more), then the page's search box
 *  ("ค้นหาด้วย Vessel Name / Callsign / Voyage No.") with `search` or `text`. */
export async function findRow(page: Page, text: string | RegExp, search?: string): Promise<Locator> {
  const row = rowOf(page, text);
  await expect(rows(page).first()).toBeVisible({ timeout: 30000 });
  for (let i = 0; i < 4 && (await row.count()) === 0; i++) {
    await rows(page).last().scrollIntoViewIfNeeded();
    await page.mouse.wheel(0, 5000);
    await settle(page, 700);
  }
  if ((await row.count()) === 0) {
    const box = page.getByPlaceholder(/ค้นหาด้วย Vessel Name/);
    for (const term of [search, typeof text === 'string' ? text : undefined].filter(Boolean) as string[]) {
      await box.fill(term);
      await page.getByRole('button', { name: 'Search', exact: true }).click();
      await settle(page, 1200);
      if (await row.count()) break;
    }
  }
  await expect(row, `ไม่พบแถว "${text}" ในตาราง`).toBeVisible();
  return row;
}

/** A button by its visible text; Ant icons add a word before or after it ("ถัดไป right", "save บันทึก"). */
export function btn(scope: Page | Locator, text: string): Locator {
  return scope.getByRole('button', { name: new RegExp(`^([\\w-]+\\s+)?${escapeRe(text)}(\\s+[\\w-]+)?$`) });
}

/** Import an Excel/CSV/EDI/XML file through the 4-step wizard on the รายการ B/L step.
 *  Returns the text of the check step (3) and of the result step (4). `flagBad` keeps
 *  incomplete B/L (flagged in MGT) instead of refusing the file. */
export async function importFile(page: Page, file: string, opts: { flagBad?: boolean; sameKeys?: boolean } = {}) {
  await btn(page, 'Import Excel / CSV / EDI / XML').first().click();
  const dlg = page.locator('.ant-modal-content:visible').filter({ hasText: 'นำเข้าไฟล์' }).last();
  await expect(dlg).toBeVisible();
  // A file made from a recipe gets new B/L numbers for every import (the site skips B/L numbers
  // already used by another draft of the same RCN); sameKeys keeps the file as it is.
  const fresh = opts.sameKeys ? null : freshCopy(file);
  await page.locator('input[type=file]').setInputFiles(fresh || file);
  await expect(dlg).toContainText('ชีตที่พบ', { timeout: 20000 });
  await btn(dlg, 'ถัดไป').last().click();                         // 1 → 2 จับคู่คอลัมน์
  await btn(dlg, 'ตรวจสอบข้อมูล').last().click();                  // 2 → 3 ตรวจสอบข้อมูล
  await expect(dlg).toContainText(/B\/L ทั้งหมด/, { timeout: 30000 });
  const checkText = (await dlg.innerText()).replace(/\s+/g, ' ');
  if (opts.flagBad) await dlg.getByRole('button', { name: /^นำเข้าทั้งหมด แล้วติดธงแถวที่ผิด/ }).click();
  const go = dlg.getByRole('button', { name: /^([\w-]+\s+)?นำเข้า \d+ B\/L(\s+[\w-]+)?$/ });
  let resultText = '';
  if (await go.count() && await go.last().isEnabled()) {
    await go.last().click();
    await expect(dlg).toContainText('สรุปผลการนำเข้า', { timeout: 30000 });
    resultText = (await dlg.innerText()).replace(/\s+/g, ' ');
    await btn(dlg, 'ปิด').last().click();
  } else {
    await btn(dlg, 'ย้อนกลับ').last().click().catch(() => {});
    await page.keyboard.press('Escape');
  }
  await settle(page, 1000);
  return { checkText, resultText };
}

/** The open "ปรับข้อมูล … หลายใบพร้อมกัน" (Batch update) dialog. */
export const batchDialog = (page: Page) =>
  page.locator('.ant-modal-content:visible').filter({ hasText: /หลายใบพร้อมกัน/ }).last();

/** Pick the first option of an Ant select (by its search input) whose text matches `text`. */
export async function pickOption(page: Page, input: Locator, text: string) {
  await input.click({ force: true });
  await input.fill(text);
  const opt = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option:visible');
  await expect(opt.first()).toBeVisible({ timeout: 15000 });
  const hit = opt.filter({ hasText: text });
  await expect(hit.first(), `ไม่มีตัวเลือก "${text}" ในรายการ`).toBeVisible({ timeout: 10000 });
  await hit.first().click();
  await page.waitForTimeout(300);
}

/** Tick a field of the Batch update dialog and give it a value (text box or select). */
export async function batchField(page: Page, label: string, value: string) {
  const dlg = batchDialog(page);
  const cb = dlg.locator('label.ant-checkbox-wrapper').filter({ hasText: new RegExp(`^\\s*${escapeRe(label)}\\s*$`) }).first();
  await expect(cb, `ไม่มีฟิลด์ "${label}" ใน Batch update`).toBeVisible();
  if (!(await cb.locator('input').isChecked())) await cb.click();
  const item = cb.locator('xpath=ancestor::*[.//input[not(@type="checkbox")]][1]');
  const input = item.locator('input:not([type=checkbox])').first();
  if ((await input.getAttribute('type')) === 'search') await pickOption(page, input, value);
  else await input.fill(value);
}

/** Text drawn in an (uncompressed) PDF report: literal strings and the hex glyph strings of the
 *  embedded font (glyph id = character code - 29, as jsPDF writes them). */
export function pdfText(pdf: Buffer): string {
  const src = pdf.toString('latin1');
  const out: string[] = [];
  for (const m of src.matchAll(/(\((?:\\.|[^\\)])*\)|<[0-9a-fA-F]*>)\s*Tj/g)) {
    const s = m[1];
    if (s.startsWith('(')) out.push(s.slice(1, -1).replace(/\\(.)/g, '$1'));
    else out.push((s.slice(1, -1).match(/.{4}/g) || []).map(h => String.fromCharCode(parseInt(h, 16) + 29)).join(''));
  }
  return out.join('\n');
}

/** The B/L number written first in a B/L-step row. */
export async function blNoOf(row: Locator): Promise<string> {
  return ((await row.innerText()).trim().match(/^\S+/) || [''])[0];
}
/** B/L numbers of all rows on the B/L step. */
export async function blNos(page: Page): Promise<string[]> {
  return (await rows(page).allInnerTexts()).map(t => (t.trim().match(/^\S+/) || [''])[0]).filter(Boolean);
}

export type SendResult = {
  confirm: string;                      // text of the "ส่ง B/L … ใช่หรือไม่?" confirmation
  attempts: number;                     // e_custom/submit calls made
  ok: boolean;                          // the submit answer said success
  error: string;                        // its error, if any
  recipients: string[];                 // hubs in the order the request lists them
  skipValidation: boolean;
  message: string;                      // what the user is shown afterwards
};

/** Press ส่งข้อมูล (row menu, or `button` on the MGT page), confirm, and wait for the submit answer. */
export async function sendData(page: Page, from: Locator | 'page', waitMs = 180_000): Promise<SendResult> {
  let attempts = 0;
  const count = (r: any) => { if (/e_custom\/submit/.test(r.url())) attempts++; };
  page.on('request', count);
  if (from === 'page') await btn(page, 'ส่งข้อมูล').first().click();
  else await rowAction(page, from, 'ส่งข้อมูล');
  const box = page.locator('.ant-modal-content:visible, .alert-overlay:visible').filter({ hasText: /ใช่หรือไม่|ต้องการส่ง/ }).last();
  await expect(box).toBeVisible({ timeout: 15000 });
  const confirm = (await box.innerText()).replace(/\s+/g, ' ');
  const answer = page.waitForResponse(r => /e_custom\/submit/.test(r.url()), { timeout: waitMs }).catch(() => null);
  await box.getByRole('button', { name: /^(Confirm|ยืนยัน|ตกลง)$/ }).click();
  const resp = await answer;
  let body: any = {}, req: any = {};
  try { body = resp ? await resp.json() : {}; } catch { /* not json */ }
  try { req = JSON.parse(resp?.request().postData() || '{}'); } catch { /* not json */ }
  await settle(page, 1500);
  const message = (await page.locator('.ant-message, .ant-notification').allInnerTexts()).join(' | ').replace(/\s+/g, ' ');
  page.off('request', count);
  const d = body?.data || {};
  const firstErr = (d?.data?.results || []).find((x: any) => !x.success)?.error || (d.success === false ? d.message : '');
  return {
    confirm, attempts, ok: !!resp && resp.ok() && d.success !== false, error: firstErr || (resp ? '' : 'ไม่มีคำตอบจาก e_custom/submit'),
    recipients: (req.recipient || []).map((x: any) => x.name), skipValidation: !!req.skip_validation, message,
  };
}

/** Send our MMAN from its row in the list (the MGT page's own ส่งข้อมูล button stays inert right
 *  after a save; the row menu always asks for confirmation). */
export async function sendByRef(page: Page, ref: string, waitMs = 180_000): Promise<SendResult> {
  return sendData(page, await listRowOfRef(page, ref), waitMs);
}

/** Old name used by the 073-076 specs. */
export async function sendFromList(page: Page, row: Locator) { return sendData(page, row); }

/** The test site's Ezybus/hub does not answer (seen 14/12/2026: "timeout of 30000ms exceeded").
 *  A case that needs a real send to go through cannot run then: mark it blocked, with the evidence. */
export function skipIfHubDown(r: SendResult) {
  const down = !r.ok && /timeout|ECONN|ETIMEDOUT|socket hang up|Network Error|Bad Gateway|503|504/i.test(`${r.error} ${r.message}`);
  test.skip(down, `BLOCKED: ระบบทดสอบส่งต่อไป Ezybus ไม่ได้ — "${r.error || r.message}" (ส่งไป ${r.recipients.join(', ')})`);
}

/** Make our own Draft MMAN with 2 complete B/L, saved, ready to send. Saving gives it its real
 *  Reference No (e.g. HECE000000004) in place of the DF-MMAN… draft number: that one is returned. */
export async function readyDraft(page: Page, rcn = '23691203100000015', file = 'TIFFA-MMAN-Import-Template.xlsx'): Promise<string> {
  const { ref: draftRef } = await createDraft(page, rcn);
  await goStep(page, 'รายการ B/L');
  await importFile(page, `${__dirname}/test-files/${file}`, { flagBad: true });
  await expect(page.locator('tbody tr.ant-table-row').first()).toBeVisible();
  await saveMgt(page);
  await settle(page, 1000);
  const text = await page.locator('body').innerText();
  return (text.match(/\b[A-Z]{4}\d{9}\b/) || [draftRef])[0];
}


// ---------------------------------------------------------------------------------------------
// Fresh keys for a generated .xlsx, in memory: the recipe's last keys (test-file-recipes.json)
// are swapped for new ones in the worksheets and the workbook is zipped again.
// ---------------------------------------------------------------------------------------------
const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
  return t;
})();
function crc32(buf: Buffer): number {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
let lastTick = 0;
function newStem(oldStem: string): string {
  const prefix = oldStem.slice(0, oldStem.length - 6);
  const tick = Math.max(Math.floor(Date.now() / 100), lastTick + 1);
  lastTick = tick;
  return prefix + (tick % 36 ** 6).toString(36).toUpperCase().padStart(6, '0');
}

/** {name, mimeType, buffer} with new keys, or null when the file was not made from a recipe. */
export function freshCopy(file: string): { name: string; mimeType: string; buffer: Buffer } | null {
  const fs = require('fs'), path = require('path'), zlib = require('zlib');
  const name = path.basename(file);
  if (!/\.xlsx$/i.test(name)) return null;
  let recipes: any[] = [];
  try { recipes = JSON.parse(fs.readFileSync(path.join(__dirname, 'test-file-recipes.json'), 'utf-8')); } catch { return null; }
  const r = recipes.find(x => x && x.name === name);
  const keys: string[] = r?.last_keys || [];
  if (!keys.length) return null;
  // ISO 6346 container numbers are swapped whole (new serial and check digit); other keys keep
  // their 3-digit row number and get a new stem
  const iso = keys.every(k => /^[A-Z]{4}\d{7}$/.test(k));
  const swap = iso ? new Map(keys.map(k => [k, isoContainer(k.slice(0, 4))]))
    : new Map([...new Set<string>(keys.map(k => k.slice(0, -3)))].map(s => [s, newStem(s)]));
  const src: Buffer = fs.readFileSync(file);
  // central directory
  let eocd = src.length - 22;
  while (eocd >= 0 && src.readUInt32LE(eocd) !== 0x06054b50) eocd--;
  const count = src.readUInt16LE(eocd + 10);
  let cd = src.readUInt32LE(eocd + 16);
  const locals: Buffer[] = [], centrals: Buffer[] = [];
  let offset = 0;
  for (let i = 0; i < count; i++) {
    const method = src.readUInt16LE(cd + 10), csize = src.readUInt32LE(cd + 20);
    const nlen = src.readUInt16LE(cd + 28), xlen = src.readUInt16LE(cd + 30), clen = src.readUInt16LE(cd + 32);
    const lho = src.readUInt32LE(cd + 42);
    const fname = src.slice(cd + 46, cd + 46 + nlen);
    const dataAt = lho + 30 + src.readUInt16LE(lho + 26) + src.readUInt16LE(lho + 28);
    let data: Buffer = src.slice(dataAt, dataAt + csize);
    let raw: Buffer = method === 8 ? zlib.inflateRawSync(data) : data;
    if (/^xl\/worksheets\/[^/]+\.xml$/.test(fname.toString())) {
      let text = raw.toString('utf-8');
      for (const [a, b] of swap) text = text.split(a).join(b);
      raw = Buffer.from(text, 'utf-8');
    }
    const comp: Buffer = zlib.deflateRawSync(raw);
    const crc = crc32(raw);
    const lh = Buffer.alloc(30);
    lh.writeUInt32LE(0x04034b50, 0); lh.writeUInt16LE(20, 4); lh.writeUInt16LE(0, 6); lh.writeUInt16LE(8, 8);
    lh.writeUInt32LE(0, 10); lh.writeUInt32LE(crc, 14); lh.writeUInt32LE(comp.length, 18); lh.writeUInt32LE(raw.length, 22);
    lh.writeUInt16LE(fname.length, 26); lh.writeUInt16LE(0, 28);
    const ch = Buffer.alloc(46);
    ch.writeUInt32LE(0x02014b50, 0); ch.writeUInt16LE(20, 4); ch.writeUInt16LE(20, 6); ch.writeUInt16LE(0, 8); ch.writeUInt16LE(8, 10);
    ch.writeUInt32LE(0, 12); ch.writeUInt32LE(crc, 16); ch.writeUInt32LE(comp.length, 20); ch.writeUInt32LE(raw.length, 24);
    ch.writeUInt16LE(fname.length, 28); ch.writeUInt16LE(0, 30); ch.writeUInt16LE(0, 32); ch.writeUInt16LE(0, 34);
    ch.writeUInt16LE(0, 36); ch.writeUInt32LE(0, 38); ch.writeUInt32LE(offset, 42);
    locals.push(lh, fname, comp);
    centrals.push(ch, fname);
    offset += 30 + fname.length + comp.length;
    cd += 46 + nlen + xlen + clen;
  }
  const cdBuf = Buffer.concat(centrals);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(count, 8); end.writeUInt16LE(count, 10);
  end.writeUInt32LE(cdBuf.length, 12); end.writeUInt32LE(offset, 16);
  return { name, mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
           buffer: Buffer.concat([...locals, cdBuf, end]) };
}


/** BR-16: a container that came from CLIS cannot be changed. Passes when its row offers no Edit,
 *  or when the Edit dialog has the CLIS fields locked; fails with what could still be changed. */
export async function expectClisContainerLocked(page: Page, row: Locator) {
  const items = await rowMenuItems(page, row);
  if (!items.some(i => /^(Edit|แก้ไข)$/.test(i))) { await closeMenu(page); return `ไม่มีคำสั่ง Edit (${items.join(', ')})`; }
  await openMenu(page).locator('.ant-dropdown-menu-item').filter({ hasText: /^\s*(Edit|แก้ไข)\s*$/ }).first().click();
  const dlg = page.locator('.ant-modal-content:visible').last();
  await expect(dlg).toBeVisible();
  const no = dlg.locator('input[id*=containerNumber]').first();
  expect(await no.isEditable().catch(() => false), 'Container Number ของตู้ที่ดึงจาก CLIS ต้องแก้ไขไม่ได้').toBe(false);
  const cargo = dlg.locator('input[id*=cargoType]').first();
  if (await cargo.count()) await expect(cargo, 'Goods Cargo Type ของตู้ที่ดึงจาก CLIS ต้องแก้ไขไม่ได้').toBeDisabled();
  return 'ช่องแก้ไขถูกปิด';
}
