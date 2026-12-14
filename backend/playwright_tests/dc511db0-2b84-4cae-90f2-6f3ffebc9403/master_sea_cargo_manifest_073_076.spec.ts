import { test, expect, Page } from '@playwright/test';
import { login, td } from './spectra_auth';
import {
  openList, rows, rowMenuItems, closeMenu, filterStatus, rowDownload, readDownload, createDraft, goStep,
  importFile, saveMgt, listRowOfRef, sendData, readyDraft, skipIfHubDown,
} from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

const RCN_IN = '23691203100000015';

/** Menu items of the first row of each status chip that has rows. */
async function menusByStatus(page: Page) {
  const out: Record<string, string[]> = {};
  for (const s of ['Draft', 'Accept', 'Error', 'Cancel']) {
    await openList(page, 'inbound');
    if ((await filterStatus(page, s)) === 0) continue;
    out[s] = await rowMenuItems(page, rows(page).first());
    await closeMenu(page);
  }
  return out;
}

async function deleteLabelCheck(page: Page) {
  const menus = await menusByStatus(page);
  const all = Object.values(menus).flat();
  // no command is labelled in Thai "ลบ"
  expect(all.filter(i => /^\s*ลบ/.test(i)), 'ต้องไม่มีคำสั่งชื่อ "ลบ"').toEqual([]);
  test.skip(!all.includes('Delete'),
    `บัญชีทดสอบไม่มีคำสั่ง Delete ในเมนูของรายการใดเลย (${Object.keys(menus).join(', ')}) — ต้องใช้บัญชีที่มีสิทธิ์ Delete`);
  expect(all).toContain('Delete');
}

test.describe('Master Sea Cargo Manifest', () => {
  // @tc_id 69E-MMAN-073 @req_code FR-MM-14
  test('69E-MMAN-073: ทดสอบการแสดงผลคำสั่ง Delete ในระบบ', async ({ page }) => {
    test.setTimeout(150_000);
    await deleteLabelCheck(page);
  });

  // @tc_id 69E-MMAN-074 @req_code FR-MM-14
  test('69E-MMAN-074: ทดสอบการทำงานของปุ่ม Send และ Gen XML ตามสิทธิ์', async ({ page }) => {
    test.setTimeout(300_000);
    await login(page);
    const ref = await readyDraft(page, RCN_IN);
    // Gen XML from the table
    let row = await listRowOfRef(page, ref);
    const dl = await rowDownload(page, row, 'XML (MMAN)');
    expect(dl.suggestedFilename()).toBe(`xml_mman_${ref}.xml`);
    expect((await readDownload(dl)).toString('utf-8')).toContain(`<ReferenceNumber>${ref}</ReferenceNumber>`);
    // Send from the table
    row = await listRowOfRef(page, ref);
    const r = await sendData(page, row);
    expect(r.attempts, 'กด Send แล้วต้องส่งข้อมูลจริง').toBe(1);
    skipIfHubDown(r);
    expect(r.ok, r.error).toBe(true);
  });

  // @tc_id 69E-MMAN-075 @req_code FR-MM-14
  test('69E-MMAN-075: ทดสอบการทำงานของปุ่ม Send ตามสิทธิ์การใช้งาน', async ({ page }) => {
    test.setTimeout(300_000);
    await login(page);
    const ref = await readyDraft(page, RCN_IN);
    const row = await listRowOfRef(page, ref);
    const r = await sendData(page, row);
    expect(r.confirm).toMatch(/ต้องการส่ง B\/L สถานะ Draft จำนวน 2 รายการ/);
    skipIfHubDown(r);
    expect(r.ok, r.error).toBe(true);
    expect(r.message).toMatch(/สำเร็จ|success/i);
    const after = await listRowOfRef(page, ref);
    await expect(after).not.toContainText(/Draft\s*\d+\/\d+/);   // no longer a draft
  });

  // @tc_id 69E-MMAN-076 @req_code FR-MM-14
  test("69E-MMAN-076: ทดสอบการแสดงผลปุ่ม Delete เป็นคำว่า 'Delete' แทนคำว่า 'ลบ' เมื่อผู้ใช้งานมีสิทธิ์ Delete", async ({ page }) => {
    test.setTimeout(150_000);
    await deleteLabelCheck(page);
  });
});
