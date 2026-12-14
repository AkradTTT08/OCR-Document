import { test, expect, Page } from '@playwright/test';
import {
  createClisDraft, openAdd, goStep, addContainer, messages, settle, saveClis, dismissAlert, chooseImportFile, checkImport,
  finishImport, closeImport, containerRows, RCN, fetchRcn,
} from './clis_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Container List (CLIS) — สรุป step (FR-CL-05) and Import Excel (FR-CL-06), on our own Drafts

const summary = async (page: Page) => (await page.locator('body').innerText()).replace(/\s+/g, ' ');

/** Messages shown after a save / check, or field errors. */
const shown = async (page: Page) => (await messages(page).allInnerTexts()).map(s => s.replace(/\s+/g, ' ').trim()).filter(Boolean).join(' | ');

/** The add page's "เพิ่มข้อมูลเรือ (Add Vessel)" popup. */
async function addVessel(page: Page) {
  await page.getByRole('button', { name: /Add Vessel|เพิ่มข้อมูลเรือ/ }).first().click();
  const dlg = page.locator('.ant-modal-content:visible').filter({ hasText: 'Add Vessel' }).last();
  await expect(dlg).toBeVisible();
  return dlg;
}

test.describe('Container List — หน้าสรุปและนำเข้า Excel', () => {
  test.beforeEach(() => test.setTimeout(180_000));

  // @tc_id 69E-CLIS-025 @req_code FR-CL-05
  test('69E-CLIS-025: ทดสอบการแสดงรายการตรวจสอบ (Checklist) ในหน้าสรุป', async ({ page }) => {
    await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    await addContainer(page);
    await goStep(page, 'สรุป');
    const t = await summary(page);
    test.info().annotations.push({ type: 'evidence', description: (t.match(/RCN อ้างอิง.{0,160}/) || [t.slice(0, 200)])[0] });
    expect(t, 'ต้องมีข้อตรวจ "RCN อ้างอิง VSED ที่ Accepted"').toMatch(/RCN อ้างอิง VSED/);
    expect(t, 'ต้องมีข้อตรวจ Container ผ่าน Accept พร้อมจำนวน').toMatch(/Container ทุกรายผ่าน Accept\s*\d+\/\d+/);
    // our draft has 1 container still in Draft → 0/1 accepted
    expect(t).toMatch(/Accept\s*0\/1/);
  });

  // @tc_id 69E-CLIS-026 @req_code FR-CL-05
  test('69E-CLIS-026: ทดสอบการแสดงช่องท่าเรือส่งข้อมูลตามชนิด RCN', async ({ page }) => {
    await createClisDraft(page);                                   // RCN from the system
    await goStep(page, 'สรุป');
    const sys = await summary(page);
    expect(sys, 'RCN จากระบบต้องแสดงท่าเรือรับ/ส่งข้อมูล').toMatch(/ท่าเรือ(รับ|ส่ง)ข้อมูล/);
    await createClisDraft(page, { rcn: null });                    // no RCN (นอกระบบ)
    await goStep(page, 'สรุป');
    const manual = await summary(page);
    test.info().annotations.push({ type: 'evidence', description: `RCN จากระบบ: ${(sys.match(/ท่าเรือ(รับ|ส่ง)ข้อมูล.{0,30}/) || [''])[0]} · RCN นอกระบบ: ${(manual.match(/ท่าเรือ(รับ|ส่ง)ข้อมูล.{0,30}/) || ['ไม่แสดง'])[0]}` });
    expect(manual, 'RCN นอกระบบต้องไม่แสดงช่องท่าเรือส่งข้อมูล').not.toMatch(/ท่าเรือ(รับ|ส่ง)ข้อมูล/);
  });

  // @tc_id 69E-CLIS-027 @req_code FR-CL-05
  test('69E-CLIS-027: ทดสอบ Negative Case การกรอกข้อมูลไม่ครบในหน้าสรุป', async ({ page }) => {
    await openAdd(page);
    // nothing filled: no RCN, no vessel → save
    await saveClis(page);
    const msg = await shown(page);
    test.info().annotations.push({ type: 'evidence', description: `บันทึกโดยไม่มีข้อมูลเรือ: URL ${page.url().replace(/.*container_list/, '')} · ข้อความ: ${msg || '-'}` });
    expect(page.url(), 'ข้อมูลบังคับไม่ครบต้องบันทึกไม่ได้').not.toMatch(/\/mgt\/edit\//);
    expect(msg, "ต้องแจ้ง 'กรุณากรอกข้อมูลให้ครบถ้วน'").toMatch(/กรุณากรอก|ให้ครบ/);
  });

  // @tc_id 69E-CLIS-028 @req_code FR-CL-05
  test('69E-CLIS-028: ทดสอบ Negative Case การตรวจสอบค่าเกินขอบเขต (Boundary Value) ในหน้าสรุป', async ({ page }) => {
    await createClisDraft(page);
    await goStep(page, 'สรุป');
    const editable = await page.locator('main input:visible:not([disabled]), main textarea:visible:not([disabled])').count();
    test.info().annotations.push({ type: 'evidence', description: `หน้าสรุปมีช่องที่แก้ไขได้ ${editable} ช่อง (เป็นหน้าแสดงผลอย่างเดียว)` });
    // the long-text field of the document is the container Remark (max 512): 513 characters must not be kept
    await goStep(page, 'รายการตู้สินค้า');
    await page.getByRole('button', { name: /เพิ่มตู้$/ }).click();
    const remark = page.locator('#clis-remark');
    await remark.fill('A'.repeat(600));
    const kept = (await remark.inputValue()).length;
    test.info().annotations.push({ type: 'evidence', description: `Remark พิมพ์ 600 ตัว เก็บไว้ ${kept} ตัว` });
    expect(kept, 'ช่องต้องไม่รับเกินความยาวที่กำหนด').toBeLessThanOrEqual(512);
  });

  // @tc_id 69E-CLIS-029 @req_code FR-CL-05
  test('69E-CLIS-029: ทดสอบ Negative Case การกรอกข้อมูลผิดรูปแบบในหน้าสรุป', async ({ page }) => {
    await openAdd(page);
    const dlg = await addVessel(page);
    const date = page.locator('#date_sao-add-vessel-arrival-date');
    await date.click();
    await date.pressSequentially('32/13/2569');
    await page.keyboard.press('Enter');
    await page.waitForTimeout(500);
    const kept = await date.inputValue();
    await dlg.getByRole('button', { name: /เพิ่มข้อมูลเรือ$/ }).last().click();
    await settle(page, 1000);
    const msg = (await dlg.locator('.ant-form-item-explain-error').allInnerTexts()).join(' | ') + ' ' + await shown(page);
    test.info().annotations.push({ type: 'evidence', description: `วันที่ 32/13/2569 → ช่องเก็บ "${kept}" · ข้อความ: ${msg.trim() || '-'}` });
    expect(kept, 'วันที่ผิดรูปแบบต้องไม่ถูกเก็บ').not.toMatch(/32\/13|13\/32/);
    expect(msg, "ต้องแจ้ง 'รูปแบบข้อมูลไม่ถูกต้อง' หรือ 'กรุณากรอกข้อมูลให้ครบถ้วน'").toMatch(/ไม่ถูกต้อง|กรุณา/);
  });

  // @tc_id 69E-CLIS-030 @req_code FR-CL-05
  test('69E-CLIS-030: ทดสอบ Negative Case หน้าสรุปข้อมูลเมื่อข้อมูลไม่ครบถ้วนหรือเกินขอบเขต', async ({ page }) => {
    // the sender (Ship Agent) is empty when there is no RCN; saving must be refused
    await openAdd(page);
    const tax = page.locator('#clis-inbound-tax');
    const agent = await tax.inputValue().catch(() => '');
    await saveClis(page);
    const msg = await shown(page);
    test.info().annotations.push({ type: 'evidence', description: `ไม่มี RCN/ข้อมูลเรือ/ผู้ส่งข้อมูล ("${agent}") แล้วกดบันทึก: ${page.url().includes('/mgt/edit/') ? 'บันทึกได้' : 'ไม่บันทึก'} · ข้อความ: ${msg || '-'}` });
    expect(page.url(), 'ข้อมูลผู้ส่งข้อมูลว่างต้องบันทึกไม่ได้').not.toMatch(/\/mgt\/edit\//);
    expect(msg).toMatch(/กรุณากรอก|ให้ครบ|เกินขอบเขต/);
  });

  // @tc_id 69E-CLIS-031 @req_code FR-CL-06
  test('69E-CLIS-031: ทดสอบการนำเข้าไฟล์ Excel ตาม Template', async ({ page }) => {
    test.setTimeout(300_000);
    await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    await chooseImportFile(page, 'CLIS-Import-Valid.xlsx');
    const c = await checkImport(page);
    test.info().annotations.push({ type: 'evidence', description: `ผลตรวจ: ทั้งหมด ${c.total} สมบูรณ์ ${c.ok} คำเตือน ${c.warn} ไม่สมบูรณ์ ${c.bad} · ${c.issues.slice(0, 300)}` });
    const res = await finishImport(page);
    expect(res).toContain('สร้างเป็นร่าง (Draft)');
    const nos = (await containerRows(page)).map(r => r.no).filter(Boolean);
    expect(nos.filter(n => /^SQCU/.test(n)).length, 'ตู้จากไฟล์ต้องเข้าตาราง').toBeGreaterThanOrEqual(2);
    // the 2 containers of the file must pass; the template's sample row (row 5 hints) must not be read as data
    expect(c.total, `ไฟล์มี 2 ตู้ แต่ระบบนับ ${c.total} แถว (อ่านแถวคำอธิบายเป็นข้อมูล)`).toBe(2);
    expect(c.bad, `ไฟล์ตาม Template ต้องสมบูรณ์ทุกแถว: ${c.issues.slice(0, 300)}`).toBe(0);
  });

  // @tc_id 69E-CLIS-033 @req_code FR-CL-06
  test('69E-CLIS-033: ทดสอบ Negative Case ข้อมูลใน Cell ผิดประเภท (Data Type Mismatch)', async ({ page }) => {
    test.setTimeout(300_000);
    await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    await chooseImportFile(page, 'CLIS-Import-Invalid-Size.xlsx');
    const c = await checkImport(page);
    await closeImport(page);
    const hit = c.issues.match(/(\d+) (SQEU\d{7}) Container cli_con_size_id ([^0-9]+?)(?= \d|$)/);
    test.info().annotations.push({ type: 'evidence', description: hit ? `แถว ${hit[1]} ตู้ ${hit[2]}: ${hit[3]}` : c.issues.slice(0, 300) });
    expect(hit, 'ต้องระบุแถวและช่อง Container Size ที่ผิด').toBeTruthy();
  });
});
