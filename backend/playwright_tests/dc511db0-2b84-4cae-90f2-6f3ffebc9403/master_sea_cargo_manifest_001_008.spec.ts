import { test, expect } from '@playwright/test';
import { login, td } from './spectra_auth';
import { openList, rows, rowOf, filterStatus, statusCount, rowMenuItems, closeMenu, goStep, rowAction, listUrl, fetchRcn, settle, gotoRetry,
} from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

test.describe('Master Sea Cargo Manifest', () => {
  // @tc_id 69E-MMAN-001 @req_code FR-MM-01
  test('69E-MMAN-001: ตรวจสอบการแสดงผลตารางและปุ่มจัดการตามสถานะเอกสาร', async ({ page }) => {
    await openList(page);
    for (const h of ['VESSEL INFORMATION', 'REFERENCE', 'CARGO SUMMARY', 'RESPONSE', 'Action']) {
      await expect(page.getByRole('columnheader', { name: h, exact: true }).first()).toBeVisible();
    }
    // Draft: View, Edit, ส่งข้อมูล, Cargo Manifest, XML — a Draft that has B/L to send
    await filterStatus(page, 'Draft');
    const draftWithBL = rows(page).filter({ hasText: /Draft\s*\d+\/[1-9]\d*/ }).first();
    await expect(draftWithBL).toBeVisible();
    const draftMenu = await rowMenuItems(page, draftWithBL);
    for (const item of ['View', 'Edit', 'ส่งข้อมูล', 'Cargo Manifest', 'XML (MMAN)']) expect(draftMenu).toContain(item);
    await closeMenu(page);
    // Sent: View, Cargo Manifest, XML only
    const sent = await statusCount(page, 'Sent');
    test.skip(sent === 0, 'ข้อมูลทดสอบไม่มีรายการสถานะ Sent (Sent: 0) — ตรวจส่วน Draft ผ่านแล้ว ส่วน Sent ยังตรวจไม่ได้');
    await filterStatus(page, 'Sent');
    const sentMenu = await rowMenuItems(page, rows(page).first());
    for (const item of ['View', 'Cargo Manifest', 'XML (MMAN)']) expect(sentMenu).toContain(item);
    expect(sentMenu).not.toContain('Edit');
  });

  // @tc_id 69E-MMAN-002 @req_code FR-MM-01
  test('69E-MMAN-002: ตรวจสอบการจำกัดสิทธิ์แก้ไขเมื่อสถานะเป็น Original Accept', async ({ page }) => {
    await openList(page);
    const n = await filterStatus(page, 'Accept');
    expect(n, 'ต้องมีรายการสถานะ Accept ในระบบทดสอบ').toBeGreaterThan(0);
    const row = rows(page).first();
    await row.locator('td').last().locator('button, [role=button], svg, span').first().click();
    const edit = page.locator('.ant-dropdown:not(.ant-dropdown-hidden) .ant-dropdown-menu-item').filter({ hasText: /^\s*Edit\s*$/ });
    // BR-03: an accepted manifest must not be editable — Edit hidden or disabled
    const visible = await edit.count();
    if (visible) await expect(edit.first()).toHaveClass(/ant-dropdown-menu-item-disabled/);
  });

  // @tc_id 69E-MMAN-003 @req_code FR-MM-01
  test('69E-MMAN-003: ตรวจสอบการแสดงผลตารางข้อมูลแบบ Lazy Load และคอลัมน์ตามทิศทางขาเข้า/ขาออก', async ({ page }) => {
    const common = ['Vessel Name / Voyage No. / RCN No.', 'Reference No.', 'B/L', 'Cont.', 'Gross Weight', 'TCD', 'MD', 'Port', 'Created By'];
    await openList(page, 'inbound');
    for (const h of [...common, 'ETA/ATA', 'POD']) await expect(page.getByRole('columnheader', { name: h, exact: true }).first()).toBeVisible();
    // every record of the list is reachable by scrolling (lazy load): rows == sum of the status chips
    let total = 0;
    for (const s of ['Draft', 'Error', 'Sent', 'Accept', 'Partial Accept', 'Cancel']) total += await statusCount(page, s);
    for (let i = 0, stuck = 0; i < Math.ceil(total / 10) + 10 && stuck < 4 && (await rows(page).count()) < total; i++) {
      const before = await rows(page).count();
      await rows(page).last().scrollIntoViewIfNeeded();
      await page.mouse.wheel(0, 4000);
      await page.locator('.ant-table-body').evaluateAll(es => es.forEach(e => e.scrollTo(0, e.scrollHeight))).catch(() => {});
      await settle(page, 1200);
      stuck = (await rows(page).count()) === before ? stuck + 1 : 0;
    }
    const pager = page.locator('.ant-pagination-options, .ant-pagination-total-text').first();
    const paged = (await pager.count()) ? (await page.locator('.ant-pagination').first().innerText()).replace(/\s+/g, ' ') : '';
    expect(await rows(page).count(), `เลื่อนหน้าจอแล้วต้องโหลดข้อมูลเพิ่มจนครบ ${total} รายการ` +
      (paged ? ` — ตารางใช้การแบ่งหน้าแทน ("${paged}")` : '')).toBe(total);
    await gotoRetry(page, listUrl('outbound'));
    await expect(rows(page).first()).toBeVisible({ timeout: 30000 });
    for (const h of [...common, 'ETD/ATD', 'POL']) await expect(page.getByRole('columnheader', { name: h, exact: true }).first()).toBeVisible();
  });

  // @tc_id 69E-MMAN-004 @req_code FR-MM-01
  test('69E-MMAN-004: ตรวจสอบการแสดงผลการ์ดสรุป 3 ใบ และตัวนับถอยหลัง 48 ชม. ตามกฎ BR-10', async ({ page }) => {
    await openList(page);
    for (const s of ['Draft', 'Error', 'Sent', 'Accept', 'Partial Accept', 'Cancel']) {
      await expect(page.getByRole('button', { name: new RegExp(`^${s}: \\d+$`) })).toBeVisible();
    }
    // a record whose ETA has not come yet shows the 48-hour window state on its summary
    const row = rows(page).filter({ hasText: /ETA\s*\d{2}\/12\/2026/ }).first();
    await rowAction(page, row, 'View');
    await goStep(page, 'สรุป / ตัดบัญชี');
    await expect(page.getByText('อยู่ในกรอบแก้ไข 48 ชม. หลัง ETA')).toBeVisible();
    await expect(page.getByText(/กรอบ 48 ชม\.|เหลือ \d+ ชม\./).first()).toBeVisible();
  });

  // @tc_id 69E-MMAN-005 @req_code FR-MM-01
  test('69E-MMAN-005: ตรวจสอบการแสดงผลปุ่มจัดการสำหรับสถานะ Error', async ({ page }) => {
    await openList(page);
    expect(await filterStatus(page, td('69E-MMAN-005', 'สถานะ'))).toBeGreaterThan(0);
    const items = await rowMenuItems(page, rows(page).first());
    for (const item of ['View', 'Edit', 'Cargo Manifest', 'XML (MMAN)']) expect(items).toContain(item);
    for (const item of ['ส่งข้อมูล', 'ส่ง Cancel', 'Delete', 'ลบ']) expect(items).not.toContain(item);
  });

  // @tc_id 69E-MMAN-006 @req_code FR-MM-01
  test('69E-MMAN-006: ตรวจสอบการจำกัดปุ่มจัดการสำหรับสถานะ Sent', async ({ page }) => {
    await openList(page);
    test.skip(await statusCount(page, 'Sent') === 0, 'ข้อมูลทดสอบไม่มีรายการสถานะ Sent (Sent: 0) — สถานะ Sent อยู่แค่ช่วงสั้นๆ ระหว่างรอกรมศุลฯ ตอบกลับ');
    await filterStatus(page, 'Sent');
    const items = await rowMenuItems(page, rows(page).first());
    for (const item of ['View', 'Cargo Manifest', 'XML (MMAN)']) expect(items).toContain(item);
    expect(items).not.toContain('Edit');
  });

  // @tc_id 69E-MMAN-007 @req_code FR-MM-02
  test('69E-MMAN-007: ตรวจสอบการดึงข้อมูล RCN และการล็อกช่องข้อมูล', async ({ page }) => {
    await login(page);
    await gotoRetry(page, listUrl() + '/mgt/add');
    await fetchRcn(page, td('69E-MMAN-007', 'RCN'));
    for (const id of ['vessel-name', 'callsign', 'voyage-number', 'eta']) {
      const f = page.locator(`#mscm-inbound-${id}`);
      await expect(f).not.toHaveValue('', { timeout: 20000 });
      await expect(f).not.toBeEditable();
    }
  });

  // @tc_id 69E-MMAN-008 @req_code FR-MM-02
  test('69E-MMAN-008: ตรวจสอบการตัดช่องข้อมูลตามทิศทางขาเข้า/ขาออก', async ({ page }) => {
    await login(page);
    await gotoRetry(page, listUrl('inbound') + '/mgt/add');
    await expect(page.getByText('Receive Control No. (RCN)').first()).toBeVisible({ timeout: 30000 });
    await expect(page.locator('label', { hasText: /^Shed No\.?$/ })).toHaveCount(0);
    await gotoRetry(page, listUrl('outbound') + '/mgt/add');
    await expect(page.getByText('Receive Control No. (RCN)').first()).toBeVisible({ timeout: 30000 });
    await expect(page.locator('label', { hasText: /^Cargo Movement$/ })).toHaveCount(0);
  });
});
