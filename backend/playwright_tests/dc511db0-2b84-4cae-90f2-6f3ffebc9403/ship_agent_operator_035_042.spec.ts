import { test, expect, Page } from '@playwright/test';
import {
  emptySaop, validateSaop, openSaop, clickChip, rows, openTimeline, timelineDates, settle, saopRow, readySaop,
  sendSaop, skipIfNoAnswer, cellTexts,
} from './saop_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Ship Agent Operator (SAOPER) — Mandatory check (FR-SA-06), Timeline (FR-SA-07), sending (FR-SA-08)

const text = async (l: any) => (await l.innerText()).replace(/\s+/g, ' ');
/** Timeline entries: status, date and message. */
function entries(t: string) {
  return [...t.matchAll(/(Draft|Sent|Accept|Partial Accept|Error|Cancel) (\d{2}-\d{2}-\d{4} \d{2}:\d{2}) (.*?)(?= (?:Draft|Sent|Accept|Partial Accept|Error|Cancel) \d{2}-\d{2}-\d{4}|$)/g)]
    .map(m => ({ status: m[1], at: m[2], msg: m[3].trim() }));
}

test.describe('Ship Agent Operator — Timeline และส่งข้อมูล', () => {
  test.beforeEach(() => test.setTimeout(180_000));

  // @tc_id 69E-SAOP-035 @req_code FR-SA-06
  test('69E-SAOP-035: ทดสอบการตรวจสอบความถูกต้องตาม Mandatory ใน FF เมื่อมีฟิลด์บังคับว่างเปล่า', async ({ page }) => {
    await emptySaop(page);                                        // GoodsShipment (Container Operator) empty
    const v = await validateSaop(page);
    test.info().annotations.push({ type: 'evidence', description: `${v.result.slice(0, 400)} · ${v.panel}` });
    expect(v.result, "ต้องแจ้ง 'ข้อมูลไม่ครบถ้วนตามเงื่อนไข Mandatory'").toMatch(/ไม่ผ่าน \([1-9]\d*\)/);
    expect(v.panel, 'ต้องบันทึกผลว่าไม่ผ่าน').toMatch(/ผลการตรวจสอบ: ไม่ผ่าน/);
  });

  // @tc_id 69E-SAOP-036 @req_code FR-SA-07
  test('69E-SAOP-036: ทดสอบการเปิด Modal Timeline จากสถานะ TCD, MD หรือ Port', async ({ page }) => {
    await openSaop(page);
    await clickChip(page, 'Accept');
    const seen: string[] = [];
    for (const unit of ['TCD', 'MD', 'Port'] as const) {
      const m = await openTimeline(page, rows(page).first(), unit);
      const t = await text(m);
      expect(t, `Timeline ของ ${unit}`).toContain(`Timeline สถานะ ${unit === 'Port' ? 'P' : unit}`);
      expect(entries(t).length).toBeGreaterThan(0);
      seen.push(`${unit}: ${entries(t).length} รายการ`);
      await page.keyboard.press('Escape');
      await settle(page, 500);
    }
    test.info().annotations.push({ type: 'evidence', description: seen.join(' · ') });
  });

  // @tc_id 69E-SAOP-037 @req_code FR-SA-07
  test('69E-SAOP-037: ทดสอบการเรียงลำดับรายการล่าสุดบน Modal Timeline', async ({ page }) => {
    await openSaop(page);
    await clickChip(page, 'Partial Accept');
    const t = await text(await openTimeline(page, rows(page).first()));
    const d = timelineDates(t);
    test.info().annotations.push({ type: 'evidence', description: t.slice(0, 300) });
    expect(d.length).toBeGreaterThanOrEqual(3);
    expect(d, 'สถานะล่าสุดต้องอยู่บนสุด').toEqual([...d].sort((a, b) => b - a));
    const status = (await cellTexts(page, 'TCD'))[0];
    expect(entries(t)[0].status, 'รายการบนสุดต้องตรงกับสถานะปัจจุบันในตาราง').toBe(status.split(' ')[0] === 'Partial' ? 'Partial Accept' : status.split(' ')[0]);
  });

  // @tc_id 69E-SAOP-038 @req_code FR-SA-07
  test('69E-SAOP-038: ทดสอบการแสดงผล Modal Timeline ให้เป็นไปตามรูปแบบมาตรฐานเดียวกับใบขน', async ({ page }) => {
    await openSaop(page);
    await clickChip(page, 'Accept');
    const creator = (await cellTexts(page, 'Created By'))[0];
    const m = await openTimeline(page, rows(page).first());
    const t = await text(m);
    const e = entries(t);
    test.info().annotations.push({ type: 'evidence', description: `Timeline: ${t.slice(0, 300)} · ผู้สร้างเอกสาร ${creator}` });
    expect(t, 'ต้องมีหัว Timeline').toMatch(/Timeline สถานะ TCD/);
    expect(e.length).toBeGreaterThan(0);
    for (const x of e) expect(x.at, 'ทุกรายการต้องมีวันเวลา').toMatch(/\d{2}-\d{2}-\d{4} \d{2}:\d{2}/);
    expect(t, `ทุกรายการต้องแสดงผู้ทำรายการ (User) เช่น ${creator}`).toContain(creator);
  });

  // @tc_id 69E-SAOP-039 @req_code FR-SA-07
  test('69E-SAOP-039: ทดสอบการแสดงผล Modal Timeline เมื่อไม่มีประวัติสถานะ', async ({ page }) => {
    const { ref } = await emptySaop(page);                        // never sent
    await openSaop(page);
    const m = await openTimeline(page, await saopRow(page, ref));
    const t = await text(m);
    test.info().annotations.push({ type: 'evidence', description: t });
    expect(t).not.toMatch(/error|exception|undefined|null/i);
    expect(entries(t).map(x => x.status), 'เอกสารใหม่มีเพียงรายการสร้าง Draft').toEqual(['Draft']);
  });

  // @tc_id 69E-SAOP-040 @req_code FR-SA-07
  test('69E-SAOP-040: ทดสอบการแสดงผล Modal Timeline เมื่อคลิกสถานะในโหมด Read-only', async ({ page }) => {
    await openSaop(page);
    const n = await clickChip(page, 'Cancel');
    test.skip(!n, 'BLOCKED: ไม่มีเอกสารสถานะ Cancel');
    const t = await text(await openTimeline(page, rows(page).first()));
    const e = entries(t);
    test.info().annotations.push({ type: 'evidence', description: t.slice(0, 300) });
    expect(e[0].status).toBe('Cancel');
    expect(e.length, 'ต้องแสดงประวัติทั้งหมด').toBeGreaterThanOrEqual(3);
    expect(e[e.length - 1].status, 'ต้องย้อนไปถึงรายการสร้าง Draft').toBe('Draft');
  });

  // @tc_id 69E-SAOP-041 @req_code FR-SA-08
  test('69E-SAOP-041: ทดสอบการส่งข้อมูล SAOPER ไปยัง Ezybus', async ({ page }) => {
    test.setTimeout(400_000);
    const { ref } = await readySaop(page, 1);
    await openSaop(page);
    const r = await sendSaop(page, await saopRow(page, ref));
    test.info().annotations.push({ type: 'evidence', description: `ถามยืนยัน "${r.confirm}" · ส่งไป ${r.recipients.join(', ')} · ${r.error || r.message}` });
    expect(r.recipients.length, 'ต้องส่งไปปลายทาง (Hub)').toBeGreaterThan(0);
    skipIfNoAnswer(r);
    expect(r.ok, r.error).toBe(true);
    await openSaop(page);
    const tcd = (await cellTexts(page, 'TCD'))[0];
    expect(tcd, 'สถานะเอกสารต้องเปลี่ยนเป็น Sent (หรือผลตอบกลับ)').toMatch(/Sent|Accept|Error/);
  });

  // @tc_id 69E-SAOP-042 @req_code FR-SA-08
  test('69E-SAOP-042: ทดสอบการอัปเดตสถานะเมื่อได้รับผลตอบกลับจาก Ezybus', async ({ page }) => {
    // Ezybus answers cannot be produced here; a document Ezybus answered with Accept is checked instead
    await openSaop(page);
    await clickChip(page, 'Accept');
    const tcd = (await cellTexts(page, 'TCD'))[0];
    const t = await text(await openTimeline(page, rows(page).first()));
    const e = entries(t);
    test.info().annotations.push({ type: 'evidence', description: `ตาราง TCD "${tcd}" · Timeline: ${e.slice(0, 3).map(x => `${x.status} ${x.at} ${x.msg}`).join(' / ')}` });
    expect(tcd).toMatch(/^Accept/);
    expect(e[0].status).toBe('Accept');
    expect(e.some(x => x.status === 'Sent'), 'ต้องมีรายการส่งก่อนได้ผลตอบกลับ').toBe(true);
  });
});
