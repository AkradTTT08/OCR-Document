import { test, expect, Page, Locator } from '@playwright/test';
import { openVsed, clickChip, chipCount, rows, settle, rowMenuItems, closeMenu, openMenu, blockWrites, createVsedDraft, openOwnDraft, colTexts } from './vsed_helpers';
import { openSaop, rowItem as saopItem, goStep as saopStep, operatorRows } from './saop_helpers';
import { openClis, readyClis, clisRow, sendClis } from './clis_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Common requirements — answers from Ezybus (IF-02) and cancelling (IF-03), on the real screens

const text = async (l: Locator) => (await l.innerText()).replace(/\s+/g, ' ');
/** Timeline entries (status, date, message), latest first as the modal lists them. */
const entries = (t: string) => [...t.matchAll(/(Partial Accept|Pre Arrival Accept|Close Vessel|Accept|Draft|Sent|Error|Cancel) (\d{2}-\d{2}-\d{4} \d{2}:\d{2})(?::\d{2})? (.*?)(?= (?:Partial Accept|Pre Arrival Accept|Close Vessel|Accept|Draft|Sent|Error|Cancel) \d{2}-\d{2}-\d{4}|$)/g)]
  .map(m => ({ status: m[1], at: m[2], msg: m[3].trim() }));

async function statusTimeline(page: Page, row: Locator, nth = 0) {
  await row.getByRole('button', { name: /Draft|Accept|Sent|Error|Cancel|Close/ }).nth(nth).click();
  const d = page.locator('.ant-modal-content:visible').last();
  await expect(d, 'ต้องเปิด Timeline').toBeVisible({ timeout: 15000 });
  await settle(page, 800);
  const t = await text(d);
  await page.keyboard.press('Escape');
  await settle(page, 500);
  return t;
}

test.describe('Common Requirements — ผลตอบกลับและการยกเลิก', () => {
  test.beforeEach(() => test.setTimeout(240_000));

  // @tc_id 69E-COMM-020 @req_code IF-01
  test('69E-COMM-020: ตรวจสอบว่า Mailbox ต้องไม่เปลี่ยนเป็น HDVJ หากการส่งข้อมูลไปยัง Ezybus ล้มเหลว', async ({ page }) => {
    const { ref } = await readyClis(page, 1);
    await openClis(page);
    await page.route('**/e_custom/submit', r => r.fulfill({ status: 502, contentType: 'application/json', body: JSON.stringify({ success: false, message: 'Rejected by Ezybus' }) }));
    const r = await sendClis(page, await clisRow(page, ref), 30_000);
    await page.unroute('**/e_custom/submit');
    const shown = r.message;
    await openClis(page);
    const row = (await (await clisRow(page, ref)).innerText()).replace(/\s+/g, ' ');
    test.info().annotations.push({ type: 'evidence', description: `Ezybus ปฏิเสธ (502) · ข้อความบนจอ: "${shown || '-'}" · แถว: ${row.slice(0, 200)}` });
    expect(row, 'Mailbox ต้องคงเดิม ไม่เปลี่ยนเป็น HDVJ').not.toMatch(/HDVJ\d+/);
    expect(shown, 'ต้องแจ้งเตือนว่าการส่งข้อมูลล้มเหลว').toMatch(/ไม่สำเร็จ|ล้มเหลว|Error|Failed|Rejected|ผิดพลาด/i);
  });

  // @tc_id 69E-COMM-021 @req_code IF-02
  test('69E-COMM-021: ทดสอบการรับผลตอบกลับสถานะ Accept จาก Ezybus และการบันทึกข้อมูล', async ({ page }) => {
    // an Ezybus answer cannot be produced here: a VSED that Ezybus answered with Accept is checked
    await openVsed(page);
    await clickChip(page, 'Pre Arrival Accept');
    const row = rows(page).first();
    const cells = (await row.innerText()).replace(/\s+/g, ' ');
    const e = entries(await statusTimeline(page, row));
    test.info().annotations.push({ type: 'evidence', description: `แถว: ${cells.slice(0, 200)} · Timeline: ${e.slice(0, 3).map(x => `${x.status} ${x.at} ${x.msg}`).join(' / ')}` });
    expect(cells, 'ต้องบันทึก RCN ที่ได้จาก Ezybus').toMatch(/\b\d{17}\b/);
    expect(e[0]?.status, 'สถานะล่าสุดต้องเป็น Accept').toMatch(/Accept/);
    expect(e[0]?.at, 'ต้องบันทึกเวลาที่ได้รับผล').toMatch(/\d{2}-\d{2}-\d{4} \d{2}:\d{2}/);
  });

  // @tc_id 69E-COMM-022 @req_code IF-02
  test('69E-COMM-022: ทดสอบการรับผลตอบกลับสถานะ Error จาก Ezybus และการบันทึก Error Log', async ({ page }) => {
    await openVsed(page);
    const n = await clickChip(page, 'Error');
    test.skip(!n, 'BLOCKED: ไม่มีเอกสาร VSED สถานะ Error');
    const e = entries(await statusTimeline(page, rows(page).first()));
    test.info().annotations.push({ type: 'evidence', description: e.slice(0, 3).map(x => `${x.status} ${x.at} ${x.msg}`).join(' / ') });
    expect(e[0]?.status).toBe('Error');
    expect(e[0]?.msg.replace(/^Vessel Schedule\s*/, ''), 'ต้องบันทึกรายละเอียดข้อผิดพลาด (Error Code / Message) จาก Ezybus').toMatch(/\w{3,}/);
    expect(e[0]?.msg, 'รายละเอียดต้องมากกว่าคำว่า Error เฉย ๆ').not.toMatch(/^(Vessel Schedule )?Error\.?$/i);
  });

  // @tc_id 69E-COMM-023 @req_code IF-02
  test('69E-COMM-023: ทดสอบการรับผลตอบกลับสถานะต่างๆ จาก Ezybus', async ({ page }) => {
    const seen: string[] = [];
    for (const chip of ['Sent', 'Error', 'Pre Arrival Accept']) {
      await openVsed(page);
      const n = await chipCount(page, chip);
      if (!n) { seen.push(`${chip}: 0`); continue; }
      await clickChip(page, chip);
      const tcd = await colTexts(page, 'TCD');
      seen.push(`${chip}: ${n} (${tcd.slice(0, 2).join(' / ')})`);
      const want = chip === 'Pre Arrival Accept' ? /Accept/ : new RegExp(chip);
      for (const t of tcd) expect(t, `เอกสารในการ์ด ${chip} ต้องแสดงสถานะ ${chip}`).toMatch(want);
    }
    test.info().annotations.push({ type: 'evidence', description: seen.join(' · ') });
    expect(seen.filter(s => !/: 0$/.test(s)).length, 'ต้องมีเอกสารที่ได้รับผลตอบกลับอย่างน้อย 2 สถานะ').toBeGreaterThanOrEqual(2);
  });

  // @tc_id 69E-COMM-024 @req_code IF-02
  test('69E-COMM-024: ทดสอบการอัปเดตสถานะเอกสารและราย Item ตามผลตอบกลับ', async ({ page }) => {
    // a Ship Agent Operator that Ezybus answered Partial Accept (someone else's: opened with writes blocked)
    await openSaop(page);
    const tried = await blockWrites(page);
    await clickChip(page, 'Partial Accept');
    const head = (await rows(page).first().innerText()).replace(/\s+/g, ' ');
    await saopItem(page, rows(page).first(), 'Edit');
    await saopStep(page, 'รายการ Container Operator');
    const items = await operatorRows(page);
    const states = items.map(r => (r.match(/(Accept|Error|Draft|Sent|Cancel)/) || [''])[1]);
    test.info().annotations.push({ type: 'evidence', description: `เอกสาร: ${head.slice(0, 160)} · ราย Item: ${states.join(', ')} (ไม่บันทึก ${tried.length})` });
    expect(head).toMatch(/Partial Accept/);
    expect(states.filter(s => s === 'Accept').length, 'ต้องมีบาง Item ที่ Accept').toBeGreaterThan(0);
    expect(states.filter(s => s && s !== 'Accept').length, 'และบาง Item ที่ยังไม่ Accept (จึงเป็น Partial)').toBeGreaterThan(0);
  });

  // @tc_id 69E-COMM-025 @req_code IF-02
  test('69E-COMM-025: ทดสอบการรับผลตอบกลับที่ TCD', async ({ page }) => {
    await openVsed(page);
    await clickChip(page, 'Pre Arrival Accept');
    const t = await statusTimeline(page, rows(page).first(), 0);
    const e = entries(t);
    test.info().annotations.push({ type: 'evidence', description: t.slice(0, 300) });
    expect(t, 'ต้องเป็น Timeline ของ TCD').toMatch(/TCD/);
    expect(e[0]?.status).toMatch(/Accept/);
  });

  // @tc_id 69E-COMM-026 @req_code IF-03, FR-VS-14
  test('69E-COMM-026: ทดสอบการสร้างเลข Ref และส่ง XML ยกเลิกเอกสาร (CANAMAN)', async ({ page }) => {
    const { ref } = await createVsedDraft(page);
    await openVsed(page);
    const row = await openOwnDraft(page, ref, '');
    const items = await rowMenuItems(page, row);
    await closeMenu(page);
    test.info().annotations.push({ type: 'evidence', description: `เมนูของ Draft ${ref}: ${items.join(', ')}` });
    expect(items, 'เอกสาร Draft ต้องมีคำสั่ง Cancel (CANAMAN) ตาม IF-03').toContain('Cancel');
  });

  // @tc_id 69E-COMM-027 @req_code IF-03
  test('69E-COMM-027: ทดสอบการปฏิเสธการยกเลิกเอกสารที่อยู่ในสถานะ Sent หรือ Accept', async ({ page }) => {
    await openVsed(page);
    const n = await clickChip(page, 'Sent');
    test.skip(!n, 'BLOCKED: ไม่มีเอกสาร VSED สถานะ Sent');
    const items = await rowMenuItems(page, rows(page).first());
    if (!items.includes('Cancel')) {
      await closeMenu(page);
      test.info().annotations.push({ type: 'evidence', description: `เอกสาร Sent ไม่มีคำสั่ง Cancel (${items.join(', ')}) — ระบบไม่อนุญาตให้ยกเลิก` });
      return;
    }
    const tried = await blockWrites(page);
    await openMenu(page).locator('.ant-dropdown-menu-item').filter({ hasText: /^\s*Cancel\s*$/ }).first().click();
    await settle(page, 1500);
    const msg = (await page.locator('.ant-modal-content:visible, .ant-message, .alert-overlay:visible').allInnerTexts()).join(' | ').replace(/\s+/g, ' ');
    test.info().annotations.push({ type: 'evidence', description: `กด Cancel ที่เอกสาร Sent: "${msg.slice(0, 200)}" (ไม่ยืนยัน ${tried.length})` });
    await page.keyboard.press('Escape');
    expect(msg, 'ต้องแจ้งว่าไม่สามารถยกเลิกเอกสารในสถานะนี้ได้').toMatch(/ไม่สามารถ|Cannot/i);
  });
});
