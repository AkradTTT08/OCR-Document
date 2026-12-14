import { test, expect, Page } from '@playwright/test';
import { login, td } from './spectra_auth';
import {
  openList, rowOf, rows, rowAction, goStep, createDraft, fetchRcn, listUrl, importFile, batchDeleteBL,
  findRow, modal, btn, batchDialog, batchField, gotoRetry, RCN_OUT, blNoOf, blNos,
} from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

const RCN_IN = '23691203100000015';
const file = (name: string) => `${__dirname}/test-files/${name}`;

/** Our own inbound / outbound draft on the รายการ B/L step. */
async function draftOnBL(page: Page, dir: 'inbound' | 'outbound' = 'inbound') {
  await login(page);
  const d = await createDraft(page, dir === 'inbound' ? RCN_IN : RCN_OUT, dir);
  await goStep(page, 'รายการ B/L');
  return d;
}

test.describe('Master Sea Cargo Manifest', () => {
  // @tc_id 69E-MMAN-033 @req_code FR-MM-06
  test('69E-MMAN-033: ทดสอบการตรวจสอบเงื่อนไขกรอบเวลา 48 ชม. ในหน้าสรุป', async ({ page }) => {
    test.setTimeout(150_000);
    // 1) the summary of a manifest whose ETA ended long ago shows the 48-hour check as failed
    await openList(page, 'inbound');
    await rowAction(page, await findRow(page, td('69E-MMAN-033', 'RCN'), td('69E-MMAN-033', 'Voyage')), 'View');
    await goStep(page, 'สรุป / ตัดบัญชี');
    const card = page.locator('[class*=checkCard]').filter({ has: page.locator('strong', { hasText: /48 ชม\./ }) });
    await expect(card).toHaveClass(/failure/);
    // 2) and a new MMAN on a VSED past its 48 hours cannot be saved for sending
    await gotoRetry(page, listUrl('outbound') + '/mgt/add');
    await fetchRcn(page, td('69E-MMAN-033', 'RCN ขาออก'), 'outbound');
    await expect(page.getByText(/เกินกำหนด 48 ชั่วโมง/).first()).toBeVisible({ timeout: 15000 });
    // the page is covered by the warning: บันทึก cannot be pressed, the record stays unsaved
    await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click({ timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(2000);
    await expect(page).toHaveURL(/\/mgt\/add/);
  });

  // @tc_id 69E-MMAN-034 @req_code FR-MM-07
  test('69E-MMAN-034: ทดสอบการนำเข้าข้อมูล B/L ขาเข้าด้วย Template ที่ถูกต้อง', async ({ page }) => {
    await draftOnBL(page);
    const r = await importFile(page, file(td('69E-MMAN-034', 'File')));
    expect(r.resultText).toContain('นำเข้า 2 B/L');
    expect(r.resultText).toContain('รอแก้ไข 0 B/L');
    await expect(rows(page)).toHaveCount(2);
    for (const row of await rows(page).all()) {
      await expect(row).toContainText('สมบูรณ์');
      await expect(row).not.toContainText('ไม่สมบูรณ์');
    }
  });

  // @tc_id 69E-MMAN-035 @req_code FR-MM-07
  test('69E-MMAN-035: ทดสอบการตรวจสอบเลขตู้ซ้ำภายใน B/L เดียวกันตามกฎ BR-06', async ({ page }) => {
    await draftOnBL(page);
    const r = await importFile(page, file(td('69E-MMAN-035', 'File')));
    expect(r.checkText).toMatch(/ตู้ซ้ำ(ภายใน|ใน)\s*(ใบ|B\/L)\s*เดียวกัน/);
    expect(r.resultText, 'ไฟล์ที่มีตู้ซ้ำต้องไม่ถูกนำเข้า').toBe('');
    await expect(rows(page)).toHaveCount(0);
  });

  // @tc_id 69E-MMAN-036 @req_code FR-MM-07
  test('69E-MMAN-036: ทดสอบการนำเข้าข้อมูล B/L ขาออกด้วย Template ที่ถูกต้อง', async ({ page }) => {
    await draftOnBL(page, 'outbound');
    const r = await importFile(page, file(td('69E-MMAN-036', 'File')));
    expect(r.resultText).toContain('นำเข้า 2 B/L');
    expect(r.resultText).toContain('รอแก้ไข 0 B/L');
    await expect(rows(page)).toHaveCount(2);
    for (const row of await rows(page).all()) {
      await expect(row).toContainText('สมบูรณ์');
      await expect(row).not.toContainText('ไม่สมบูรณ์');
    }
  });

  // @tc_id 69E-MMAN-037 @req_code FR-MM-07
  test('69E-MMAN-037: ทดสอบการแก้ไขรายการที่ไม่สมบูรณ์หลังจาก Import', async ({ page }) => {
    await draftOnBL(page);
    await importFile(page, file(td('69E-MMAN-037', 'File')), { flagBad: true });
    const row = rowOf(page, await blNoOf(rows(page).first()));
    await expect(row).toContainText('ไม่สมบูรณ์');
    await rowAction(page, row, 'แก้ไข B/L');
    await expect(modal(page)).toBeVisible();
    await modal(page).locator('#mscm-bl-shipper-name').fill(td('69E-MMAN-037', 'Shipper Name'));
    await modal(page).getByRole('button', { name: /บันทึก B\/L/ }).click();
    await expect(modal(page)).toBeHidden({ timeout: 15000 });
    await expect(row).toContainText('สมบูรณ์');
    await expect(row).not.toContainText('ไม่สมบูรณ์');
  });

  // @tc_id 69E-MMAN-038 @req_code FR-MM-07
  test('69E-MMAN-038: ทดสอบการลบรายการที่ไม่สมบูรณ์หลังจาก Import', async ({ page }) => {
    await draftOnBL(page);
    await importFile(page, file(td('69E-MMAN-038', 'File')), { flagBad: true });
    const bad = await blNoOf(rows(page).first());
    await expect(rowOf(page, bad)).toContainText('ไม่สมบูรณ์');
    await batchDeleteBL(page, [bad]);
    await expect(rowOf(page, bad)).toHaveCount(0);
  });

  // @tc_id 69E-MMAN-039 @req_code FR-MM-08
  test('69E-MMAN-039: ทดสอบการ Batch Update รายการที่มีสถานะผสมกัน', async ({ page }) => {
    // a Partial Accept MMAN (5 of 10 B/L accepted); nothing is saved: the page is left without บันทึก
    await openList(page, 'inbound');
    await rowAction(page, await findRow(page, td('69E-MMAN-039', 'RCN'), td('69E-MMAN-039', 'Voyage')), 'Edit');
    await goStep(page, 'รายการ B/L');
    const kgm = async (r: any) => ((await r.innerText()).match(/[\d,]+\.\d{3} KGM/) || [''])[0];
    const accepted = rows(page).filter({ has: page.getByRole('button', { name: /^Accept$/ }) }).first();
    const draft = rows(page).filter({ has: page.getByRole('button', { name: /^Draft$/ }) }).first();
    await expect(accepted).toBeVisible();
    await expect(draft).toBeVisible();
    const before = await kgm(accepted);
    const weight = td('69E-MMAN-039', 'Weight');
    await btn(page, 'Batch update').first().click();
    await expect(batchDialog(page)).toBeVisible();
    await batchField(page, 'Total Gross Weight', weight);
    await btn(batchDialog(page), 'Set Data').click();
    await expect(batchDialog(page)).toBeHidden({ timeout: 10000 });
    // Draft B/L take the new value, accepted B/L keep theirs
    await expect(draft).toContainText(`${Number(weight).toLocaleString('en-US')}.000 KGM`);
    expect(await kgm(accepted), 'B/L ที่ Accept แล้วต้องไม่ถูกแก้').toBe(before);
    // and the user is told why some B/L were left out
    await expect(page.locator('.ant-message, .ant-notification, .alert-overlay:visible').filter({ hasText: /Accept|ไม่สามารถแก้ไข/ }).first(),
      'ต้องแจ้งเตือนว่าแก้ไขรายการที่สถานะ Accept ไม่ได้').toBeVisible({ timeout: 5000 });
  });

  // @tc_id 69E-MMAN-040 @req_code FR-MM-08
  test('69E-MMAN-040: ทดสอบการ Batch Update ข้อมูล B/L ในขั้นตอนที่ 2 และ 3', async ({ page }) => {
    await draftOnBL(page, 'outbound');
    await importFile(page, file('TIFFA-MMAN-Export-Template.xlsx'));
    const pod = td('69E-MMAN-040', 'Port of Discharge');
    await btn(page, 'Batch update').first().click();
    await expect(batchDialog(page)).toContainText('2 รายการ');
    await batchField(page, 'Port of Discharge', pod);
    await btn(batchDialog(page), 'Set Data').click();
    await expect(batchDialog(page)).toBeHidden({ timeout: 10000 });
    for (const no of await blNos(page)) {
      await rowAction(page, rowOf(page, no), 'แก้ไข B/L');
      const m = modal(page);
      await expect(m.locator('.ant-select').filter({ has: page.locator('#mscm-bl-dischargePort') })).toContainText(pod);
      await btn(m, 'ยกเลิก').last().click();
      await expect(modal(page)).toBeHidden({ timeout: 10000 });
    }
  });
});
