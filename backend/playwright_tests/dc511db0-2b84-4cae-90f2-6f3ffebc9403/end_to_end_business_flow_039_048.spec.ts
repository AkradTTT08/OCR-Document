import { test, expect, Page } from '@playwright/test';
import {
  openList, filterStatus, rows, rowOf, rowAction, rowMenuItems, closeMenu, goStep, createDraft, addBLWith, uniqueBL, isoContainer,
  saveMgt, btn, settle, RCN_OUT, OUT_BL, modal, alertBox, gotoRetry, listUrl,
} from './mman_helpers';
import { openClis, clisRow } from './clis_helpers';
import { login } from './spectra_auth';
import { note, flat, timelineOf, blocked, OTHERS, mmanToAccept, validateOn, peekMmanCancel, cancelRefs } from './e2e_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// End-to-end flows of Master Sea Cargo Manifest (MMAN) on the real Sea screens, with our own Draft documents.

const RCN_IN = '23691203100000015';

test.describe('E2E — Master Sea Cargo Manifest', () => {
  test.beforeEach(() => test.setTimeout(300_000));

  // @tc_id 69E-E2E-039 @req_code FR-MM-06, FR-MM-11
  test('69E-E2E-039: [E2E] ทดสอบการตรวจสอบความถูกต้อง (Validation) 4 ข้อก่อนส่งข้อมูล', async ({ page }) => {
    await login(page);
    const { ref } = await createDraft(page, RCN_IN);
    await goStep(page, 'รายการ B/L');
    const cont = isoContainer();
    await addBLWith(page, { no: uniqueBL('V'), weight: '1000' }, { manual: [cont] });   // a container CLIS does not have
    await saveMgt(page);
    const v = await validateOn(page, 'MMAN');
    note(`${ref} ตู้ ${cont} (ไม่มีใน CLIS): ${v.slice(0, 300)}`);
    expect(v, 'ต้องแจ้งรายการตรวจสอบที่ไม่ผ่าน').toMatch(/ไม่ผ่าน \(?[1-9]/);
    expect(v, 'ต้องแจ้งว่าตู้ไม่มีใน CLIS').toMatch(new RegExp(`${cont}|CLIS`));
  });

  // @tc_id 69E-E2E-041 @req_code FR-MM-02, FR-MM-03, FR-MM-05, FR-MM-10
  test('69E-E2E-041: [E2E] ทดสอบการสร้าง Outbound MMAN', async ({ page }) => {
    await login(page);
    const { ref } = await createDraft(page, RCN_OUT, 'outbound');
    await goStep(page, 'รายการ B/L');
    await addBLWith(page, { no: uniqueBL('O'), weight: '1200', ...OUT_BL, consignee: 'SPECTRA QA OUTBOUND CO., LTD.' }, { manual: [isoContainer()] });
    await addBLWith(page, { no: uniqueBL('O'), weight: '800', ...OUT_BL, consignee: 'SPECTRA QA OUTBOUND CO., LTD.' }, { manual: [isoContainer()] });
    await saveMgt(page);
    const body = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
    const card = (body.match(/[^.]{0,40}2,000(\.000)?\s*KGM[^.]{0,40}/) || [''])[0];
    let file = '', xml = '';
    page.once('download', async d => { file = d.suggestedFilename(); });
    const dl = page.waitForEvent('download', { timeout: 20000 }).catch(() => null);
    await btn(page, 'XML').first().click();
    const d = await dl;
    if (d) { const s = await d.createReadStream(); const parts: Buffer[] = []; for await (const c of s) parts.push(Buffer.from(c)); xml = Buffer.concat(parts).toString('utf8'); }
    const shown = (await page.locator('.ant-message, .ant-notification, .alert-overlay:visible').allInnerTexts()).join(' | ');
    note(`${ref}: การ์ดสรุป "${card}" · XML ${file || d?.suggestedFilename() || '-'} ${shown}`);
    expect(card, 'ยอดรวมในการ์ดสรุปต้องตรงกับตาราง (1,200 + 800)').not.toBe('');
    expect(d, `ต้องดาวน์โหลด XML ได้ (${shown})`).not.toBeNull();
    expect(xml).toMatch(/<\?xml|<[A-Za-z]/);
  });

  // @tc_id 69E-E2E-042 @req_code FR-MM-09, FR-MM-12
  test('69E-E2E-042: [E2E] ทดสอบการยกเลิกเอกสาร (CANMAN) ทั้งใบ', async ({ page }) => {
    const c = await peekMmanCancel(page);
    const done = await cancelRefs(page);
    note(`${c.ref} เมนู: ${c.items.join(', ')} · ส่ง Cancel เปิด "${c.text.slice(0, 120)}" ช่องเหตุผล ${c.reason} · เอกสาร Cancel: Ref ${done.refs.join(', ') || '-'} · Timeline ${done.tl.slice(0, 120)}`);
    expect(c.items, 'MMAN Accept ต้องมีคำสั่งยกเลิก').toContain('ส่ง Cancel');
    expect(c.reason, 'ต้องให้ระบุเหตุผลการยกเลิก').toBeGreaterThan(0);
    blocked(`ยืนยันยกเลิกจริงไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-043 @req_code FR-MM-01, FR-MM-02, FR-MM-03, FR-MM-06, FR-MM-11
  test('69E-E2E-043: [E2E] ทดสอบการสร้างและส่งข้อมูล Master Sea Cargo Manifest (MMAN) สำเร็จ', async ({ page }) => {
    await mmanToAccept(page);
  });

  // @tc_id 69E-E2E-044 @req_code FR-MM-04, FR-MM-09, FR-MM-11
  test('69E-E2E-044: [E2E] ทดสอบการแก้ไขข้อมูลหลังจากถูก Reject จากหน่วยงาน', async ({ page }) => {
    await openList(page, 'inbound');
    test.skip(!(await filterStatus(page, 'Error')), 'BLOCKED: ไม่มี MMAN สถานะ Reject/Error ในระบบทดสอบ');
    const row = rows(page).first();
    const items = await rowMenuItems(page, row);
    await closeMenu(page);
    const tl = await timelineOf(page, row);
    note(`เมนู: ${items.join(', ')} · Timeline: ${tl.slice(0, 200)}`);
    expect(items, 'เอกสารที่ถูก Reject ต้องแก้ไขได้').toContain('Edit');
    blocked(`แก้ไขและส่งใหม่บนเอกสารของผู้อื่นไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-045 @req_code FR-MM-12
  test('69E-E2E-045: [E2E] ทดสอบการยกเลิกเอกสารทั้งใบ (CANMAN)', async ({ page }) => {
    const c = await peekMmanCancel(page);
    const done = await cancelRefs(page);
    note(`ส่ง Cancel: "${c.text.slice(0, 120)}" ช่องเหตุผล ${c.reason} · Cancel List: ${done.text.slice(0, 200)}`);
    expect(done.refs.length, 'เอกสารที่ยกเลิกแล้วต้องมีเลข Ref Cancel').toBeGreaterThan(0);
    expect(done.tl, 'Timeline ต้องบันทึกการยกเลิก').toMatch(/Cancel/);
    expect(c.reason, "ต้องให้ระบุเหตุผล 'Duplicate Entry'").toBeGreaterThan(0);
    blocked(`ยืนยันยกเลิกจริงไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-046 @req_code FR-MM-05
  test('69E-E2E-046: [E2E] ทดสอบการลบรายการตู้สินค้าออกจาก B/L', async ({ page }) => {
    await login(page);
    const { ref } = await createDraft(page, RCN_IN);
    await goStep(page, 'รายการ B/L');
    // the same steps as MMAN-027: แก้ไข B/L → ตู้สินค้า → move the container out (→), confirm, save
    const no = uniqueBL('D');
    const [cont] = await addBLWith(page, { no, weight: '700' }, { clis: 1 });
    await saveMgt(page);
    await expect(rowOf(page, no)).toContainText('1 ตู้');
    await rowAction(page, rowOf(page, no), 'แก้ไข B/L');
    const m = modal(page);
    await expect(m).toBeVisible();
    await m.getByRole('tab', { name: /ตู้สินค้า/ }).click();
    await m.getByRole('button', { name: new RegExp(`^${cont}`) }).first().click();
    await m.locator('button').filter({ hasText: /^\s*1\s*$/ }).last().click();
    const ask = alertBox(page).filter({ hasText: /นำตู้สินค้าออกจาก B\/L/ });
    await expect(ask, 'ต้องถามยืนยันก่อนนำตู้ออก').toBeVisible();
    const askText = (await ask.innerText()).replace(/\s+/g, ' ');
    await ask.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(m.getByRole('tab', { name: /ตู้สินค้า\s*0/ })).toBeVisible();
    await m.getByRole('button', { name: /บันทึก B\/L/ }).click();
    await expect(modal(page)).toBeHidden({ timeout: 15000 });
    await saveMgt(page);
    await expect(rowOf(page, no), 'ตู้ต้องถูกลบออกจาก B/L').toContainText('0 ตู้');
    const mine = cont, fromClis = cont;
    await openClis(page);
    const clis = await clisRow(page, RCN_IN).catch(() => null);
    note(`${ref}: B/L ${no} นำตู้ ${mine} ออก ("${askText}") → 0 ตู้ · CLIS ของ RCN ${RCN_IN} ${clis ? 'ยังอยู่' : 'ไม่พบ'} (ตู้ ${fromClis})`);
    expect(clis, 'ข้อมูลใน CLIS ต้องไม่ถูกกระทบ (BR-16)').not.toBeNull();
  });

  // @tc_id 69E-E2E-048 @req_code FR-MM-14
  test('69E-E2E-048: [E2E] ทดสอบการจำกัดสิทธิ์การใช้งาน (View Only)', async () => {
    blocked('ระบบทดสอบไม่มีบัญชีที่มีสิทธิ์ View อย่างเดียว (บัญชีทดสอบมีสิทธิ์ Operator)');
  });
});
