import { test, expect, Page } from '@playwright/test';
import {
  openSaop, rows, settle, clickChip, chipCount, totalItems, rowMenuItems, closeMenu, rowItem, saopRow, readySaop, createSaopDraft,
  openAdd, fetchRcn, goStep, download, blockWrites, saveSaop, messages, emptySaop, FETCH_RCN,
} from './saop_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Ship Agent Operator (SAOPER) — menus by status, cards, Original Accept, add page (FR-SA-02, FR-SA-03)

const norm = (items: string[]) => items.map(s => s.replace(/^XML \(SAOPER\)$/, 'XML'));

test.describe('Ship Agent Operator — สถานะ เมนู และหน้าเพิ่มข้อมูล', () => {
  test.beforeEach(() => test.setTimeout(180_000));

  // @tc_id 69E-SAOP-009 @req_code FR-SA-02
  test('69E-SAOP-009: ตรวจสอบการแสดงปุ่มจัดการตามสถานะเอกสาร', async ({ page }) => {
    const { ref } = await readySaop(page, 1);
    await openSaop(page);
    const draft = norm(await rowMenuItems(page, await saopRow(page, ref)));
    await closeMenu(page);
    test.info().annotations.push({ type: 'evidence', description: `Draft ${ref}: ${draft.join(', ')}` });
    expect(draft, 'Draft ต้องมี View, Edit, ส่งข้อมูล, XML').toEqual(['View', 'Edit', 'ส่งข้อมูล', 'XML']);
    await openSaop(page);
    if (!(await clickChip(page, 'Sent'))) {
      test.info().annotations.push({ type: 'blocked', description: 'ส่วน Sent: ไม่มีเอกสารสถานะ Sent (Sent: 0) — ตรวจได้เฉพาะ Draft' });
      return;
    }
    const sent = norm(await rowMenuItems(page, rows(page).first()));
    expect(sent, 'Sent ต้องมีเฉพาะ View, XML').toEqual(['View', 'XML']);
  });

  // @tc_id 69E-SAOP-011 @req_code FR-SA-02
  test('69E-SAOP-011: ตรวจสอบการแสดงการ์ดสรุป 3 ใบ', async ({ page }) => {
    await openSaop(page);
    for (const t of ['Draft / Error / Sent', 'Accept / Partial Accept', 'Cancel']) {
      await expect(page.getByText(t, { exact: true }).first(), `ต้องมีการ์ด "${t}"`).toBeVisible();
    }
    const seen: string[] = [];
    for (const chip of ['Draft', 'Error', 'Accept', 'Partial Accept', 'Cancel']) {
      await openSaop(page);
      const n = await chipCount(page, chip);
      await clickChip(page, chip);
      const shown = n ? await totalItems(page) : 0;
      seen.push(`${chip} ${n}/${shown}`);
      expect(shown, `การ์ด ${chip} แสดง ${n} แต่กรองได้ ${shown} รายการ`).toBe(n);
    }
    test.info().annotations.push({ type: 'evidence', description: `จำนวนบนการ์ด/ที่กรองได้: ${seen.join(' · ')}` });
  });

  // @tc_id 69E-SAOP-013 @req_code FR-SA-02
  test('69E-SAOP-013: ตรวจสอบการป้องกันการแก้ไขเอกสารสถานะ Original Accept', async ({ page }) => {
    await openSaop(page);
    const tried = await blockWrites(page);                       // someone else's document: nothing may be saved
    await clickChip(page, 'Accept');
    const items = await rowMenuItems(page, rows(page).first());
    await closeMenu(page);
    if (!items.includes('Edit')) {
      test.info().annotations.push({ type: 'evidence', description: `เอกสาร Accept ไม่มีคำสั่ง Edit (${items.join(', ')})` });
      return;
    }
    await rowItem(page, rows(page).first(), 'Edit');
    const msg = (await messages(page).allInnerTexts()).join(' | ');
    const editable = await page.locator('main input:visible:not([disabled]):not([type=search]), #sao-inbound-discharge-port:not([disabled]), #sao-inbound-berth-date:not([disabled])').count();
    const save = page.getByRole('button', { name: 'บันทึก', exact: true }).first();
    test.info().annotations.push({ type: 'evidence', description: `เปิด Edit เอกสาร Accept ได้ · ช่องที่ยังแก้ได้ ${editable} · ปุ่มบันทึก ${await save.isEnabled() ? 'กดได้' : 'ปิด'} · ข้อความ: ${msg || '-'} (ไม่มีการบันทึก ${tried.length} คำขอถูกกัน)` });
    expect(msg || (editable === 0 && !(await save.isEnabled()) ? 'locked' : ''), 'เอกสาร Original Accept ต้องแก้ไขไม่ได้ หรือแจ้งเตือนตาม BR-03').not.toBe('');
  });

  // @tc_id 69E-SAOP-014 @req_code FR-SA-03
  test('69E-SAOP-014: ตรวจสอบการเก็บเลขผู้เสียภาษีที่มีเลข 0 นำหน้า', async ({ page }) => {
    const { ref } = await readySaop(page, 1);
    await goStep(page, 'ข้อมูลเรือ / ตัวแทน');
    const tax = await page.locator('#sao-inbound-ship-agent-tax-number').inputValue({ timeout: 10000 }).catch(() => '');
    const f = await download(page, () => page.getByRole('button', { name: 'XML', exact: true }).first().click());
    const xml = f.body.toString('utf-8');
    const taxes = [...xml.matchAll(/<TaxNumber>([^<]*)<\/TaxNumber>/g)].map(m => m[1]);
    test.info().annotations.push({ type: 'evidence', description: `${ref}: Tax No. ในหน้าจอ ${tax || '(ขั้นตอน 1)'} · ใน XML ${taxes.join(', ')}` });
    expect(taxes.length).toBeGreaterThan(0);
    for (const t of taxes) expect(t, 'เลขผู้เสียภาษีต้องครบ 13 หลัก (หรือ 12 หลักของผู้ประกอบการต่างประเทศ) และคงเลข 0 นำหน้า').toMatch(/^0\d{11,12}$/);
  });

  // @tc_id 69E-SAOP-015 @req_code FR-SA-03
  test('69E-SAOP-015: ตรวจสอบการแจ้งเตือนเมื่อกรอกเลข RCN ซ้ำหรือไม่มีในระบบ', async ({ page }) => {
    await openAdd(page);
    const msg = await fetchRcn(page, '9999999999');
    test.info().annotations.push({ type: 'evidence', description: `RCN 9999999999: "${msg}"` });
    expect(msg, "ต้องแจ้ง 'RCN Not Found' หรือ 'Invalid RCN'").toMatch(/Not Found|Invalid RCN|ไม่พบ/i);
  });

  // @tc_id 69E-SAOP-016 @req_code FR-SA-03
  test('69E-SAOP-016: ตรวจสอบการดึงข้อมูลเรือจาก RCN', async ({ page }) => {
    await openAdd(page);
    await fetchRcn(page, FETCH_RCN);                               // looked up only, never saved
    await expect(page.locator('#sao-inbound-vessel-name')).toHaveValue('KUO JANE');
    await expect(page.locator('#sao-inbound-voyage')).not.toHaveValue('');
    await expect(page.locator('#sao-inbound-callsign')).not.toHaveValue('');
    await expect(page.locator('#sao-inbound-expected-date')).not.toHaveValue('');
  });

  // @tc_id 69E-SAOP-017 @req_code FR-SA-03
  test('69E-SAOP-017: ตรวจสอบการสร้างเลข Draft', async ({ page }) => {
    const { ref } = await emptySaop(page);                         // the suite's own Draft (created the first time)
    expect(ref, 'เลข Draft ต้องเป็น DF-SAOPERYYMMDDXXXXXX').toMatch(/^DF-SAOPER\d{12}$/);
    const [yy, mm, dd] = [ref.slice(9, 11), ref.slice(11, 13), ref.slice(13, 15)].map(Number);
    const made = new Date(2000 + yy, mm - 1, dd);
    expect(made.getMonth(), `YYMMDD ใน ${ref} ต้องเป็นวันที่ที่ถูกต้อง`).toBe(mm - 1);
    expect(made.getTime(), 'วันที่ในเลข Draft ต้องไม่เกินวันนี้').toBeLessThanOrEqual(Date.now());
  });

  // @tc_id 69E-SAOP-018 @req_code FR-SA-03
  test('69E-SAOP-018: ตรวจสอบการล็อกช่องข้อมูลที่ดึงมาจาก RCN', async ({ page }) => {
    await openAdd(page);
    await fetchRcn(page, FETCH_RCN);
    for (const id of ['sao-inbound-vessel-name', 'sao-inbound-callsign', 'sao-inbound-voyage', 'sao-inbound-expected-date']) {
      await expect(page.locator('#' + id), `${id} ต้องแก้ไขไม่ได้`).toBeDisabled();
    }
  });
});
