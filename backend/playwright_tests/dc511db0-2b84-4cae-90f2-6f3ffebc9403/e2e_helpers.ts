import { test, expect, Page, Locator } from '@playwright/test';
import { settle, rowMenuItems, openMenu, closeMenu, blockWrites, openRowTimeline, rows, pickDate } from './vsed_helpers';
import { sendData, skipIfHubDown, SendResult, readyDraft, sendByRef, btn, openList as openMman, listRowOfRef, filterStatus, rowAction, modal, listUrl } from './mman_helpers';
import { readyClis, clisRow, sendClis, skipIfNoAnswer as clisNoAnswer, openClis, openTimeline as clisTimeline, clickChip as clisChip, rowItem as clisItem, download } from './clis_helpers';
import { createVsedDraft, openOwnDraft, validateVsed, downloadXml, xmlProblems, gotoRetry, vsedUrl, search } from './vsed_helpers';
import { readySaop, validateSaop, sendSaop, skipIfNoAnswer, openSaop, openTimeline as saopTimeline, saopRow, MAIN_RCN, OWN_REF } from './saop_helpers';

// Shared steps of the end-to-end flows. Sending uses sendData (any Sea menu); a cancel on a document that
// belongs to another tester is only looked at: every write is blocked and the window is closed with "no".

export const note = (s: string) => test.info().annotations.push({ type: 'evidence', description: s });
export const flat = async (l: Locator) => (await l.innerText()).replace(/\s+/g, ' ');

/** Send a row (ส่งข้อมูล in its menu), log where it went, and stop as blocked when the hub does not answer. */
export async function sendRowOrBlock(page: Page, row: Locator, what: string): Promise<SendResult> {
  const r = await sendData(page, row, 120_000);
  note(`ส่ง ${what} → ${r.recipients.join(', ') || '-'} · ${r.ok ? 'สำเร็จ' : r.error || r.message}`);
  expect(r.attempts, 'ต้องเรียกส่งข้อมูลเข้า Ezybus').toBeGreaterThan(0);
  skipIfHubDown(r);
  expect(r.ok, r.error).toBe(true);
  return r;
}

/** Open the cancel window of a row with every write blocked, read it, and answer "no". */
export async function peekCancel(page: Page, row: Locator, item = 'Cancel') {
  const tried = await blockWrites(page);
  const items = await rowMenuItems(page, row);
  let text = '', reason = 0, buttons: string[] = [];
  if (items.includes(item)) {
    await openMenu(page).locator('.ant-dropdown-menu-item').filter({ hasText: new RegExp(`^\\s*${item}\\s*$`) }).first().click();
    await settle(page, 1500);
    const dlg = page.locator('.ant-modal-content:visible, .alert-overlay:visible').last();
    if (await dlg.count()) {
      text = await flat(dlg);
      reason = await dlg.locator('textarea, input[type=text]:not([readonly])').count();
      buttons = (await dlg.getByRole('button').allInnerTexts()).map(s => s.trim()).filter(Boolean);
      const no = dlg.getByRole('button', { name: /^(Cancel|ยกเลิก|ปิด|ไม่)$/ });
      if (await no.count()) await no.last().click(); else await page.keyboard.press('Escape');
    }
  } else await closeMenu(page);
  await settle(page, 600);
  await page.unroute('**/api/**');
  return { items, text, reason, buttons, tried };
}

/** The status Timeline of a row (its nth status button) as flat text. */
export async function timelineOf(page: Page, row: Locator, nth = 0) {
  const dlg = await openRowTimeline(page, row, nth);
  const t = await flat(dlg);
  await page.keyboard.press('Escape');
  await settle(page, 500);
  return t;
}

/** A row of ours (vessel "SPECTRA QA …") in the current list, else the first row. */
export async function ownOrFirst(page: Page, mine: RegExp = /SPECTRA QA/) {
  const own = rows(page).filter({ hasText: mine });
  const n = await own.count();
  return { row: n ? own.first() : rows(page).first(), own: n > 0 };
}

export const blocked = (why: string) => test.skip(true, `BLOCKED: ${why}`);
export const OTHERS = 'เอกสารสถานะนี้เป็นของผู้ทดสอบคนอื่น (ห้ามยืนยัน) และเอกสารของชุดทดสอบไปไม่ถึงสถานะนี้เพราะ Ezybus ของระบบทดสอบไม่ตอบ';

/** Rows of our own SAOPER (the RCNs the suite owns). */
export const OWN_SAOP = /2369120310000001[234]/;

/** Create our Draft, check it passes validation and gives a good XML, then send it. */
export async function vsedToAccept(page: Page, final: RegExp = /Accept/) {
  test.setTimeout(420_000);
  const d = await createVsedDraft(page);
  expect(d.ref, 'ต้องได้เลข Draft DF-VSYYMMDDXXXXXX').toMatch(/^DF-VS\d{12}$/);
  const v = await flat(await validateVsed(page));
  note(`${d.ref}: ผลตรวจ "${v.slice(0, 120)}"`);
  await page.keyboard.press('Escape');
  expect(v, 'ข้อมูลครบต้องผ่านการตรวจสอบ').not.toMatch(/ไม่ผ่าน \([1-9]/);
  const row = await openOwnDraft(page, d.ref, '');
  const { name, xml } = await downloadXml(page, row);
  expect(name).toBe(`xml_vsed_${d.ref}.xml`);
  expect(await xmlProblems(page, xml)).toBe('');
  const r = await sendRowOrBlock(page, row, d.ref);
  expect(r.recipients).toEqual(expect.arrayContaining(['CUSTOMS', 'MD']));
  await gotoRetry(page, vsedUrl());
  await search(page, d.voyage);
  const sent = rows(page).filter({ hasText: d.voyage }).first();
  const tl = await timelineOf(page, sent);
  note(`Timeline: ${tl.slice(0, 200)}`);
  expect(tl, `สถานะต้องเป็น ${final.source} หลังส่ง`).toMatch(final);
  return d;
}

/** Our main SAOPER Draft with one operator, validated and sent from the MGT page. */
export async function saopToAccept(page: Page) {
  test.setTimeout(420_000);
  const d = await readySaop(page, 1);
  expect(d.ref).toMatch(OWN_REF);
  const v = await validateSaop(page);
  note(`${d.ref}: ตรวจสอบ "${v.result.slice(0, 120)}" · ${v.panel}`);
  expect(v.panel, 'ข้อมูลครบต้องผ่านการตรวจสอบ').toMatch(/ผ่าน/);
  expect(v.panel).not.toMatch(/ไม่ผ่าน/);
  // the MGT page's ส่งข้อมูล shows no confirm; the list row's ส่งข้อมูล does (as in COMM-019)
  await openSaop(page);
  const r = await sendSaop(page, await saopRow(page, d.ref));
  note(`ส่ง ${d.ref} → ${r.recipients.join(', ')} · ${r.ok ? 'สำเร็จ' : r.error || r.message}`);
  expect(r.recipients).toEqual(expect.arrayContaining(['CUSTOMS', 'MD']));
  skipIfNoAnswer(r);
  expect(r.ok, r.error).toBe(true);
  await openSaop(page);
  const tl = await flat(await saopTimeline(page, await saopRow(page, MAIN_RCN)));
  expect(tl, 'สถานะต้องเป็น Accept หลังได้รับตอบกลับ').toMatch(/Accept/);
}

/** The result window of a "ตรวจสอบความถูกต้อง <menu>" button on an MGT page, as text (closed afterwards). */
export async function validateOn(page: Page, menu: 'CLIS' | 'MMAN') {
  await page.getByRole('button', { name: `ตรวจสอบความถูกต้อง ${menu}` }).first().click();
  await settle(page, 2500);
  const t = (await page.locator('.ant-modal-content:visible, .ant-drawer-content:visible, .alert-overlay:visible').allInnerTexts()).join(' ## ').replace(/\s+/g, ' ');
  await page.keyboard.press('Escape');
  await settle(page, 800);
  const body = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
  return `${t} ## ${(body.match(/ตรวจสอบล่าสุด.{0,160}/) || [''])[0]}`;
}

/** Our CLIS Draft with containers, validated, then sent from the list. */
export async function clisToAccept(page: Page, containers = 1) {
  test.setTimeout(420_000);
  const d = await readyClis(page, containers);
  expect(d.ref, 'ต้องได้เลข Draft DF-CLIS…').toMatch(/^DF-CLIS\d+/);
  const v = await validateOn(page, 'CLIS');
  note(`${d.ref} ตู้ ${d.nos.join(', ')}: ตรวจสอบ "${v.slice(0, 140)}"`);
  await openClis(page);
  const row = await clisRow(page, d.ref);
  const r = await sendClis(page, row);
  note(`ส่ง ${d.ref} → ${r.recipients.join(', ')} · ${r.ok ? 'สำเร็จ' : r.error || r.message}`);
  expect(r.recipients).toContain('CUSTOMS');
  clisNoAnswer(r);
  expect(r.ok, r.error).toBe(true);
  await openClis(page);
  const tl = await flat(await clisTimeline(page, await clisRow(page, d.ref)));
  expect(tl, 'สถานะต้องเป็น Accept และแสดงผลตอบกลับใน Timeline').toMatch(/Accept/);
  return d;
}

/** Our MMAN Draft (B/L from the import template), saved, validated, sent from the list. */
export async function mmanToAccept(page: Page) {
  test.setTimeout(480_000);
  await openMman(page, 'inbound');   // signs in first
  const ref = await readyDraft(page);
  const v = await validateOn(page, 'MMAN');
  note(`${ref}: ตรวจสอบ "${v.slice(0, 160)}"`);
  const r = await sendByRef(page, ref, 120_000);
  note(`ส่ง ${ref} → ${r.recipients.join(', ')} · ${r.ok ? 'สำเร็จ' : r.error || r.message}`);
  expect(r.attempts, 'ต้องเรียกส่งข้อมูลเข้า Ezybus').toBeGreaterThan(0);
  skipIfHubDown(r);
  expect(r.ok, r.error).toBe(true);
  await openMman(page, 'inbound');
  const tl = await timelineOf(page, await listRowOfRef(page, ref));
  expect(tl, 'สถานะต้องเป็น Accept').toMatch(/Accept/);
  return ref;
}

/** CLIS add page, RCN นอกระบบ: the "Add Vessel" window filled with our vessel. Returns the window's errors. */
export async function clisManualVessel(page: Page, name = 'MV-TEST-01', voyage = '001A') {
  await page.getByRole('button', { name: /Add Vessel|เพิ่มข้อมูลเรือ/ }).first().click();
  const dlg = page.locator('.ant-modal-content:visible').filter({ hasText: 'Add Vessel' }).last();
  await expect(dlg, 'ต้องเปิดหน้าต่างเพิ่มข้อมูลเรือ').toBeVisible();
  const ids = await dlg.locator('input:not([readonly]):not([disabled]):not([type=checkbox]):not([type=radio])').evaluateAll(els => els.map(e => e.id).filter(Boolean));
  for (const id of ids) {
    const el = page.locator('#' + id);
    if (/port/i.test(id)) {          // Port of Discharge: a search select
      await el.click({ force: true }); await el.fill('THLCH');
      await page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option').first().click({ timeout: 10000 }).catch(() => {});
      continue;
    }
    if (/time/i.test(id)) { await el.click(); await el.fill('10:00'); await page.keyboard.press('Enter'); continue; }
      if (/date/i.test(id)) { await pickDate(page, id, new Date(2026, 11, 20)); continue; }
    if (/voy/i.test(id)) { await el.fill(voyage); continue; }
    if (/rcn/i.test(id)) { await el.fill(`SQ${Date.now().toString().slice(-10)}`); continue; }
    if (/vessel|name/i.test(id)) { await el.fill(name); continue; }
    if (await el.inputValue() === '') await el.fill('SQA01');
  }
  await dlg.getByRole('button', { name: /เพิ่มข้อมูลเรือ$/ }).last().click();
  await settle(page, 1500);
  const err = [...await dlg.locator('.ant-form-item-explain-error').allInnerTexts().catch(() => []), ...await page.locator('.ant-message, .ant-notification, .alert-overlay:visible').allInnerTexts()].join(' | ').replace(/\s+/g, ' ');
  return { ids, err, open: await dlg.isVisible() };
}

/** MMAN Accept document (someone else's): open its "ส่ง Cancel" window with every write blocked and close it. */
export async function peekMmanCancel(page: Page) {
  await openMman(page, 'inbound');
  expect(await filterStatus(page, 'Accept'), 'ต้องมี MMAN สถานะ Accept').toBeGreaterThan(0);
  const row = rows(page).first();
  const ref = ((await row.innerText()).match(/\b[A-Z]{4}\d{9}\b/) || [''])[0];
  const items = await rowMenuItems(page, row);
  await closeMenu(page);
  const tried = await blockWrites(page);
  let text = '', reason = 0;
  if (items.includes('ส่ง Cancel')) {
    await rowAction(page, row, 'ส่ง Cancel');
    await settle(page, 1500);
    const dlg = page.locator('.ant-modal-content:visible, .alert-overlay:visible').last();
    text = await flat(dlg);
    reason = await dlg.locator('textarea, input[type=text]:not([readonly])').count();
    const no = dlg.getByRole('button', { name: /^(Cancel|ยกเลิก|ปิด)$/ });
    if (await no.count()) await no.last().click(); else await page.keyboard.press('Escape');
    await settle(page, 600);
  }
  await page.unroute('**/api/**');
  return { ref, items, text, reason, tried };
}

/** The Cancel List of a cancelled MMAN: its CANMAN Ref numbers. */
export async function cancelRefs(page: Page) {
  await gotoRetry(page, listUrl('inbound'));
  if (!(await filterStatus(page, 'Cancel'))) return { refs: [] as string[], text: 'ไม่มี MMAN สถานะ Cancel', tl: '' };
  const row = rows(page).first();
  const tl = await timelineOf(page, row);
  // Cancel List may be on View or Edit; Edit is opened with every write blocked (someone else's document)
  let where = '';
  for (const item of ['View', 'Edit']) {
    await gotoRetry(page, listUrl('inbound'));
    await filterStatus(page, 'Cancel');
    if (item === 'Edit') await blockWrites(page);
    await rowAction(page, rows(page).first(), item);
    await settle(page, 2000);
    if (await btn(page, 'Cancel List').count()) { where = item; break; }
  }
  if (!where) {
    const shown = (await page.locator('main button:visible').allInnerTexts()).map(x => x.trim()).filter(Boolean).slice(0, 20).join(', ');
    await page.unrouteAll({ behavior: 'ignoreErrors' }).catch(() => {});
    return { refs: [] as string[], text: `ไม่มีปุ่ม Cancel List ในหน้า View/Edit ของ MMAN สถานะ Cancel (ปุ่มที่มี: ${shown})`, tl };
  }
  await btn(page, 'Cancel List').first().click();
  await settle(page, 1500);
  const text = await flat(modal(page));
  await page.keyboard.press('Escape');
  await page.unrouteAll({ behavior: 'ignoreErrors' }).catch(() => {});
  return { refs: text.match(/\b[A-Z]{4}MM\d{7}\b/g) || [], text, tl };
}

/** The CLIS report (Print PDF) of an Accept document, if the screen offers one. */
export async function clisPdf(page: Page) {
  await openClis(page);
  await clisChip(page, 'Accept');
  const row = rows(page).first();
  const ref = ((await row.innerText()).match(/\b[A-Z]{4}\d{6,}\b/) || [''])[0];
  await clisItem(page, row, 'View');
  const pdf = page.getByRole('button', { name: /PDF|พิมพ์/ }).filter({ visible: true });
  const buttons = (await page.getByRole('button').allInnerTexts()).map(s => s.trim()).filter(Boolean);
  note(`${ref}: ปุ่มบนหน้า ${buttons.slice(0, 14).join(', ')}`);
  expect(await pdf.count(), "CLIS ต้องมีปุ่ม 'Print PDF'").toBeGreaterThan(0);
  return { ref, file: await reportFrom(page, () => pdf.first().click()) };
}

/** A report button: a download, or a new tab showing the file (blob: or a URL). Returns its name and bytes. */
export async function reportFrom(page: Page, click: () => Promise<void>) {
  const dl = page.waitForEvent('download', { timeout: 30000 }).catch(() => null);
  const tab = page.context().waitForEvent('page', { timeout: 30000 }).catch(() => null);
  await page.evaluate(() => { (window as any).__printed = 0; window.print = () => { (window as any).__printed++; }; });
  await click();
  const first = await Promise.race([dl, tab]);
  if (first && 'suggestedFilename' in first) {
    const s = await first.createReadStream();
    const parts: Buffer[] = [];
    for await (const c of s) parts.push(Buffer.from(c));
    return { name: first.suggestedFilename(), body: Buffer.concat(parts), how: 'download' };
  }
  const p = first || await tab;
  if (!p) {
    const printed = await page.evaluate(() => (window as any).__printed || 0).catch(() => 0);
    return { name: '', body: Buffer.alloc(0), how: printed ? 'เรียก window.print() (พิมพ์หน้าจอของเบราว์เซอร์ ไม่ใช่รายงาน PDF จากระบบ)' : 'ไม่มีไฟล์หรือแท็บใหม่' };
  }
  await p.waitForLoadState().catch(() => {});
  const url = p.url();
  const b64 = await p.evaluate(async u => {
    const r = await fetch(u); const a = new Uint8Array(await r.arrayBuffer()); let s = '';
    for (let i = 0; i < a.length; i++) s += String.fromCharCode(a[i]);
    return btoa(s);
  }, url).catch(() => '');
  await p.close().catch(() => {});
  return { name: decodeURIComponent(url.split('/').pop() || '').split('?')[0], body: Buffer.from(b64, 'base64'), how: `แท็บใหม่ ${url.slice(0, 40)}` };
}
