import { test, expect } from '@playwright/test';
import { login, td } from './spectra_auth';
import { openList, rows, rowOf, rowAction, goStep, listUrl, fetchRcn, createDraft, alertBox, blCards, addBL, uniqueBL, saveMgt, batchDeleteBL, findRow, gotoRetry,
} from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

const num = (s: string) => Number(String(s).replace(/[^\d.]/g, ''));

test.describe('Master Sea Cargo Manifest', () => {
  // @tc_id 69E-MMAN-009 @req_code FR-MM-02
  test('69E-MMAN-009: ตรวจสอบการสร้างเลข Draft DF-MMANYYMMDDXXXXXX เมื่อบันทึกข้อมูลขั้นตอนที่ 1', async ({ page }) => {
    await login(page);
    const { ref } = await createDraft(page, td('69E-MMAN-009', 'RCN'));
    const now = new Date(Date.now() + 7 * 3600 * 1000);   // Asia/Bangkok
    const yymmdd = now.toISOString().slice(2, 10).replace(/-/g, '');
    expect(ref).toMatch(new RegExp(`^DF-MMAN${yymmdd}\\d{6}$`));
  });

  // @tc_id 69E-MMAN-010 @req_code FR-MM-02
  test('69E-MMAN-010: ตรวจสอบการป้องกันการดึงข้อมูล RCN ที่มีสถานะเป็น Original Accept', async ({ page }) => {
    await login(page);
    await gotoRetry(page, listUrl() + '/mgt/add');
    await page.locator('#mscm-inbound-rcn-no').fill(td('69E-MMAN-010', 'RCN'));
    await page.getByRole('button', { name: 'ดึงข้อมูล RCN' }).click();
    // BR-04: a warning, and no vessel data is pulled in
    await expect(alertBox(page).first()).toBeVisible({ timeout: 20000 });
    await expect(alertBox(page).first()).toContainText(/Original Accept|ไม่สามารถ/);
    await expect(alertBox(page).getByRole('button', { name: 'ยืนยัน' })).toHaveCount(0);
    await expect(page.locator('#mscm-inbound-vessel-name')).toHaveValue('');
  });

  // @tc_id 69E-MMAN-011 @req_code FR-MM-02
  test('69E-MMAN-011: ตรวจสอบการแจ้งเตือนเมื่อดึงข้อมูล RCN ที่ไม่ถูกต้อง', async ({ page }) => {
    await login(page);
    await gotoRetry(page, listUrl() + '/mgt/add');
    await page.locator('#mscm-inbound-rcn-no').fill(td('69E-MMAN-011', 'RCN'));
    await page.getByRole('button', { name: 'ดึงข้อมูล RCN' }).click();
    await expect(alertBox(page).first()).toContainText('ไม่พบข้อมูล RCN', { timeout: 20000 });
    for (const id of ['vessel-name', 'voyage-number', 'eta']) await expect(page.locator(`#mscm-inbound-${id}`)).toHaveValue('');
  });

  // @tc_id 69E-MMAN-012 @req_code FR-MM-02
  test('69E-MMAN-012: ตรวจสอบการล้างค่าข้อมูลเมื่อแก้ไขเลข RCN', async ({ page }) => {
    await login(page);
    await gotoRetry(page, listUrl() + '/mgt/add');
    await fetchRcn(page, td('69E-MMAN-012', 'RCN'));
    await expect(page.locator('#mscm-inbound-vessel-name')).not.toHaveValue('', { timeout: 20000 });
    await page.locator('#mscm-inbound-rcn-no').fill(td('69E-MMAN-012', 'RCN ใหม่'));
    for (const id of ['vessel-name', 'callsign', 'voyage-number', 'eta']) await expect(page.locator(`#mscm-inbound-${id}`)).toHaveValue('');
  });

  // @tc_id 69E-MMAN-013 @req_code FR-MM-03
  test('69E-MMAN-013: ตรวจสอบความถูกต้องของการ์ดสรุปยอดรวม', async ({ page }) => {
    // our own draft with two B/L (the shared manifest of the Test Data was emptied by other testers)
    await login(page);
    await createDraft(page, '23691203100000015');
    await goStep(page, 'รายการ B/L');
    await addBL(page, { no: uniqueBL('T'), weight: '1200' });
    await addBL(page, { no: uniqueBL('T'), weight: '345.5' });
    await saveMgt(page);
    const cards = await blCards(page);
    const blRows = rows(page).filter({ visible: true });
    await expect(blRows.first()).toBeVisible();
    expect(await blRows.count()).toBe(cards.totalBL);
    let weight = 0, pkg = 0, meas = 0;
    for (const t of await blRows.allInnerTexts()) {
      weight += num((t.match(/([\d,.]+)\s*KGM/) || ['', '0'])[1]);
      pkg += num((t.match(/([\d,.]+)\s*PK/) || ['', '0'])[1]);
      meas += num((t.match(/([\d,.]+)\s*MTQ/) || ['', '0'])[1]);
    }
    expect(weight).toBeCloseTo(cards.grossWeight, 3);
    expect(pkg).toBeCloseTo(cards.totalPackage, 3);
    expect(meas).toBeCloseTo(Number.isNaN(cards.measurement) ? 0 : cards.measurement, 3);   // the card shows "-" when no B/L has a measurement
  });

  // @tc_id 69E-MMAN-014 @req_code FR-MM-03
  test('69E-MMAN-014: ตรวจสอบการสลับโหมดการแสดงผลตาราง', async ({ page }) => {
    await openList(page);
    await rowAction(page, await findRow(page, 'HDVJ000000017'), 'View');
    await goStep(page, 'รายการ B/L');
    const nBL = (await blCards(page)).totalBL;
    await page.getByText('เต็ม', { exact: true }).first().click();
    await expect(page.getByText(new RegExp(`${nBL} B/L · \\d+ ตู้ · กางอยู่ ${nBL}`))).toBeVisible();
    await expect(page.locator('tr.ant-table-expanded-row').first()).toBeVisible();
    await page.getByText('กระชับ', { exact: true }).first().click();
    await expect(page.getByText(new RegExp(`${nBL} B/L · \\d+ ตู้ · กางอยู่ 0`))).toBeVisible();
  });

  // @tc_id 69E-MMAN-015 @req_code FR-MM-03
  test('69E-MMAN-015: ตรวจสอบการคำนวณยอดรวมในการ์ดสรุปเมื่อมีการลบรายการ B/L ออกจากตาราง', async ({ page }) => {
    test.setTimeout(240_000);
    await openList(page);
    await createDraft(page, td('69E-MMAN-009', 'RCN'));
    await goStep(page, 'รายการ B/L');
    const a = uniqueBL('A'), b = uniqueBL('B');
    await addBL(page, { no: a, weight: '1000' });
    await addBL(page, { no: b, weight: '250' });
    // the cards count saved B/L only: save, then compare cards with the table
    await saveMgt(page);
    const before = await blCards(page);
    expect(await rows(page).count()).toBe(before.totalBL);
    expect(before.totalBL).toBe(2);
    // delete one B/L with Batch Delete
    await batchDeleteBL(page, [b]);
    await expect(rowOf(page, b)).toHaveCount(0, { timeout: 20000 });
    await saveMgt(page);
    const after = await blCards(page);
    expect(after.totalBL).toBe(before.totalBL - 1);
    expect(after.grossWeight).toBeCloseTo(before.grossWeight - 250, 3);
    expect(await rows(page).count()).toBe(after.totalBL);
  });

  // @tc_id 69E-MMAN-016 @req_code FR-MM-03
  test('69E-MMAN-016: ตรวจสอบการแสดงผล Port of Discharge เมื่อข้อมูลจาก VSED เป็นค่าว่าง', async ({ page }) => {
    await openList(page);
    const noPort = rows(page).filter({ hasText: /\t-\t|POD\s*-/ });
    test.skip(await noPort.count() === 0, 'ไม่มีข้อมูล VSED ที่ Port ว่างในระบบทดสอบ — ต้องให้ทีม VSED สร้างเรือที่ไม่ส่ง Port มาก่อน');
    await rowAction(page, noPort.first(), 'View');
    await goStep(page, 'รายการ B/L');
    await expect(page.getByText(/Port of Discharge\s*-/).first()).toBeVisible();
  });
});
