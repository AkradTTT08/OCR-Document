import { test, expect, Page } from '@playwright/test';
import { login } from './spectra_auth';
import { createVsedDraft, vsedUrl, gotoRetry, settle, selectIn, saveVsed, fillVessel, rows, clickChip, rowItem, dismissAlert } from './vsed_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Vessel Schedule — ข้อมูลเรือ (FR-VS-07) and สรุป (FR-VS-08)

const P = 'vsed_inbound_';
const selectText = (page: Page, id: string) => page.locator('.ant-select').filter({ has: page.locator('#' + id) }).first();

async function openAdd(page: Page) {
  await login(page);
  await gotoRetry(page, vsedUrl('inbound', '/mgt/add'));
  await expect(page.locator(`#input_text_${P}vessel_name`)).toBeVisible({ timeout: 30000 });
}

async function berthOptions(page: Page): Promise<string[]> {
  await page.locator(`#${P}berth_number`).click({ force: true });
  const opts = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option');
  await expect(opts.first()).toBeVisible({ timeout: 15000 });
  const list = (await opts.allInnerTexts()).map(s => s.trim());
  await page.keyboard.press('Escape');
  return list;
}

async function goSummary(page: Page) {
  await page.getByRole('button', { name: 'สรุป', exact: true }).click();
  await expect(page.getByText('Summary before Submit')).toBeVisible({ timeout: 15000 });
  await settle(page, 800);
}

test.describe('Vessel Schedule — ข้อมูลเรือ และสรุป', () => {
  // @tc_id 69E-VSED-044 @req_code FR-VS-07
  test('69E-VSED-044: ทดสอบการแสดงผลชื่อท่าเรือและ Berth Number เมื่อกลับมาแก้ไข', async ({ page }) => {
    const { ref } = await createVsedDraft(page);
    await gotoRetry(page, vsedUrl());
    await clickChip(page, 'Draft');
    await rowItem(page, rows(page).filter({ hasText: ref }).first(), 'Edit');
    await expect(page.locator(`#input_text_${P}vessel_name`)).toBeVisible({ timeout: 30000 });
    await settle(page, 1500);
    const uuid = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;
    for (const [id, want] of [[`${P}port_of_discharge`, 'THLCH - Laem Chabang'], [`${P}berth_number`, 'LCBA0'], [`${P}last_port_of_call`, 'SGSIN'], [`${P}next_port`, 'THBKK']]) {
      const t = await selectText(page, id).innerText();
      expect(t, `${id} ต้องแสดงชื่อ ไม่ใช่ UUID`).not.toMatch(uuid);
      expect(t).toContain(want);
    }
  });

  // @tc_id 69E-VSED-046 @req_code FR-VS-07
  test('69E-VSED-046: ตรวจสอบว่าระบบไม่แสดง Sender Registration ID ในหน้าจอการเพิ่ม/แก้ไขข้อมูลเรือ', async ({ page }) => {
    await openAdd(page);
    await expect(page.getByText(/Sender Registration/i)).toHaveCount(0);
    await createVsedDraft(page);
    await expect(page.getByText(/Sender Registration/i)).toHaveCount(0);
  });

  // @tc_id 69E-VSED-047 @req_code FR-VS-07
  test('69E-VSED-047: ตรวจสอบว่า Berth Number แสดงข้อมูลอิงตาม Port of Loading ที่เลือก', async ({ page }) => {
    await openAdd(page);
    // inbound: the berth list follows the Port of Discharge
    await expect(page.locator(`#${P}berth_number`), 'ก่อนเลือกท่าเรือ Berth ต้องเลือกไม่ได้').toBeDisabled();
    await selectIn(page, `${P}port_of_discharge`, 'THBKK - Bangkok');
    const bkk = await berthOptions(page);
    await selectIn(page, `${P}port_of_discharge`, 'THLCH - Laem Chabang');
    const lch = await berthOptions(page);
    expect(bkk.length).toBeGreaterThan(0);
    expect(lch.length).toBeGreaterThan(0);
    expect(lch, 'เปลี่ยนท่าเรือแล้วรายการ Berth ต้องเปลี่ยนตาม').not.toEqual(bkk);
    expect(lch.filter(b => bkk.includes(b)), 'Berth ของกรุงเทพต้องไม่อยู่ในรายการของแหลมฉบัง').toEqual([]);
    expect(lch.some(b => /LAEMCHABANG/i.test(b)), 'รายการของแหลมฉบังต้องมีท่า LAEMCHABANG').toBe(true);
    test.info().annotations.push({ type: 'evidence', description: `THBKK: ${bkk.join(', ')} | THLCH: ${lch.join(', ')}` });
  });

  // @tc_id 69E-VSED-048 @req_code FR-VS-07
  test('69E-VSED-048: ตรวจสอบความสัมพันธ์ของ Berth Number ตาม Port of Loading', async ({ page }) => {
    await openAdd(page);
    await selectIn(page, `${P}port_of_discharge`, 'THBKK - Bangkok');
    const bkk = await berthOptions(page);
    await selectIn(page, `${P}port_of_discharge`, 'THLCH - Laem Chabang');
    const lch = await berthOptions(page);
    expect(lch.length).toBeGreaterThan(0);
    // berths of another port must not be offered (UNITH - Unithai Shipyard is in Laem Chabang)
    expect(lch.filter(b => bkk.includes(b)), 'Berth ต้องเป็นของ Laem Chabang เท่านั้น').toEqual([]);
    expect(lch.filter(b => /LAEMCHABANG/i.test(b)).length, 'ต้องมีท่าของ Laem Chabang').toBeGreaterThan(0);
    test.info().annotations.push({ type: 'evidence', description: `THLCH: ${lch.join(', ')}` });
  });

  // @tc_id 69E-VSED-049 @req_code FR-VS-08
  test('69E-VSED-049: ทดสอบแท็บสรุปข้อมูลแบบอ่านอย่างเดียว', async ({ page }) => {
    await createVsedDraft(page);
    await goSummary(page);
    const card = page.locator('main').filter({ hasText: 'Summary before Submit' }).first();
    const editable = await page.locator('main input:visible:not([disabled]):not([readonly]), main textarea:visible:not([disabled]):not([readonly])')
      .evaluateAll(es => es.filter(e => !e.closest('header, .ant-layout-header, [class*=search]') && (e as HTMLInputElement).type !== 'checkbox').map(e => e.id || (e as HTMLInputElement).placeholder));
    expect(editable.filter(id => !/rc_select_0|ค้นหา/.test(id)), 'แท็บสรุปต้องไม่มีช่องให้แก้ไข').toEqual([]);
    await expect(card).toContainText('SPECTRA QA');
  });

  // @tc_id 69E-VSED-050 @req_code FR-VS-08
  test('69E-VSED-050: ทดสอบการแสดงผลประเภทข้อความตอบกลับสำหรับ Draft ที่ยังไม่ส่ง', async ({ page }) => {
    await createVsedDraft(page);
    await goSummary(page);
    for (const who of ['กรมศุลกากร (TCD)', 'กรมเจ้าท่า (MD)', 'การท่าเรือ']) {
      const row = page.locator('tr').filter({ hasText: who }).first();
      await expect(row, `ต้องมีรายการส่งข้อมูล ${who}`).toBeVisible();
      const cells = (await row.locator('td').allInnerTexts()).map(s => s.trim());
      expect(cells[1], `${who}: MessageType ต้องว่าง (ยังไม่ส่ง)`).toBe('-');
      expect(cells[cells.length - 1], `${who}: ข้อความตอบกลับต้องว่าง`).toBe('-');
      expect(cells.join(' ')).toContain('Draft');
    }
  });

  // @tc_id 69E-VSED-051 @req_code FR-VS-08
  test('69E-VSED-051: ทดสอบการแจ้งเตือน Error เมื่อข้อมูลขั้นตอนที่ 1 ไม่ครบถ้วน', async ({ page }) => {
    await openAdd(page);
    await fillVessel(page);
    await page.locator(`#input_text_${P}vessel_name`).fill('');
    await saveVsed(page);
    await expect(page.locator('.ant-message, .ant-notification, .alert-overlay:visible').filter({ hasText: /กรอกข้อมูลไม่ครบ|ให้ครบถ้วน/ }).first()).toBeVisible();
    await expect(page.locator('body')).toContainText(/Vessel Name/);
    expect(page.url(), 'ข้อมูลไม่ครบต้องบันทึกไม่ได้').toContain('/mgt/add');
    await dismissAlert(page);
    await page.getByRole('button', { name: 'สรุป', exact: true }).click();
    await settle(page, 1000);
    await expect(page.getByText('Summary before Submit'), 'ยังไม่บันทึกต้องสรุปข้อมูลไม่ได้').toHaveCount(0);
  });

  // @tc_id 69E-VSED-052 @req_code FR-VS-08
  test('69E-VSED-052: ตรวจสอบการแสดงสถานะ มีสินค้า/ไม่มีสินค้า ในแท็บสรุป', async ({ page }) => {
    test.setTimeout(300_000);
    await createVsedDraft(page, { haveItem: true });
    await goSummary(page);
    await expect(page.locator('main')).toContainText(/· มีสินค้า/);
    await createVsedDraft(page, { haveItem: false });
    await goSummary(page);
    await expect(page.locator('main')).toContainText(/ไม่มีสินค้า/);
  });
});
