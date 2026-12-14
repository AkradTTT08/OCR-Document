import { test, expect, Page } from '@playwright/test';
import {
  settle, goStep, openClis, clickChip, rows, rowItem, blockWrites, openTimeline, chipCount, readyClis, clisRow, download,
  rowMenuItems, closeMenu,
} from './clis_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Container List (CLIS) — Cancel (FR-CL-08), Timeline (FR-CL-09), XML from the list (FR-CL-10)
// Cancel is only ever opened on other testers' Accept documents with every write blocked; nothing is confirmed.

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

/** Field for the cancel reason in the ส่ง Cancel window (or the confirmation after it). */
async function reasonField(page: Page, dlg: ReturnType<Page['locator']>) {
  const inDialog = dlg.locator('textarea, input[type=text]').filter({ hasNot: page.locator('[id^=rc_select]') });
  const labelled = page.getByLabel(/เหตุผล|Reason/i);
  return (await labelled.count()) ? labelled.first() : (await inDialog.count()) ? inDialog.first() : null;
}

/** Dates of a Timeline modal, in the order shown. */
function timelineDates(text: string) {
  return [...text.matchAll(/(\d{2})-(\d{2})-(\d{4}) (\d{2}):(\d{2})/g)].map(m => new Date(+m[3], +m[2] - 1, +m[1], +m[4], +m[5]).getTime());
}

test.describe('Container List — ยกเลิก, Timeline และ XML', () => {
  test.beforeEach(() => test.setTimeout(180_000));

  // @tc_id 69E-CLIS-042 @req_code FR-CL-08
  test('69E-CLIS-042: ทดสอบการยกเลิกข้อมูลแบบรายตู้ (Item Cancel)', async ({ page }) => {
    const { dlg } = await cancelDialogOnAccept(page);
    await dlg.getByRole('radio', { name: /^Cancel By Container/ }).click();
    await settle(page, 600);
    await dlg.locator('.ant-table-tbody .ant-checkbox-input').first().check({ force: true });
    await expect(dlg, 'เลือกตู้แล้วต้องนับ "เลือกแล้ว 1"').toContainText(/Cancel By Container\s*เลือกแล้ว 1 \/ \d+/);
    const t = (await dlg.innerText()).replace(/\s+/g, ' ');
    test.info().annotations.push({ type: 'evidence', description: (t.match(/Cancel By Container\s*เลือกแล้ว \d+ \/ \d+/) || [''])[0] });
    test.skip(true, 'BLOCKED: เลือกยกเลิกรายตู้ได้ (ผ่าน) แต่ส่งจริงไม่ได้ — เอกสาร Accept เป็นของผู้ทดสอบคนอื่น และเอกสารของเราส่ง Ezybus ไม่ได้คำตอบ');
  });

  // @tc_id 69E-CLIS-043 @req_code FR-CL-08
  test('69E-CLIS-043: ทดสอบการตรวจสอบความถูกต้องเมื่อไม่ระบุเหตุผลการยกเลิก', async ({ page }) => {
    const { dlg } = await cancelDialogOnAccept(page);
    await dlg.getByRole('radio', { name: /^All สามารถ Cancel/ }).click();
    const field = await reasonField(page, dlg);
    let next = '';
    if (!field) {
      await dlg.getByRole('button', { name: /ส่ง Cancel$/ }).last().click();
      const ask = page.locator('.alert-overlay:visible, .ant-modal-content:visible').filter({ hasText: 'ใช่หรือไม่' }).last();
      await expect(ask).toBeVisible();
      next = (await ask.innerText()).replace(/\s+/g, ' ');
      await ask.getByRole('button', { name: 'Cancel', exact: true }).click();        // answer "no"
    }
    test.info().annotations.push({ type: 'evidence', description: field ? 'มีช่องเหตุผล' : `หน้าต่าง ส่ง Cancel ไม่มีช่องเหตุผล — กด ส่ง Cancel แล้วถามยืนยันทันที: "${next}"` });
    expect(field, "ต้องมีช่องเหตุผลการยกเลิก และแจ้ง 'กรุณาระบุเหตุผลการยกเลิก' เมื่อว่าง").not.toBeNull();
  });

  // @tc_id 69E-CLIS-044 @req_code FR-CL-08
  test('69E-CLIS-044: ตรวจสอบการยกเลิกรายการที่สถานะปัจจุบันไม่อนุญาตให้ยกเลิก (เช่น สถานะ Cancelled แล้ว)', async ({ page }) => {
    await openClis(page);
    const n = await chipCount(page, 'Cancel');
    test.skip(n === 0, 'BLOCKED: ไม่มีเอกสารสถานะ Cancel ในระบบทดสอบ (Cancel: 0) และยกเลิกเอกสาร Accept ของผู้อื่นไม่ได้');
    await clickChip(page, 'Cancel');
    const items = await rowMenuItems(page, rows(page).first());
    await closeMenu(page);
    expect(items.join(','), 'เอกสาร Cancel ต้องไม่มีคำสั่งยกเลิกหรือส่งข้อมูล').not.toMatch(/Cancel|ยกเลิก|ส่งข้อมูล/);
  });

  // @tc_id 69E-CLIS-045 @req_code FR-CL-08
  test('69E-CLIS-045: ตรวจสอบการยกเลิกโดยระบุเหตุผลที่มีอักขระพิเศษหรือเกินจำนวนตัวอักษรที่กำหนด', async ({ page }) => {
    const { dlg } = await cancelDialogOnAccept(page);
    await dlg.getByRole('radio', { name: /^All สามารถ Cancel/ }).click();
    const field = await reasonField(page, dlg);
    test.info().annotations.push({ type: 'evidence', description: field ? 'มีช่องเหตุผล' : 'หน้าต่าง ส่ง Cancel ไม่มีช่องให้ระบุเหตุผล จึงตรวจอักขระพิเศษ/ความยาวไม่ได้' });
    expect(field, 'ต้องมีช่องเหตุผลการยกเลิกที่ตรวจอักขระพิเศษและความยาว').not.toBeNull();
    await field!.fill('@#$%^&*()_' + 'A'.repeat(260));
    expect((await field!.inputValue()).length, 'เหตุผลต้องไม่เกิน 255 ตัว').toBeLessThanOrEqual(255);
  });

  // @tc_id 69E-CLIS-046 @req_code FR-CL-09
  test('69E-CLIS-046: ทดสอบการแสดงผล Modal Timeline สำหรับสถานะต่างๆ', async ({ page }) => {
    const seen: string[] = [];
    for (const chip of ['Accept', 'Partial Accept', 'Error', 'Draft']) {
      await openClis(page);
      if (!(await clickChip(page, chip))) continue;
      const m = await openTimeline(page, rows(page).first());
      const t = (await m.innerText()).replace(/\s+/g, ' ');
      const d = timelineDates(t);
      expect(d.length, `Timeline ของ ${chip} ต้องมีรายการ`).toBeGreaterThan(0);
      expect(d, `Timeline ของ ${chip} ต้องเรียงล่าสุดไว้บนสุด`).toEqual([...d].sort((a, b) => b - a));
      const first = (t.match(/Timeline สถานะ TCD (\S+(?: Accept)?)/) || ['', ''])[1];
      expect(first, `สถานะบนสุดต้องเป็น ${chip}`).toBe(chip);
      seen.push(`${chip}: ${t.replace(/^.*Timeline สถานะ TCD /, '').slice(0, 120)}`);
      await page.keyboard.press('Escape');
    }
    test.info().annotations.push({ type: 'evidence', description: seen.join(' · ') });
    expect(seen.length).toBeGreaterThanOrEqual(3);
  });

  // @tc_id 69E-CLIS-047 @req_code FR-CL-09
  test('69E-CLIS-047: ทดสอบการแสดงผล Modal Timeline จากหน้า MGT', async ({ page }) => {
    await openClis(page);
    await clickChip(page, 'Accept');
    await rowItem(page, rows(page).first(), 'Edit');
    const panel = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
    const part = (panel.match(/สถานะปัจจุบัน:.*?ตรวจสอบความถูกต้อง CLIS/) || [''])[0];
    test.info().annotations.push({ type: 'evidence', description: part });
    expect(part, 'หน้า MGT ต้องแสดง Timeline สถานะ').toMatch(/สถานะปัจจุบัน: Accept/);
    const d = timelineDates(part);
    expect(d.length).toBeGreaterThanOrEqual(2);
    expect(d, 'Timeline ในหน้า MGT ต้องเรียงล่าสุดไว้บนสุด').toEqual([...d].sort((a, b) => b - a));
  });

  // @tc_id 69E-CLIS-048 @req_code FR-CL-09
  test('69E-CLIS-048: ทดสอบ Negative Case ของ Modal Timeline (ข้อมูลผิดรูปแบบ/เกินขอบเขต)', async ({ page }) => {
    await openClis(page);
    await clickChip(page, 'Accept');
    const m = await openTimeline(page, rows(page).first());
    const inputs = await m.locator('input:visible, textarea:visible').count();
    test.info().annotations.push({ type: 'evidence', description: `Modal Timeline มีช่องกรอก ${inputs} ช่อง (แสดงผลอย่างเดียว) จึงกรอก '!!!@@@###' ไม่ได้` });
    if (inputs) {
      await m.locator('input:visible, textarea:visible').first().fill('!!!@@@###');
      await page.keyboard.press('Enter');
      await settle(page, 800);
      await expect(m, "ต้องแจ้ง 'Invalid format' หรือ 'Data not found'").toContainText(/Invalid|not found|ไม่พบ|ไม่ถูกต้อง/i);
    }
  });

  // @tc_id 69E-CLIS-051 @req_code FR-CL-10
  test('69E-CLIS-051: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้าตารางข้อมูล', async ({ page }) => {
    const { ref } = await readyClis(page, 1);
    await openClis(page);
    const row = await clisRow(page, ref);
    const f = await download(page, () => rowItem(page, row, 'XML (CLIS)'));
    const xml = f.body.toString('utf-8');
    test.info().annotations.push({ type: 'evidence', description: `${f.name} (${xml.length} bytes)` });
    expect(f.name).toBe(`xml_clis_${ref}.xml`);
    expect(xml.trim()).toMatch(/^(<\?xml[^>]*\?>\s*)?<CustomsContainerList[\s>]/);
    expect(xml).toContain('http://ebxml.customs.go.th/XMLSchema/CustomsContainerList_1_00');
  });
});
