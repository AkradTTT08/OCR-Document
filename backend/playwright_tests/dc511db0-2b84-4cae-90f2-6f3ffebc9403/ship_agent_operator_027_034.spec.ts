import { test, expect, Page } from '@playwright/test';
import {
  readySaop, emptySaop, goStep, openAdd, fetchRcn, validateSaop, download, settle, operatorRows, operatorTotals,
} from './saop_helpers';
import { openVsed, clickChip as vsedChip, rows as vsedRows } from './vsed_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Ship Agent Operator (SAOPER) — สรุป (FR-SA-05) and ตรวจสอบความถูกต้อง / XML (FR-SA-06), on our own Drafts

const pageText = async (page: Page) => (await page.locator('body').innerText()).replace(/\s+/g, ' ');
const summaryOf = (t: string) => (t.match(/Summary before Submit.*?ย้อนกลับ/) || [''])[0];

test.describe('Ship Agent Operator — หน้าสรุปและตรวจสอบความถูกต้อง', () => {
  test.beforeEach(() => test.setTimeout(180_000));

  // @tc_id 69E-SAOP-027 @req_code FR-SA-05
  test('69E-SAOP-027: ทดสอบการแจ้งเตือนกรณี Operator ไม่ผ่าน Accept', async ({ page }) => {
    await readySaop(page, 1);                                    // its operators are still Draft (never sent)
    await goStep(page, 'สรุป');
    const s = summaryOf(await pageText(page));
    test.info().annotations.push({ type: 'evidence', description: s });
    expect(s, 'ต้องเตือนว่ามี Operator ที่ยังไม่ผ่าน Accept').toMatch(/! Operator ทุกรายผ่าน Accept 0\/[1-9]\d* ราย/);
  });

  // @tc_id 69E-SAOP-028 @req_code FR-SA-05
  test('69E-SAOP-028: ทดสอบการแสดงผลข้อมูลสรุปจากแท็บ 1 และ 2', async ({ page }) => {
    await readySaop(page, 2);
    await goStep(page, 'รายการ Container Operator');
    const t = operatorTotals(await operatorRows(page));            // what tab 2 holds
    await goStep(page, 'สรุป');
    const s = summaryOf(await pageText(page));
    const num = (re: RegExp) => +((s.match(re) || [])[1] || 'NaN').replace(/,/g, '');
    test.info().annotations.push({ type: 'evidence', description: `แท็บ 2: ${t.n} ราย BL ${t.bl} ตู้ ${t.cont} GW ${t.gw} PK ${t.pkg} · สรุป: ${s}` });
    expect(t.n).toBeGreaterThanOrEqual(2);
    expect(s).toMatch(/Receive Control No\. 23691203100000012/);
    expect(s).toMatch(/Vessel \/ Voyage KUO JANE · KJ005M/);
    expect(num(/Container Operators (\d+) รายการ/), 'จำนวน Operator').toBe(t.n);
    expect(num(/BL \/ ตู้ (\d+) \//), 'จำนวน BL').toBe(t.bl);
    expect(num(/BL \/ ตู้ \d+ \/ (\d+)/), 'จำนวนตู้').toBe(t.cont);
    expect(num(/Gross Weight รวม ([\d,.]+)/), 'Gross Weight รวม').toBeCloseTo(t.gw, 3);
    expect(num(/Package รวม ([\d,]+)/), 'Package รวม').toBe(t.pkg);
  });

  // @tc_id 69E-SAOP-029 @req_code FR-SA-05
  test('69E-SAOP-029: ทดสอบการแสดงผลข้อมูลสรุปในกรณีที่ RCN อ้างอิง VSED ยังไม่ถูก Accept', async ({ page }) => {
    // an RCN whose VSED is not Accepted (Error / Sent)
    let rcn = '';
    for (const chip of ['Error', 'Sent']) {
      await openVsed(page);
      if (!(await vsedChip(page, chip))) continue;
      rcn = ((await vsedRows(page).allInnerTexts()).join(' ').match(/\b2369\d{13}\b/) || [''])[0];
      if (rcn) break;
    }
    test.skip(!rcn, 'BLOCKED: ไม่มี VSED ที่ยังไม่ Accept ให้ทดสอบ');
    await openAdd(page);
    const msg = await fetchRcn(page, rcn);
    const vessel = await page.locator('#sao-inbound-vessel-name').inputValue();
    test.info().annotations.push({ type: 'evidence', description: `RCN ${rcn} (VSED ยังไม่ Accept): ${msg || '-'} · Vessel "${vessel}"` });
    expect(vessel, 'ต้องไม่ดึงข้อมูลเรือที่ VSED ยังไม่ Accept').toBe('');
    expect(msg, 'ต้องแจ้งว่า RCN ยังไม่ผ่าน Accept / ไม่ตรงเงื่อนไข').toMatch(/ไม่พบ|ไม่ตรง|Accept/);
  });

  // @tc_id 69E-SAOP-030 @req_code FR-SA-05
  test('69E-SAOP-030: ทดสอบการแสดงผลข้อมูลสรุปในกรณีที่ข้อมูลจากแท็บ 1 และ 2 ไม่ครบถ้วน', async ({ page }) => {
    await emptySaop(page);                                        // no Container Operator
    await goStep(page, 'สรุป');
    const s = summaryOf(await pageText(page));
    const v = await validateSaop(page);
    test.info().annotations.push({ type: 'evidence', description: `สรุป: ${s} · ตรวจสอบ: ${v.result.slice(0, 300)} · ${v.panel}` });
    expect(s, 'สรุปต้องแสดงว่า Container Operator ว่าง').toMatch(/Container Operators 0 รายการ/);
    expect(v.result, 'ตรวจสอบความถูกต้องต้องบอกว่ายังไม่มี Container Operator (ข้อมูลไม่ครบในแท็บ 2)').toMatch(/ไม่ผ่าน \([1-9]\d*\)/);
  });

  // @tc_id 69E-SAOP-031 @req_code FR-SA-06
  test('69E-SAOP-031: ทดสอบการตรวจสอบความถูกต้อง (Validate) และการสร้างไฟล์ XML', async ({ page }) => {
    const { ref } = await readySaop(page, 1);
    const v = await validateSaop(page);
    expect(v.result).toMatch(/ตรวจสอบข้อมูลไม่ผ่าน \(0\)/);
    expect(v.panel).toMatch(/ตรวจสอบล่าสุด: \d{2}\/\d{2}\/\d{4} \d{2}:\d{2} น\. ผลการตรวจสอบ: ผ่าน/);
    const f = await download(page, () => page.getByRole('button', { name: 'XML', exact: true }).first().click());
    test.info().annotations.push({ type: 'evidence', description: `${v.panel} · ${f.name}` });
    expect(f.name).toBe(`xml_saoper_${ref}.xml`);
  });

  // @tc_id 69E-SAOP-032 @req_code FR-SA-06
  test('69E-SAOP-032: ทดสอบการตรวจสอบความถูกต้องตาม Mandatory ใน FF', async ({ page }) => {
    await emptySaop(page);                                        // the FF needs at least one Container Operator (GoodsShipment)
    const v = await validateSaop(page);
    test.info().annotations.push({ type: 'evidence', description: `${v.result.slice(0, 400)} · ${v.panel}` });
    expect(v.result, 'ต้องแสดงรายการ Error ของฟิลด์ Mandatory ที่ยังไม่กรอก').toMatch(/ไม่ผ่าน \([1-9]\d*\)/);
  });

  // @tc_id 69E-SAOP-033 @req_code FR-SA-06
  test('69E-SAOP-033: ทดสอบการบันทึกจำนวนที่ไม่ผ่านและวันที่เวลาที่ตรวจ', async ({ page }) => {
    await readySaop(page, 1);
    const before = Date.now();
    const v = await validateSaop(page);
    const m = v.panel.match(/ตรวจสอบล่าสุด: (\d{2})\/(\d{2})\/(\d{4}) (\d{2}):(\d{2})/);
    expect(m, 'ต้องแสดงวันเวลาที่ตรวจล่าสุด').toBeTruthy();
    const at = new Date(+m![3], +m![2] - 1, +m![1], +m![4], +m![5]).getTime();
    test.info().annotations.push({ type: 'evidence', description: `${v.result.slice(0, 120)} · ${v.panel}` });
    expect(Math.abs(at - before), 'เวลาที่ตรวจต้องเป็นเวลาปัจจุบัน').toBeLessThan(3 * 60_000);
    expect(v.result, 'ต้องแสดงจำนวนรายการที่ไม่ผ่าน').toMatch(/ไม่ผ่าน \(\d+\)/);
  });

  // @tc_id 69E-SAOP-034 @req_code FR-SA-06
  test('69E-SAOP-034: ทดสอบการสร้างไฟล์ xml_saoper_ref.xml', async ({ page }) => {
    const { ref } = await readySaop(page, 1);
    const f = await download(page, () => page.getByRole('button', { name: 'XML', exact: true }).first().click());
    const xml = f.body.toString('utf-8');
    test.info().annotations.push({ type: 'evidence', description: `${f.name} (${xml.length} bytes)` });
    expect(f.name).toBe(`xml_saoper_${ref}.xml`);
    expect(xml).toContain('<CustomsShipAgentOperator');
    expect(xml).toContain(`<ReferenceNumber>${ref}</ReferenceNumber>`);
    expect(xml).toContain('<GoodsShipment>');
  });
});
