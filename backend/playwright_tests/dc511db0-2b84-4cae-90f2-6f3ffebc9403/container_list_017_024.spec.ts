import { test, expect, Page } from '@playwright/test';
import {
  openAdd, createClisDraft, goStep, addContainer, containerPopup, containerRows, messages, containerNo, settle, selectIn,
} from './clis_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Container List (CLIS) — add page (FR-CL-03) and the รายการตู้สินค้า step (FR-CL-04), on our own Drafts

/** Labels of the visible form fields on the page (or in a dialog). */
async function labels(scope: ReturnType<Page['locator']>) {
  return (await scope.locator('label:visible').allInnerTexts()).map(s => s.replace(/\s+/g, ' ').replace(/\s*\*\s*$/, '').trim()).filter(Boolean);
}

/** Open the "เพิ่มข้อมูลเรือ (Add Vessel)" popup used for an RCN นอกระบบ. */
async function openAddVessel(page: Page) {
  await page.getByRole('button', { name: /Add Vessel|เพิ่มข้อมูลเรือ/ }).first().click();
  const dlg = page.locator('.ant-modal-content:visible').filter({ hasText: 'Add Vessel' }).last();
  await expect(dlg, 'ต้องเปิดหน้าต่างเพิ่มข้อมูลเรือ (RCN นอกระบบ)').toBeVisible();
  return dlg;
}

/** Options of an Ant select in the open popup. */
async function optionsOf(page: Page, id: string) {
  await page.locator('#' + id).click({ force: true });
  const list = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option');
  await expect(list.first()).toBeVisible();
  const out = (await list.allInnerTexts()).map(s => s.trim());
  await page.keyboard.press('Escape');
  return out;
}

const DISCH = /^(Disch\. Port|Port of Discharge|ท่าเรือส่งข้อมูล|ท่าเรือรับข้อมูล)$/;

test.describe('Container List — เพิ่มข้อมูลและรายการตู้สินค้า', () => {
  test.beforeEach(() => test.setTimeout(180_000));

  // @tc_id 69E-CLIS-017 @req_code FR-CL-03
  test('69E-CLIS-017: ตรวจสอบการบันทึกข้อมูล RCN นอกระบบ', async ({ page }) => {
    // no RCN, Vessel Name, Callsign or Voyage — only the Ship Agent
    const { ref } = await createClisDraft(page, { rcn: null });
    await expect(page.getByText(/สถานะปัจจุบัน:\s*Draft/)).toBeVisible();
    test.info().annotations.push({ type: 'evidence', description: `บันทึกโดยไม่มี RCN ได้ ${ref} (ไม่ตรวจเลข RCN ตาม BR-05)` });
  });

  // @tc_id 69E-CLIS-018 @req_code FR-CL-03
  test('69E-CLIS-018: ตรวจสอบการไม่แสดง Sender Registration ID', async ({ page }) => {
    await openAdd(page);
    const text = await page.locator('body').innerText();
    test.info().annotations.push({ type: 'evidence', description: `ฟิลด์ในหน้าเพิ่มข้อมูล: ${(await labels(page.locator('body'))).join(', ')}` });
    expect(text, 'ต้องไม่มีฟิลด์ Sender Registration ID').not.toMatch(/Sender Registration/i);
  });

  // @tc_id 69E-CLIS-019 @req_code FR-CL-03
  test('69E-CLIS-019: ตรวจสอบการไม่แสดงช่องท่าเรือส่งข้อมูลเมื่อเลือก RCN นอกระบบ', async ({ page }) => {
    await openAdd(page);
    const dlg = await openAddVessel(page);
    const f = await labels(dlg);
    test.info().annotations.push({ type: 'evidence', description: `ฟิลด์ใน "เพิ่มข้อมูลเรือ (RCN นอกระบบ)": ${f.join(', ')}` });
    expect(f.filter(l => DISCH.test(l)), 'เมื่อเป็น RCN นอกระบบ ต้องไม่แสดงช่องท่าเรือส่งข้อมูล (Disch. Port)').toEqual([]);
  });

  // @tc_id 69E-CLIS-020 @req_code FR-CL-03
  test('69E-CLIS-020: ตรวจสอบการซ่อนช่องท่าเรือส่งข้อมูลเมื่อเลือก RCN นอกระบบ', async ({ page }) => {
    await openAdd(page);
    const main = await labels(page.locator('form, .ant-form').first());
    expect(main.filter(l => DISCH.test(l)), 'ส่วนข้อมูลเรือ/ผู้ส่งข้อมูลต้องไม่มีช่อง Disch. Port').toEqual([]);
    const dlg = await openAddVessel(page);
    const f = await labels(dlg);
    test.info().annotations.push({ type: 'evidence', description: `หน้าหลัก: ${main.join(', ')} · หน้าต่าง RCN นอกระบบ: ${f.join(', ')}` });
    expect(f.filter(l => DISCH.test(l)), 'หน้าต่างข้อมูลเรือแบบ RCN นอกระบบต้องไม่มีช่อง Disch. Port').toEqual([]);
  });

  // @tc_id 69E-CLIS-021 @req_code FR-CL-04
  test('69E-CLIS-021: ทดสอบการเพิ่มตู้สินค้าด้วยข้อมูลที่ถูกต้อง', async ({ page }) => {
    await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    const no = await addContainer(page, { status: '4 - MTY' });
    await expect(containerPopup(page)).toHaveCount(0);
    const rowsNow = await containerRows(page);
    const row = rowsNow.find(r => r.no === no);
    expect(row, `ตู้ ${no} ต้องแสดงในตาราง`).toBeTruthy();
    expect(row!.text).toMatch(/4 – MTY|4 - MTY/);
    test.info().annotations.push({ type: 'evidence', description: `เพิ่มตู้ ${no} สถานะ 4 แล้ว: ${row!.text}` });
    test.info().annotations.push({ type: 'note', description: 'Rack: ระบบให้ "เพิ่ม Rack" เฉพาะตู้ขนาด ZZZZ (ตาม Template ชีต 3_Rack) — ตู้ 22G1 ไม่มี Rack' });
  });

  // @tc_id 69E-CLIS-022 @req_code FR-CL-04
  test('69E-CLIS-022: ทดสอบการตรวจสอบเลขตู้ซ้ำในใบเดียวกัน', async ({ page }) => {
    await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    const no = await addContainer(page);
    await addContainer(page, { no });
    const msg = (await messages(page).allInnerTexts()).join(' | ') + ' ' + (await containerPopup(page).innerText().catch(() => ''));
    const same = (await containerRows(page)).filter(r => r.no === no).length;
    test.info().annotations.push({ type: 'evidence', description: `เพิ่มตู้ ${no} ซ้ำ: ในตารางมี ${same} แถว · ข้อความ: ${msg.replace(/\s+/g, ' ').slice(0, 200)}` });
    expect(msg, "ต้องแจ้ง 'เลขตู้ซ้ำภายในใบเดียวกัน'").toMatch(/ซ้ำ|duplicate/i);
    expect(same, 'ต้องไม่บันทึกเลขตู้ซ้ำ').toBe(1);
  });

  // @tc_id 69E-CLIS-023 @req_code FR-CL-04
  test('69E-CLIS-023: ทดสอบการเลือก Container Status Code ที่ไม่อยู่ในเงื่อนไข', async ({ page }) => {
    await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    await page.getByRole('button', { name: /เพิ่มตู้$/ }).click();
    await expect(containerPopup(page)).toContainText('Container No.');
    const opts = await optionsOf(page, 'clis-cli_con_status_id');
    test.info().annotations.push({ type: 'evidence', description: `ตัวเลือก Container Status Code: ${opts.join(', ')}` });
    expect(opts.map(o => o.split(/\s/)[0]), 'เลือกได้เฉพาะ 4, 7, 8, 9').toEqual(['4', '7', '8', '9']);
  });

  // @tc_id 69E-CLIS-024 @req_code FR-CL-04
  test('69E-CLIS-024: ทดสอบการแสดงผลตารางตู้สินค้าแบบ Lazy Load', async ({ page }) => {
    await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    await addContainer(page);
    const pager = page.locator('.ant-pagination:visible');
    const size = (await page.locator('.ant-pagination-options .ant-select-selection-item:visible').allInnerTexts()).join(' ');
    test.info().annotations.push({ type: 'evidence', description: `ตารางตู้สินค้าใช้ ${await pager.count() ? `การแบ่งหน้า (${size || 'มีปุ่มเลขหน้า'})` : 'การเลื่อนโหลด'}` });
    expect(await pager.count(), `ตารางตู้สินค้าต้องโหลดต่อเมื่อเลื่อน (Lazy Load) — ตอนนี้แบ่งหน้า ${size}`).toBe(0);
  });
});
