import { test, expect, Page } from '@playwright/test';
import { td } from './spectra_auth';
import {
  openList, rows, rowAction, rowMenuItems, closeMenu, rowDownload, readDownload, filterStatus, findRow,
  pdfText, modal, settle,
  alertBox,
} from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

/** Block every request that would change data (cancel / send / save), and count them. */
async function blockWrites(page: Page) {
  const blocked: string[] = [];
  await page.route('**/api/**', route => {
    const r = route.request();
    if (r.method() !== 'GET' && !/filter|get-|search|list|timeline/i.test(r.url())) {
      blocked.push(r.method() + ' ' + r.url());
      return route.abort();
    }
    return route.continue();
  });
  return blocked;
}

const emptyState = (page: Page) => page.locator('.ant-empty, .ant-table-placeholder').filter({ hasText: /No data|ไม่พบข้อมูล|ไม่มีข้อมูล/ }).first();

test.describe('Master Sea Cargo Manifest', () => {
  // @tc_id 69E-MMAN-065 @req_code FR-MM-12
  test('69E-MMAN-065: ทดสอบการยกเลิกรายการที่สถานะไม่รองรับการยกเลิก', async ({ page }) => {
    await openList(page, 'inbound');
    expect(await filterStatus(page, 'Cancel'), 'ต้องมีรายการสถานะ Cancel ในระบบ').toBeGreaterThan(0);
    const items = await rowMenuItems(page, rows(page).first());
    await closeMenu(page);
    // a cancelled MMAN offers no way to cancel it again
    expect(items).not.toContain('ส่ง Cancel');
    expect(items).not.toContain('ส่งข้อมูล');
  });

  // @tc_id 69E-MMAN-066 @req_code FR-MM-12
  test('69E-MMAN-066: ทดสอบการยกเลิกรายการโดยไม่ระบุเหตุผล', async ({ page }) => {
    await openList(page, 'inbound');
    const blocked = await blockWrites(page);                 // nothing can really be cancelled here
    const row = await findRow(page, td('69E-MMAN-066', 'Reference No'), td('69E-MMAN-066', 'Voyage'));
    await rowAction(page, row, 'ส่ง Cancel');
    const dlg = modal(page);
    await expect(dlg).toBeVisible();
    const reason = dlg.locator('textarea, input[type=text]').filter({ hasNot: page.locator('[placeholder*="ค้นหา"]') });
    const hasReason = (await reason.count()) > 0;
    if (hasReason) await reason.first().fill('');
    await dlg.getByRole('button', { name: /^(ยืนยัน|ส่ง Cancel|Confirm|ตกลง|ส่งข้อมูล)$/ }).last().click();
    // the site may go straight to "ต้องการส่งข้อมูล Cancel … ใช่หรือไม่?": answer Cancel, nothing is sent
    const confirm = alertBox(page).filter({ hasText: /ใช่หรือไม่/ });
    const asked = await confirm.waitFor({ state: 'visible', timeout: 5000 }).then(() => true).catch(() => false);
    const confirmText = asked ? (await confirm.innerText()).replace(/\s+/g, ' ') : '';
    if (asked) await confirm.getByRole('button', { name: /^(Cancel|ยกเลิก)$/ }).click();
    expect(hasReason, `หน้าต่าง "ส่ง Cancel" ต้องมีช่องเหตุผลการยกเลิก — ไม่มีช่องนี้ และกดส่งแล้วขึ้น: "${confirmText}"`).toBe(true);
    await expect(page.getByText(/กรุณาระบุเหตุผล|ระบุเหตุผล|Reason.*required/i).first()).toBeVisible({ timeout: 8000 });
    expect(blocked, 'ระบบต้องไม่ส่งคำขอยกเลิกเมื่อไม่มีเหตุผล').toEqual([]);
  });

  // @tc_id 69E-MMAN-067 @req_code FR-MM-13
  test('69E-MMAN-067: ทดสอบการเรียกดูรายงาน MMAN ตามรูปแบบที่กำหนด', async ({ page }) => {
    const ref = td('69E-MMAN-067', 'Reference No');
    await openList(page, 'inbound');
    const dl = await rowDownload(page, await findRow(page, ref, td('69E-MMAN-067', 'Voyage')), 'Cargo Manifest');
    expect(dl.suggestedFilename()).toBe(`MMAN-Inbound-${ref}.pdf`);
    const pdf = await readDownload(dl);
    expect(pdf.subarray(0, 5).toString()).toBe('%PDF-');
    const text = pdfText(pdf);
    // the Cargo Manifest layout: header block, then one block per B/L with its containers
    for (const label of ['Cargo Manifest', 'Vessel Name :', 'Callsign :', 'Voyage :', 'Arrival Date :',
      'Port of Loading :', 'Port of Discharge :', 'B/L No.', 'Description of Goods', 'Weight', 'Measurement', 'CONTAINER NO :']) {
      expect(text, `รายงานต้องมี "${label}"`).toContain(label);
    }
  });

  // @tc_id 69E-MMAN-068 @req_code FR-MM-13
  test('69E-MMAN-068: ทดสอบการเรียกใช้งานคำสั่งรายงาน MMAN จากหน้าจอ Master Sea Cargo Manifest', async ({ page }) => {
    const ref = td('69E-MMAN-068', 'Reference No');
    await openList(page, 'inbound');
    const dl = await rowDownload(page, await findRow(page, ref, td('69E-MMAN-068', 'Voyage')), 'Cargo Manifest');
    expect(dl.suggestedFilename()).toBe(`MMAN-Inbound-${ref}.pdf`);
    expect((await readDownload(dl)).length).toBeGreaterThan(1000);
    // and from the outbound list
    await openList(page, 'outbound');
    const out = await rowDownload(page, rows(page).first(), 'Cargo Manifest');
    expect(out.suggestedFilename()).toMatch(/^MMAN-Outbound-.+\.pdf$/);
    expect((await readDownload(out)).subarray(0, 5).toString()).toBe('%PDF-');
  });

  // @tc_id 69E-MMAN-069 @req_code FR-MM-13
  test('69E-MMAN-069: ทดสอบความถูกต้องของข้อมูลในรายงาน MMAN', async ({ page }) => {
    const ref = td('69E-MMAN-069', 'Reference No');
    await openList(page, 'inbound');
    const row = await findRow(page, ref, td('69E-MMAN-069', 'Voyage'));
    const text = pdfText(await readDownload(await rowDownload(page, row, 'Cargo Manifest')));
    expect(text).toContain(td('69E-MMAN-069', 'Vessel'));
    expect(text).toContain(td('69E-MMAN-069', 'Voyage'));
    // every B/L of the manifest is in the report
    await rowAction(page, row, 'View');
    await page.getByRole('button', { name: 'รายการ B/L', exact: true }).first().click();
    await settle(page, 1500);
    const blNos = (await rows(page).allInnerTexts()).map(t => (t.trim().match(/^\S+/) || [''])[0]).filter(Boolean);
    expect(blNos.length).toBeGreaterThan(0);
    for (const no of blNos) expect(text, `รายงานต้องมี B/L ${no}`).toContain(no);
  });

  // @tc_id 69E-MMAN-070 @req_code FR-MM-13
  test('69E-MMAN-070: ทดสอบการออกรายงาน MMAN ในกรณีที่ไม่มีข้อมูลในระบบ (Empty Data Set)', async ({ page }) => {
    await openList(page, 'inbound');
    await page.getByPlaceholder(/ค้นหาด้วย Vessel Name/).fill(td('69E-MMAN-070', 'Search'));
    await page.getByRole('button', { name: 'Search', exact: true }).click();
    await settle(page, 1500);
    await expect(rows(page)).toHaveCount(0);
    await expect(emptyState(page)).toBeVisible();          // nothing to print a report from
  });

  // @tc_id 69E-MMAN-071 @req_code FR-MM-13
  test('69E-MMAN-071: ทดสอบการออกรายงาน MMAN โดยเลือกช่วงวันที่ (Date Range) ที่ไม่มีข้อมูลเอกสาร', async ({ page }) => {
    await openList(page, 'inbound');
    const range = page.locator('.ant-picker-range').first();
    test.skip(!(await range.count()), 'หน้า Master Sea Cargo Manifest ไม่มีตัวกรองช่วงวันที่');
    const [from, to] = await range.locator('input').all();
    const day = td('69E-MMAN-071', 'Date');
    await from.click(); await from.fill(day); await to.fill(day); await page.keyboard.press('Enter');
    await page.getByRole('button', { name: 'Search', exact: true }).click();
    await settle(page, 1500);
    await expect(rows(page)).toHaveCount(0);
    await expect(emptyState(page)).toBeVisible();
  });

  // @tc_id 69E-MMAN-072 @req_code FR-MM-14
  test('69E-MMAN-072: ทดสอบการแสดงผลคอลัมน์ Action เมื่อถอนสิทธิ์การใช้งานทั้งหมด', async () => {
    test.skip(true, 'ต้องใช้บัญชีทดสอบที่ถูกถอนสิทธิ์ทั้งหมด (test_user_no_perm) ซึ่งยังไม่มีในระบบทดสอบ และการถอนสิทธิ์ต้องทำโดยผู้ดูแลระบบ');
  });
});
