import { test, expect } from '@playwright/test';
import {
  settle, openClis, clickChip, rows, rowMenuItems, closeMenu, readyClis, createClisDraft, download, xlsxText, messages,
} from './clis_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Container List (CLIS) — resend after Error (FR-CL-11) and reports (FR-CL-12)

test.describe('Container List — ส่งซ้ำและรายงาน', () => {
  test.beforeEach(() => test.setTimeout(180_000));

  // @tc_id 69E-CLIS-060 @req_code FR-CL-11
  test('69E-CLIS-060: ทดสอบการส่งข้อมูลซ้ำ (Resend) ในกรณีที่สถานะก่อนหน้าเป็น Error', async ({ page }) => {
    await openClis(page);
    const n = await clickChip(page, 'Error');
    test.skip(!n, 'BLOCKED: ไม่มีเอกสารสถานะ Error');
    const items = await rowMenuItems(page, rows(page).first());
    await closeMenu(page);
    test.info().annotations.push({ type: 'evidence', description: `เมนูของเอกสาร Error: ${items.join(', ')}` });
    expect(items, 'เอกสาร Error ต้องส่งข้อมูลใหม่ได้ (มีคำสั่ง ส่งข้อมูล)').toContain('ส่งข้อมูล');
  });

  // @tc_id 69E-CLIS-062 @req_code FR-CL-12
  test('69E-CLIS-062: ทดสอบการออกรายงาน Excel จากหน้าตารางและหน้า MGT', async ({ page }) => {
    const { ref, nos } = await readyClis(page, 2);
    const f = await download(page, () => page.getByRole('button', { name: /Export Excel$/ }).first().click());
    const text = xlsxText(f.body);
    test.info().annotations.push({ type: 'evidence', description: `${f.name} (${f.body.length} bytes): ${text.slice(0, 300)}` });
    expect(f.name).toMatch(/^CLIS-Container-List-inbound-.*\.xlsx$/);
    for (const no of nos) expect(text, `รายงานต้องมีตู้ ${no}`).toContain(no);
    // the list page: Excel report of the table
    await openClis(page);
    const listExcel = page.getByRole('button', { name: /Excel|รายงาน/ });
    test.info().annotations.push({ type: 'evidence', description: `หน้าตารางมีปุ่มรายงาน Excel ${await listExcel.count()} ปุ่ม (เอกสาร ${ref})` });
    expect(await listExcel.count(), 'หน้าตาราง Container List ต้องมีปุ่มออกรายงาน Excel').toBeGreaterThan(0);
  });

  // @tc_id 69E-CLIS-063 @req_code FR-CL-12
  test('69E-CLIS-063: ทดสอบการออกรายงานเมื่อไม่มีข้อมูล (Negative Case)', async ({ page }) => {
    await createClisDraft(page);                                   // no containers
    const pdf = page.locator('button').filter({ has: page.locator('.anticon-file-pdf, [aria-label*=pdf i]') })
      .or(page.getByRole('button', { name: /PDF|พิมพ์/ }));
    expect(await pdf.count(), 'ต้องมีปุ่มรายงาน PDF').toBeGreaterThan(0);
    const dl = page.waitForEvent('download', { timeout: 15000 }).catch(() => null);
    const popup = page.waitForEvent('popup', { timeout: 15000 }).catch(() => null);
    await pdf.first().click();
    await settle(page, 2000);
    const msg = (await messages(page).allInnerTexts()).join(' | ').replace(/\s+/g, ' ');
    const [d, p] = await Promise.all([dl, popup]);
    test.info().annotations.push({ type: 'evidence', description: `ใบที่ไม่มีตู้: ${d ? `ดาวน์โหลด ${d.suggestedFilename()}` : p ? 'เปิดหน้ารายงาน' : 'ไม่มีไฟล์'} · ข้อความ: ${msg || '-'}` });
    expect(msg, "ต้องแจ้ง 'ไม่พบข้อมูลสำหรับออกรายงาน'").toMatch(/ไม่พบข้อมูล/);
  });
});
