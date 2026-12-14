import { test, expect, Page } from '@playwright/test';
import {
  openClis, clickChip, rows, settle, rowItem, rowMenuItems, closeMenu, readyClis, clisRow, openTimeline, goStep, createClisDraft,
  chooseImportFile, checkImport, finishImport, containerRows, containerPopup, selectIn, blockWrites, openAdd, pickShipAgent, saveClis,
  refOnPage, sendClis, skipIfNoAnswer, filterColumn, addContainer,
} from './clis_helpers';
import { note, flat, blocked, OTHERS, clisManualVessel, mmanToAccept } from './e2e_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// End-to-end flows of Container List (CLIS) and the start of Master Sea Cargo Manifest, on the real Sea screens.

/** CLIS Accept document (someone else's): open its "ส่ง Cancel" window with every write blocked, read it, close it. */
async function peekClisCancel(page: Page) {
  await openClis(page);
  await clickChip(page, 'Accept');
  const row = rows(page).first();
  const ref = ((await row.innerText()).match(/\b[A-Z]{4}\d{6,}\b/) || [''])[0];
  const tried = await blockWrites(page);
  await rowItem(page, row, 'Edit');
  await goStep(page, 'รายการตู้สินค้า');
  const header = (await page.getByRole('button').allInnerTexts()).map(s => s.trim()).filter(Boolean);
  await page.getByRole('button', { name: /ส่ง Cancel$/ }).first().click();
  await settle(page, 1500);
  const dlg = page.locator('.ant-modal-content:visible').last();
  const text = await flat(dlg);
  const reason = await dlg.locator('textarea, input[type=text]:not([readonly])').count();
  await page.keyboard.press('Escape');
  await settle(page, 600);
  await page.unroute('**/api/**');
  return { ref, header, text, reason, tried };
}

test.describe('E2E — Container List', () => {
  test.beforeEach(() => test.setTimeout(300_000));

  // @tc_id 69E-E2E-029 @req_code FR-CL-08
  test('69E-E2E-029: [E2E] ยกเลิกเอกสารทั้งใบ (CANMAN)', async ({ page }) => {
    const c = await peekClisCancel(page);
    note(`${c.ref}: ปุ่ม ${c.header.slice(0, 12).join(', ')} · ส่ง Cancel เปิด "${c.text.slice(0, 200)}" · ช่องเหตุผล ${c.reason} (ไม่ยืนยัน กันคำขอ ${c.tried.length})`);
    expect(c.text, 'ต้องเปิดหน้าต่างยกเลิก').not.toBe('');
    expect(c.reason, 'Modal ต้องให้ระบุเหตุผลการยกเลิก').toBeGreaterThan(0);
    blocked(`ยืนยันยกเลิกจริงไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-031 @req_code FR-CL-03, FR-CL-05
  test('69E-E2E-031: [E2E] สร้างเอกสาร Container List ใหม่ด้วย RCN นอกระบบจนถึงสถานะ Sent', async ({ page }) => {
    test.setTimeout(420_000);
    await openAdd(page);
    const v = await clisManualVessel(page, 'MV-TEST-01', '001A');
    note(`Add Vessel: ${v.open ? 'หน้าต่างยังเปิด' : 'สำเร็จ'} ${v.err}`);
    expect(v.open, `เพิ่มข้อมูลเรือนอกระบบต้องสำเร็จ (${v.err})`).toBe(false);
    await pickShipAgent(page);
    await saveClis(page);
    await expect(page).toHaveURL(/\/mgt\/edit\//, { timeout: 30000 });
    const ref = await refOnPage(page);
    expect(ref).toMatch(/^DF-CLIS\d{12}$/);
    // a Draft without containers has no ส่งข้อมูล: add one container and save
    await goStep(page, 'รายการตู้สินค้า');
    const cont = await addContainer(page);
    await saveClis(page);
    note(`${ref}: ตู้ ${cont}`);
    await openClis(page);
    const r = await sendClis(page, await clisRow(page, ref));
    note(`ส่ง ${ref} → ${r.recipients.join(', ')} · ${r.ok ? 'สำเร็จ' : r.error || r.message}`);
    skipIfNoAnswer(r);
    expect(r.ok, r.error).toBe(true);
  });

  // @tc_id 69E-E2E-032 @req_code FR-CL-06
  test('69E-E2E-032: [E2E] นำเข้าตู้สินค้าผ่าน Excel, ตรวจสอบความซ้ำซ้อน และแก้ไขข้อมูลก่อนบันทึก', async ({ page }) => {
    await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    await chooseImportFile(page, 'CLIS-Import-Duplicate-Container.xlsx');
    const c = await checkImport(page);
    const dup = c.issues.match(/\d+ ([A-Z]{4}\d{7}) Container cli_con_number พบเลขตู้ซ้ำในไฟล์/g) || [];
    const res = await finishImport(page);
    const onScreen = (await containerRows(page)).filter(r => /^SQDU/.test(r.no));
    note(`ผลตรวจ ไม่สมบูรณ์ ${c.bad}/${c.total} · ${dup.join(' · ')} · ${res.slice(0, 120)} · แถวที่ติดธง ${onScreen.filter(r => /ไม่สมบูรณ์/.test(r.text)).length}`);
    expect(dup.length, 'ต้องแจ้งรายการซ้ำ').toBeGreaterThanOrEqual(2);
    expect(res, 'ต้องไม่บันทึกจนกว่าจะแก้ไข').toContain('ยังไม่ได้บันทึกลงฐานข้อมูล');
    expect(onScreen.every(r => /ไม่สมบูรณ์/.test(r.text)), 'แถวซ้ำต้องติดธงให้แก้ไขก่อนบันทึก').toBe(true);
  });

  // @tc_id 69E-E2E-033 @req_code FR-CL-02, FR-CL-04
  test('69E-E2E-033: [E2E] แก้ไขข้อมูลตู้สินค้าในสถานะ Draft และตรวจสอบการคำนวณเวลานับถอยหลัง', async ({ page }) => {
    const { ref, nos } = await readyClis(page, 1);
    const card = ((await page.locator('body').innerText()).replace(/\s+/g, ' ').match(/[^.]{0,60}(นับถอยหลัง|เหลือเวลา|\d+\s*ชม\.\s*\d+\s*น\.)[^.]{0,60}/) || [''])[0];
    const row = rows(page).filter({ hasText: nos[0] }).first();
    const items = await rowMenuItems(page, row);
    const edit = items.find(i => /^(Edit|แก้ไข)$/.test(i));
    await closeMenu(page);
    expect(edit, `ตู้ใน Draft ต้องแก้ไขได้ (เมนู ${items.join(', ')})`).toBeTruthy();
    await rowItem(page, row, edit!);
    await expect(containerPopup(page)).toBeVisible();
    await selectIn(page, 'clis-cli_con_status_id', '7');
    const status = await containerPopup(page).locator('.ant-select').filter({ has: page.locator('#clis-cli_con_status_id') }).innerText();
    await containerPopup(page).getByRole('button', { name: /^(save )?บันทึก$/ }).click();
    await settle(page, 1500);
    await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click();
    await settle(page, 2500);
    const after = (await containerRows(page)).find(r => r.no === nos[0]);
    note(`${ref}: การ์ดนับถอยหลัง "${card || 'ไม่พบ'}" · เปลี่ยนสถานะตู้เป็น "${status}" → ${after?.text.slice(0, 160)}`);
    expect(after?.text, 'ข้อมูลตู้ต้องอัปเดต').toMatch(/\b7\b/);
    expect(card, 'ต้องแสดงเวลานับถอยหลัง 48 ชม. (BR-10)').not.toBe('');
  });

  // @tc_id 69E-E2E-034 @req_code FR-CL-11
  test('69E-E2E-034: [E2E] ส่งข้อมูล CLIS ไปยัง Ezybus และตรวจสอบการเปลี่ยนสถานะเป็น Accept/Partial Accept', async ({ page }) => {
    test.setTimeout(420_000);
    const { ref } = await readyClis(page, 2);
    await openClis(page);
    const r = await sendClis(page, await clisRow(page, ref));
    note(`ส่ง ${ref} → ${r.recipients.join(', ')} · ${r.ok ? 'สำเร็จ' : r.error || r.message}`);
    skipIfNoAnswer(r);
    expect(r.ok, r.error).toBe(true);
    await openClis(page);
    const row = await clisRow(page, ref);
    const tl = await flat(await openTimeline(page, row));
    expect(tl).toMatch(/Accept|Partial Accept/);
    await expect(row, 'Mailbox ต้องเปลี่ยนเป็น HDVJ (BR-13)').toContainText(/HDVJ/);
  });

  // @tc_id 69E-E2E-035 @req_code FR-CL-08
  test('69E-E2E-035: [E2E] ยกเลิกเอกสารทั้งใบ (Cancel) และตรวจสอบสถานะใน Timeline', async ({ page }) => {
    const c = await peekClisCancel(page);
    await openClis(page);
    test.skip(!(await clickChip(page, 'Cancel')), 'BLOCKED: ไม่มี CLIS สถานะ Cancel ให้ดูผล');
    const tl = await flat(await openTimeline(page, rows(page).first()));
    note(`ส่ง Cancel เปิด "${c.text.slice(0, 120)}" · Timeline ของเอกสาร Cancel: ${tl.slice(0, 200)}`);
    expect(tl, 'Timeline ต้องบันทึกสถานะ Cancel').toMatch(/Cancel/);
    blocked(`ยืนยันยกเลิกจริงไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-036 @req_code FR-CL-02
  test('69E-E2E-036: [E2E] ทดสอบข้อจำกัดสิทธิ์การแก้ไขเมื่อสถานะเป็น Original Accept', async ({ page }) => {
    await openClis(page);
    await clickChip(page, 'Accept');
    const row = rows(page).first();
    const items = await rowMenuItems(page, row);
    await closeMenu(page);
    note(`เมนูของ CLIS Accept ${(await row.innerText()).replace(/\s+/g, ' ').slice(0, 80)}: ${items.join(', ')}`);
    expect(items, 'Original Accept ต้องไม่มีปุ่ม Edit (BR-03)').not.toContain('Edit');
    expect(items.filter(i => /Cancel/.test(i)), 'Original Accept ต้องไม่มีปุ่ม Cancel (BR-03)').toEqual([]);
  });

  // @tc_id 69E-E2E-037 @req_code FR-MM-01, FR-MM-02, FR-MM-03, FR-MM-06, FR-MM-11
  test('69E-E2E-037: [E2E] ทดสอบการสร้าง Inbound MMAN ตั้งแต่ดึงข้อมูลจนถึงส่งข้อมูลสำเร็จ', async ({ page }) => {
    await mmanToAccept(page);
  });
});
