import { test, expect, Page } from '@playwright/test';
import {
  createVsedDraft, validateVsed, lastCheck, downloadXml, settle, openVsed, rows, clickChip, openRowTimeline, openOwnDraft, parseDmy,
  colTexts, filterColumn,
} from './vsed_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Vessel Schedule — validation (FR-VS-09) and the status Timeline (FR-VS-10)

const P = 'vsed_inbound_';

/** Dates in a timeline, top to bottom. */
async function timelineDates(dlg: ReturnType<Page['locator']>): Promise<number[]> {
  const t = (await dlg.innerText()).replace(/\s+/g, ' ');
  return [...t.matchAll(/(\d{2}-\d{2}-\d{4} \d{2}:\d{2})/g)].map(m => parseDmy(m[1])!.getTime());
}

test.describe('Vessel Schedule — ตรวจสอบความถูกต้อง และ Timeline', () => {
  // @tc_id 69E-VSED-061 @req_code FR-VS-09
  test('69E-VSED-061: ทดสอบความถูกต้องของ XML ที่สร้างจากการตรวจสอบ', async ({ page, context }) => {
    const { ref } = await createVsedDraft(page);
    const mgt = await downloadXml(page, 'page');
    const dlg = await validateVsed(page);
    // ดู XML: a new tab, a download or the XML shown in the dialog
    const tab = context.waitForEvent('page', { timeout: 8000 }).catch(() => null);
    const file = page.waitForEvent('download', { timeout: 8000 }).catch(() => null);
    await dlg.getByRole('button', { name: /ดู XML/ }).click();
    const [p, d] = await Promise.all([tab, file]);
    let xml = '';
    if (d) { const c: Buffer[] = []; for await (const x of await d.createReadStream()) c.push(Buffer.from(x)); xml = Buffer.concat(c).toString('utf8'); }
    else if (p) { await p.waitForLoadState(); xml = await p.content(); }
    else xml = (await page.locator('.ant-modal-content:visible pre, .ant-modal-content:visible code, .ant-modal-content:visible textarea').allInnerTexts()).join('\n');
    expect(xml, 'กด "ดู XML" ในหน้าตรวจสอบแล้วต้องแสดง XML').toMatch(/<\?xml|<[A-Za-z]/);
    expect(xml).toContain(ref);
    const dates = (s: string) => [...s.matchAll(/>(\d{4}-?\d{2}-?\d{2}[T ]?[\d:]*)</g)].map(m => m[1]);
    expect(dates(xml), 'รูปแบบวันที่/เวลาใน XML ต้องตรงกับ XML จากหน้า MGT').toEqual(dates(mgt.xml));
  });

  // @tc_id 69E-VSED-062 @req_code FR-VS-09
  test('69E-VSED-062: ตรวจสอบการบันทึกวันที่และเวลาที่ตรวจล่าสุด', async ({ page }) => {
    test.setTimeout(300_000);
    await createVsedDraft(page);
    await validateVsed(page);
    await page.keyboard.press('Escape');
    const first = await lastCheck(page);
    expect(first, 'ต้องแสดงวันที่และเวลาที่ตรวจล่าสุด').toMatch(/\d{2}\/\d{2}\/\d{4} \d{2}:\d{2}/);
    await page.waitForTimeout(61_000);
    await validateVsed(page);
    await page.keyboard.press('Escape');
    await settle(page, 1000);
    const second = await lastCheck(page);
    expect(second, 'กดตรวจใหม่แล้วเวลาต้องอัปเดต').not.toBe(first);
  });

  // @tc_id 69E-VSED-063 @req_code FR-VS-09
  test('69E-VSED-063: ตรวจสอบการบันทึกวันที่และเวลาที่ตรวจล่าสุดเมื่อกดปุ่มตรวจสอบความถูกต้อง VSED', async ({ page }) => {
    await createVsedDraft(page);
    const before = Date.now();
    await validateVsed(page);
    await page.keyboard.press('Escape');
    const t = await lastCheck(page);
    const when = parseDmy(t);
    expect(when, `อ่านเวลาตรวจล่าสุดไม่ได้: "${t}"`).not.toBeNull();
    expect(Math.abs(when!.getTime() - before), 'เวลาตรวจล่าสุดต้องเป็นเวลาที่เพิ่งกด').toBeLessThan(3 * 60_000);
  });

  // @tc_id 69E-VSED-064 @req_code FR-VS-09
  test('69E-VSED-064: ตรวจสอบการแจ้งเตือนเมื่อพบข้อมูลไม่ผ่านเกณฑ์ Mandatory ใน FF', async ({ page }) => {
    await createVsedDraft(page);
    await page.locator(`#input_text_${P}vessel_name`).fill('');
    const dlg = await validateVsed(page);
    const text = (await dlg.innerText()).replace(/\s+/g, ' ');
    const n = Number((text.match(/ไม่ผ่าน \((\d+)\)/) || ['', '0'])[1]);
    expect(n, `ลบ Vessel Name แล้วตรวจ ต้องพบช่องที่ไม่ผ่าน — ผล: "${text.slice(0, 160)}"`).toBeGreaterThan(0);
    expect(text).toMatch(/Vessel Name/i);
  });

  // @tc_id 69E-VSED-065 @req_code FR-VS-10
  test('69E-VSED-065: ทดสอบการแสดง Modal Timeline เมื่อคลิกสถานะ TCD/MD/Port', async ({ page }) => {
    await openVsed(page);
    await clickChip(page, 'Pre Arrival Accept');
    const row = rows(page).first();
    for (const [i, who] of [[0, 'TCD'], [1, 'MD'], [2, 'Port']] as const) {
      const dlg = await openRowTimeline(page, row, i);
      await expect(dlg).toContainText(new RegExp(`Timeline สถานะ ${who}`, 'i'));
      expect((await timelineDates(dlg)).length, `Timeline ${who} ต้องมีประวัติ`).toBeGreaterThan(0);
      await page.keyboard.press('Escape');
      await page.waitForTimeout(500);
    }
  });

  // @tc_id 69E-VSED-066 @req_code FR-VS-10
  test('69E-VSED-066: ทดสอบการเรียงลำดับสถานะใน Modal Timeline', async ({ page }) => {
    await openVsed(page);
    await clickChip(page, 'Pre Arrival Accept');
    let checked = 0;
    for (let i = 0; i < Math.min(8, await rows(page).count()) && checked < 3; i++) {
      const dlg = await openRowTimeline(page, rows(page).nth(i), 0);
      const d = await timelineDates(dlg);
      await page.keyboard.press('Escape');
      await page.waitForTimeout(400);
      if (d.length < 2) continue;
      expect(d, 'สถานะล่าสุดต้องอยู่บนสุด').toEqual([...d].sort((a, b) => b - a));
      checked++;
    }
    expect(checked, 'ต้องมีเอกสารที่มีประวัติหลายสถานะ').toBeGreaterThan(0);
  });

  // @tc_id 69E-VSED-067 @req_code FR-VS-10
  test('69E-VSED-067: ทดสอบการแสดงสถานะ Draft สีแดงใน Modal Timeline', async ({ page }) => {
    test.setTimeout(240_000);
    await openVsed(page);
    // a document edited after it was accepted: TCD is Draft again and it already has an RCN
    await filterColumn(page, 'TCD', ['Draft']);
    const rcn = await colTexts(page, 'RCN No./Reference No.');
    const idx = rcn.findIndex(r => /^\d{17}/.test(r));
    test.skip(idx < 0, 'BLOCKED: ไม่มีเอกสารที่ถูกแก้กลับเป็น Draft หลัง Accept/Reject (ต้องได้ผลตอบกลับจากกรมศุลฯ ก่อน ซึ่งระบบทดสอบส่งต่อไป Ezybus ไม่ได้)');
    const dlg = await openRowTimeline(page, rows(page).nth(idx), 0);
    const draft = dlg.getByText(/^Draft$/).first();
    const color = await draft.evaluate(e => getComputedStyle(e).color);
    const [r, g, b] = (color.match(/\d+/g) || []).map(Number);
    expect(r > 150 && g < 100 && b < 100, `Draft หลัง Accept ต้องเป็นสีแดง (ได้ ${color})`).toBe(true);
  });

  // @tc_id 69E-VSED-069 @req_code FR-VS-10
  test('69E-VSED-069: ตรวจสอบการแสดง Modal Timeline สำหรับรายการใหม่ (New Draft)', async ({ page }) => {
    const { ref } = await createVsedDraft(page);
    const row = await openOwnDraft(page, ref, '');
    const dlg = await openRowTimeline(page, row, 0);
    await expect(dlg).toContainText('Draft');
    await expect(dlg).toContainText('Vessel Schedule Created.');
    expect((await timelineDates(dlg)).length, 'รายการใหม่ต้องมีแค่สถานะเริ่มต้น').toBe(1);
  });
});
