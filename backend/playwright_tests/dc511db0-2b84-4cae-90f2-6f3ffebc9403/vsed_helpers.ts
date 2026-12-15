import { test, expect, Page, Locator } from '@playwright/test';
import { login, BASE_URL } from './spectra_auth';
import { rows, settle, gotoRetry, rowMenuItems, closeMenu, openMenu, escapeRe, alertBox } from './mman_helpers';

// Shared steps for the Vessel Schedule (VSED) specs, written against the real EzySuite screens
// (Manifest › Sea Manifest › Inbound/Outbound (VSED) › Vessel Schedule).
export type Dir = 'inbound' | 'outbound';
export { rows, settle, gotoRetry, rowMenuItems, closeMenu, openMenu, alertBox, login };

export const vsedUrl = (dir: Dir = 'inbound', sub = '') =>
  new URL(`manifest/sea_manifest/${dir}/vessel_schedule${sub}`, BASE_URL).toString();

/** Status chips on top of the list ("Draft: 7", "Pre Arrival Accept: 46", …). */
export const CHIPS = ['Draft', 'Error', 'Sent', 'Pre Arrival Accept', 'Close Vessel', 'Cancel'];

export async function openVsed(page: Page, dir: Dir = 'inbound') {
  await login(page);
  const heading = page.getByRole('heading', { name: `Vessel Schedule (${dir === 'inbound' ? 'Inbound' : 'Outbound'})` });
  await gotoRetry(page, vsedUrl(dir));
  // right after login the app may still redirect itself to Home: open the list again once
  if (!(await heading.waitFor({ timeout: 10000 }).then(() => true, () => false)) || !page.url().includes('vessel_schedule')) {
    await settle(page, 1000);
    await gotoRetry(page, vsedUrl(dir));
  }
  await expect(heading).toBeVisible({ timeout: 30000 });
  await expect(rows(page).first()).toBeVisible({ timeout: 30000 });
  await settle(page, 800);
}

export async function chipCount(page: Page, status: string): Promise<number> {
  const t = await page.getByRole('button', { name: new RegExp(`^${escapeRe(status)}: \\d+$`) }).innerText();
  return Number((t.match(/(\d+)\s*$/) || ['', '0'])[1]);
}

/** Click a status chip; returns the count it shows. */
export async function clickChip(page: Page, status: string): Promise<number> {
  const n = await chipCount(page, status);
  await page.getByRole('button', { name: new RegExp(`^${escapeRe(status)}: \\d+$`) }).click();
  await settle(page, 1200);
  return n;
}

/** "Total 96 items" of the table's pager (or the rows on screen when there is no pager). */
export async function totalItems(page: Page): Promise<number> {
  const t = await page.locator('.ant-pagination-total-text').first().innerText().catch(() => '');
  const m = t.match(/Total\s+([\d,]+)/);
  return m ? Number(m[1].replace(/,/g, '')) : rows(page).count();
}

export async function search(page: Page, text: string) {
  await page.getByPlaceholder(/ค้นหาด้วย Vessel Name/).fill(text);
  await page.getByRole('button', { name: 'Search', exact: true }).click();
  await settle(page, 1500);
}

/** Row whose text contains `text`, found with the search box when it is not on the first page. */
export async function findVsedRow(page: Page, text: string, searchFor?: string): Promise<Locator> {
  let row = rows(page).filter({ hasText: text }).first();
  if (!(await row.count()) && searchFor) { await search(page, searchFor); row = rows(page).filter({ hasText: text }).first(); }
  await expect(row, `ไม่พบรายการ "${text}" ในตาราง Vessel Schedule`).toBeVisible({ timeout: 15000 });
  return row;
}

export async function rowItem(page: Page, row: Locator, name: string) {
  await rowMenuItems(page, row);
  await openMenu(page).locator('.ant-dropdown-menu-item').filter({ hasText: new RegExp(`^\\s*${escapeRe(name)}\\s*$`) }).first().click();
}

/** First row of the list that has `status` in its document status / TCD columns. */
export async function rowWithStatus(page: Page, status: RegExp): Promise<Locator | null> {
  const n = await rows(page).count();
  for (let i = 0; i < n; i++) {
    const r = rows(page).nth(i);
    if (status.test((await r.innerText()).replace(/\s+/g, ' '))) return r;
  }
  return null;
}

// ---------------------------------------------------------------------------------------------
// Our own Draft VSED (Add Vessel Schedule → ข้อมูลเรือ → บันทึก)
// ---------------------------------------------------------------------------------------------
export type VesselInput = {
  name?: string; callsign?: string; voyage?: string; transport?: string; flag?: string; pod?: string;
  lastPort?: string; nextPort?: string; daysAhead?: number; time?: string; weight?: string; haveItem?: boolean;
};

let lastStamp = 0;
/** Short unique text (base 36 time) for voyage numbers and names of our test vessels. */
export function stamp(): string {
  const t = Math.max(Math.floor(Date.now() / 1000), lastStamp + 1);
  lastStamp = t;
  return (t % 36 ** 5).toString(36).toUpperCase().padStart(5, '0');
}

export async function selectIn(page: Page, id: string, option: string) {
  const input = page.locator('#' + id);
  await input.click({ force: true });
  await input.fill(option.split(' ')[0]);
  const opt = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option').filter({ hasText: option });
  await expect(opt.first(), `ไม่มีตัวเลือก "${option}" ใน ${id}`).toBeVisible({ timeout: 15000 });
  await opt.first().click();
  await page.waitForTimeout(300);
}

export async function pickDate(page: Page, id: string, date: Date) {
  const iso = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;
  await page.locator('#' + id).click();
  const panel = page.locator('.ant-picker-dropdown:not(.ant-picker-dropdown-hidden)').last();
  await expect(panel).toBeVisible();
  for (let k = 0; k < 12 && !(await panel.locator(`td[title="${iso}"]`).count()); k++) {
    await panel.locator(date.getTime() > Date.now() ? '.ant-picker-header-next-btn' : '.ant-picker-header-prev-btn').click();
  }
  await panel.locator(`td[title="${iso}"]`).click();
  await page.waitForTimeout(300);
}

export async function pickTime(page: Page, id: string, hhmm: string) {
  const input = page.locator('#' + id);
  await input.click();
  await input.fill(hhmm);
  await page.keyboard.press('Enter');
  await page.waitForTimeout(300);
}

/** Fill the ข้อมูลเรือ step of the Add/Edit page (inbound ids: vsed_inbound_…). */
export async function fillVessel(page: Page, v: VesselInput = {}, dir: Dir = 'inbound') {
  const p = `vsed_${dir}_`;
  const s = stamp();
  const when = new Date(Date.now() + (v.daysAhead ?? 5) * 86400000);
  await page.locator(`#input_text_${p}vessel_name`).fill(v.name ?? `SPECTRA QA ${s}`);
  await page.locator(`#input_text_${p}callsign`).fill(v.callsign ?? `SQA${s}`);
  await selectIn(page, `${p}type_of_transport`, v.transport ?? '1 - เรือหรือรถไฟ Container');
  if (v.haveItem) await page.locator(`#${p}have_item`).check();
  await selectIn(page, `${p}nationality_flag`, v.flag ?? 'TH - THAILAND');
  await page.locator(`#input_text_${p}master_name`).fill('SPECTRA QA MASTER');
  for (const f of ['net_tonnage', 'gross_tonnage', 'dead_weight_tonnage']) await page.locator(`#input_numberformat_${p}${f}`).fill('1000');
  await page.locator(`#input_text_${p}voyage_number`).fill(v.voyage ?? `Q${s}N`);
  await selectIn(page, `${p}port_of_discharge`, v.pod ?? 'THLCH - Laem Chabang');
  await pickDate(page, `date_${p}expected_arrival_date`, when);
  await pickTime(page, `timepicker_${p}expected_arrival_time`, v.time ?? '10:00');
  await selectIn(page, `${p}last_port_of_call`, v.lastPort ?? 'SGSIN - Singapore');
  await selectIn(page, `${p}berth_number`, 'LCBA0');
  await pickDate(page, `date_${p}estimate_berth_date`, when);
  await pickTime(page, `timepicker_${p}estimate_berth_time`, v.time ?? '10:00');
  await selectIn(page, `${p}next_port`, v.nextPort ?? 'THBKK - Bangkok');
  await page.locator(`#input_numberformat_${p}total_gross_weight`).fill(v.weight ?? '5000');
  await selectIn(page, `${p}total_gross_weight_unit`, 'KGM - Kilogram');
}

export async function saveVsed(page: Page) {
  await page.getByRole('button', { name: 'บันทึก', exact: true }).click();
  await settle(page, 2500);
}

/** The Reference No. in the ข้อมูลคงที่ panel ("DF-VS261214000001"). */
export async function refOnPage(page: Page): Promise<string> {
  const t = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
  return (t.match(/Reference No\.:?\s*([A-Z]{2}-?[A-Z0-9]+)/) || ['', ''])[1];
}

/** Create and save our own Draft VSED. Returns its Reference No. and edit URL. */
export async function createVsedDraft(page: Page, v: VesselInput = {}, dir: Dir = 'inbound') {
  test.info().setTimeout(Math.max(test.info().timeout, 180_000));
  await login(page);
  await gotoRetry(page, vsedUrl(dir, '/mgt/add'));
  await expect(page.locator(`#input_text_vsed_${dir}_vessel_name`)).toBeVisible({ timeout: 30000 });
  await fillVessel(page, v, dir);
  await saveVsed(page);
  await page.waitForURL(/\/mgt\/edit\//, { timeout: 30000 }).catch(() => {});
  if (!/\/mgt\/edit\//.test(page.url())) {
    // say why the system refused, so the failure shows whether the system or the input is wrong
    const shown = (await page.locator('.ant-message, .ant-notification, .ant-form-item-explain-error, .alert-overlay:visible, [role="alert"]')
      .allInnerTexts()).map(t => t.replace(/\s+/g, ' ').trim()).filter(Boolean);
    test.info().annotations.push({ type: 'evidence', description: `กดบันทึกแล้วยังอยู่ที่ ${page.url()} · ข้อความ: ${shown.join(' / ') || '-'}` });
    expect(page.url(), `บันทึกข้อมูลเรือแล้วต้องไปหน้า Edit (ข้อความจากระบบ: ${shown.join(' / ') || '-'})`).toMatch(/\/mgt\/edit\//);
  }
  const ref = await refOnPage(page);
  expect(ref, 'ต้องได้เลข Reference ของ Draft').toMatch(/^DF-VS\d{12}$/);
  return { ref, url: page.url(), voyage: await page.locator(`#input_text_vsed_${dir}_voyage_number`).inputValue() };
}

/** The status Timeline modal of a row (click its TCD/MD/Port status button). */
export async function openRowTimeline(page: Page, row: Locator, nth = 0) {
  await row.getByRole('button', { name: /Draft|Accept|Sent|Error|Cancel|Close/ }).nth(nth).click();
  const dlg = page.locator('.ant-modal-content:visible').last();
  await expect(dlg).toBeVisible({ timeout: 15000 });
  await settle(page, 1000);
  return dlg;
}

/** Make every write request fail before it leaves the browser; returns the ones that were tried. */
export async function blockWrites(page: Page): Promise<string[]> {
  const tried: string[] = [];
  await page.route('**/api/**', route => {
    const r = route.request();
    if (r.method() === 'GET' || /filter|get-|search|list|timeline|check-permission|find-by-path/.test(r.url())) return route.continue();
    tried.push(r.method() + ' ' + r.url().split('?')[0]);
    return route.abort();
  });
  return tried;
}

/** Day/month/year of "dd/mm/yyyy" or "dd-mm-yyyy" (with optional time) as a Date, else null. */
export function parseDmy(s: string): Date | null {
  const m = s.match(/(\d{2})[/-](\d{2})[/-](\d{4})(?:\s+(\d{2}):(\d{2}))?/);
  return m ? new Date(Number(m[3]), Number(m[2]) - 1, Number(m[1]), Number(m[4] || 0), Number(m[5] || 0)) : null;
}

// ---------------------------------------------------------------------------------------------
// Table columns (leaf headers, left to right) and the column filters in their headers
// ---------------------------------------------------------------------------------------------
export const COLS = ['', 'ลำดับ', 'Vessel Name/Callsign', 'Voyage No.', 'ETA/ATA', 'POD', 'Berth', 'RCN No./Reference No.',
  'Message Function', 'TCD', 'MD', 'Port', 'สถานะ', 'Cargo', 'Gross Weight', 'SAOPER', 'CLIS', 'MMAN', 'Create By', 'Action'];

/** Index of a leaf column, read from the header row (falls back to COLS). */
export async function colIndex(page: Page, name: string): Promise<number> {
  const leaf = (await page.locator('.ant-table-thead tr').last().locator('th').allInnerTexts()).map(s => s.replace(/\s+/g, ' ').trim());
  // the last header row has no ลำดับ / checkbox / Action / Create By cells (they span both rows)
  const i = COLS.indexOf(name);
  if (i < 0) throw new Error(`ไม่รู้จักคอลัมน์ ${name}`);
  if (!leaf.some(t => t.startsWith(name))) throw new Error(`ไม่พบหัวคอลัมน์ "${name}" — มี: ${leaf.join(', ')}`);
  return i;
}

export async function colTexts(page: Page, name: string): Promise<string[]> {
  const i = await colIndex(page, name);
  return (await rows(page).evaluateAll((trs, i) => trs.map(tr => (tr.querySelectorAll(':scope > td')[i as number]?.textContent || '').replace(/\s+/g, ' ').trim()), i));
}

export function headerCell(page: Page, name: string): Locator {
  return page.locator('.ant-table-thead th').filter({ hasText: new RegExp(`^\\s*${escapeRe(name)}`) }).first();
}

/** Open the filter of a column header; returns the dropdown. */
export async function openColumnFilter(page: Page, name: string): Promise<Locator> {
  await headerCell(page, name).locator('.ant-table-filter-trigger').first().click();
  const dd = page.locator('.ant-table-filter-dropdown:visible, .ant-dropdown:not(.ant-dropdown-hidden) .ant-table-filter-dropdown').last();
  await expect(dd).toBeVisible();
  return dd;
}

/** Tick options of a column's checkbox filter and press Search. */
export async function filterColumn(page: Page, name: string, options: string[]) {
  const dd = await openColumnFilter(page, name);
  for (const o of options) {
    // the filter is either a checkbox menu or a checkable tree (Message Function)
    const item = dd.locator('.ant-tree-treenode, .ant-dropdown-menu-item, li, label').filter({ hasText: new RegExp(`^\\s*${escapeRe(o)}\\s*$`) }).first();
    await expect(item, `ตัวกรอง ${name} ไม่มีตัวเลือก "${o}"`).toBeVisible();
    const box = item.locator('.ant-tree-checkbox');
    await ((await box.count()) ? box.first() : item).click();
  }
  await dd.locator('button[id^="button_search_column_"]').or(dd.getByRole('button', { name: 'Search', exact: true })).first().click();
  await settle(page, 1500);
}

/** dd/mm/yyyy, with a Buddhist-era year (2569) turned into the Christian era the screens use. */
export function ceDate(s: string): string {
  const m = s.match(/(\d{1,2})\/(\d{1,2})\/(\d{4})/);
  if (!m) return s;
  const y = Number(m[3]) > 2400 ? Number(m[3]) - 543 : Number(m[3]);
  return `${m[1].padStart(2, '0')}/${m[2].padStart(2, '0')}/${y}`;
}

/** ETA/ATA range filter of the table header ("Start date" / "End date"). */
export async function filterEtaRange(page: Page, from: string, to: string) {
  const dd = await openColumnFilter(page, 'ETA/ATA');
  const [a, b] = [dd.getByPlaceholder('Start date'), dd.getByPlaceholder('End date')];
  await a.click(); await a.fill(ceDate(from)); await page.keyboard.press('Enter');
  await b.click(); await b.fill(ceDate(to)); await page.keyboard.press('Enter');
  await page.waitForTimeout(400);
  return dd;
}

/** Hours left in the ETA/ATA cell ("8 ชม. 1 น.", "-41 ชม. 0 น."), or null when there is no countdown. */
export function hoursLeft(etaCell: string): number | null {
  const m = etaCell.match(/(-?\d+)\s*ชม\.\s*(\d+)\s*น\./);
  if (!m) return null;
  const h = Number(m[1]);
  return h < 0 || m[1].startsWith('-') ? h - Number(m[2]) / 60 : h + Number(m[2]) / 60;
}

/** ตรวจสอบความถูกต้อง VSED on the MGT page: returns the result dialog. */
export async function validateVsed(page: Page) {
  await dismissAlert(page);
  await page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' }).first().click();
  const dlg = page.locator('.ant-modal-content:visible, .ant-drawer-content:visible').filter({ hasText: 'ตรวจสอบความถูกต้อง VSED' }).last();
  await expect(dlg).toBeVisible({ timeout: 30000 });
  await settle(page, 800);
  return dlg;
}

/** "ผลการตรวจสอบ: 14/12/2026 17:58 น." of the side panel. */
export async function lastCheck(page: Page): Promise<string> {
  const t = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
  return (t.match(/ผลการตรวจสอบ:\s*(\d{2}\/\d{2}\/\d{4} \d{2}:\d{2}(:\d{2})?)/) || ['', ''])[1];
}

/** Download the XML of a row, or of the MGT page (its XML button). Returns name and text. */
export async function downloadXml(page: Page, from: Locator | 'page'): Promise<{ name: string; xml: string }> {
  const dl = page.waitForEvent('download', { timeout: 30000 });
  if (from === 'page') await page.getByRole('button', { name: 'XML', exact: true }).first().click();
  else await rowItem(page, from, 'XML');
  const d = await dl;
  const s = await d.createReadStream();
  const chunks: Buffer[] = [];
  for await (const c of s) chunks.push(Buffer.from(c));
  return { name: d.suggestedFilename(), xml: Buffer.concat(chunks).toString('utf8') };
}

/** Well-formed XML (parsed in the browser). */
export async function xmlProblems(page: Page, xml: string): Promise<string> {
  return page.evaluate(x => {
    const doc = new DOMParser().parseFromString(x, 'application/xml');
    const err = doc.getElementsByTagName('parsererror')[0];
    return err ? (err.textContent || 'parse error').slice(0, 200) : '';
  }, xml);
}

/** Open a Draft of ours from the list (Draft card + its Reference No.). */
export async function openOwnDraft(page: Page, ref: string, action = 'Edit') {
  await gotoRetry(page, vsedUrl());
  await expect(rows(page).first()).toBeVisible({ timeout: 30000 });
  await clickChip(page, 'Draft');
  const row = rows(page).filter({ hasText: ref }).first();
  await expect(row, `ไม่พบ Draft ${ref}`).toBeVisible({ timeout: 15000 });
  if (action) await rowItem(page, row, action);
  return row;
}

/** Close the app's own alert box (alert-overlay) when one is open. */
export async function dismissAlert(page: Page) {
  const box = page.locator('.alert-overlay:visible');
  if (!(await box.count())) return;
  const b = box.locator('button').last();
  if (await b.count()) await b.click().catch(() => {});
  // the toast has no button: clicking the grey overlay outside it closes it (or it hides itself)
  else await box.first().click({ position: { x: 5, y: 400 } }).catch(() => {});
  await expect(box).toHaveCount(0, { timeout: 10000 }).catch(() => {});
}

/** "n/max" counter shown next to a field's label. */
export async function fieldCounter(page: Page, input: Locator): Promise<{ n: number; max: number } | null> {
  const t = await input.locator('xpath=ancestor::div[.//label][1]').innerText().catch(() => '');
  const m = t.match(/(\d+)\s*\/\s*(\d+)/);
  return m ? { n: Number(m[1]), max: Number(m[2]) } : null;
}
