import { test, expect, Page } from '@playwright/test';
import {
  openAdd, saveSaop, messages, readySaop, goStep, fillOperator, addOperator, operatorPopup, rows, settle,
  download, dismissAlert, operatorRows as operatorLines, rowMenuItems, openMenu, alertBox,
} from './saop_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Ship Agent Operator (SAOPER) — mandatory fields, tax numbers (FR-SA-03), Container Operator modal (FR-SA-04), summary (FR-SA-05)

/** Tags must open and close in order, and no raw < > & in text. */
function wellFormed(xml: string): string {
  const stack: string[] = [];
  const body = xml.replace(/<\?[^>]*\?>/g, '').replace(/<!--[\s\S]*?-->/g, '');
  for (const m of body.matchAll(/<(\/?)([A-Za-z_][\w:.-]*)([^>]*?)(\/?)>/g)) {
    if (m[4]) continue;
    if (!m[1]) stack.push(m[2]);
    else if (stack.pop() !== m[2]) return `ปิดแท็ก </${m[2]}> ไม่ตรงลำดับ`;
  }
  if (stack.length) return `แท็กไม่ถูกปิด: ${stack.join(', ')}`;
  const text = body.replace(/<[^>]*>/g, '');
  if (/[<>]/.test(text) || /&(?!(amp|lt|gt|quot|apos|#\d+|#x[0-9a-f]+);)/i.test(text)) return 'มีอักขระพิเศษที่ไม่ได้ Escape';
  return '';
}

const operatorRows = operatorLines;

/** The suite's Draft, on the Container Operator step. Operators added by a case are not saved unless the case saves. */
async function onOperators(page: Page) {
  const d = await readySaop(page, 1);
  await goStep(page, 'รายการ Container Operator');
  return d;
}
const popupNo = async (page: Page) => +(((await operatorPopup(page).innerText()).match(/Operator ที่ (\d+)/) || [])[1] || 0);

/** Press "บันทึก & ถัดไป": the popup must move on to the next operator; then close it. */
async function saveAndNext(page: Page) {
  const n = await popupNo(page);
  await operatorPopup(page).getByRole('button', { name: /บันทึก & ถัดไป$/ }).click();
  await settle(page, 1500);
  const msg = (await messages(page).allInnerTexts()).join(' | ');
  await expect(operatorPopup(page), `บันทึก & ถัดไป ต้องเปิด Operator ที่ ${n + 1}`).toContainText(`Operator ที่ ${n + 1}`);
  await operatorPopup(page).getByRole('button', { name: /ยกเลิก$/ }).click();
  await settle(page, 800);
  return msg;
}

/** Delete an operator row this case saved (keeps the shared Draft as it was) and save. */
async function removeOperator(page: Page, text: string) {
  const row = rows(page).filter({ hasText: text }).first();
  if (!(await row.count())) return;
  const items = await rowMenuItems(page, row);
  if (!items.includes('Delete')) { await page.keyboard.press('Escape'); return; }
  await openMenu(page).locator('.ant-dropdown-menu-item').filter({ hasText: /^\s*Delete\s*$/ }).first().click();
  await settle(page, 800);
  const yes = page.locator('.ant-modal-content:visible, .alert-overlay:visible').last().getByRole('button', { name: /^(Confirm|ยืนยัน|ตกลง|Delete|ลบ)$/ });
  if (await yes.count()) await yes.last().click();
  await settle(page, 1000);
  await saveSaop(page);
  await dismissAlert(page);
}

test.describe('Ship Agent Operator — ข้อมูลบังคับและ Container Operator', () => {
  test.beforeEach(() => test.setTimeout(180_000));

  // @tc_id 69E-SAOP-019 @req_code FR-SA-03
  test('69E-SAOP-019: ตรวจสอบการบันทึกข้อมูลโดยเว้นช่องบังคับ', async ({ page }) => {
    await openAdd(page);
    await saveSaop(page);                                          // no RCN, no Ship Agent
    const msg = (await messages(page).allInnerTexts()).join(' | ').replace(/\s+/g, ' ');
    test.info().annotations.push({ type: 'evidence', description: `บันทึกโดยเว้นช่องบังคับ: ${page.url().includes('/mgt/edit/') ? 'บันทึกได้' : 'ไม่บันทึก'} · ข้อความ: ${msg || '-'}` });
    expect(page.url(), 'ต้องไม่บันทึกข้อมูล').not.toMatch(/\/mgt\/edit\//);
    expect(msg, "ต้องแจ้ง 'กรุณากรอกข้อมูลให้ครบถ้วน'").toMatch(/กรุณา|ให้ครบ/);
  });

  // @tc_id 69E-SAOP-020 @req_code FR-SA-03
  test('69E-SAOP-020: ตรวจสอบ Data Integrity ของเลขผู้เสียภาษีที่มีเลข 0 นำหน้า', async ({ page }) => {
    const { ref, url } = await readySaop(page, 1);
    await page.goto(url);                                         // read back what was saved
    await settle(page, 2000);
    const shown = await page.locator('#sao-inbound-ship-agent-tax-number').inputValue();
    const company = await page.locator('#sao-inbound-company-tax-number').inputValue();
    await goStep(page, 'รายการ Container Operator');
    const oper = (await operatorRows(page))[0] || '';
    test.info().annotations.push({ type: 'evidence', description: `${ref} หลังบันทึก: Ship Agent ${shown} · Company ${company} · Operator ${oper.split(' ').slice(1, 3).join(' ')}` });
    expect(shown).toMatch(/^0\d{12}$/);
    expect(company).toMatch(/^0\d{12}$/);
    expect(oper, 'เลขผู้เสียภาษีของ Operator ต้องคงเลข 0 นำหน้า').toMatch(/^\d+ 0\d{11,12} /);
  });

  // @tc_id 69E-SAOP-021 @req_code FR-SA-04
  test('69E-SAOP-021: ทดสอบการเพิ่มข้อมูล Container Operator ผ่าน Modal', async ({ page }) => {
    await onOperators(page);
    await fillOperator(page, { name: 'ABC Shipping & Logistics', gw: '12345.678' });
    const msg = await saveAndNext(page);
    const r = (await operatorRows(page)).find(x => x.includes('ABC Shipping & Logistics')) || '';
    test.info().annotations.push({ type: 'evidence', description: `${r || '-'} · ข้อความ: ${msg || '-'}` });
    expect(r, 'ต้องมีแถว Operator ที่เพิ่ม').toContain('ABC Shipping & Logistics');
    expect(r).toContain('12,345.678');
  });

  // @tc_id 69E-SAOP-022 @req_code FR-SA-04
  test('69E-SAOP-022: ทดสอบการตรวจสอบขอบเขต (Boundary Value) ของ Total Gross Weight ที่เกิน n..11,3', async ({ page }) => {
    await onOperators(page);
    await fillOperator(page, { gw: '123456789012.345' });
    const kept = await page.locator('#input_numberformat_saoper-totalGrossWeight').inputValue();
    test.info().annotations.push({ type: 'evidence', description: `พิมพ์ 123456789012.345 → ช่องเก็บ "${kept}" (n..11,3 = จำนวนเต็มไม่เกิน 8 หลัก)` });
    const digits = kept.replace(/,/g, '').split('.');
    expect(digits[0].length, 'จำนวนเต็มต้องไม่เกิน 8 หลัก').toBeLessThanOrEqual(8);
    expect((digits[1] || '').length, 'ทศนิยมต้องไม่เกิน 3 หลัก').toBeLessThanOrEqual(3);
    expect(kept.replace(/,/g, ''), 'ต้องไม่บันทึกค่าเกินขอบเขต').not.toBe('123456789012.345');
  });

  // @tc_id 69E-SAOP-023 @req_code FR-SA-04
  test('69E-SAOP-023: ทดสอบการรองรับอักขระพิเศษใน Company Name ที่อาจส่งผลต่อการ Generate XML', async ({ page }) => {
    await onOperators(page);
    const name = 'A&B <Shipping> "Co.,Ltd"';
    await addOperator(page, { name, pick: 1 });
    await saveSaop(page);
    await dismissAlert(page);
    try {
      const r = (await operatorRows(page)).find(x => x.includes('A&B')) || '';
      const f = await download(page, () => page.getByRole('button', { name: 'XML', exact: true }).first().click());
      const xml = f.body.toString('utf-8');
      test.info().annotations.push({ type: 'evidence', description: `แถว: ${r} · XML ${f.name}: ${wellFormed(xml) || 'โครงสร้างถูกต้อง'}` });
      expect(r, 'ชื่อบริษัทต้องถูกบันทึกครบ').toContain(name);
      expect(wellFormed(xml), 'XML ต้องจัดการอักขระพิเศษถูกต้อง').toBe('');
    } finally {
      await removeOperator(page, 'A&B');
    }
  });

  // @tc_id 69E-SAOP-024 @req_code FR-SA-04
  test('69E-SAOP-024: ทดสอบการบันทึก Total Gross Weight รูปแบบ n..11,3', async ({ page }) => {
    await onOperators(page);
    await fillOperator(page, { name: 'SQA GW 24', gw: '12345678.123' });
    await saveAndNext(page);
    const r = (await operatorRows(page)).find(x => x.includes('SQA GW 24')) || '';
    test.info().annotations.push({ type: 'evidence', description: r || '-' });
    expect(r).toContain('12,345,678.123');
  });

  // @tc_id 69E-SAOP-025 @req_code FR-SA-04
  test('69E-SAOP-025: ทดสอบการรองรับอักขระพิเศษใน Company Name', async ({ page }) => {
    await onOperators(page);
    const name = 'ABC-Shipping & Logistics, Co., Ltd.';
    await fillOperator(page, { name });
    await saveAndNext(page);
    const r = (await operatorRows(page)).find(x => x.includes('ABC-Shipping')) || '';
    test.info().annotations.push({ type: 'evidence', description: r || '-' });
    expect(r).toContain(name);
  });

  // @tc_id 69E-SAOP-026 @req_code FR-SA-05
  test('69E-SAOP-026: ทดสอบการแสดงผลข้อมูลสรุปและสถานะ RCN', async ({ page }) => {
    const { ref } = await readySaop(page, 1);
    await goStep(page, 'สรุป');
    const t = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
    test.info().annotations.push({ type: 'evidence', description: (t.match(/Summary before Submit.*?ย้อนกลับ/) || [''])[0] });
    expect(t).toContain(`Reference No. ${ref}`);
    expect(t).toMatch(/Vessel \/ Voyage KUO JANE · KJ005M/);
    expect(t, 'ต้องแสดงสถานะ RCN อ้างอิง VSED ที่ Accept').toMatch(/RCN อ้างอิง VSED ที่ Accepted แล้ว 23691203100000012/);
  });
});
