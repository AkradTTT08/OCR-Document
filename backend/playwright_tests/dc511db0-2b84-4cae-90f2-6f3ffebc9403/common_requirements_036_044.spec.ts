import { test, expect, Page } from '@playwright/test';
import { login } from './spectra_auth';
import { openVsed, rows, settle, gotoRetry, vsedUrl, rowMenuItems, closeMenu, createVsedDraft, openOwnDraft } from './vsed_helpers';
import { createDraft as mmanDraft, goStep as mmanStep, modal as mmanModal } from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Common requirements — Master Data (IF-05) and table / customer APIs (IF-06), on the real Sea screens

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

/** Search the VSED list; returns the filter request body, rows shown and whether a pager is used. */
async function vsedSearchRequest(page: Page, text: string) {
  await openVsed(page);
  const req = page.waitForRequest(r => /filter-data-vessel-schedule/.test(r.url()), { timeout: 15000 });
  await page.getByPlaceholder(/ค้นหาด้วย Vessel Name/).fill(text);
  await page.getByRole('button', { name: 'Search', exact: true }).click();
  const body = (await req).postData() || '';
  await settle(page, 1500);
  return body;
}

/** Scroll the list to its end: does it ask for the next rows by itself (lazy load)? */
async function lazyLoad(page: Page) {
  const before = await rows(page).count();
  const more = page.waitForRequest(r => /filter-data-vessel-schedule/.test(r.url()), { timeout: 8000 }).then(() => true, () => false);
  await rows(page).last().scrollIntoViewIfNeeded();
  await page.mouse.wheel(0, 4000);
  const asked = await more;
  await settle(page, 1500);
  const pager = await page.locator('.ant-pagination:visible').count();
  return { before, after: await rows(page).count(), asked, pager };
}

/** An outbound/inbound B/L form of our own MMAN Draft; the B/L is never saved. */
async function blForm(page: Page) {
  await login(page);
  await mmanDraft(page, '23691203100000015', 'inbound');
  await mmanStep(page, 'รายการ B/L');
  await page.getByRole('button', { name: 'เพิ่ม B/L' }).first().click();
  const m = mmanModal(page);
  await expect(m).toBeVisible({ timeout: 15000 });
  return m;
}

test.describe('Common Requirements — Master Data และ API ตาราง', () => {
  test.beforeEach(() => test.setTimeout(240_000));

  // @tc_id 69E-COMM-036 @req_code IF-05
  test('69E-COMM-036: ทดสอบการกรองข้อมูลทะเบียนรถและคนขับตามบริษัท (Token)', async () => {
    test.skip(true, 'BLOCKED: ระบบ Sea Manifest ที่ทดสอบไม่มีขั้นตอนเลือกทะเบียนรถ/คนขับ (Car/Trailer) — ไม่มีหน้าจอให้ทดสอบ');
  });

  // @tc_id 69E-COMM-037 @req_code IF-05
  test('69E-COMM-037: ทดสอบความถูกต้องของข้อมูลใน UI Dropdown เทียบกับ API Response', async ({ page }) => {
    const { labels, api } = await dropdownAndApi(page, 'vsed_inbound_last_port_of_call');
    const codes = labels.map(l => l.split(' - ')[0].trim());
    const missing = codes.filter(c => !api.includes(`"${c}"`));
    test.info().annotations.push({ type: 'evidence', description: `ท่าเรือ (Last Port of Call) ${labels.length} รายการ เช่น ${labels.slice(0, 4).join(', ')} · ไม่พบใน API: ${missing.join(', ') || '-'}` });
    expect(labels.length).toBeGreaterThan(0);
    expect(missing, 'รายการท่าเรือใน Dropdown ต้องตรงกับ API Master Data').toEqual([]);
  });

  // @tc_id 69E-COMM-038 @req_code IF-05
  test('69E-COMM-038: ทดสอบการกรองสถานะ Active ใน Dropdown ทะเบียนรถ', async () => {
    test.skip(true, 'BLOCKED: ระบบ Sea Manifest ที่ทดสอบไม่มีหน้าจัดการข้อมูลรถ / Dropdown ทะเบียนรถ');
  });

  // @tc_id 69E-COMM-040 @req_code IF-06
  test('69E-COMM-040: ทดสอบการทำงานของ API ตาราง (Filter/Sort/Lazy Load)', async ({ page }) => {
    const body = await vsedSearchRequest(page, 'KUO');
    const names = (await rows(page).allInnerTexts()).map(t => t.replace(/\s+/g, ' '));
    test.info().annotations.push({ type: 'evidence', description: `คำขอค้นหา: ${body.slice(0, 200)} · ${names.length} แถว` });
    expect(body, 'ต้องส่งคำค้นไปกับ API').toContain('KUO');
    expect(names.length).toBeGreaterThan(0);
    for (const n of names) expect(n, 'ทุกแถวต้องตรงเงื่อนไข').toMatch(/KUO/);
    const l = await lazyLoad(page);
    test.info().annotations.push({ type: 'evidence', description: `เลื่อนถึงท้ายตาราง: ${l.before}→${l.after} แถว · เรียก API เพิ่ม ${l.asked ? 'ใช่' : 'ไม่'} · มีตัวแบ่งหน้า ${l.pager}` });
    expect(l.asked || l.pager === 0, 'ตารางต้องโหลดข้อมูลเพิ่มอัตโนมัติเมื่อเลื่อน (Lazy Load) แทนการแบ่งหน้า').toBe(true);
  });

  // @tc_id 69E-COMM-041 @req_code IF-06
  test('69E-COMM-041: ทดสอบการดึงข้อมูล CIC Customers และตรวจสอบ Business Type', async ({ page }) => {
    const m = await blForm(page);
    await m.locator('#mscm-bl-cargoMovement').click({ force: true });
    const opts = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option');
    await expect(opts.first()).toBeVisible({ timeout: 15000 });
    const labels = (await opts.allInnerTexts()).map(s => s.trim());
    test.info().annotations.push({ type: 'evidence', description: `Cargo Movement: ${labels.join(', ')}` });
    const tr = opts.filter({ hasText: /Transhipment|Transit/i }).first();
    expect(await tr.count(), 'ต้องเลือกประเภท Transhipment ได้').toBeGreaterThan(0);
    await tr.click();
    // the Shipper is looked up from CIC by its tax number (Name is free text): key a known company's tax number
    const cic = page.waitForResponse(r => /customer|cic|company|tax/i.test(r.url()) && r.request().method() !== 'OPTIONS', { timeout: 10000 }).catch(() => null);
    const tax = m.locator('#mscm-bl-shipper-taxNumber');
    await tax.click();
    await tax.pressSequentially('0105542003108');
    await page.keyboard.press('Tab');
    const resp = await cic;
    await settle(page, 1500);
    const list = (await page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option, .ant-auto-complete-dropdown:visible .ant-select-item').allInnerTexts()).slice(0, 5);
    const name = await m.locator('#mscm-bl-shipper-name').inputValue();
    const notice = (await page.locator('.ant-message, .ant-notification, .alert-overlay:visible').allInnerTexts()).join(' ');
    test.info().annotations.push({ type: 'evidence', description: `เลขภาษี Shipper 0105542003108 → คำขอ CIC ${resp ? `${resp.url().split('?')[0].slice(-60)} ${resp.status()}` : 'ไม่มีการเรียก'} · ชื่อที่เติมให้ "${name}" · รายการ ${list.join(' / ') || '-'} · ${notice || ''}` });
    await page.keyboard.press('Escape');
    expect(list.length > 0 || name !== '' || /ไม่พบ/.test(notice), 'ต้องดึงรายชื่อลูกค้า (CIC) ตาม Business Type หรือแจ้งเตือนว่าไม่พบ').toBe(true);
  });

  // @tc_id 69E-COMM-042 @req_code IF-06
  test('69E-COMM-042: ทดสอบการทำงานของ Lazy Load ในหน้าตารางข้อมูล', async ({ page }) => {
    await openVsed(page);
    const l = await lazyLoad(page);
    test.info().annotations.push({ type: 'evidence', description: `เลื่อนถึงท้ายตาราง: ${l.before}→${l.after} แถว · เรียก API ชุดถัดไป ${l.asked ? 'ใช่' : 'ไม่'} · ตัวแบ่งหน้า ${l.pager}` });
    expect(l.asked, 'ต้องเรียก API เพื่อดึงข้อมูลชุดถัดไปเมื่อเลื่อนถึงท้ายตาราง').toBe(true);
    expect(l.after).toBeGreaterThan(l.before);
  });

  // @tc_id 69E-COMM-043 @req_code IF-06
  test('69E-COMM-043: ทดสอบการดึงข้อมูล CIC Customers ตาม Business Type', async ({ page }) => {
    const m = await blForm(page);
    const t = (await m.innerText()).replace(/\s+/g, ' ');
    // UN No. belongs to each container: the ตู้สินค้า tab's "เพิ่มตู้" window (closed without saving)
    await m.getByRole('tab', { name: /ตู้สินค้า/ }).click();
    await m.getByRole('button', { name: 'เพิ่มตู้' }).click();
    const c = page.locator('.ant-modal-content:visible').filter({ hasText: /เพิ่มตู้สินค้าที่/ }).last();
    await expect(c).toBeVisible();
    // UN No. is asked for dangerous goods: pick a Dangerous Goods Cargo Type first
    const cargo = c.locator('#mscm-bl-container-cargoType');
    await cargo.click({ force: true });
    const dg = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option').filter({ hasText: /Dangerous|อันตราย/ });
    if (await dg.first().isVisible().catch(() => false)) { await dg.first().click(); await settle(page, 800); } else await page.keyboard.press('Escape');
    const ct = (await c.innerText()).replace(/\s+/g, ' ');
    await page.keyboard.press('Escape');
    const parts: Record<string, boolean> = { Shipper: /Shipper/.test(t), Consignee: /Consignee/.test(t), 'Notify Party': /Notify Party/.test(t), 'UN No.': /UN No|UN Number|UNDG/i.test(ct) };
    const missing = Object.keys(parts).filter(k => !parts[k]);
    test.info().annotations.push({ type: 'evidence', description: `ฟอร์ม B/L มี: ${Object.keys(parts).filter(k => parts[k]).join(', ')} · ไม่มี: ${missing.join(', ') || '-'} · หน้าต่างตู้: ${ct.slice(0, 160)}` });
    expect(missing, 'ต้องมีข้อมูล Shipper, Consignee, Notify Party และ UN No.').toEqual([]);
  });

  // @tc_id 69E-COMM-044 @req_code IF-06
  test('69E-COMM-044: ทดสอบการตรวจสอบสิทธิ์ก่อนลบข้อมูลผ่าน API', async ({ page }) => {
    // the suite has one account (a Ship Agent that may delete its own Drafts); a Viewer account is not available
    const { ref } = await createVsedDraft(page);
    const items = await rowMenuItems(page, await openOwnDraft(page, ref, ''));
    await closeMenu(page);
    test.info().annotations.push({ type: 'evidence', description: `บัญชีทดสอบเป็นผู้สร้างเอกสาร: เมนู ${items.join(', ')}` });
    test.skip(true, 'BLOCKED: ไม่มีบัญชีสิทธิ์ Viewer ในระบบทดสอบ — ตรวจการปฏิเสธการลบตามสิทธิ์ไม่ได้');
  });
});
