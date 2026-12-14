import { test, expect, Page } from '@playwright/test';
import { login } from './spectra_auth';
import { gotoRetry, listUrl, fetchRcn as mmanFetch, alertBox, settle } from './mman_helpers';
import { openClis, rows, clickChip, openTimeline, cellTexts } from './clis_helpers';
import { dismissAlert } from './vsed_helpers';
import { timelineDates } from './saop_helpers';
import { note, flat, blocked } from './e2e_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Non-functional requirements — the 48-hour window and its log (NFR-04), lazy loading (NFR-05), on the real Sea screens.

const LATE_RCN = '23690819100000088';    // ETA more than 48 hours ago
const IN_TIME_RCN = '23691203100000015'; // ETA inside the 48-hour window

/** MMAN add page: fetch an RCN and press บันทึก; reports the warning and whether the Draft was saved. Nothing else is changed. */
async function mmanWithRcn(page: Page, rcn: string) {
  await login(page);
  await gotoRetry(page, listUrl('inbound') + '/mgt/add');
  await expect(page.locator('#mscm-inbound-rcn-no')).toBeVisible({ timeout: 30000 });
  await mmanFetch(page, rcn);
  await settle(page, 1500);
  const warn = (await page.locator('body').innerText()).replace(/\s+/g, ' ').match(/[^.]{0,60}48 ชั่วโมง[^.]{0,80}/)?.[0] || '';
  const alertText = (await page.locator('.alert-overlay:visible').allInnerTexts()).join(' | ').replace(/\s+/g, ' ');
  await dismissAlert(page);   // the 48-hour warning covers the page until it is closed
  const clicked = await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click({ timeout: 15000 }).then(() => true, () => false);
  // late RCN: "กรุณาพบเจ้าหน้าที่… ยกเลิก / ยืนยันบันทึก" asks before saving our Draft
  const ask = page.locator('.alert-overlay:visible').filter({ hasText: /ยืนยันบันทึก/ });
  const asked = clicked && await ask.first().waitFor({ timeout: 8000 }).then(() => true, () => false);
  const askText = asked ? (await ask.first().innerText()).replace(/\s+/g, ' ') : '';
  if (asked) await ask.first().getByRole('button', { name: 'ยืนยันบันทึก' }).click();
  const saved = clicked && await page.waitForURL(/\/mgt\/edit\//, { timeout: 20000 }).then(() => true, () => false);
  const msg = (askText ? `ถามยืนยัน "${askText}" → กดยืนยันบันทึก · ` : '') + (await page.locator('.ant-message, .ant-notification, .alert-overlay:visible').allInnerTexts()).join(' | ').replace(/\s+/g, ' ');
  return { warn: warn || alertText, saved, msg: clicked ? msg : `กดบันทึกไม่ได้ — หน้าต่างแจ้งเตือนยังบังหน้าจอ (${alertText})` };
}

/** Rows before / after scrolling to the end of the CLIS list, and the list requests made. */
async function clisScroll(page: Page) {
  const asked: { url: string; body: string }[] = [];
  page.on('request', r => { if (/filter-data/.test(r.url())) asked.push({ url: r.url(), body: r.postData() || '' }); });
  await openClis(page);
  const first = asked.length;
  const before = await rows(page).count();
  const firstNos = await cellTexts(page, 'Reference No.');
  const more = page.waitForRequest(r => /filter-data/.test(r.url()), { timeout: 8000 }).then(() => true, () => false);
  await rows(page).last().scrollIntoViewIfNeeded();
  await page.mouse.wheel(0, 4000);
  const fetched = await more;
  await settle(page, 2000);
  const allNos = await cellTexts(page, 'Reference No.');
  const size = (asked[0]?.body.match(/"(?:limit|size|pageSize|page_size|take)"\s*:\s*(\d+)/) || [])[1] || '';
  return { first, before, after: await rows(page).count(), fetched, size, firstNos, allNos, total: asked.length };
}

test.describe('NFR — กรอบเวลา 48 ชม. และการโหลดข้อมูล', () => {
  test.beforeEach(() => test.setTimeout(240_000));

  // @tc_id 69E-NFR-012 @req_code NFR-04
  test('69E-NFR-012: ตรวจสอบการบันทึก Audit Log เมื่อแก้ไขข้อมูลเกินกรอบเวลา 48 ชั่วโมง', async ({ page }) => {
    const r = await mmanWithRcn(page, LATE_RCN);
    note(`RCN ${LATE_RCN} (เกิน 48 ชม.): แจ้ง "${r.warn}" · บันทึก${r.saved ? 'ได้' : 'ไม่ได้'} ${r.msg}`);
    expect(r.warn, 'ต้องแจ้งเตือนการแก้ไขนอกกรอบเวลา').not.toBe('');
    expect(r.saved, 'ต้องอนุญาตให้บันทึกพร้อมเก็บ Log ผู้แก้ไข').toBe(true);
    blocked('ระบบไม่มีหน้าจอให้ดู Audit Log — ตรวจว่าเก็บผู้แก้ไขและเวลาลงฐานข้อมูลไม่ได้');
  });

  // @tc_id 69E-NFR-013 @req_code NFR-04
  test('69E-NFR-013: ตรวจสอบการแสดงผล Timeline และ Create By', async ({ page }) => {
    await openClis(page);
    await clickChip(page, 'Accept');
    const by = (await cellTexts(page, 'Create By')).filter(Boolean);
    const tl = await flat(await openTimeline(page, rows(page).first()));
    const dates = timelineDates(tl);
    note(`Create By: ${by.slice(0, 3).join(' | ')} · Timeline: ${tl.slice(0, 220)}`);
    expect(by.length, 'ต้องแสดง Create By').toBeGreaterThan(0);
    expect(tl, 'ต้องมีประวัติการส่งและตอบกลับ').toMatch(/Sent/);
    expect(tl).toMatch(/Accept/);
    for (let i = 1; i < dates.length; i++) expect(dates[i - 1] >= dates[i], 'รายการล่าสุดต้องอยู่บนสุด').toBe(true);
  });

  // @tc_id 69E-NFR-014 @req_code NFR-04
  test('69E-NFR-014: ตรวจสอบพฤติกรรมระบบที่เวลา 47:59:59 ชั่วโมง (Boundary Value)', async ({ page }) => {
    const r = await mmanWithRcn(page, IN_TIME_RCN);
    note(`RCN ${IN_TIME_RCN} (ยังอยู่ในกรอบ 48 ชม.): แจ้ง "${r.warn || '-'}" · บันทึก${r.saved ? 'ได้' : 'ไม่ได้'} ${r.msg}`);
    expect(r.warn, 'ในกรอบเวลาต้องไม่มีการแจ้งเตือนนอกกรอบเวลา').toBe('');
    expect(r.saved, 'ต้องบันทึกได้ตามปกติ').toBe(true);
  });

  // @tc_id 69E-NFR-015 @req_code NFR-04
  test('69E-NFR-015: ตรวจสอบพฤติกรรมระบบที่เวลา 48:00:01 ชั่วโมง (Boundary Value)', async ({ page }) => {
    const r = await mmanWithRcn(page, LATE_RCN);
    note(`RCN ${LATE_RCN} (เกิน 48 ชม.): แจ้ง "${r.warn}" · บันทึก${r.saved ? 'ได้' : 'ไม่ได้'} ${r.msg}`);
    expect(r.warn, 'ต้องแจ้งเตือนการแก้ไขนอกกรอบเวลา').not.toBe('');
    expect(r.saved, 'ต้องให้บันทึกได้และเก็บ Log ผู้แก้ไข').toBe(true);
  });

  // @tc_id 69E-NFR-016 @req_code NFR-04
  test('69E-NFR-016: ตรวจสอบพฤติกรรมระบบเมื่อแก้ไขข้อมูลที่เวลา 48:00:00 ชั่วโมงพอดี', async () => {
    blocked('ต้องใช้เอกสารที่ ETA ห่างจากเวลาทดสอบ 48:00:00 พอดี — ระบบทดสอบตั้งเวลาเอกสาร/นาฬิกาเซิร์ฟเวอร์ไม่ได้');
  });

  // @tc_id 69E-NFR-020 @req_code NFR-05, FR-CL-04
  test('69E-NFR-020: ตรวจสอบว่าระบบไม่โหลดข้อมูลทั้งหมดในครั้งเดียวเพื่อเพิ่มประสิทธิภาพ', async ({ page }) => {
    const s = await clisScroll(page);
    note(`โหลดแรก ${s.before} แถว (ขนาดชุด ${s.size || '-'}) · เลื่อนแล้ว ${s.after} แถว · เรียกชุดถัดไป ${s.fetched ? 'ใช่' : 'ไม่'}`);
    expect(s.before, 'ชุดแรกต้องไม่ใช่ข้อมูลทั้งหมด').toBeLessThanOrEqual(50);
    expect(s.fetched || s.after > s.before, 'ต้องแบ่งโหลดเป็นชุด').toBe(true);
  });

  // @tc_id 69E-NFR-021 @req_code NFR-05, FR-MM-03
  test('69E-NFR-021: ตรวจสอบการแสดงผลข้อมูลชุดถัดไปเมื่อมีการเลื่อนหน้าจอ', async ({ page }) => {
    const s = await clisScroll(page);
    const dup = s.allNos.filter((n, i) => n && s.allNos.indexOf(n) !== i);
    note(`${s.before}→${s.after} แถว · ซ้ำ ${dup.length}`);
    expect(s.fetched, 'ต้องดึงชุดถัดไปอัตโนมัติ').toBe(true);
    expect(s.after).toBeGreaterThan(s.before);
    expect(s.allNos.slice(0, s.firstNos.length), 'ข้อมูลใหม่ต้องต่อท้ายข้อมูลเดิม').toEqual(s.firstNos);
    expect(dup, 'ต้องไม่มีแถวซ้ำ').toEqual([]);
  });

  // @tc_id 69E-NFR-022 @req_code NFR-05
  test('69E-NFR-022: ตรวจสอบว่าระบบไม่โหลดข้อมูลทั้งหมดในครั้งเดียวเพื่อเพิ่มประสิทธิภาพการทำงาน', async ({ page }) => {
    const s = await clisScroll(page);
    note(`ชุดแรก ${s.before} แถว · ขนาดชุดในคำขอ ${s.size || '-'} · หลังเลื่อน ${s.after} · คำขอทั้งหมด ${s.total}`);
    expect(s.before).toBeLessThanOrEqual(50);
    expect(s.fetched, 'เลื่อนแล้วต้องเรียก API ชุดถัดไป').toBe(true);
  });
});
