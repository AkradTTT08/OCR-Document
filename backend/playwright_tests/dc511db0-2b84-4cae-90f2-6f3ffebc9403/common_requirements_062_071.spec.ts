import { test, expect, Page } from '@playwright/test';
import { login, td } from './spectra_auth';
import { readyClis, download, xlsxText, containerRows, goStep as clisStep } from './clis_helpers';
import { openList as openMman, findRow, rowDownload, readDownload, pdfText, createDraft as mmanDraft, goStep as mmanStep, importFile, batchDialog, batchField, btn, rows, settle } from './mman_helpers';
import { openAdd as saopAdd, fetchRcn, FETCH_RCN, readySaop, goStep as saopStep } from './saop_helpers';
import { openVsed, filterColumn, colTexts } from './vsed_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Common requirements — reports (IF-10), SAOPER ↔ VSED (IF-11) and the review items (FR-RM-12), on the real Sea screens

const pageText = async (page: Page) => (await page.locator('body').innerText()).replace(/\s+/g, ' ');

test.describe('Common Requirements — รายงาน, RCN และรายการทบทวน', () => {
  test.beforeEach(() => test.setTimeout(240_000));

  // @tc_id 69E-COMM-062 @req_code IF-10, FR-CL-12
  test('69E-COMM-062: ทดสอบการออกรายงานรูปแบบ Excel สำหรับ CLIS', async ({ page }) => {
    const { ref, nos } = await readyClis(page, 1);
    const f = await download(page, () => page.getByRole('button', { name: /Export Excel$/ }).first().click());
    const text = xlsxText(f.body);
    test.info().annotations.push({ type: 'evidence', description: `${ref} → ${f.name}: ตู้ ${nos.join(', ')} ${nos.every(n => text.includes(n)) ? 'อยู่ในไฟล์' : 'ไม่ครบ'}` });
    expect(f.name).toMatch(/\.xlsx$/);
    for (const n of nos) expect(text, `รายงานต้องมีตู้ ${n}`).toContain(n);
  });

  // @tc_id 69E-COMM-063 @req_code IF-10, FR-MM-13
  test('69E-COMM-063: ทดสอบการออกรายงานรูปแบบ PDF สำหรับ MMAN', async ({ page }) => {
    const ref = td('69E-MMAN-067', 'Reference No');
    await openMman(page, 'inbound');
    const dl = await rowDownload(page, await findRow(page, ref, td('69E-MMAN-067', 'Voyage')), 'Cargo Manifest');
    const pdf = await readDownload(dl);
    const text = pdfText(pdf);
    test.info().annotations.push({ type: 'evidence', description: `${dl.suggestedFilename()} (${pdf.length} bytes)` });
    expect(dl.suggestedFilename()).toBe(`MMAN-Inbound-${ref}.pdf`);
    expect(pdf.subarray(0, 5).toString()).toBe('%PDF-');
    for (const label of ['Cargo Manifest', 'Vessel Name :', 'Voyage :', 'B/L No.']) expect(text, `รายงานต้องมี "${label}"`).toContain(label);
  });

  // @tc_id 69E-COMM-065 @req_code IF-11, FR-SA-03
  test('69E-COMM-065: ทดสอบการดึงข้อมูลเรือจาก RCN ที่สถานะ Accept แล้ว (ไม่ใช่ Original Accept)', async ({ page }) => {
    await saopAdd(page);
    const msg = await fetchRcn(page, FETCH_RCN);                     // looked up only, never saved
    const vessel = await page.locator('#sao-inbound-vessel-name').inputValue();
    const voyage = await page.locator('#sao-inbound-voyage').inputValue();
    test.info().annotations.push({ type: 'evidence', description: `RCN ${FETCH_RCN}: ${vessel} / ${voyage} ${msg}` });
    expect(vessel).toBe('KUO JANE');
    expect(voyage).not.toBe('');
  });

  // @tc_id 69E-COMM-066 @req_code IF-11, FR-SA-03
  test('69E-COMM-066: ทดสอบการปฏิเสธการดึงข้อมูลหาก RCN เป็นสถานะ Original Accept', async ({ page }) => {
    await openVsed(page);
    await filterColumn(page, 'Message Function', ['9 - Original']);
    await filterColumn(page, 'TCD', ['Accept']);
    const rcns = (await colTexts(page, 'RCN No./Reference No.')).map(t => (t.match(/\b\d{17}\b/) || [''])[0]).filter(Boolean);
    test.skip(!rcns.length, 'BLOCKED: ระบบทดสอบไม่มี VSED แบบ Original Accept');
    await saopAdd(page);
    const msg = await fetchRcn(page, rcns[0]);
    const vessel = await page.locator('#sao-inbound-vessel-name').inputValue();
    test.info().annotations.push({ type: 'evidence', description: `RCN ${rcns[0]} (Original Accept): ข้อความ "${msg}" · Vessel "${vessel}"` });
    expect(vessel, 'ต้องไม่ดึงข้อมูลเรือจาก RCN Original Accept').toBe('');
    expect(msg, "ต้องแจ้ง 'ไม่สามารถดึงข้อมูลจาก RCN ที่เป็น Original Accept ได้'").toMatch(/Original Accept/);
  });

  // @tc_id 69E-COMM-067 @req_code IF-11
  test('69E-COMM-067: ทดสอบการตรวจสอบความถูกต้องของข้อมูลเรือเมื่อมีการเปลี่ยน RCN อ้างอิง (Dirty Data Check)', async ({ page }) => {
    await saopAdd(page);
    await fetchRcn(page, FETCH_RCN);
    const first = { vessel: await page.locator('#sao-inbound-vessel-name').inputValue(), callsign: await page.locator('#sao-inbound-callsign').inputValue() };
    await page.locator('#sao-inbound-rcn-no').fill('23691203100000008');   // another RCN, not fetched yet
    await settle(page, 800);
    const stale = await page.locator('#sao-inbound-vessel-name').inputValue();
    await fetchRcn(page, '23691203100000008');
    const second = { vessel: await page.locator('#sao-inbound-vessel-name').inputValue(), callsign: await page.locator('#sao-inbound-callsign').inputValue() };
    test.info().annotations.push({ type: 'evidence', description: `RCN แรก ${first.vessel}/${first.callsign} → เปลี่ยนเลขแล้วยังแสดง "${stale}" → ดึงใหม่ ${second.vessel}/${second.callsign}` });
    expect(second.vessel, 'ต้องแสดงข้อมูลของ RCN ล่าสุด').toBe('KUO HUNG');
    expect(second.callsign).not.toBe(first.callsign);
    expect(stale, 'เมื่อเปลี่ยน RCN ต้องล้างข้อมูลเรือเก่าที่ค้างอยู่').toBe('');
  });

  // @tc_id 69E-COMM-068 @req_code IF-11, FR-SA-05
  test('69E-COMM-068: ทดสอบการตรวจสอบ RCN อ้างอิง VSED ที่สถานะ Accept ในขั้นตอนสรุป (Summary Step)', async ({ page }) => {
    await readySaop(page, 1);
    await saopStep(page, 'สรุป');
    const s = ((await pageText(page)).match(/Summary before Submit.*?ย้อนกลับ/) || [''])[0];
    test.info().annotations.push({ type: 'evidence', description: s });
    expect(s).toMatch(/Vessel \/ Voyage KUO JANE · KJ005M/);
    expect(s, 'ต้องแสดงว่า RCN อ้างอิง VSED ที่ Accept แล้ว').toMatch(/RCN อ้างอิง VSED ที่ Accepted แล้ว 23691203100000012 · KUO JANE/);
  });

  // @tc_id 69E-COMM-069 @req_code FR-RM-12, FR-SA-06
  test('69E-COMM-069: ตรวจสอบความถูกต้องของ Berth Date ใน XML และรูปแบบวันที่', async ({ page }) => {
    await readySaop(page, 1);
    await saopStep(page, 'ข้อมูลเรือ / ตัวแทน');
    const shown = await page.locator('#sao-inbound-berth-date').inputValue();
    const f = await download(page, () => page.getByRole('button', { name: 'XML', exact: true }).first().click());
    const xml = f.body.toString('utf-8');
    const berth = (xml.match(/<BerthDate>([^<]*)<\/BerthDate>/) || [])[1] || '';
    const [d, m, y] = shown.split(/[-/]/);
    test.info().annotations.push({ type: 'evidence', description: `หน้าจอ ${shown} · XML <BerthDate>${berth}</BerthDate>` });
    expect(berth, 'Berth Date ใน XML ต้องเป็นรูปแบบ ISO').toMatch(/^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?)?$/);
    expect(berth.slice(0, 10), 'ต้องตรงกับวันที่บนหน้าจอ').toBe(`${y}-${m}-${d}`);
  });

  // @tc_id 69E-COMM-071 @req_code FR-RM-12, FR-MM-08
  test('69E-COMM-071: ตรวจสอบการทำงานของ Batch Update ใน MMAN ขาเข้า', async ({ page }) => {
    test.setTimeout(400_000);
    await login(page);
    await mmanDraft(page, '23691203100000015', 'inbound');          // our own Draft; B/L come from the import template
    await mmanStep(page, 'รายการ B/L');
    await importFile(page, `${__dirname}/test-files/TIFFA-MMAN-Import-Template.xlsx`);
    await btn(page, 'Batch update').first().click();
    await expect(batchDialog(page)).toBeVisible();
    await batchField(page, 'Total Gross Weight', '4321');
    await btn(batchDialog(page), 'Set Data').click();
    await expect(batchDialog(page)).toBeHidden({ timeout: 10000 });
    const bl = (await rows(page).allInnerTexts()).map(t => t.replace(/\s+/g, ' '));
    expect(bl.length).toBeGreaterThan(1);
    for (const r of bl) expect(r, 'ทุก B/L ต้องได้ค่าใหม่').toContain('4,321.000 KGM');
    await mmanStep(page, 'ตู้สินค้าใน B/L');
    const step3 = await page.getByRole('button', { name: /Batch update/i }).count();
    test.info().annotations.push({ type: 'evidence', description: `ขั้นที่ 2: ${bl.length} B/L ได้ 4,321.000 KGM · ขั้นที่ 3 มีปุ่ม Batch update ${step3}` });
    expect(step3, 'ขั้นที่ 3 ต้องมี Batch Update ด้วย').toBeGreaterThan(0);
  });
});
