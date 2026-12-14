import { test, expect, Page, Locator } from '@playwright/test';
import { openVsed, rows, settle, clickChip, rowItem, blockWrites, colTexts, colIndex } from './vsed_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Vessel Schedule — Cancel (FR-VS-14), permissions and the Cargo mark (FR-VS-15).
// Cancelling belongs to other testers' vessels: every write request is stopped in the browser.

const NO_ROLE = 'BLOCKED: ต้องมีบัญชีทดสอบที่ไม่มีสิทธิ์ (View อย่างเดียว / ไม่มี Add-Edit / ไม่มี Export) — บัญชีที่บันทึกไว้มีสิทธิ์ครบ ' +
  'ตั้งบัญชีที่สองใน Phase 5 แล้วรันข้อนี้ใหม่';

async function openCancel(page: Page, row: Locator) {
  await rowItem(page, row, 'Cancel');
  const dlg = page.locator('.ant-modal-content:visible').filter({ hasText: 'ยกเลิกเอกสาร Vessel Schedule' }).last();
  await expect(dlg).toBeVisible({ timeout: 15000 });
  return dlg;
}

test.describe('Vessel Schedule — ยกเลิกเอกสาร และสิทธิ์', () => {
  // @tc_id 69E-VSED-089 @req_code FR-VS-14
  test('69E-VSED-089: ตรวจสอบการยกเลิกเอกสาร VSED สำหรับเรือเปล่า (Empty Vessel)', async ({ page }) => {
    await openVsed(page);
    await clickChip(page, 'Pre Arrival Accept');
    const empty = (await colTexts(page, 'Cargo')).findIndex(c => !c.includes('✓'));
    test.skip(empty < 0, 'BLOCKED: ไม่มีเรือเปล่าสถานะ Pre Arrival Accept');
    const tried = await blockWrites(page);
    const dlg = await openCancel(page, rows(page).nth(empty));
    await dlg.getByText('อื่นๆ', { exact: true }).click();
    const other = dlg.locator('textarea:visible, input[type=text]:visible:not([id*=doc-type]):not([id*=tax-id]):not([id*=branch])');
    if (await other.count()) await other.last().fill('Test Cancel');
    await dlg.getByRole('button', { name: 'ส่งข้อมูล', exact: true }).click();
    const ok = page.locator('.alert-overlay:visible, .ant-modal-content:visible').filter({ hasText: /ใช่หรือไม่/ });
    if (await ok.count()) await ok.last().getByRole('button', { name: /^(Confirm|ยืนยัน)$/ }).click();
    await settle(page, 2500);
    expect(tried.length, 'เรือเปล่าต้องส่งคำขอยกเลิกได้').toBeGreaterThan(0);
    test.info().annotations.push({ type: 'evidence', description: `คำขอ (ถูกหยุดไว้): ${tried.join(', ')}` });
  });

  // @tc_id 69E-VSED-090 @req_code FR-VS-14
  test('69E-VSED-090: ตรวจสอบการแจ้งเตือนเมื่อไม่ระบุเหตุผลการยกเลิกเอกสาร', async ({ page }) => {
    await openVsed(page);
    await clickChip(page, 'Pre Arrival Accept');
    const tried = await blockWrites(page);
    const dlg = await openCancel(page, rows(page).first());
    await dlg.getByRole('button', { name: 'ส่งข้อมูล', exact: true }).click();
    await settle(page, 1500);
    const msg = page.locator('.ant-form-item-explain-error, .ant-message, .ant-notification, .alert-overlay:visible').filter({ hasText: /เหตุผล/ });
    await expect(msg.first(), 'ต้องแจ้ง "กรุณาระบุเหตุผลการยกเลิก"').toBeVisible();
    expect(tried, 'ไม่ระบุเหตุผลต้องไม่ส่งข้อมูล').toEqual([]);
  });

  // @tc_id 69E-VSED-091 @req_code FR-VS-15
  test('69E-VSED-091: ตรวจสอบการควบคุมการแสดงผลปุ่มตามสิทธิ์ผู้ใช้งาน', async () => {
    test.skip(true, NO_ROLE);
  });

  // @tc_id 69E-VSED-092 @req_code FR-VS-15
  test('69E-VSED-092: ตรวจสอบการป้องกันการเข้าถึง URL โดยตรง', async () => {
    test.skip(true, NO_ROLE);
  });

  // @tc_id 69E-VSED-093 @req_code FR-VS-15
  test('69E-VSED-093: ตรวจสอบการแสดงผลเครื่องหมายถูกในคอลัมน์ Cargo', async ({ page }) => {
    await openVsed(page);
    const i = await colIndex(page, 'Cargo');
    const marks = await rows(page).evaluateAll((trs, i) => trs.map(tr => {
      const td = tr.querySelectorAll(':scope > td')[i as number] as HTMLElement;
      const mark = Array.from(td?.querySelectorAll('*') || []).find(e => (e.textContent || '').trim() === '✓') as HTMLElement | undefined;
      if (!mark) return null;
      const s = getComputedStyle(mark);
      return { border: s.borderTopWidth + ' ' + s.borderTopStyle, bg: s.backgroundColor };
    }).filter(Boolean), i);
    expect(marks.length, 'ต้องมีเรือที่มีสินค้า (✓)').toBeGreaterThan(0);
    for (const m of marks) expect(m!.border, 'เครื่องหมายถูกต้องมีกรอบ').not.toMatch(/^0px|none/);
  });

  // @tc_id 69E-VSED-094 @req_code FR-VS-15
  test('69E-VSED-094: ตรวจสอบการจำกัดสิทธิ์ปุ่ม Sign & Send สำหรับผู้ใช้งานระดับ View', async () => {
    test.skip(true, NO_ROLE);
  });

  // @tc_id 69E-VSED-095 @req_code FR-VS-15
  test('69E-VSED-095: ตรวจสอบการจำกัดสิทธิ์ปุ่ม Export สำหรับผู้ใช้งานที่ไม่มีสิทธิ์', async () => {
    test.skip(true, NO_ROLE);
  });
});
