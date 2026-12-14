import { test, expect, Page } from '@playwright/test';
import { openVsed, rows, CHIPS, chipCount, clickChip, totalItems, rowMenuItems, closeMenu, search, colTexts, filterColumn } from './vsed_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Vessel Schedule — card counts (FR-VS-04) and the row menu per status (FR-VS-05)

/** Row menu of the first row shown under a status card. */
async function menuOf(page: Page, chip: string): Promise<string[]> {
  await openVsed(page);
  const n = await clickChip(page, chip);
  test.skip(n === 0, `BLOCKED: ระบบทดสอบไม่มีเอกสารสถานะ ${chip}`);
  const items = await rowMenuItems(page, rows(page).first());
  await closeMenu(page);
  test.info().annotations.push({ type: 'evidence', description: `${chip}: ${items.join(', ')}` });
  return items;
}

/** XML (CANMAN) is the XML of a cancellation: the same kind of action as XML. */
const kinds = (items: string[]) => [...new Set(items.map(i => (/^XML/.test(i) ? 'XML' : i)))];

test.describe('Vessel Schedule — การ์ดสถานะ และปุ่มจัดการ', () => {
  // @tc_id 69E-VSED-026 @req_code FR-VS-04
  test('69E-VSED-026: ตรวจสอบความถูกต้องของจำนวนรายการในการ์ดสรุปสถานะ', async ({ page }) => {
    test.setTimeout(180_000);
    await openVsed(page);
    for (const c of ['Draft', 'Error', 'Sent']) {
      const n = await clickChip(page, c);
      expect(await totalItems(page), `การ์ด ${c} = ${n} ต้องตรงกับจำนวนในตาราง`).toBe(n);
      await clickChip(page, c);   // off again
    }
  });

  // @tc_id 69E-VSED-028 @req_code FR-VS-04
  test('69E-VSED-028: ตรวจสอบความถูกต้องของจำนวนรายการในการ์ดสรุปสถานะเทียบกับตารางจริง', async ({ page }) => {
    test.setTimeout(240_000);
    await openVsed(page);
    const all = await totalItems(page);
    let sum = 0;
    for (const c of CHIPS) {
      const n = await clickChip(page, c);
      expect(await totalItems(page), `การ์ด ${c} = ${n} ต้องตรงกับจำนวนในตาราง`).toBe(n);
      sum += n;
      await clickChip(page, c);
    }
    expect(sum, `ผลรวมทุกการ์ด (${sum}) ต้องเท่ากับจำนวนเอกสารทั้งหมด (${all})`).toBe(all);
  });

  // @tc_id 69E-VSED-030 @req_code FR-VS-05
  test('69E-VSED-030: ตรวจสอบปุ่มจัดการสำหรับสถานะ Draft', async ({ page }) => {
    expect(kinds(await menuOf(page, 'Draft'))).toEqual(['View', 'Edit', 'ส่งข้อมูล', 'XML']);
  });

  // @tc_id 69E-VSED-031 @req_code FR-VS-05
  test('69E-VSED-031: ตรวจสอบข้อจำกัดการแก้ไขสำหรับสถานะ Original Accept', async ({ page }) => {
    await openVsed(page);
    await filterColumn(page, 'Message Function', ['9 - Original']);
    await filterColumn(page, 'TCD', ['Accept']);
    const rowsOA = rows(page);
    test.skip((await rowsOA.count()) === 0, 'BLOCKED: ระบบทดสอบไม่มีเอกสาร Original Accept');
    const items = await rowMenuItems(page, rowsOA.first());
    await closeMenu(page);
    test.info().annotations.push({ type: 'evidence', description: items.join(', ') });
    expect(items, 'Original Accept ต้องไม่มี Edit').not.toContain('Edit');
    expect(items, 'Original Accept ต้องไม่มี Cancel').not.toContain('Cancel');
  });

  // @tc_id 69E-VSED-032 @req_code FR-VS-05
  test('69E-VSED-032: ตรวจสอบปุ่มจัดการสำหรับสถานะ Error', async ({ page }) => {
    expect(kinds(await menuOf(page, 'Error'))).toEqual(['View', 'Edit', 'XML']);
  });

  // @tc_id 69E-VSED-033 @req_code FR-VS-05
  test('69E-VSED-033: ตรวจสอบปุ่มจัดการสำหรับสถานะ Sent', async ({ page }) => {
    expect(kinds(await menuOf(page, 'Sent'))).toEqual(['View', 'XML']);
  });

  // @tc_id 69E-VSED-034 @req_code FR-VS-05
  test('69E-VSED-034: ตรวจสอบปุ่มจัดการสำหรับสถานะ Partial Accept', async ({ page }) => {
    await openVsed(page);
    // VSED has no Partial Accept card; look for such a document in the response columns
    const resp = [...await colTexts(page, 'TCD'), ...await colTexts(page, 'MD'), ...await colTexts(page, 'Port')];
    const hasCard = await page.getByRole('button', { name: /^Partial Accept: \d+$/ }).count();
    test.skip(!hasCard && !resp.some(t => /Partial/i.test(t)),
      'BLOCKED: Vessel Schedule ไม่มีสถานะ Partial Accept (การ์ดมีแค่ Draft/Error/Sent, Pre Arrival Accept/Close Vessel, Cancel) และไม่มีเอกสารสถานะนี้');
    expect(kinds(await menuOf(page, 'Partial Accept'))).toEqual(['View', 'Edit', 'XML']);
  });

  // @tc_id 69E-VSED-035 @req_code FR-VS-05
  test('69E-VSED-035: ตรวจสอบปุ่มจัดการสำหรับสถานะ Pre Arrival Accept', async ({ page }) => {
    const items = await menuOf(page, 'Pre Arrival Accept');
    for (const i of ['View', 'Edit', 'Closed Vessel', 'XML', 'Cancel']) expect(items, `ต้องมีปุ่ม ${i}`).toContain(i);
  });
});
