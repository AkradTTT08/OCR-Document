import { test, expect, Page } from '@playwright/test';
import { login, td } from './spectra_auth';
import {
  openList, rows, rowOf, rowAction, goStep, createDraft, addBLWith, uniqueBL, saveMgt, isoContainer,
  findRow, modal, settle, firstRcn,
  alertBox, expectClisContainerLocked, containerRow,
} from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

const RCN_IN = '23691203100000015';
const checkCard = (page: Page, title: RegExp) =>
  page.locator('[class*=checkCard]').filter({ has: page.locator('strong', { hasText: title }) }).first();

async function openSummary(page: Page, key: string, search: string, dir: 'inbound' | 'outbound' = 'inbound') {
  await openList(page, dir);
  await rowAction(page, await findRow(page, key, search), 'View');
  await goStep(page, 'สรุป / ตัดบัญชี');
}

test.describe('Master Sea Cargo Manifest', () => {
  // @tc_id 69E-MMAN-025 @req_code FR-MM-05
  test('69E-MMAN-025: ทดสอบการดึงตู้สินค้าจาก CLIS เข้าสู่ B/L', async ({ page }) => {
    await login(page);
    await createDraft(page, RCN_IN);
    await goStep(page, 'รายการ B/L');
    const no = uniqueBL('L');
    const [cont] = await addBLWith(page, { no, weight: '900' }, { clis: 1 });
    await saveMgt(page);
    await goStep(page, 'ตู้สินค้าใน B/L');
    const row = await containerRow(page, cont);              // the step lists every CLIS container of the RCN, paged
    await expect(row).toContainText(/\d - (General|Dangerous|ของสด)/);     // Cargo Type
    await expect(row).toContainText(/IMO/);                                // IMO / UN column
    await expect(row).toContainText(no);
    await expect(row).toContainText('พบใน CLIS');
  });

  // @tc_id 69E-MMAN-026 @req_code FR-MM-05
  test('69E-MMAN-026: ทดสอบการแก้ไขตู้สินค้าที่เพิ่มเองใน B/L', async ({ page }) => {
    await login(page);
    await createDraft(page, RCN_IN);
    await goStep(page, 'รายการ B/L');
    const no = uniqueBL('E');
    const cont = isoContainer();
    await addBLWith(page, { no, weight: '2000' }, { manual: [cont] });
    await saveMgt(page);
    await goStep(page, 'ตู้สินค้าใน B/L');
    await rowAction(page, rowOf(page, cont), 'Edit');
    const dlg = page.locator('.ant-modal-content:visible').last();
    // a container added by hand stays editable: change its Goods Cargo Type and save
    const cargo = dlg.locator('input[id*=cargoType]').first();
    await expect(cargo).toBeEnabled();
    await cargo.click({ force: true });
    await cargo.fill('7');
    await page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option:visible').first().click();
    await dlg.getByRole('button', { name: /^(save\s*)?บันทึก$/ }).click();
    await expect(dlg).toBeHidden({ timeout: 10000 });
    await saveMgt(page);
    await expect(rowOf(page, cont)).toContainText(/7 - /);
  });

  // @tc_id 69E-MMAN-027 @req_code FR-MM-05
  test('69E-MMAN-027: ทดสอบการลบตู้สินค้าออกจาก B/L', async ({ page }) => {
    await login(page);
    await createDraft(page, RCN_IN);
    await goStep(page, 'รายการ B/L');
    const no = uniqueBL('X');
    const [cont] = await addBLWith(page, { no, weight: '700' }, { clis: 1 });
    await saveMgt(page);
    await expect(rowOf(page, no)).toContainText('1 ตู้');
    // edit the B/L, move the container back out of it (→), save
    await rowAction(page, rowOf(page, no), 'แก้ไข B/L');
    await expect(modal(page)).toBeVisible();
    const m = modal(page);
    await m.getByRole('tab', { name: /ตู้สินค้า/ }).click();
    await m.getByRole('button', { name: new RegExp(`^${cont}`) }).first().click();
    await m.locator('button').filter({ hasText: /^\s*1\s*$/ }).last().click();
    // "นำตู้สินค้าออกจาก B/L ใช่หรือไม่? จำนวน 1 รายการ"
    const ask = alertBox(page).filter({ hasText: /นำตู้สินค้าออกจาก B\/L/ });
    await expect(ask).toBeVisible();
    await ask.getByRole('button', { name: 'ยืนยัน' }).click();
    await expect(m.getByRole('tab', { name: /ตู้สินค้า\s*0/ })).toBeVisible();
    await m.getByRole('button', { name: /บันทึก B\/L/ }).click();
    await expect(modal(page)).toBeHidden({ timeout: 15000 });
    await saveMgt(page);
    await expect(rowOf(page, no)).toContainText('0 ตู้');
    // the container itself is still in CLIS (it is offered again in ตู้สินค้ากลาง)
    await rowAction(page, rowOf(page, no), 'แก้ไข B/L');
    await modal(page).getByRole('tab', { name: /ตู้สินค้า/ }).click();
    await modal(page).getByRole('button', { name: 'ดึงจาก CLIS' }).click();
    // ตู้สินค้ากลาง is paged (all CLIS containers of the RCN): search it for the container
    const central = modal(page).locator('[aria-label="ค้นหา ตู้สินค้ากลาง"]');
    await modal(page).getByRole('textbox', { name: 'ค้นหา ตู้สินค้ากลาง' }).fill(cont);
    await central.getByRole('button', { name: 'ค้นหา', exact: true }).click();
    await expect(modal(page).getByRole('button', { name: new RegExp(`^${cont}`) })).toBeVisible({ timeout: 20000 });
  });

  // @tc_id 69E-MMAN-028 @req_code FR-MM-05
  test('69E-MMAN-028: ทดสอบการป้องกันการแก้ไขข้อมูลตู้สินค้าที่ดึงมาจาก CLIS', async ({ page }) => {
    await login(page);
    await createDraft(page, RCN_IN);
    await goStep(page, 'รายการ B/L');
    const [cont] = await addBLWith(page, { no: uniqueBL('P'), weight: '600' }, { clis: 1 });
    await saveMgt(page);
    await goStep(page, 'ตู้สินค้าใน B/L');
    test.info().annotations.push({ type: 'evidence', description: await expectClisContainerLocked(page, await containerRow(page, cont)) });
  });

  // @tc_id 69E-MMAN-029 @req_code FR-MM-06
  test('69E-MMAN-029: ทดสอบการตรวจสอบเงื่อนไขกรอบเวลา 48 ชม. หลังเรือเข้า', async ({ page }) => {
    // a manifest whose ETA was weeks ago: the 48-hour window is over
    await openSummary(page, td('69E-MMAN-029', 'RCN'), td('69E-MMAN-029', 'Voyage'));
    const card = checkCard(page, /กรอบแก้ไข 48 ชม\./);
    await expect(card).toBeVisible();
    await expect(card).toHaveClass(/failure/);
    await expect(card).toContainText(/เหลือ 0 ชม\. 0 น\./);
  });

  // @tc_id 69E-MMAN-030 @req_code FR-MM-06
  test('69E-MMAN-030: ทดสอบการแสดงรายการตรวจสอบ 4 ข้อในหน้าสรุป', async ({ page }) => {
    await openSummary(page, 'HDVJ000000017', 'KM005M');
    const cards = page.locator('[class*=checkCard]');
    for (const t of [/RCN/, /Container Operator/, /CLIS/, /48 ชม\./]) {
      await expect(cards.filter({ has: page.locator('strong', { hasText: t }) }), `ต้องมีรายการตรวจสอบ ${t}`).toHaveCount(1);
    }
    await expect(cards).toHaveCount(4);
    for (const c of await cards.all()) await expect(c).toHaveClass(/success|failure/);
  });

  // @tc_id 69E-MMAN-031 @req_code FR-MM-06
  test('69E-MMAN-031: ทดสอบฟังก์ชัน ตัดบัญชี ในโหมดขาเข้า', async ({ page }) => {
    await openSummary(page, 'HDVJ000000017', 'KM005M');
    await expect(page.getByText('สรุป MMAN ขาเข้า / การตัดบัญชี')).toBeVisible();
    await expect(page.getByRole('button', { name: /ตัดบัญชี$/ }).filter({ hasNotText: 'สรุป' })).toBeVisible();
  });

  // @tc_id 69E-MMAN-032 @req_code FR-MM-06
  test('69E-MMAN-032: ทดสอบฟังก์ชัน ใบขนฯถ่ายลำ ในโหมดขาออก', async ({ page }) => {
    await openList(page, 'outbound');
    await rowAction(page, rows(page).first(), 'View');
    await goStep(page, 'สรุป / ตัดบัญชี');
    await expect(page.getByRole('button', { name: /ใบขนฯ?ถ่ายลำ/ })).toBeVisible();
  });
});
