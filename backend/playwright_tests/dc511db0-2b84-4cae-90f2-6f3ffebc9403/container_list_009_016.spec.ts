import { test, expect, Page, Locator } from '@playwright/test';
import {
  openClis, rows, settle, cellTexts, clickChip, chipCount, CHIPS, rowMenuItems, closeMenu, rowItem, messages, createClisDraft,
  goStep, col, escapeRe,
} from './clis_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Container List (CLIS) — search limits, status counts, menus, 48-hour countdown, Draft number
// (FR-CL-01, FR-CL-02, FR-CL-03)

const norm = (items: string[]) => items.map(s => s.replace(/^XML \(CLIS\)$/, 'XML'));

/** ATA/ETA date and the countdown text of the ETA/ATA cell ("ATA 13/12/2026 17:00:00 21 ชม. 8 น."). */
function eta(cell: string) {
  const m = cell.match(/(ETA|ATA)\s+(\d{2})\/(\d{2})\/(\d{4})\s+(\d{2}):(\d{2})/);
  const c = cell.match(/(-?\d+)\s*ชม\.\s*(\d+)\s*น\./);
  return {
    kind: m?.[1] || '',
    at: m ? new Date(Number(m[4]), Number(m[3]) - 1, Number(m[2]), Number(m[5]), Number(m[6])) : null,
    left: c ? Number(c[1]) * 60 + Math.sign(Number(c[1]) || 1) * Number(c[2]) : null,   // minutes
  };
}

/** Rows that show the 48-hour countdown, with how far it is from ATA + 48 h (minutes). */
async function countdownRows(page: Page) {
  const cells = await cellTexts(page, 'ETA/ATA');
  const now = Date.now();
  return cells.map((c, i) => ({ i, c, ...eta(c) })).filter(r => r.left !== null && r.at)
    .map(r => ({ ...r, expected: Math.max(0, Math.round((r.at!.getTime() + 48 * 3600_000 - now) / 60000)) }));   // stops at 0 after 48 h
}

/** No row is inside its 48-hour window (ATA already passed, within the last 48 h; an ATA in the future does not count): the countdown cannot be seen today → BLOCKED. */
async function skipWhenNoWindow(page: Page, shown: number) {
  if (shown > 0) return;
  const cells = await cellTexts(page, 'ETA/ATA');
  const now = Date.now();
  const inWindow = cells.map(eta).filter(r => r.kind === 'ATA' && r.at && now >= r.at.getTime() && now - r.at.getTime() < 48 * 3600_000);
  const shownIn = inWindow.length ? cells.filter(c => { const r = eta(c); return r.kind === 'ATA' && r.at && now >= r.at.getTime() && now - r.at.getTime() < 48 * 3600_000; }) : cells.slice(0, 3);
  test.info().annotations.push({ type: 'evidence', description: inWindow.length ? `${inWindow.length} แถวที่ ATA อยู่ในช่วง 48 ชม. แต่ไม่แสดงตัวนับ: ${shownIn.slice(0, 6).join(' | ')}` : `ตัวอย่าง ETA/ATA: ${shownIn.join(' | ')}` });
  test.skip(inWindow.length === 0, `BLOCKED: วันนี้ไม่มีเอกสาร CLIS ที่ ATA อยู่ในช่วง 48 ชม. (ตรวจ ${cells.length} แถว) — ไม่มีรายการให้ดูตัวนับถอยหลัง`);
}

test.describe('Container List — สถานะ เมนู และตัวนับถอยหลัง', () => {
  test.beforeEach(() => test.setTimeout(180_000));

  // @tc_id 69E-CLIS-009 @req_code FR-CL-01
  test('69E-CLIS-009: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลค้นหา RCN No. เกินขอบเขตที่กำหนด', async ({ page }) => {
    await openClis(page);
    const box = page.getByPlaceholder(/ค้นหาด้วย Vessel Name/);
    await box.fill('1234567890123456');
    await page.getByRole('button', { name: 'Search', exact: true }).click();
    await settle(page, 1500);
    const msg = await messages(page).allInnerTexts();
    test.info().annotations.push({ type: 'evidence', description: `ข้อความหลังค้นหา RCN 16 หลัก: ${msg.join(' | ') || '-'}` });
    expect(msg.join(' '), "ต้องแจ้ง 'RCN No. exceeds maximum length of 15 characters'").toMatch(/exceeds maximum length|เกิน.*15/i);
  });

  // @tc_id 69E-CLIS-010 @req_code FR-CL-02
  test('69E-CLIS-010: ตรวจสอบการแสดงจำนวนรายการ Accept/ทั้งหมด ในคอลัมน์ TCD, MD, Port', async ({ page }) => {
    test.setTimeout(180_000);
    await openClis(page);
    await clickChip(page, 'Accept');
    const row = rows(page).first();
    const tcd = (await row.locator(':scope > td').nth(col('TCD')).innerText()).replace(/\s+/g, ' ');
    const port = (await row.locator(':scope > td').nth(col('Port')).innerText()).replace(/\s+/g, ' ');
    const [, st, acc, all] = tcd.match(/^(\S+(?: Accept)?) (\d+)\/(\d+)$/) || [];
    expect(st, `ช่อง TCD ต้องแสดง "สถานะ Accept/ทั้งหมด" (ได้ "${tcd}")`).toBeTruthy();
    expect(port).toMatch(/^\S+(?: Accept)? \d+\/\d+$/);
    // compare with the containers of that document
    await rowItem(page, row, 'Edit');
    await goStep(page, 'รายการตู้สินค้า');
    const total = Number(((await page.locator('.ant-pagination-total-text').first().innerText()).match(/Total (\d+)/) || ['', '0'])[1]);
    const accepted = (await rows(page).allInnerTexts()).filter(t => /\bAccept\b/.test(t.split(/\t/).slice(-4).join(' '))).length;
    test.info().annotations.push({ type: 'evidence', description: `TCD "${tcd}", Port "${port}" · ในเอกสารมีตู้ ${total} ตู้ (หน้าแรก Accept ${accepted})` });
    expect(Number(all), 'จำนวนทั้งหมดในช่อง TCD ต้องเท่ากับจำนวนตู้ในเอกสาร').toBe(total);
    expect(Number(acc), 'จำนวน Accept ต้องไม่เกินจำนวนทั้งหมด').toBeLessThanOrEqual(Number(all));
    if (total <= 10) expect(Number(acc), 'จำนวน Accept ต้องตรงกับตู้ที่ TCD Accept').toBe(accepted);
  });

  // @tc_id 69E-CLIS-011 @req_code FR-CL-02
  test('69E-CLIS-011: ตรวจสอบการแสดงปุ่มจัดการตามสถานะเอกสาร', async ({ page }) => {
    await openClis(page);
    await clickChip(page, 'Draft');
    // a Draft that has containers (an empty Draft has nothing to send)
    const counts = await cellTexts(page, 'ตู้ทั้งหมด - ไซต์ตู้ - ประเภทตู้');
    const i = counts.findIndex(c => /^[1-9]\d* ตู้/.test(c));
    expect(i, 'ต้องมี Draft ที่มีตู้สินค้า').toBeGreaterThanOrEqual(0);
    const draft = norm(await rowMenuItems(page, rows(page).nth(i)));
    await closeMenu(page);
    test.info().annotations.push({ type: 'evidence', description: `Draft (${counts[i]}): ${draft.join(', ')}` });
    expect(draft, 'Draft ต้องมี View, Edit, ส่งข้อมูล, Container List, XML').toEqual(['View', 'Edit', 'ส่งข้อมูล', 'Container List', 'XML']);
    await openClis(page);
    const sent = await clickChip(page, 'Sent');
    if (!sent) {
      test.info().annotations.push({ type: 'blocked', description: 'ส่วน Sent: ไม่มีเอกสารสถานะ Sent (ระบบทดสอบส่งต่อ Ezybus ไม่ได้) — ตรวจได้เฉพาะ Draft (ผ่าน)' });
      return;
    }
    const s = norm(await rowMenuItems(page, rows(page).first()));
    expect(s, 'Sent ต้องมีเฉพาะ View, Container List, XML').toEqual(['View', 'Container List', 'XML']);
  });

  // @tc_id 69E-CLIS-012 @req_code FR-CL-02
  test('69E-CLIS-012: ตรวจสอบตัวนับถอยหลัง 48 ชม. เมื่อมีการแก้ไขเวลา ETA/ATD ย้อนหลัง', async ({ page }) => {
    await openClis(page);
    const cd = await countdownRows(page);
    await skipWhenNoWindow(page, cd.length);
    expect(cd.length, 'ต้องมีรายการที่แสดงตัวนับถอยหลัง 48 ชม.').toBeGreaterThan(0);
    for (const r of cd) expect(Math.abs(r.left! - r.expected), `ตัวนับของแถว ${r.i + 1} ต้องเท่ากับ ATA + 48 ชม. − เวลาปัจจุบัน (${r.c})`).toBeLessThanOrEqual(3);
    test.skip(true, 'BLOCKED บางส่วน: ตัวนับคำนวณจาก ATA ปัจจุบันถูกต้อง แต่ ETA/ATA ของ CLIS มาจาก VSED ที่ Accept ของผู้ทดสอบคนอื่น (แก้ย้อนหลังเองไม่ได้)');
  });

  // @tc_id 69E-CLIS-013 @req_code FR-CL-02
  test('69E-CLIS-013: ตรวจสอบการแสดงผลการ์ดสรุป 3 ใบในสถานะ Sent', async ({ page }) => {
    await openClis(page);
    const cards = (await page.locator('.ant-card, [class*=card]').filter({ has: page.getByRole('button', { name: /: \d+$/ }) }).allInnerTexts())
      .map(s => s.replace(/\s+/g, ' ').trim());
    for (const t of ['Draft / Error / Sent', 'Accept / Partial Accept', 'Cancel']) {
      await expect(page.getByText(t, { exact: true }).first(), `ต้องมีการ์ด "${t}"`).toBeVisible();
    }
    await expect(page.getByRole('button', { name: /^Sent: \d+$/ })).toBeVisible();
    expect(await page.getByRole('button', { name: /^Send: \d+$/ }).count(), 'การ์ดต้องใช้คำว่า Sent ไม่ใช่ Send').toBe(0);
    const n = await clickChip(page, 'Sent');
    const shown = await rows(page).count();
    expect(shown, `กดการ์ด Sent (${n}) แล้วต้องแสดงเท่ากับจำนวนบนการ์ด`).toBe(Math.min(n, 25));
    const words = (await rows(page).allInnerTexts()).join(' ');
    expect(words, 'สถานะในตารางต้องไม่ใช้คำว่า Send').not.toMatch(/\bSend\b/);
    test.info().annotations.push({ type: 'evidence', description: `การ์ด: ${cards.join(' / ').slice(0, 200)} · Sent ${n} รายการ` });
  });

  // @tc_id 69E-CLIS-014 @req_code FR-CL-02
  test('69E-CLIS-014: ตรวจสอบการทำงานของตัวนับถอยหลัง 48 ชม. เมื่อสถานะเป็น Original Accept', async ({ page }) => {
    await openClis(page);
    const cd = await countdownRows(page);
    await skipWhenNoWindow(page, cd.length);
    expect(cd.length, 'ต้องมีรายการ ATA ที่แสดงตัวนับถอยหลัง 48 ชม.').toBeGreaterThan(0);
    for (const r of cd) {
      expect(r.kind, 'ตัวนับเริ่มเมื่อมี ATA (เรือเข้าแล้ว)').toBe('ATA');
      expect(Math.abs(r.left! - r.expected), `แถว ${r.i + 1}: ตัวนับ ${r.left} นาที ต้องเท่ากับ ATA + 48 ชม. − ตอนนี้ (${r.expected} นาที)`).toBeLessThanOrEqual(3);
    }
    test.info().annotations.push({ type: 'evidence', description: cd.map(r => `${r.c} → คาด ${r.expected} นาที`).join(' · ') });
  });

  // @tc_id 69E-CLIS-015 @req_code FR-CL-02
  test('69E-CLIS-015: ตรวจสอบการคำนวณใหม่ของตัวนับถอยหลัง 48 ชม. เมื่อแก้ไขเวลา ETA/ATD', async ({ page }) => {
    test.setTimeout(240_000);
    await openClis(page);
    const first = (await countdownRows(page)).filter(r => r.expected > 2);    // still counting
    await skipWhenNoWindow(page, first.length);
    await page.waitForTimeout(65_000);
    await page.reload();
    await settle(page, 2500);
    const again = await countdownRows(page);
    expect(first.length, 'ต้องมีรายการที่ยังนับถอยหลังอยู่').toBeGreaterThan(0);
    const r0 = first[0], r1 = again.find(r => r.c.split(' ').slice(0, 3).join(' ') === r0.c.split(' ').slice(0, 3).join(' '));
    expect(r1, 'แถวเดิมต้องยังแสดงตัวนับ').toBeTruthy();
    expect(r0.left! - r1!.left!, 'ตัวนับต้องคำนวณใหม่ทุกครั้ง (ลดลงตามเวลา)').toBeGreaterThanOrEqual(1);
    test.skip(true, 'BLOCKED บางส่วน: ตัวนับคำนวณใหม่ตามเวลา (ผ่าน) แต่การแก้ ETA/ATD ต้องทำที่ VSED ที่ Accept ของผู้ทดสอบคนอื่น');
  });

  // @tc_id 69E-CLIS-016 @req_code FR-CL-03
  test('69E-CLIS-016: ตรวจสอบการบันทึกข้อมูลและสร้างเลข Draft', async ({ page }) => {
    const { ref } = await createClisDraft(page);
    const d = new Date();
    const ymd = `${String(d.getFullYear()).slice(2)}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`;
    expect(ref, 'เลข Draft ต้องเป็น DF-CLISYYMMDDXXXXXX').toMatch(new RegExp(`^DF-CLIS${ymd}\\d{6}$`));
    await expect(page.getByText(/สถานะปัจจุบัน:\s*Draft/)).toBeVisible();
    await expect(page.getByText('Container List Created.').first()).toBeVisible();
  });
});
