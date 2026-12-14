import { test, expect, Page, Locator } from '@playwright/test';
import { openVsed, clickChip as vsedChip, rows, settle, search as vsedSearch, rowMenuItems, closeMenu, openMenu, blockWrites, createVsedDraft, findVsedRow } from './vsed_helpers';
import { openSaop, clickChip as saopChip, openTimeline as saopTimeline, openAdd as saopAdd, fetchRcn as saopFetch, FETCH_RCN, readySaop, saopRow, sendSaop } from './saop_helpers';
import { openClis, openTimeline as clisTimeline, readyClis, clisRow, sendClis, skipIfNoAnswer, openAdd as clisAdd, fetchRcn as clisFetch, rowItem as clisItem } from './clis_helpers';
import { openList as openMman, filterStatus as mmanStatus } from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Common requirements — the same flow in every Sea menu (FR-X-02) and sending to Ezybus (IF-01), on the real screens

const text = async (l: Locator) => (await l.innerText()).replace(/\s+/g, ' ');
const firstStatus = (t: string) => (t.match(/(Partial Accept|Pre Arrival Accept|Accept|Draft|Sent|Error|Cancel|Close Vessel)/) || [''])[1];

/** Timeline of the first row's TCD status, and that status as the list shows it. */
async function tcdTimeline(page: Page, row: Locator, open: (row: Locator) => Promise<Locator>) {
  const cell = await row.innerText();
  const dlg = await open(row);
  const t = await text(dlg);
  await page.keyboard.press('Escape');
  await settle(page, 500);
  return { list: cell.replace(/\s+/g, ' '), timeline: t };
}

test.describe('Common Requirements — Flow และการส่งข้อมูล', () => {
  test.beforeEach(() => test.setTimeout(240_000));

  // @tc_id 69E-COMM-011 @req_code FR-X-02
  test('69E-COMM-011: ตรวจสอบความสอดคล้องของ Flow การทำงานในแต่ละเมนู', async ({ page }) => {
    const seen: string[] = [];
    const check = (menu: string, r: { list: string; timeline: string }) => {
      const latest = firstStatus(r.timeline.replace(/^.*?Timeline[^A-Z]*/, ''));
      seen.push(`${menu}: ล่าสุดใน Timeline "${latest}"`);
      expect(r.timeline, `${menu}: ต้องเปิด Modal Timeline (ประวัติสถานะพร้อมวันเวลา)`).toMatch(/(Draft|Sent|Accept|Error|Cancel)\s+\d{2}-\d{2}-\d{4} \d{2}:\d{2}/);
      expect(r.list, `${menu}: สถานะล่าสุดใน Timeline ต้องตรงกับหน้าตาราง`).toContain(latest);
    };
    await openVsed(page);
    await vsedChip(page, 'Pre Arrival Accept');
    const vr = rows(page).first();
    check('Vessel Schedule', await tcdTimeline(page, vr, async row => {
      await row.getByRole('button', { name: /Draft|Accept|Sent|Error|Cancel|Close/ }).first().click();
      const d = page.locator('.ant-modal-content:visible').last(); await expect(d).toBeVisible({ timeout: 15000 }); await settle(page, 800); return d;
    }));
    await openSaop(page);
    await saopChip(page, 'Accept');
    check('Ship Agent Operator', await tcdTimeline(page, rows(page).first(), row => saopTimeline(page, row)));
    await openClis(page);
    check('Container List', await tcdTimeline(page, rows(page).first(), row => clisTimeline(page, row)));
    await openMman(page, 'inbound');
    await mmanStatus(page, 'Accept');
    check('Master Sea Cargo Manifest', await tcdTimeline(page, rows(page).first(), async row => {
      await row.getByRole('button', { name: /Draft|Accept|Sent|Error|Cancel/ }).first().click();
      const d = page.locator('.ant-modal-content:visible').last(); await expect(d).toBeVisible({ timeout: 15000 }); await settle(page, 800); return d;
    }));
    test.info().annotations.push({ type: 'evidence', description: seen.join(' · ') });
  });

  // @tc_id 69E-COMM-013 @req_code FR-X-02
  test('69E-COMM-013: ตรวจสอบการบันทึกข้อมูลในหน้าจอตาม Flow', async ({ page }) => {
    const { ref } = await createVsedDraft(page, { name: 'TEST-SHIP' });
    await openVsed(page);
    const row = await findVsedRow(page, ref, ref);
    test.info().annotations.push({ type: 'evidence', description: `บันทึก Draft ${ref}: ${(await row.innerText()).replace(/\s+/g, ' ').slice(0, 160)}` });
    await expect(row, 'ข้อมูลที่บันทึกต้องแสดงในตาราง').toContainText(ref);
  });

  // @tc_id 69E-COMM-014 @req_code FR-X-02
  test('69E-COMM-014: ตรวจสอบความสอดคล้องของสถานะเอกสาร (Status Transition) ระหว่างการทำงานในแต่ละโมดูล', async ({ page }) => {
    // the VSED of the RCN (its status and vessel) …
    await openVsed(page);
    await vsedSearch(page, FETCH_RCN);
    const vsed = (await rows(page).first().innerText()).replace(/\s+/g, ' ');
    const vessel = (vsed.match(/KUO \w+|[A-Z][A-Z ]{2,}/) || [''])[0].trim();
    // … reaches SAOPER (looked up only, nothing saved) …
    await saopAdd(page);
    await saopFetch(page, FETCH_RCN);
    const inSaop = await page.locator('#sao-inbound-vessel-name').inputValue();
    // … and CLIS
    await clisAdd(page);
    await clisFetch(page, FETCH_RCN);
    const inClis = (await page.locator('main input').evaluateAll(els => els.map(e => (e as HTMLInputElement).value))).find(v => v === vessel) || '';
    test.info().annotations.push({ type: 'evidence', description: `VSED ${FETCH_RCN}: ${vsed.slice(0, 140)} · SAOPER ดึงได้ "${inSaop}" · CLIS ดึงได้ "${inClis}"` });
    expect(vsed, 'VSED ต้นทางต้องผ่าน Accept แล้ว').toMatch(/Accept/);
    expect(inSaop, 'SAOPER ต้องดึงข้อมูลเรือจาก VSED ได้').toBe(vessel);
    expect(inClis, 'CLIS ต้องดึงข้อมูลเรือเดียวกันได้').toBe(vessel);
  });

  // @tc_id 69E-COMM-015 @req_code FR-X-02
  test('69E-COMM-015: ตรวจสอบการทำงานของ Modal ยกเลิกเอกสาร (Cancel Modal) ในทุกโมดูล', async ({ page }) => {
    // Only other testers' accepted documents can be cancelled: every write is blocked (after signing in) and nothing is confirmed.
    await openVsed(page);
    const tried = await blockWrites(page);
    const seen: string[] = [];
    const look = async (menu: string, dlg: Locator) => {
      await expect(dlg, `${menu}: ต้องเปิด Modal ยกเลิก`).toBeVisible({ timeout: 15000 });
      const t = await text(dlg);
      const buttons = (await dlg.getByRole('button').allInnerTexts()).map(s => s.trim()).filter(Boolean);
      seen.push(`${menu}: "${t.slice(0, 80)}" ปุ่ม ${buttons.join('/')}`);
      expect(buttons.some(b => /ยกเลิก|Cancel|ปิด/.test(b)), `${menu}: ต้องมีปุ่มยกเลิก`).toBe(true);
      expect(buttons.some(b => /ยืนยัน|Confirm|ส่ง Cancel|ส่งข้อมูล|ตกลง/.test(b)), `${menu}: ต้องมีปุ่มยืนยัน`).toBe(true);
      await page.keyboard.press('Escape');
      await settle(page, 600);
    };
    await openVsed(page);
    await vsedChip(page, 'Pre Arrival Accept');
    const vrow = rows(page).filter({ hasText: /./ }).first();
    if ((await rowMenuItems(page, vrow)).includes('Cancel')) {
      await openMenu(page).locator('.ant-dropdown-menu-item').filter({ hasText: /^\s*Cancel\s*$/ }).first().click();
      await look('Vessel Schedule', page.locator('.ant-modal-content:visible').last());
    } else { await closeMenu(page); seen.push('Vessel Schedule: ไม่มีคำสั่ง Cancel'); }
    await openClis(page);
    await vsedChip(page, 'Accept');
    await clisItem(page, rows(page).first(), 'Edit');
    await page.getByRole('button', { name: 'รายการตู้สินค้า', exact: true }).first().click();
    await settle(page, 1500);
    await page.getByRole('button', { name: /ส่ง Cancel$/ }).first().click();
    await settle(page, 1500);
    await look('Container List', page.locator('.ant-modal-content:visible').filter({ hasText: 'สามารถ Cancel ได้' }).last());
    test.info().annotations.push({ type: 'evidence', description: `${seen.join(' · ')} (ไม่ยืนยัน — คำขอเขียน ${tried.length} รายการถูกกัน)` });
    test.skip(true, 'BLOCKED: เปิด Modal ยกเลิกได้ครบ แต่ยืนยันจริงไม่ได้ — เอกสารที่ยกเลิกได้เป็นของผู้ทดสอบคนอื่น');
  });

  // @tc_id 69E-COMM-016 @req_code IF-01
  test('69E-COMM-016: ตรวจสอบการเปลี่ยน Mailbox เป็น HDVJ เมื่อส่งข้อมูล CLIS สำเร็จ', async ({ page }) => {
    test.setTimeout(400_000);
    const { ref } = await readyClis(page, 1);
    await openClis(page);
    const r = await sendClis(page, await clisRow(page, ref));
    test.info().annotations.push({ type: 'evidence', description: `ส่ง ${ref} ไป ${r.recipients.join(', ')} · ${r.error || r.message}` });
    skipIfNoAnswer(r);
    expect(r.ok, r.error).toBe(true);
    await openClis(page);
    const row = (await rows(page).first().innerText()).replace(/\s+/g, ' ');
    expect(row, 'ส่งสำเร็จแล้ว Reference No. ต้องเป็น Mailbox HDVJ').toMatch(/HDVJ\d+/);
  });

  // @tc_id 69E-COMM-017 @req_code IF-01
  test('69E-COMM-017: ตรวจสอบว่า Mailbox ไม่เปลี่ยนหากการส่งข้อมูลล้มเหลว', async ({ page }) => {
    const { ref } = await readyClis(page, 1);
    await openClis(page);
    await page.route('**/e_custom/submit', r => r.abort('timedout'));    // Connection Timeout
    const r = await sendClis(page, await clisRow(page, ref), 30_000);
    await page.unroute('**/e_custom/submit');
    await openClis(page);
    const row = (await (await clisRow(page, ref)).innerText()).replace(/\s+/g, ' ');
    test.info().annotations.push({ type: 'evidence', description: `ส่งไม่สำเร็จ (${r.error || r.message}) · แถว: ${row.slice(0, 200)}` });
    expect(row, 'Mailbox ต้องไม่เปลี่ยนเป็น HDVJ').not.toMatch(/HDVJ\d+/);
    expect(row, 'ยังต้องเป็น Draft ของเราเลขเดิม').toContain(ref);
  });

  // @tc_id 69E-COMM-018 @req_code IF-01
  test('69E-COMM-018: ตรวจสอบการส่งข้อมูล XML ไปยัง Ezybus', async ({ page }) => {
    test.setTimeout(400_000);
    const { ref } = await readyClis(page, 1);
    await openClis(page);
    const sent = page.waitForRequest(q => /e_custom\/submit/.test(q.url()), { timeout: 30000 });
    const rP = sendClis(page, await clisRow(page, ref));
    const body = JSON.parse((await sent).postData() || '{}');
    const r = await rP;
    test.info().annotations.push({ type: 'evidence', description: `คำขอส่ง: doc_type ${body.doc_type} · ปลายทาง ${r.recipients.join(', ')} · ผล ${r.error || r.message || (r.ok ? 'สำเร็จ' : '-')}` });
    expect(body.doc_type).toBe('CLIS');
    expect(r.recipients.length).toBeGreaterThan(0);
    skipIfNoAnswer(r);
    expect(r.ok, r.error).toBe(true);
  });

  // @tc_id 69E-COMM-019 @req_code IF-01
  test('69E-COMM-019: ตรวจสอบการส่งข้อมูลไปยังปลายทาง TCD และ MD', async ({ page }) => {
    // where a Ship Agent Operator (it reports to TCD, MD and Port) would go: the request is stopped before it leaves the browser
    const { ref } = await readySaop(page, 1);
    await openSaop(page);
    let body: any = null;
    await page.route('**/e_custom/submit', r => { body = JSON.parse(r.request().postData() || '{}'); return r.abort(); });
    await sendSaop(page, await saopRow(page, ref), 15_000);
    await page.unroute('**/e_custom/submit');
    const to = (body?.recipient || []).map((x: any) => x.name);
    test.info().annotations.push({ type: 'evidence', description: `ปลายทางของ ${ref}: ${to.join(', ')} (ไม่ได้ส่งจริง)` });
    expect(to, 'ต้องส่งถึงกรมศุลกากร (TCD)').toContain('CUSTOMS');
    expect(to, 'ต้องส่งถึงกรมเจ้าท่า (MD)').toContain('MD');
  });
});
