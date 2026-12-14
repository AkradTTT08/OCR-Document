import { test, expect, Page, Request } from '@playwright/test';
import { login, td } from './spectra_auth';
import { gotoRetry, vsedUrl, settle, rows, pickDate } from './vsed_helpers';
import { readySaop, goStep as saopStep, saveSaop, operatorRows, refOnPage as saopRef, openSaop, saopRow, rowItem as saopItem } from './saop_helpers';
import { openClis, openAdd as clisAdd, rowItem as clisItem, goStep as clisStep, clickChip } from './clis_helpers';
import { openList as openMman, findRow, rowDownload, readDownload, pdfText } from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Common requirements — saving and reading documents (IF-07) and the Timeline API (IF-08), on the real Sea screens

/** Open the Timeline of the first CLIS row and keep the request it made (headers included, used only in this test). */
async function clisTimelineRequest(page: Page): Promise<{ req: Request; modal: string }> {
  await openClis(page);
  await clickChip(page, 'Accept');
  const reqP = page.waitForRequest(r => /get-timeline/.test(r.url()), { timeout: 15000 });
  await rows(page).first().getByRole('button', { name: /Draft|Accept|Sent|Error|Cancel/ }).first().click();
  const req = await reqP;
  const dlg = page.locator('.ant-modal-content:visible').last();
  await expect(dlg).toBeVisible({ timeout: 15000 });
  await settle(page, 800);
  const modal = (await dlg.innerText()).replace(/\s+/g, ' ');
  await page.keyboard.press('Escape');
  return { req, modal };
}

/** Send the same Timeline request again with other headers; returns status and body. */
async function replay(page: Page, req: Request, change: (h: Record<string, string>) => void) {
  const h = { ...(await req.allHeaders()) };
  for (const k of Object.keys(h)) if (/^(:|host$|content-length$|connection$|accept-encoding$)/i.test(k)) delete h[k];
  change(h);
  const r = await page.request.get(req.url(), { headers: h, failOnStatusCode: false });
  return { status: r.status(), body: (await r.text()).slice(0, 300) };
}

test.describe('Common Requirements — บันทึก/อ่านเอกสาร และ Timeline API', () => {
  test.beforeEach(() => test.setTimeout(240_000));

  // @tc_id 69E-COMM-045 @req_code IF-07
  test('69E-COMM-045: ทดสอบการบันทึกข้อมูลทีละขั้นตอน (Save Steps)', async ({ page }) => {
    const { ref } = await readySaop(page, 1);
    await saopStep(page, 'ข้อมูลเรือ / ตัวแทน');
    const saved = page.waitForResponse(r => r.request().method() !== 'GET' && /ship-agent-operator/.test(r.url()), { timeout: 30000 });
    await saveSaop(page);
    const resp = await saved;
    await saopStep(page, 'รายการ Container Operator');
    const before = await operatorRows(page);
    await page.reload();                                           // read back what the database holds
    await settle(page, 2500);
    await saopStep(page, 'รายการ Container Operator');
    const after = await operatorRows(page);
    test.info().annotations.push({ type: 'evidence', description: `${ref}: บันทึกขั้นที่ 1 → ${resp.request().method()} ${resp.url().split('?')[0].slice(-60)} ${resp.status()} · ขั้นที่ 2 ก่อน/หลังโหลดใหม่ ${before.length}/${after.length} Operator` });
    expect(resp.status(), 'การบันทึกต้องสำเร็จ (2xx)').toBeLessThan(300);
    expect(after, 'ข้อมูลขั้นที่ 2 ต้องถูกเก็บในฐานข้อมูล').toEqual(before);
  });

  // @tc_id 69E-COMM-046 @req_code IF-07
  test('69E-COMM-046: ทดสอบการดึงข้อมูลด้วย ID (Get by ID)', async ({ page }) => {
    const { ref } = await readySaop(page, 1);
    await openSaop(page);
    const row = await saopRow(page, ref);
    // the document is read with GET …/ship-agent-operator/get-by-id, its ID sent in the ref-id header
    const got = page.waitForResponse(r => r.request().method() === 'GET' && /ship-agent-operator\/get-by-id/.test(r.url()), { timeout: 30000 }).catch(() => null);
    await saopItem(page, row, 'View');
    const resp = await got;
    const id = (page.url().match(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/) || [''])[0];
    const body = resp ? await resp.text() : '';
    await expect.poll(() => saopRef(page), { timeout: 15000 }).toBe(ref);
    test.info().annotations.push({ type: 'evidence', description: `เปิด ${ref} (id ${id}) → ${resp ? resp.url().split('?')[0].replace(/^https?:\/\/[^/]+/, '') : 'ไม่พบคำขอ get by id'} ${resp?.status() ?? ''} ref-id ${resp?.request().headers()['ref-id'] === id ? 'ตรงกัน' : 'ไม่ตรง'}` });
    expect(resp, 'ต้องเรียก API ดึงข้อมูลด้วย ID').not.toBeNull();
    expect(resp!.request().headers()['ref-id'], 'ต้องส่ง ID ของเอกสารที่เปิด').toBe(id);
    expect(body, 'ข้อมูลที่ได้ต้องเป็นเอกสารเดียวกับที่บันทึก').toContain(ref);
  });

  // @tc_id 69E-COMM-047 @req_code IF-07
  test('69E-COMM-047: ทดสอบฟังก์ชัน Quick Create Vessel/RCN', async ({ page }) => {
    await clisAdd(page);
    await page.getByRole('button', { name: /Add Vessel|เพิ่มข้อมูลเรือ/ }).first().click();
    const dlg = page.locator('.ant-modal-content:visible').filter({ hasText: 'Add Vessel' }).last();
    await expect(dlg, "ต้องเปิดหน้าต่างเพิ่มข้อมูลเรือ ('+')").toBeVisible();
    const inputs = dlg.locator('input[type=text]:not([readonly]):not([disabled]), input[type=search]:not([disabled]), input:not([type]):not([readonly]):not([disabled])');
    const ids = await inputs.evaluateAll(els => els.map(e => e.id));
    for (const id of ids) {
      const el = page.locator('#' + id);
      if (/port/i.test(id)) {          // Port of Discharge: a search select
        await el.click({ force: true }); await el.fill('THLCH');
        await page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option').first().click({ timeout: 10000 }).catch(() => {});
        continue;
      }
      if (/time/i.test(id)) { await el.click(); await el.fill('10:00'); await page.keyboard.press('Enter'); continue; }
      if (/date/i.test(id)) { await pickDate(page, id, new Date(2026, 11, 20)); continue; }
      if (/rcn/i.test(id)) { await el.fill(`SQ${Date.now().toString().slice(-10)}`); continue; }
      if (/vessel|name/i.test(id)) { await el.fill('TIFFA_TEST_01'); continue; }
      if (await el.inputValue() === '') await el.fill('SQA01');
    }
    await dlg.getByRole('button', { name: /เพิ่มข้อมูลเรือ$/ }).last().click();
    await settle(page, 1500);
    const err = [...await dlg.locator('.ant-form-item-explain-error').allInnerTexts().catch(() => []), ...await page.locator('.ant-message, .ant-notification, .alert-overlay:visible').allInnerTexts()].join(' | ').replace(/\s+/g, ' ');
    const values = await page.locator('main input').evaluateAll(els => els.map(e => (e as HTMLInputElement).value));
    test.info().annotations.push({ type: 'evidence', description: `ช่องในหน้าต่าง: ${ids.join(', ')} · ข้อผิดพลาด: ${err || '-'} · ค่าบนหน้าจอ: ${values.filter(Boolean).slice(0, 8).join(', ')}` });
    expect(await dlg.isVisible(), `หน้าต่างต้องปิดหลังเพิ่มข้อมูลเรือ (${err})`).toBe(false);
    expect(values, 'ข้อมูลเรือใหม่ต้องแสดงบนหน้าจอทันที').toContain('TIFFA_TEST_01');
  });

  // @tc_id 69E-COMM-048 @req_code IF-07
  test('69E-COMM-048: ทดสอบการ Export รายงาน PDF', async ({ page }) => {
    const ref = td('69E-MMAN-067', 'Reference No');
    await openMman(page, 'inbound');
    const dl = await rowDownload(page, await findRow(page, ref, td('69E-MMAN-067', 'Voyage')), 'Cargo Manifest');
    const pdf = await readDownload(dl);
    const text = pdfText(pdf);
    test.info().annotations.push({ type: 'evidence', description: `${dl.suggestedFilename()} ${pdf.length} bytes` });
    expect(pdf.subarray(0, 5).toString()).toBe('%PDF-');
    expect(dl.suggestedFilename()).toContain(ref);
    expect(text).toContain(td('69E-MMAN-067', 'Voyage'));
  });

  // @tc_id 69E-COMM-049 @req_code IF-07
  test('69E-COMM-049: ทดสอบการตรวจสอบข้อมูลก่อนบันทึก (Validation)', async ({ page }) => {
    await login(page);
    await gotoRetry(page, vsedUrl('inbound', '/mgt/add'));
    await expect(page.locator('#input_text_vsed_inbound_vessel_name')).toBeVisible({ timeout: 30000 });
    const writes: string[] = [];
    page.on('request', r => { if (r.method() !== 'GET' && /vessel-schedule/.test(r.url()) && !/filter|get-|check/.test(r.url())) writes.push(r.method() + ' ' + r.url().split('?')[0].slice(-50)); });
    await page.getByRole('button', { name: 'บันทึก', exact: true }).click();
    await settle(page, 2000);
    const msg = (await page.locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-form-item-explain-error').allInnerTexts()).join(' | ').replace(/\s+/g, ' ');
    test.info().annotations.push({ type: 'evidence', description: `บันทึกโดย Vessel Name ว่าง: ข้อความ "${msg.slice(0, 200)}" · คำขอบันทึก ${writes.join(', ') || 'ไม่มี'}` });
    expect(msg, "ต้องแจ้ง 'กรุณากรอกข้อมูลให้ครบถ้วน'").toMatch(/กรุณา/);
    expect(writes, 'ต้องไม่เรียก API บันทึกข้อมูล').toEqual([]);
  });

  // @tc_id 69E-COMM-050 @req_code IF-08, FR-VS-10
  test('69E-COMM-050: ทดสอบการดึงข้อมูล Timeline ด้วย Header ที่ถูกต้อง', async ({ page }) => {
    const { req, modal } = await clisTimelineRequest(page);
    const h = await req.allHeaders();
    test.info().annotations.push({ type: 'evidence', description: `${req.method()} ${req.url().replace(/^https?:\/\/[^/]+/, '')} · ref-id=${h['ref-id']} send-typ=${h['send-typ']} · ${modal.slice(0, 160)}` });
    expect(h['ref-id'], 'ต้องส่ง Header ref-id').toMatch(/[0-9a-f-]{36}/);
    expect(h['send-typ']).toBe('TCD');
    expect(modal, 'ต้องแสดง Timeline ของ TCD').toMatch(/TCD/);
    expect(modal).toMatch(/\d{2}-\d{2}-\d{4} \d{2}:\d{2}/);
  });

  // @tc_id 69E-COMM-051 @req_code IF-08, FR-CL-09
  test('69E-COMM-051: ทดสอบการดึงข้อมูล Timeline สำหรับ CLIS แบบรายตู้', async ({ page }) => {
    await openClis(page);
    await clickChip(page, 'Accept');
    await clisItem(page, rows(page).first(), 'View');
    await clisStep(page, 'รายการตู้สินค้า');
    const c = rows(page).first();
    const no = ((await c.innerText()).match(/\b[A-Z]{4}\d{7}\b/) || [''])[0];
    await c.getByRole('button', { name: /Draft|Accept|Sent|Error|Cancel/ }).first().click();
    const dlg = page.locator('.ant-modal-content:visible').last();
    await expect(dlg).toBeVisible({ timeout: 15000 });
    const t = (await dlg.innerText()).replace(/\s+/g, ' ');
    test.info().annotations.push({ type: 'evidence', description: `ตู้ ${no}: ${t.slice(0, 240)}` });
    expect(t, 'Timeline ต้องเป็นของตู้ที่เลือก').toContain(no);
    expect(t).toMatch(/Container List Item/);
  });

  // @tc_id 69E-COMM-052 @req_code IF-08
  test('69E-COMM-052: ทดสอบการดึงข้อมูล Timeline กรณีส่ง Header ไม่ครบถ้วน', async ({ page }) => {
    const { req } = await clisTimelineRequest(page);
    const ok = await replay(page, req, () => {});
    const bad = await replay(page, req, h => { delete h['send-typ']; });
    test.info().annotations.push({ type: 'evidence', description: `Header ครบ → ${ok.status} · ไม่มี send-typ → ${bad.status} ${bad.body}` });
    expect(ok.status).toBe(200);
    expect(bad.status, 'ไม่มี send-typ ต้องถูกปฏิเสธ (4xx)').toBeGreaterThanOrEqual(400);
    expect(bad.body, "ต้องแจ้ง 'Invalid Header Information'").toMatch(/Invalid Header|header/i);
  });
});
