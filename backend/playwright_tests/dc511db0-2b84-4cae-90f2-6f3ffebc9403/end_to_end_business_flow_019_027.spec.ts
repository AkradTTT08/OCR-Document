import { test, expect } from '@playwright/test';
import {
  openSaop, clickChip, readySaop, openAdd as saopAdd, fetchRcn as saopFetch, goStep as saopStep, fillOperator, operatorPopup,
  messages as saopMessages, openTimeline, rowItem, rows, settle, rowMenuItems, closeMenu,
} from './saop_helpers';
import {
  openAdd as clisAdd, createClisDraft, goStep as clisStep, addContainer, containerRows, containerPopup, messages as clisMessages,
  pickShipAgent, saveClis, refOnPage,
} from './clis_helpers';
import { note, flat, peekCancel, ownOrFirst, blocked, OTHERS, saopToAccept, clisToAccept, clisManualVessel, OWN_SAOP } from './e2e_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// End-to-end flows of Ship Agent Operator (SAOPER) and Container List (CLIS) on the real Sea screens.

test.describe('E2E — Ship Agent Operator และ Container List', () => {
  test.beforeEach(() => test.setTimeout(300_000));

  // @tc_id 69E-E2E-019 @req_code FR-SA-01, FR-SA-03, FR-SA-04, FR-SA-05, FR-SA-06, FR-SA-08
  test('69E-E2E-019: [E2E] ทดสอบการสร้างและส่งข้อมูล SAOPER สำเร็จ (Happy Path)', async ({ page }) => {
    await saopToAccept(page);
  });

  // @tc_id 69E-E2E-020 @req_code FR-SA-03, FR-SA-04, FR-SA-06
  test('69E-E2E-020: [E2E] ทดสอบการแจ้งเตือน Validation Error เมื่อกรอกข้อมูลผิดพลาด', async ({ page }) => {
    await saopAdd(page);
    const msg = await saopFetch(page, '99999999999999999');
    const vessel = await page.locator('#sao-inbound-vessel-name').inputValue();
    note(`RCN ที่ไม่มีในระบบ: "${msg}" · Vessel "${vessel}"`);
    expect(msg, 'RCN ที่ไม่มีในระบบต้องมีข้อความแจ้ง').toMatch(/ไม่พบ|not found/i);
    expect(vessel).toBe('');
    await readySaop(page, 1);
    await saopStep(page, 'รายการ Container Operator');
    await fillOperator(page, { gw: '1234567890123.4567' });
    const kept = await page.locator('#input_numberformat_saoper-totalGrossWeight').inputValue();
    await operatorPopup(page).getByRole('button', { name: /^(save )?บันทึก$/ }).click();
    await settle(page, 1200);
    const open = await operatorPopup(page).isVisible();
    const err = `${(await operatorPopup(page).locator('.ant-form-item-explain-error').allInnerTexts().catch(() => [])).join(' | ')} ${(await saopMessages(page).allInnerTexts()).join(' | ')}`.trim();
    if (open) await page.keyboard.press('Escape');
    note(`Total Gross Weight 1234567890123.4567 → ช่องเก็บ "${kept}" · ${open ? 'ไม่ให้บันทึก' : 'บันทึกได้'} · ${err || '-'}`);
    const digits = kept.replace(/[^\d.]/g, '').split('.');
    expect(open || (digits[0].length <= 8 && (digits[1] || '').length <= 3), 'ต้องไม่ยอมรับค่าเกิน n..11,3').toBe(true);
  });

  // @tc_id 69E-E2E-021 @req_code FR-SA-02, FR-SA-08
  test('69E-E2E-021: [E2E] ทดสอบการแก้ไขข้อมูลหลังจากได้รับสถานะ Reject', async ({ page }) => {
    await openSaop(page);
    test.skip(!(await clickChip(page, 'Error')), 'BLOCKED: ไม่มี SAOPER สถานะ Error/Reject ในระบบทดสอบ');
    const { row, own } = await ownOrFirst(page, OWN_SAOP);
    const items = await rowMenuItems(page, row);
    await closeMenu(page);
    note(`เมนูของเอกสาร Error: ${items.join(', ')}`);
    expect(items, 'เอกสารที่ถูกปฏิเสธต้องแก้ไขได้').toContain('Edit');
    if (!own) blocked(`แก้ไขและส่งใหม่บนเอกสารของผู้อื่นไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-022 @req_code FR-SA-08
  test('69E-E2E-022: [E2E] ทดสอบการยกเลิกเอกสาร (Cancel) ทั้งใบ', async ({ page }) => {
    await openSaop(page);
    await clickChip(page, 'Accept');
    const row = rows(page).first();
    const listItems = await rowMenuItems(page, row);
    await closeMenu(page);
    await rowItem(page, row, 'Edit');
    const header = (await page.getByRole('button').allInnerTexts()).map(s => s.trim()).filter(Boolean);
    note(`เมนูในตาราง: ${listItems.join(', ')} · ปุ่มบนหน้า: ${header.slice(0, 14).join(', ')}`);
    expect(listItems.concat(header).filter(b => /CANMAN|Cancel All|ยกเลิกทั้งใบ|ยกเลิกเอกสาร/.test(b)).length,
      'ต้องมีคำสั่งยกเลิกเอกสารทั้งใบ (CANMAN)').toBeGreaterThan(0);
    blocked(`ยืนยันยกเลิกจริงไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-024 @req_code FR-SA-02, FR-SA-08
  test('69E-E2E-024: [E2E] ทดสอบการแก้ไขข้อมูล (Amend) หลังจากได้รับสถานะ Partial Accept', async ({ page }) => {
    await openSaop(page);
    test.skip(!(await clickChip(page, 'Partial Accept')), 'BLOCKED: ไม่มี SAOPER สถานะ Partial Accept');
    const row = rows(page).first();
    const items = await rowMenuItems(page, row);
    await closeMenu(page);
    const tl = await flat(await openTimeline(page, row));
    await page.keyboard.press('Escape');
    note(`เมนู: ${items.join(', ')} · Timeline: ${tl.slice(0, 200)}`);
    expect(items, 'Partial Accept ต้องแก้ไขได้').toContain('Edit');
    blocked(`ส่งแก้ไขเข้า Ezybus บนเอกสารของผู้อื่นไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-025 @req_code FR-CL-01, FR-CL-03, FR-CL-04, FR-CL-05, FR-CL-11
  test('69E-E2E-025: [E2E] สร้างเอกสาร CLIS ใหม่ด้วย RCN จากระบบจนถึงสถานะ Accept', async ({ page }) => {
    await clisToAccept(page, 1);
  });

  // @tc_id 69E-E2E-026 @req_code FR-CL-03
  test('69E-E2E-026: [E2E] สร้างเอกสาร CLIS ด้วย RCN นอกระบบ', async ({ page }) => {
    await clisAdd(page);
    const v = await clisManualVessel(page);
    const body = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
    note(`Add Vessel: ช่อง ${v.ids.join(', ')} · ${v.open ? 'หน้าต่างยังเปิด' : 'ปิดแล้ว'} ${v.err}`);
    expect(body, 'ต้องไม่แสดง Sender Registration ID').not.toMatch(/Sender Registration/i);
    expect(v.open, `เพิ่มข้อมูลเรือนอกระบบต้องสำเร็จ (${v.err})`).toBe(false);
    await pickShipAgent(page);
    await saveClis(page);
    await expect(page).toHaveURL(/\/mgt\/edit\//, { timeout: 30000 });
    const ref = await refOnPage(page);
    note(`บันทึกได้ ${ref}`);
    expect(ref).toMatch(/^DF-CLIS\d{12}$/);
  });

  // @tc_id 69E-E2E-027 @req_code FR-CL-04
  test('69E-E2E-027: [E2E] ตรวจสอบการป้องกันเลขตู้ซ้ำ (Duplicate Container Number)', async ({ page }) => {
    const { ref } = await createClisDraft(page);
    await clisStep(page, 'รายการตู้สินค้า');
    const no = await addContainer(page);
    await addContainer(page, { no });
    const msg = `${(await clisMessages(page).allInnerTexts()).join(' | ')} ${await containerPopup(page).innerText().catch(() => '')}`.replace(/\s+/g, ' ');
    const same = (await containerRows(page)).filter(r => r.no === no).length;
    note(`${ref}: เพิ่ม ${no} ซ้ำ → ในตาราง ${same} แถว · "${msg.slice(0, 200)}"`);
    expect(msg, "ต้องแจ้ง 'Container Number ห้ามซ้ำ'").toMatch(/ซ้ำ|duplicate/i);
    expect(same, 'ต้องไม่บันทึกรายการซ้ำ').toBe(1);
  });
});
