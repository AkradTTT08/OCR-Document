import { test, expect, Page } from '@playwright/test';
import { login, td } from './spectra_auth';
import {
  rowOf, rows, goStep, createDraft, importFile, addBLWith, uniqueBL, saveMgt, isoContainer, modal, btn,
  batchDialog, batchField, pickOption, RCN_OUT, OUT_BL, openList, findRow, rowAction, settle,
} from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

const RCN_IN = '23691203100000015';
const file = (name: string) => `${__dirname}/test-files/${name}`;

async function draftOnBL(page: Page, dir: 'inbound' | 'outbound' = 'inbound') {
  await login(page);
  const d = await createDraft(page, dir === 'inbound' ? RCN_IN : RCN_OUT, dir);
  await goStep(page, 'รายการ B/L');
  return d;
}


const TIMELINE = '**/master-sea-cargo-manifest/get-timeline**';
const BAD_TEXT = /\b(null|undefined|NaN|Invalid Date|\[object Object\])\b/;
const errorShown = (page: Page) => page.locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-modal-content:visible')
  .filter({ hasText: /ผิดพลาด|ไม่สำเร็จ|ไม่ถูกต้อง|error|ไม่พบข้อมูล|No data/i }).first();

/** Open the status Timeline of the accepted MMAN from the list (TCD column). */
async function openTimeline(page: Page) {
  await openList(page, 'inbound');
  const row = await findRow(page, td('69E-MMAN-045', 'Reference No'), td('69E-MMAN-045', 'Voyage'));
  await row.getByRole('button', { name: /Accept|Draft|Sent|Error|Cancel/ }).first().click();
  const dlg = page.locator('.ant-modal-content:visible').last();
  await expect(dlg).toBeVisible({ timeout: 15000 });
  await settle(page, 1200);
  return { row, dlg };
}

/** Answer the timeline API with `body` (or a status code) instead of the server. */
async function fakeTimeline(page: Page, status: number, body: unknown) {
  await page.route(TIMELINE, route => route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) }));
}
const entry = (over: Record<string, unknown>) => ({
  smt_id: 'x1', smt_doc_type: 'MMAN', smt_send_typ: 'TCD', smt_status_name: 'Accept', smt_message: 'ok',
  smt_message_data: null, smt_stamp_date: '2026-12-08T10:35:34.943Z', smt_created_date: '2026-12-08T10:35:34.943Z',
  ms_color: '["#ecf8ef","#12b76a"]', ...over,
});

test.describe('Master Sea Cargo Manifest', () => {
  // @tc_id 69E-MMAN-041 @req_code FR-MM-08
  test('69E-MMAN-041: ทดสอบการ Batch Update ข้อมูล B/L ขาออกในขั้นตอนที่ 2', async ({ page }) => {
    await draftOnBL(page, 'outbound');
    const conts = [isoContainer(), isoContainer()];
    await addBLWith(page, { no: uniqueBL('S'), weight: '800', ...OUT_BL }, { manual: [conts[0]] });
    await addBLWith(page, { no: uniqueBL('S'), weight: '900', ...OUT_BL }, { manual: [conts[1]] });
    await saveMgt(page);
    await goStep(page, 'ตู้สินค้าใน B/L');
    await btn(page, 'Batch Update').first().click();
    const dlg = batchDialog(page);
    await expect(dlg).toBeVisible();
    // range: from the first to the last container
    // the dialog may already offer the whole range (1 … last); otherwise pick From and To
    if (!(await dlg.innerText()).includes('2 รายการ')) {
      const sel = dlg.locator('.ant-select');
      await pickOption(page, sel.nth(0).locator('input'), conts[0]);
      await pickOption(page, sel.nth(1).locator('input'), conts[1]);
      // the list may order the two containers the other way: From must come before To
      if ((await dlg.innerText()).includes('จุดเริ่มต้องอยู่ก่อนจุดจบ')) {
        await pickOption(page, sel.nth(0).locator('input'), conts[1]);
        await pickOption(page, sel.nth(1).locator('input'), conts[0]);
      }
    }
    await expect(dlg).toContainText('2 รายการ');
    for (const c of conts) await expect(dlg).toContainText(c);
    // the Test Data names the size in trade terms (40HC); the system lists ISO 6346 size-type codes
    const ISO: Record<string, string> = { '20GP': '22G1', '40GP': '42G1', '40HC': '45G1', '45HC': 'L5G1' };
    const given = td('69E-MMAN-041', 'Container Size');
    const size = ISO[given.toUpperCase()] || given;
    test.info().annotations.push({ type: 'evidence', description: `Container Size ${given} = รหัส ISO ${size}` });
    await batchField(page, 'Container Size', size);
    await btn(dlg, 'Set Data').click();
    await expect(dlg).toBeHidden({ timeout: 10000 });
    for (const c of conts) await expect(rowOf(page, c)).toContainText(size);
  });

  // @tc_id 69E-MMAN-042 @req_code FR-MM-08
  test('69E-MMAN-042: ทดสอบการ Batch Update ข้อมูล B/L ขาออกในขั้นตอนที่ 3', async ({ page }) => {
    await draftOnBL(page, 'outbound');
    await importFile(page, file('TIFFA-MMAN-Export-Template.xlsx'));
    await btn(page, 'Batch update').first().click();
    await expect(batchDialog(page)).toContainText('2 รายการ');
    const name = td('69E-MMAN-042', 'Consignee Name');
    await batchField(page, 'Consignee Name', name);
    await btn(batchDialog(page), 'Set Data').click();
    for (const row of await rows(page).all()) await expect(row).toContainText(name);
  });

  // @tc_id 69E-MMAN-043 @req_code FR-MM-08
  test('69E-MMAN-043: ทดสอบ Negative Case: การ Batch Update โดยไม่เลือกรายการ', async ({ page }) => {
    await draftOnBL(page);                                  // a new draft: no B/L to select
    await expect(rows(page)).toHaveCount(0);
    await btn(page, 'Batch update').first().click();
    await expect(page.locator('.ant-message, .ant-notification, .alert-overlay:visible')
      .filter({ hasText: /กรุณาเลือก|อย่างน้อย 1/ }).first()).toBeVisible({ timeout: 8000 });
    await expect(batchDialog(page)).toBeHidden();
  });
  // @tc_id 69E-MMAN-044 @req_code FR-MM-09
  test('69E-MMAN-044: ทดสอบ Negative Case ของ Modal Timeline เมื่อข้อมูลสถานะผิดพลาด', async ({ page }) => {
    test.setTimeout(150_000);
    await login(page);
    await fakeTimeline(page, 200, { status_code: 200, message: 'success',
      data: [entry({ smt_status_name: null, smt_message: null, smt_stamp_date: null, smt_created_date: null, ms_color: 'not json' })] });
    const { dlg } = await openTimeline(page);
    await expect(dlg).not.toContainText(BAD_TEXT);
    await expect(errorShown(page), 'ต้องแจ้งเตือนเมื่อข้อมูลสถานะผิดพลาด').toBeVisible();
  });

  // @tc_id 69E-MMAN-045 @req_code FR-MM-09
  test('69E-MMAN-045: ทดสอบการแสดง Modal Timeline จากตาราง MMAN และ B/L ราย Item', async ({ page }) => {
    test.setTimeout(150_000);
    const { row, dlg } = await openTimeline(page);
    await expect(dlg).toContainText('สถานะ MMAN');
    await expect(dlg).toContainText(/TCD|MD|PORT/);
    await expect(dlg).toContainText(/\d{2}-\d{2}-\d{4} \d{2}:\d{2}/);
    await expect(dlg).toContainText(/Accept|Sent|Draft/);
    await page.keyboard.press('Escape');
    // the B/L item timeline on step 2
    await rowAction(page, row, 'View');
    await goStep(page, 'รายการ B/L');
    await rows(page).first().getByRole('button', { name: /Accept|Draft|Sent|Error|Cancel/ }).first().click();
    const bl = page.locator('.ant-modal-content:visible').last();
    await expect(bl).toContainText('สถานะ B/L');
    await expect(bl).toContainText(/\d{2}-\d{2}-\d{4} \d{2}:\d{2}/);
    await expect(bl).toContainText(/Bill of Lading Created|Master Bill of Lading/);
  });

  // @tc_id 69E-MMAN-046 @req_code FR-MM-09
  test('69E-MMAN-046: ทดสอบ Negative Case ของการแสดงผลสถานะผ่าน Modal Timeline', async ({ page }) => {
    test.setTimeout(150_000);
    await login(page);
    await fakeTimeline(page, 500, { status_code: 500, message: 'Internal Server Error' });
    const { dlg } = await openTimeline(page);
    await expect(dlg).not.toContainText(BAD_TEXT);
    await expect(errorShown(page), 'ต้องแจ้ง Error เมื่อเรียกข้อมูลสถานะไม่สำเร็จ').toBeVisible();
  });

  // @tc_id 69E-MMAN-047 @req_code FR-MM-09
  test('69E-MMAN-047: ทดสอบ Negative Case: Modal Timeline เมื่อข้อมูลสถานะไม่สมบูรณ์', async ({ page }) => {
    test.setTimeout(150_000);
    await login(page);
    await fakeTimeline(page, 200, { status_code: 200, message: 'success', data: [] });
    const { dlg } = await openTimeline(page);
    await expect(dlg).not.toContainText(BAD_TEXT);
    await expect(dlg).toContainText(/ไม่พบข้อมูล|ไม่มีข้อมูล|No data/i);
  });

  // @tc_id 69E-MMAN-048 @req_code FR-MM-09
  test('69E-MMAN-048: ทดสอบ Negative Case: Modal Timeline เมื่อข้อมูลสถานะผิดรูปแบบ', async ({ page }) => {
    test.setTimeout(150_000);
    await login(page);
    await fakeTimeline(page, 200, { status_code: 200, message: 'success',
      data: [entry({ smt_stamp_date: '2099-99-99T99:99:99Z', smt_created_date: 'not-a-date', smt_send_typ: 'XYZ' })] });
    const { dlg } = await openTimeline(page);
    await expect(dlg, 'วันที่ผิดรูปแบบต้องไม่แสดงเป็น Invalid Date / NaN').not.toContainText(BAD_TEXT);
  });
});
