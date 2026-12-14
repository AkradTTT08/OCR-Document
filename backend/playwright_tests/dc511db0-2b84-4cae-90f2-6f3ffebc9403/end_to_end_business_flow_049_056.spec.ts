import { test, expect } from '@playwright/test';
import { openClis, clickChip as clisChip, rows, settle, rowMenuItems, closeMenu, createClisDraft, goStep, chooseImportFile, checkImport,
  finishImport, containerRows, clisRow, sendClis, skipIfNoAnswer, search } from './clis_helpers';
import { openSaop, clickChip as saopChip, readySaop } from './saop_helpers';
import { note, blocked, OTHERS, vsedToAccept, saopToAccept, mmanToAccept, peekMmanCancel, cancelRefs, ownOrFirst, OWN_SAOP } from './e2e_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// End-to-end flows across VSED → SAOPER → CLIS → MMAN and reports, on the real Sea screens.

test.describe('E2E — ข้ามโมดูล และรายงาน', () => {
  test.beforeEach(() => test.setTimeout(300_000));

  // @tc_id 69E-E2E-049 @req_code FR-VS-07, FR-VS-12, IF-01, IF-04, IF-07
  test('69E-E2E-049: [E2E] ทดสอบการสร้างและส่งข้อมูล Vessel Schedule (VSED) ขาเข้า', async ({ page }) => {
    await vsedToAccept(page, /Sent|Accept/);
  });

  // @tc_id 69E-E2E-050 @req_code FR-SA-03, FR-SA-08, IF-01, IF-08, IF-11
  test('69E-E2E-050: [E2E] ทดสอบการสร้าง SAOPER อ้างอิงข้อมูลจาก VSED', async ({ page }) => {
    await readySaop(page, 1);
    await page.getByRole('button', { name: 'ข้อมูลเรือ / ตัวแทน', exact: true }).first().click();
    await settle(page, 1200);
    const vessel = await page.locator('#sao-inbound-vessel-name').inputValue();
    note(`ข้อมูลเรือที่ดึงจาก VSED: ${vessel}`);
    expect(vessel, 'ต้องดึงข้อมูลเรือจาก VSED มาแสดง').toBe('KUO JANE');
    await saopToAccept(page);
  });

  // @tc_id 69E-E2E-051 @req_code FR-CL-03, FR-CL-06, IF-09, IF-11
  test('69E-E2E-051: [E2E] ทดสอบการนำเข้าข้อมูลตู้สินค้า (CLIS) ผ่าน Excel Template', async ({ page }) => {
    test.setTimeout(420_000);
    const { ref } = await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    await chooseImportFile(page, 'CLIS-Import-Clean.xlsx');
    const c = await checkImport(page);
    await finishImport(page);
    const nos = (await containerRows(page)).map(r => r.no).filter(n => /^SQCU/.test(n));
    note(`${ref}: ไฟล์ ${c.total} แถว (สมบูรณ์ ${c.ok}) → ตู้บนหน้าจอ ${nos.join(', ')}`);
    expect(nos.length, 'ต้องแสดงรายการตู้จาก Excel ครบ').toBeGreaterThanOrEqual(2);
    await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click();
    await settle(page, 2500);
    await openClis(page);
    const r = await sendClis(page, await clisRow(page, ref));
    note(`ส่ง ${ref} → ${r.recipients.join(', ')} · ${r.ok ? 'สำเร็จ' : r.error || r.message}`);
    skipIfNoAnswer(r);
    expect(r.ok, r.error).toBe(true);
  });

  // @tc_id 69E-E2E-052 @req_code FR-MM-02, FR-MM-03, FR-MM-11, IF-01, IF-02
  test('69E-E2E-052: [E2E] ทดสอบการสร้าง Master Sea Cargo Manifest (MMAN) และรับผลตอบกลับ', async ({ page }) => {
    await mmanToAccept(page);
  });

  // @tc_id 69E-E2E-053 @req_code FR-MM-12, IF-03, IF-04
  test('69E-E2E-053: [E2E] ทดสอบการยกเลิกเอกสาร (CANMAN) และการสร้าง XML', async ({ page }) => {
    const c = await peekMmanCancel(page);
    const done = await cancelRefs(page);
    note(`ส่ง Cancel: "${c.text.slice(0, 120)}" · Cancel List: ${done.text.slice(0, 200)}`);
    expect(done.refs.length, 'ต้องมีเลข Ref ของ Cancel (AMCXMM…)').toBeGreaterThan(0);
    blocked(`ยืนยันยกเลิกจริงไม่ได้ — ${OTHERS}`);
  });

  // @tc_id 69E-E2E-054 @req_code FR-CL-01, FR-CL-12, IF-06, IF-10
  test('69E-E2E-054: [E2E] ทดสอบการค้นหา กรอง และส่งออกรายงาน CLIS', async ({ page }) => {
    await openClis(page);
    await clisChip(page, 'Accept');
    await search(page, 'KUO');
    const n = await rows(page).count();
    const texts = (await rows(page).allInnerTexts()).map(t => t.replace(/\s+/g, ' '));
    const items = n ? await rowMenuItems(page, rows(page).first()) : [];
    await closeMenu(page);
    const buttons = (await page.getByRole('button').allInnerTexts()).map(s => s.trim()).filter(Boolean);
    note(`ค้นหา KUO + Accept: ${n} แถว · เมนูแถว ${items.join(', ')} · ปุ่มบนหน้า ${buttons.filter(b => /Export|PDF|Excel|รายงาน/.test(b)).join(', ') || '-'}`);
    expect(n).toBeGreaterThan(0);
    for (const t of texts) expect(t).toMatch(/KUO/);
    expect(items.concat(buttons).some(b => /PDF|Export Report/.test(b)), "ต้องมีปุ่ม 'Export Report' (PDF)").toBe(true);
  });

  // @tc_id 69E-E2E-055 @req_code FR-X-01, FR-X-02, FR-VS-07, FR-VS-12, IF-01, IF-04
  test('69E-E2E-055: [E2E] ทดสอบการสร้าง VSED จนถึงการส่งข้อมูลไปยังหน่วยงาน', async ({ page }) => {
    await vsedToAccept(page, /Sent|Accept/);
  });

  // @tc_id 69E-E2E-056 @req_code FR-SA-03, FR-SA-06, FR-SA-08, IF-02, IF-11
  test('69E-E2E-056: [E2E] ทดสอบ SAOPER กรณีส่งข้อมูลแล้วถูกปฏิเสธ (Reject)', async ({ page }) => {
    await openSaop(page);
    test.skip(!(await saopChip(page, 'Error')), 'BLOCKED: ไม่มี SAOPER สถานะ Rejected/Error ในระบบทดสอบ');
    const { row, own } = await ownOrFirst(page, OWN_SAOP);
    const items = await rowMenuItems(page, row);
    await closeMenu(page);
    note(`เมนูของเอกสาร Error: ${items.join(', ')}`);
    expect(items, 'ต้องให้แก้ไขก่อนส่งใหม่').toContain('Edit');
    if (!own) blocked(`แก้ไขและส่งใหม่บนเอกสารของผู้อื่นไม่ได้ — ${OTHERS}`);
  });
});
