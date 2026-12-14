import { test, expect, Page } from '@playwright/test';
import {
  createClisDraft, goStep, addContainer, settle, chooseImportFile, checkImport, finishImport, containerRows, importDialog,
  messages, tickContainers, openBatch, batchDialog, batchField, openClis, clickChip, rows, rowItem, blockWrites, readyClis,
} from './clis_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Container List (CLIS) — Import Excel checks (FR-CL-06), Batch Update (FR-CL-07), Cancel (FR-CL-08)

/** Our Draft with two containers, on the รายการตู้สินค้า step. */
async function draftWithTwo(page: Page) {
  await createClisDraft(page);
  await goStep(page, 'รายการตู้สินค้า');
  return [await addContainer(page), await addContainer(page)];
}

/** Open ส่ง Cancel on someone else's Accept document with every write blocked (nothing is sent). */
async function cancelDialogOnAccept(page: Page) {
  await openClis(page);
  const tried = await blockWrites(page);
  await clickChip(page, 'Accept');
  await rowItem(page, rows(page).first(), 'Edit');
  await goStep(page, 'รายการตู้สินค้า');
  await page.getByRole('button', { name: /ส่ง Cancel$/ }).first().click();
  await settle(page, 1500);
  const dlg = page.locator('.ant-modal-content:visible').filter({ hasText: 'สามารถ Cancel ได้' }).last();
  await expect(dlg, 'ต้องเปิดหน้าต่าง ส่ง Cancel').toBeVisible();
  return { dlg, tried };
}

test.describe('Container List — นำเข้า, Batch Update และยกเลิก', () => {
  test.beforeEach(() => test.setTimeout(180_000));

  // @tc_id 69E-CLIS-034 @req_code FR-CL-06
  test('69E-CLIS-034: ทดสอบการตรวจสอบความถูกต้องราย Item และการไม่บันทึกข้อมูลจนกว่าจะกด Save (BR-15)', async ({ page }) => {
    test.setTimeout(300_000);
    const { url } = await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    await chooseImportFile(page, 'CLIS-Import-Duplicate-Container.xlsx');
    const c = await checkImport(page);
    const dup = (c.issues.match(/\d+ ([A-Z]{4}\d{7}) Container cli_con_number พบเลขตู้ซ้ำในไฟล์/g) || []);
    test.info().annotations.push({ type: 'evidence', description: `ผลตรวจ: ไม่สมบูรณ์ ${c.bad}/${c.total} · ${dup.join(' · ')}` });
    expect(dup.length, 'ต้องแจ้งแถวที่เลขตู้ซ้ำเป็นรายแถว').toBeGreaterThanOrEqual(2);
    expect(c.bad).toBeGreaterThanOrEqual(2);
    const res = await finishImport(page);
    expect(res, 'ผลการนำเข้าต้องบอกว่ายังไม่บันทึก').toContain('ยังไม่ได้บันทึกลงฐานข้อมูล');
    const onScreen = (await containerRows(page)).filter(r => /^SQDU/.test(r.no));
    expect(onScreen.length, 'แถวที่นำเข้าต้องแสดงในตาราง').toBeGreaterThan(0);
    expect(onScreen.every(r => /ไม่สมบูรณ์/.test(r.text)), 'แถวที่ผิดต้องมีธงไม่สมบูรณ์').toBe(true);
    // not saved yet: open the document again without pressing บันทึก
    await page.goto(url);
    await settle(page, 2000);
    await goStep(page, 'รายการตู้สินค้า');
    const after = (await containerRows(page)).filter(r => /^SQDU/.test(r.no));
    expect(after.length, 'ก่อนกด บันทึก ข้อมูลต้องยังไม่ถูกบันทึก').toBe(0);
  });

  // @tc_id 69E-CLIS-035 @req_code FR-CL-06
  test('69E-CLIS-035: ทดสอบ Negative Case ไฟล์ Excel ขนาดใหญ่เกินกำหนดหรือข้อมูลผิดประเภท', async ({ page }) => {
    test.setTimeout(240_000);
    await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    const big = { name: 'CLIS-Too-Big-21MB.xlsx', mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                  buffer: Buffer.alloc(21 * 1024 * 1024, 0x41) };
    await chooseImportFile(page, big);
    const dlg = importDialog(page);
    const text = (await dlg.innerText()).replace(/\s+/g, ' ');
    const msg = (await messages(page).allInnerTexts()).join(' | ');
    test.info().annotations.push({ type: 'evidence', description: `ไฟล์ 21 MB: ${msg || text.match(/เลือกไฟล์.{0,200}/)?.[0]}` });
    expect(text + ' ' + msg, "ต้องแจ้ง 'ไฟล์มีขนาดเกินกำหนด'").toMatch(/เกิน.*20 ?MB|ขนาดเกิน|too large/i);
    expect(text, 'ไฟล์ที่เกินขนาดต้องไม่ถูกอ่าน').not.toContain('อ่านไฟล์แล้ว');
  });

  // @tc_id 69E-CLIS-036 @req_code FR-CL-07
  test('69E-CLIS-036: ทดสอบการดึงรายการช่องจาก Config ใน Modal Batch Update', async ({ page }) => {
    const nos = await draftWithTwo(page);
    await tickContainers(page, 2);
    const dlg = await openBatch(page);
    const t = (await dlg.innerText()).replace(/\s+/g, ' ');
    test.info().annotations.push({ type: 'evidence', description: t.slice(0, 600) });
    expect(t).toContain('2 รายการ');
    for (const n of nos) expect(t).toContain(n);
    for (const f of ['Container Size', 'Port of Loading', 'Port of Discharge', 'Place of Delivery', 'Place of Origin', 'Final Port', 'Shed Number',
                     'Container Status Code', 'Cargo Type', 'Container Operator Tax No.', 'Container Operator Branch', 'Total Gross Weight',
                     'Total Gross Weight Unit', 'UNDG Number', 'IMO Class']) {
      expect(t, `Batch Update ต้องมีช่อง ${f}`).toContain(f);
    }
  });

  // @tc_id 69E-CLIS-037 @req_code FR-CL-07
  test('69E-CLIS-037: ทดสอบการปรับปรุงข้อมูลตู้สินค้าพร้อมกันทั้งฝั่ง Import และ Export', async ({ page }) => {
    const nos = await draftWithTwo(page);
    await tickContainers(page, 2);
    await openBatch(page);
    await batchField(page, 'Total Gross Weight', '6000');
    const dlg = batchDialog(page);
    await expect(dlg).toContainText(/เลือกแล้ว 1 ฟิลด์/);
    await dlg.getByRole('button', { name: /Set Data$/ }).click();
    await settle(page, 1500);
    const r = await containerRows(page);
    for (const n of nos) expect(r.find(x => x.no === n)?.text, `ตู้ ${n} ต้องมีน้ำหนัก 6,000`).toMatch(/6,000\.000/);
    test.info().annotations.push({ type: 'evidence', description: `ปรับ Total Gross Weight = 6000 ให้ ${nos.join(', ')} พร้อมกันได้` });
    test.skip(true, 'BLOCKED บางส่วน: ฝั่ง Import ปรับพร้อมกันได้ (ผ่าน) แต่ Container List (Inbound) มีเฉพาะตู้ขาเข้า — ไม่มีตู้ Export ในเอกสารเดียวกันให้เลือก');
  });

  // @tc_id 69E-CLIS-038 @req_code FR-CL-07
  test('69E-CLIS-038: ทดสอบการแจ้งเตือนเมื่อไม่ได้เลือกตู้สินค้าก่อนกด Batch Update', async ({ page }) => {
    await draftWithTwo(page);
    await page.getByRole('button', { name: /Batch Update$/ }).click();
    await settle(page, 1200);
    const msg = (await messages(page).allInnerTexts()).join(' | ');
    const dlg = batchDialog(page);
    const opened = await dlg.count() ? (await dlg.innerText()).replace(/\s+/g, ' ').slice(0, 120) : '';
    test.info().annotations.push({ type: 'evidence', description: `ไม่เลือกตู้แล้วกด Batch Update: ${opened ? `เปิดหน้าต่าง "${opened}"` : 'ไม่เปิดหน้าต่าง'} · ข้อความ: ${msg || '-'}` });
    expect(msg, "ต้องแจ้ง 'กรุณาเลือกรายการตู้สินค้าที่ต้องการปรับปรุง'").toMatch(/กรุณาเลือก/);
  });

  // @tc_id 69E-CLIS-039 @req_code FR-CL-07
  test('69E-CLIS-039: ตรวจสอบการแจ้งเตือนเมื่อผู้ใช้งานกดบันทึก Batch Update โดยไม่ได้เลือกช่องข้อมูลที่ต้องการปรับปรุง', async ({ page }) => {
    await draftWithTwo(page);
    await tickContainers(page, 2);
    const dlg = await openBatch(page);
    await expect(dlg).toContainText(/เลือกแล้ว 0 ฟิลด์/);
    const set = dlg.getByRole('button', { name: /Set Data$/ });
    if (await set.isEnabled()) {
      await set.click();
      await settle(page, 1000);
      const msg = (await messages(page).allInnerTexts()).join(' | ');
      expect(msg, "ต้องแจ้ง 'กรุณาระบุข้อมูลที่ต้องการปรับปรุงอย่างน้อย 1 รายการ'").toMatch(/อย่างน้อย 1|กรุณาระบุ|กรุณาเลือก/);
    } else {
      test.info().annotations.push({ type: 'evidence', description: 'ยังไม่เลือกฟิลด์ ("เลือกแล้ว 0 ฟิลด์") ปุ่ม Set Data ถูกปิด — บันทึกไม่ได้' });
    }
  });

  // @tc_id 69E-CLIS-040 @req_code FR-CL-07
  test('69E-CLIS-040: ตรวจสอบการบันทึก Batch Update เมื่อกรอกข้อมูลเกินขอบเขตความยาวของฟิลด์ (Boundary Value)', async ({ page }) => {
    await draftWithTwo(page);
    await tickContainers(page, 2);
    await openBatch(page);
    const input = await batchField(page, 'Container Operator Tax No.', 'A'.repeat(22));
    const kept = await input.inputValue();
    test.info().annotations.push({ type: 'evidence', description: `Container Operator Tax No. พิมพ์ 22 ตัว เก็บ ${kept.length} ตัว (สูงสุด 17)` });
    expect(kept.length, 'ต้องไม่รับเกิน 17 ตัวอักษร').toBeLessThanOrEqual(17);
  });

  // @tc_id 69E-CLIS-041 @req_code FR-CL-08
  test('69E-CLIS-041: ทดสอบการยกเลิกข้อมูลแบบทั้งใบ (Full Cancel)', async ({ page }) => {
    const { dlg, tried } = await cancelDialogOnAccept(page);
    const t = (await dlg.innerText()).replace(/\s+/g, ' ');
    expect(t).toMatch(/All\s*สามารถ Cancel ได้ \d+ \/ \d+/);
    await dlg.getByRole('radio', { name: /^All สามารถ Cancel/ }).click();
    await dlg.getByRole('button', { name: /ส่ง Cancel$/ }).last().click();
    const ask = page.locator('.alert-overlay:visible, .ant-modal-content:visible').filter({ hasText: 'ใช่หรือไม่' }).last();
    await expect(ask).toBeVisible();
    const q = (await ask.innerText()).replace(/\s+/g, ' ');
    await ask.getByRole('button', { name: 'Cancel', exact: true }).click();      // answer "no": nothing is cancelled
    test.info().annotations.push({ type: 'evidence', description: `ทั้งใบ: ${t.match(/All\s*สามารถ Cancel ได้ \d+ \/ \d+/)?.[0]} · ถามยืนยัน "${q}" · ไม่มีการส่งข้อมูล (${tried.length} คำขอ)` });
    test.skip(true, 'BLOCKED: เอกสาร Accept มีเฉพาะของผู้ทดสอบคนอื่น (เอกสารของเราส่ง Ezybus ไม่ได้คำตอบ จึงไม่ถึง Accept) — ยกเลิกจริงไม่ได้; ตรวจถึงขั้นถามยืนยันแล้ว');
  });
});
