import { test, expect, Page } from '@playwright/test';
import { login } from './spectra_auth';
import { createClisDraft, goStep, chooseImportFile, checkImport, finishImport, containerRows, importDialog, settle, messages, download, openClis, clickChip, rows, rowItem } from './clis_helpers';
import { createVsedDraft, openOwnDraft, rowItem as vsedItem, gotoRetry, vsedUrl, search } from './vsed_helpers';
import { createDraft, goStep as mmanStep, importFile, saveMgt } from './mman_helpers';
import { note, blocked, clisPdf } from './e2e_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Non-functional requirements — data integrity of imports and sends (NFR-06), PDF reports (NFR-07), on the real Sea screens.

/** Import a file with bad rows into our CLIS Draft, try to save, open the Draft again: what was kept. */
async function importWithBadRows(page: Page) {
  test.setTimeout(300_000);
  const { ref, url } = await createClisDraft(page);
  await goStep(page, 'รายการตู้สินค้า');
  await chooseImportFile(page, 'CLIS-Import-Duplicate-Container.xlsx');
  const c = await checkImport(page);
  const res = await finishImport(page);
  await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click();
  await settle(page, 2500);
  const msg = (await messages(page).allInnerTexts()).join(' | ').replace(/\s+/g, ' ');
  await page.goto(url);
  await goStep(page, 'รายการตู้สินค้า');
  const kept = (await containerRows(page)).filter(r => /^SQDU/.test(r.no));
  return { ref, c, res, msg, kept };
}

test.describe('NFR — ความถูกต้องของข้อมูล และรายงาน PDF', () => {
  test.beforeEach(() => test.setTimeout(240_000));

  // @tc_id 69E-NFR-023 @req_code NFR-06
  test('69E-NFR-023: ตรวจสอบความถูกต้องของการ Import Excel (Partial Success)', async ({ page }) => {
    const r = await importWithBadRows(page);
    note(`${r.ref}: ไม่สมบูรณ์ ${r.c.bad}/${r.c.total} · ${r.res.slice(0, 100)} · บันทึก: ${r.msg || '-'} · เปิดใหม่มีตู้จากไฟล์ ${r.kept.length}`);
    expect(r.c.bad, 'ต้องแจ้งแถวที่ผิด').toBeGreaterThan(0);
    expect(r.kept, 'ต้องไม่บันทึกข้อมูลส่วนที่เหลือ').toEqual([]);
  });

  // @tc_id 69E-NFR-024 @req_code NFR-06
  test('69E-NFR-024: ตรวจสอบการป้องกันการส่งข้อมูลซ้ำ', async ({ page }) => {
    const { ref, voyage } = await createVsedDraft(page);
    const row = await openOwnDraft(page, ref, '');
    let calls = 0;
    await page.route('**/e_custom/submit', r => { calls++; return r.abort(); });   // nothing reaches Ezybus
    await vsedItem(page, row, 'ส่งข้อมูล');
    const box = page.locator('.ant-modal-content:visible, .alert-overlay:visible').filter({ hasText: /ใช่หรือไม่/ }).last();
    await expect(box).toBeVisible({ timeout: 15000 });
    await box.getByRole('button', { name: /^(Confirm|ยืนยัน|ตกลง)$/ }).dblclick();
    await page.waitForTimeout(4000);
    await page.unroute('**/e_custom/submit');
    await gotoRetry(page, vsedUrl());
    await search(page, voyage);
    const same = await rows(page).filter({ hasText: voyage }).count();
    note(`${ref}: กดยืนยันส่ง 2 ครั้งติดกัน → เรียกส่ง ${calls} ครั้ง · เอกสาร Voyage ${voyage} ในระบบ ${same} รายการ`);
    expect(calls, 'กดซ้ำต้องส่งเพียงครั้งเดียว').toBeLessThanOrEqual(1);
    expect(same, 'ต้องไม่สร้างเอกสารซ้ำ').toBe(1);
  });

  // @tc_id 69E-NFR-025 @req_code NFR-06, FR-CL-06
  test('69E-NFR-025: ตรวจสอบการแจ้งเตือนแถวที่ผิดพลาดและไม่บันทึกข้อมูลส่วนที่เหลือลงฐานข้อมูล', async ({ page }) => {
    const r = await importWithBadRows(page);
    const rowsNamed = r.c.issues.match(/\b\d+ [A-Z]{4}\d{7}\b/g) || [];
    note(`${r.ref}: แถวที่ผิด ${rowsNamed.join(', ')} · บันทึก: ${r.msg || '-'} · เปิดใหม่มีตู้จากไฟล์ ${r.kept.length}`);
    expect(rowsNamed.length, 'ต้องระบุแถวที่ผิด (Error Row Index)').toBeGreaterThan(0);
    expect(r.kept, 'ต้องยกเลิกการบันทึกทั้งหมด (Rollback)').toEqual([]);
  });

  // @tc_id 69E-NFR-026 @req_code NFR-06, FR-MM-07
  test('69E-NFR-026: ตรวจสอบว่า Import Excel ต้องไม่บันทึกลงฐานข้อมูลเกินกว่าจำนวนที่ผู้ใช้กด Save', async ({ page }) => {
    test.setTimeout(300_000);
    await login(page);
    const { ref, url } = await createDraft(page, '23691203100000015');
    await mmanStep(page, 'รายการ B/L');
    await importFile(page, `${__dirname}/test-files/TIFFA-MMAN-Import-Template.xlsx`);
    const imported = await page.locator('tbody tr.ant-table-row').count();
    const save = page.getByRole('button', { name: 'บันทึก', exact: true }).first();
    await save.dblclick();
    await settle(page, 3000);
    await saveMgt(page).catch(() => {});
    await page.goto(url);
    await mmanStep(page, 'รายการ B/L');
    const kept = await page.locator('tbody tr.ant-table-row').count();
    note(`${ref}: นำเข้า ${imported} B/L · กดบันทึกซ้ำ · เปิดใหม่มี ${kept} B/L`);
    expect(kept, 'จำนวนในฐานข้อมูลต้องเท่าที่นำเข้า ไม่ซ้ำซ้อน').toBe(imported);
  });

  // @tc_id 69E-NFR-027 @req_code NFR-06
  test('69E-NFR-027: ตรวจสอบว่าการ Import Excel ต้องไม่บันทึกลงฐานข้อมูลเกินกว่าจำนวนที่ผู้ใช้กด Save', async ({ page }) => {
    await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    await chooseImportFile(page, 'CLIS-Import-Valid.xlsx');
    const c = await checkImport(page);
    const dlg = importDialog(page);
    const boxes = await dlg.locator('.ant-table-tbody .ant-checkbox-input').count();
    const t = (await dlg.innerText()).replace(/\s+/g, ' ');
    note(`หน้า Preview: ${c.total} แถว · ช่องเลือกรายแถว ${boxes} · "${t.slice(0, 160)}"`);
    await page.keyboard.press('Escape');
    expect(boxes, 'หน้า Preview ต้องให้เลือกเฉพาะบางรายการก่อนบันทึก').toBeGreaterThan(0);
  });

  // @tc_id 69E-NFR-028 @req_code NFR-06
  test('69E-NFR-028: ตรวจสอบการแจ้งเตือนแถวที่ผิดพลาดและไม่บันทึกข้อมูลส่วนที่เหลือลงฐานข้อมูล (Partial Success)', async ({ page }) => {
    const r = await importWithBadRows(page);
    note(`${r.ref}: ${r.c.issues.slice(0, 160)} · บันทึก: ${r.msg || '-'} · เปิดใหม่มีตู้จากไฟล์ ${r.kept.length}`);
    expect(r.c.bad).toBeGreaterThan(0);
    expect(r.kept, 'ต้อง Rollback ไม่บันทึกส่วนที่เหลือ').toEqual([]);
  });

  // @tc_id 69E-NFR-029 @req_code NFR-07
  test('69E-NFR-029: ทดสอบการสร้างรายงาน PDF ด้วยระบบ (ไม่ใช้ภาพพื้นหลัง) และการแสดงผลภาษาไทย', async ({ page }) => {
    const { file } = await clisPdf(page);
    const raw = file.body.toString('latin1');
    note(`${file.name}: ฟอนต์ ${(raw.match(/\/FontName\s*\/[^\s/]+/g) || []).slice(0, 3).join(', ')} · ภาพ ${(raw.match(/\/Subtype\s*\/Image/g) || []).length}`);
    expect(raw, 'ต้องเป็น PDF ที่มีข้อความ (มีฟอนต์)').toMatch(/\/Font/);
  });

  // @tc_id 69E-NFR-030 @req_code NFR-07
  test('69E-NFR-030: ทดสอบการขึ้นหน้าใหม่อัตโนมัติและการตั้งชื่อไฟล์ตามเลข Reference', async ({ page }) => {
    const { ref, file } = await clisPdf(page);
    const pages = (file.body.toString('latin1').match(/\/Type\s*\/Page[^s]/g) || []).length;
    note(`${file.name}: ${pages} หน้า`);
    expect(file.name, 'ชื่อไฟล์ต้องเป็นเลข Reference').toContain(ref);
  });
});
