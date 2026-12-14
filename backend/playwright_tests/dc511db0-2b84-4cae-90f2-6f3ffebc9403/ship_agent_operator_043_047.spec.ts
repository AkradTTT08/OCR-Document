import { test, expect, Page } from '@playwright/test';
import {
  openSaop, clickChip, rows, rowItem, goStep, settle, blockWrites, openTimeline, rowMenuItems, closeMenu, openMenu,
} from './saop_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Ship Agent Operator (SAOPER) — Cancel (CANMAN) and item-level answers (FR-SA-08).
// Cancel is only opened on other testers' Accept documents with every write blocked; nothing is confirmed.

const text = async (l: any) => (await l.innerText()).replace(/\s+/g, ' ');

/** Open an Accept / Partial Accept document's Container Operator step with writes blocked. */
async function acceptedOperators(page: Page, chip = 'Accept') {
  await openSaop(page);
  const tried = await blockWrites(page);
  await clickChip(page, chip);
  await rowItem(page, rows(page).first(), 'Edit');
  await goStep(page, 'รายการ Container Operator');
  return tried;
}

/** Click Cancel in an operator row's menu; returns what opens (a reason window or a yes/no question) and answers "no". */
async function openOperatorCancel(page: Page) {
  const items = await rowMenuItems(page, rows(page).first());
  expect(items, 'Operator ต้องมีคำสั่ง Cancel').toContain('Cancel');
  await openMenu(page).locator('.ant-dropdown-menu-item').filter({ hasText: /^\s*Cancel\s*$/ }).first().click();
  await settle(page, 1200);
  const box = page.locator('.ant-modal-content:visible, .alert-overlay:visible').last();
  const t = await box.count() ? await text(box) : '';
  const reason = await box.locator('textarea, input[type=text]').count();
  const no = box.getByRole('button', { name: /^(Cancel|ยกเลิก|ปิด)$/ });
  if (await no.count()) await no.last().click();
  else await page.keyboard.press('Escape');
  await settle(page, 600);
  return { t, reason, items };
}

test.describe('Ship Agent Operator — ยกเลิก (CANMAN)', () => {
  test.beforeEach(() => test.setTimeout(240_000));

  // @tc_id 69E-SAOP-043 @req_code FR-SA-08
  test('69E-SAOP-043: ทดสอบการยกเลิกเอกสาร (CANMAN) ทั้งใบ', async ({ page }) => {
    const tried = await acceptedOperators(page);
    const header = (await page.getByRole('button').allInnerTexts()).map(s => s.trim()).filter(Boolean);
    const whole = header.filter(b => /CANMAN|Cancel All|ยกเลิกทั้งใบ|ส่ง Cancel/.test(b));
    const o = await openOperatorCancel(page);
    test.info().annotations.push({ type: 'evidence', description: `ปุ่มบนหน้า: ${header.slice(0, 12).join(', ')} · ยกเลิกทั้งใบ: ${whole.join(', ') || 'ไม่มี'} · ยกเลิกราย Operator เปิด "${o.t.slice(0, 160)}" (ไม่มีการส่ง ${tried.length} คำขอถูกกัน)` });
    expect(whole.length, 'ต้องมีคำสั่งยกเลิกเอกสารทั้งใบ (CANMAN)').toBeGreaterThan(0);
    test.skip(true, 'BLOCKED: ยกเลิกจริงต้องใช้เอกสาร Accept ซึ่งเป็นของผู้ทดสอบคนอื่น');
  });

  // @tc_id 69E-SAOP-045 @req_code FR-SA-08
  test('69E-SAOP-045: ทดสอบการบันทึกผลการตอบกลับจาก Ezybus แยกรายรายการลงใน Timeline', async ({ page }) => {
    await openSaop(page);
    await clickChip(page, 'Partial Accept');
    const oper = ((await rows(page).first().innerText()).match(/\b(\d+)\/(\d+)\b/) || []);
    const t = await text(await openTimeline(page, rows(page).first()));
    test.info().annotations.push({ type: 'evidence', description: `Operator ${oper[0]} · Timeline: ${t.slice(0, 400)}` });
    // item level: the answer of each Container Operator (its tax no. / name) must be told apart in the Timeline
    expect(t, 'Timeline ต้องแยกผลตอบกลับราย Operator (ระบุเลขผู้เสียภาษีหรือชื่อ Operator)').toMatch(/\b0\d{11,12}\b|Operator \d+ (Accept|Error)|CO\.|LTD/i);
  });

  // @tc_id 69E-SAOP-046 @req_code FR-SA-08
  test('69E-SAOP-046: ทดสอบการยกเลิกเอกสาร (CANMAN) เฉพาะรายรายการผ่าน Modal ยกเลิก', async ({ page }) => {
    const tried = await acceptedOperators(page);
    const o = await openOperatorCancel(page);
    test.info().annotations.push({ type: 'evidence', description: `เมนู Operator: ${o.items.join(', ')} · กด Cancel เปิด: "${o.t.slice(0, 200)}" · ช่องเหตุผล ${o.reason} · ไม่ยืนยัน (${tried.length} คำขอถูกกัน)` });
    expect(o.t, 'ต้องเปิดหน้าต่างยืนยันการยกเลิกรายการ').not.toBe('');
    test.skip(true, 'BLOCKED: ยกเลิกรายการเปิดได้ (ผ่าน) แต่ยืนยันจริงไม่ได้ — เอกสาร Accept เป็นของผู้ทดสอบคนอื่น');
  });

  // @tc_id 69E-SAOP-047 @req_code FR-SA-08
  test('69E-SAOP-047: ทดสอบการสร้างเลข Ref ของ Cancel และส่ง XML เข้า Ezybus เมื่อทำรายการยกเลิก', async ({ page }) => {
    await acceptedOperators(page, 'Partial Accept');               // a document that has CANMAN records
    await page.getByRole('button', { name: /Cancel List/ }).click();
    await settle(page, 1500);
    const list = page.locator('.ant-modal-content:visible').filter({ hasText: 'CANMAN' }).last();
    await expect(list).toBeVisible();
    const t = await text(list);
    const refs = t.match(/\b[A-Z]{4}SA\d{7}\b/g) || [];
    test.info().annotations.push({ type: 'evidence', description: t.slice(0, 400) });
    expect(refs.length, 'ต้องมีเลข Cancel Ref No.').toBeGreaterThan(0);
    await page.keyboard.press('Escape');
    await openSaop(page);                                          // the document's Timeline is opened from the list
    await clickChip(page, 'Partial Accept');
    const tl = await text(await openTimeline(page, rows(page).first()));
    test.info().annotations.push({ type: 'evidence', description: `Timeline: ${tl.slice(0, 300)}` });
    expect(tl, 'ต้องมีบันทึกการส่ง CANMAN เข้า Ezybus').toMatch(/CANMAN Document Sent/);
  });
});
