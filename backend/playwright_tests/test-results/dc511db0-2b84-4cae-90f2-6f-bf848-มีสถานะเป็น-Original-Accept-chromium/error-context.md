# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_009_016.spec.ts >> Master Sea Cargo Manifest >> 69E-MMAN-010: ตรวจสอบการป้องกันการดึงข้อมูล RCN ที่มีสถานะเป็น Original Accept
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_009_016.spec.ts:23:3

# Error details

```
Error: expect(locator).toContainText(expected) failed

Locator: locator('.alert-overlay:visible').first()
Expected pattern: /Original Accept|ไม่สามารถ/
Received string:  "RCN นี้ถูกนำไปใช้งานแล้วRCN 23691203100000016 ถูกนำไปใช้งานแล้ว ยืนยันที่จะใช้ต่อหรือไม่?ยกเลิกยืนยัน"
Timeout: 5000ms

Call log:
  - Expect "toContainText" locator('.alert-overlay:visible').first() with timeout 5000ms
  - waiting for locator('.alert-overlay:visible').first()
    14 × locator resolved to <div class="alert-overlay alert-position-center">…</div>
       - unexpected value "RCN นี้ถูกนำไปใช้งานแล้วRCN 23691203100000016 ถูกนำไปใช้งานแล้ว ยืนยันที่จะใช้ต่อหรือไม่?ยกเลิกยืนยัน"

```

```yaml
- img
- text: RCN นี้ถูกนำไปใช้งานแล้ว RCN 23691203100000016 ถูกนำไปใช้งานแล้ว ยืนยันที่จะใช้ต่อหรือไม่?
- button "ยกเลิก"
- button "ยืนยัน"
```

# Test source

```ts
  1   | import { test, expect } from '@playwright/test';
  2   | import { login, td } from './spectra_auth';
  3   | import { openList, rows, rowOf, rowAction, goStep, listUrl, fetchRcn, createDraft, alertBox, blCards, addBL, uniqueBL, saveMgt, batchDeleteBL, findRow, gotoRetry,
  4   | } from './mman_helpers';
  5   | import { markKnownDefect } from './known_defects';
  6   | 
  7   | // a known defect of the system runs as test.fail() (see known_defects.ts)
  8   | test.beforeEach(async ({}, info) => markKnownDefect(info));
  9   | 
  10  | const num = (s: string) => Number(String(s).replace(/[^\d.]/g, ''));
  11  | 
  12  | test.describe('Master Sea Cargo Manifest', () => {
  13  |   // @tc_id 69E-MMAN-009 @req_code FR-MM-02
  14  |   test('69E-MMAN-009: ตรวจสอบการสร้างเลข Draft DF-MMANYYMMDDXXXXXX เมื่อบันทึกข้อมูลขั้นตอนที่ 1', async ({ page }) => {
  15  |     await login(page);
  16  |     const { ref } = await createDraft(page, td('69E-MMAN-009', 'RCN'));
  17  |     const now = new Date(Date.now() + 7 * 3600 * 1000);   // Asia/Bangkok
  18  |     const yymmdd = now.toISOString().slice(2, 10).replace(/-/g, '');
  19  |     expect(ref).toMatch(new RegExp(`^DF-MMAN${yymmdd}\\d{6}$`));
  20  |   });
  21  | 
  22  |   // @tc_id 69E-MMAN-010 @req_code FR-MM-02
  23  |   test('69E-MMAN-010: ตรวจสอบการป้องกันการดึงข้อมูล RCN ที่มีสถานะเป็น Original Accept', async ({ page }) => {
  24  |     await login(page);
  25  |     await gotoRetry(page, listUrl() + '/mgt/add');
  26  |     await page.locator('#mscm-inbound-rcn-no').fill(td('69E-MMAN-010', 'RCN'));
  27  |     await page.getByRole('button', { name: 'ดึงข้อมูล RCN' }).click();
  28  |     // BR-04: a warning, and no vessel data is pulled in
  29  |     await expect(alertBox(page).first()).toBeVisible({ timeout: 20000 });
> 30  |     await expect(alertBox(page).first()).toContainText(/Original Accept|ไม่สามารถ/);
      |                                          ^ Error: expect(locator).toContainText(expected) failed
  31  |     await expect(alertBox(page).getByRole('button', { name: 'ยืนยัน' })).toHaveCount(0);
  32  |     await expect(page.locator('#mscm-inbound-vessel-name')).toHaveValue('');
  33  |   });
  34  | 
  35  |   // @tc_id 69E-MMAN-011 @req_code FR-MM-02
  36  |   test('69E-MMAN-011: ตรวจสอบการแจ้งเตือนเมื่อดึงข้อมูล RCN ที่ไม่ถูกต้อง', async ({ page }) => {
  37  |     await login(page);
  38  |     await gotoRetry(page, listUrl() + '/mgt/add');
  39  |     await page.locator('#mscm-inbound-rcn-no').fill(td('69E-MMAN-011', 'RCN'));
  40  |     await page.getByRole('button', { name: 'ดึงข้อมูล RCN' }).click();
  41  |     await expect(alertBox(page).first()).toContainText('ไม่พบข้อมูล RCN', { timeout: 20000 });
  42  |     for (const id of ['vessel-name', 'voyage-number', 'eta']) await expect(page.locator(`#mscm-inbound-${id}`)).toHaveValue('');
  43  |   });
  44  | 
  45  |   // @tc_id 69E-MMAN-012 @req_code FR-MM-02
  46  |   test('69E-MMAN-012: ตรวจสอบการล้างค่าข้อมูลเมื่อแก้ไขเลข RCN', async ({ page }) => {
  47  |     await login(page);
  48  |     await gotoRetry(page, listUrl() + '/mgt/add');
  49  |     await fetchRcn(page, td('69E-MMAN-012', 'RCN'));
  50  |     await expect(page.locator('#mscm-inbound-vessel-name')).not.toHaveValue('', { timeout: 20000 });
  51  |     await page.locator('#mscm-inbound-rcn-no').fill(td('69E-MMAN-012', 'RCN ใหม่'));
  52  |     for (const id of ['vessel-name', 'callsign', 'voyage-number', 'eta']) await expect(page.locator(`#mscm-inbound-${id}`)).toHaveValue('');
  53  |   });
  54  | 
  55  |   // @tc_id 69E-MMAN-013 @req_code FR-MM-03
  56  |   test('69E-MMAN-013: ตรวจสอบความถูกต้องของการ์ดสรุปยอดรวม', async ({ page }) => {
  57  |     // our own draft with two B/L (the shared manifest of the Test Data was emptied by other testers)
  58  |     await login(page);
  59  |     await createDraft(page, '23691203100000015');
  60  |     await goStep(page, 'รายการ B/L');
  61  |     await addBL(page, { no: uniqueBL('T'), weight: '1200' });
  62  |     await addBL(page, { no: uniqueBL('T'), weight: '345.5' });
  63  |     await saveMgt(page);
  64  |     const cards = await blCards(page);
  65  |     const blRows = rows(page).filter({ visible: true });
  66  |     await expect(blRows.first()).toBeVisible();
  67  |     expect(await blRows.count()).toBe(cards.totalBL);
  68  |     let weight = 0, pkg = 0, meas = 0;
  69  |     for (const t of await blRows.allInnerTexts()) {
  70  |       weight += num((t.match(/([\d,.]+)\s*KGM/) || ['', '0'])[1]);
  71  |       pkg += num((t.match(/([\d,.]+)\s*PK/) || ['', '0'])[1]);
  72  |       meas += num((t.match(/([\d,.]+)\s*MTQ/) || ['', '0'])[1]);
  73  |     }
  74  |     expect(weight).toBeCloseTo(cards.grossWeight, 3);
  75  |     expect(pkg).toBeCloseTo(cards.totalPackage, 3);
  76  |     expect(meas).toBeCloseTo(Number.isNaN(cards.measurement) ? 0 : cards.measurement, 3);   // the card shows "-" when no B/L has a measurement
  77  |   });
  78  | 
  79  |   // @tc_id 69E-MMAN-014 @req_code FR-MM-03
  80  |   test('69E-MMAN-014: ตรวจสอบการสลับโหมดการแสดงผลตาราง', async ({ page }) => {
  81  |     await openList(page);
  82  |     await rowAction(page, await findRow(page, 'HDVJ000000017'), 'View');
  83  |     await goStep(page, 'รายการ B/L');
  84  |     const nBL = (await blCards(page)).totalBL;
  85  |     await page.getByText('เต็ม', { exact: true }).first().click();
  86  |     await expect(page.getByText(new RegExp(`${nBL} B/L · \\d+ ตู้ · กางอยู่ ${nBL}`))).toBeVisible();
  87  |     await expect(page.locator('tr.ant-table-expanded-row').first()).toBeVisible();
  88  |     await page.getByText('กระชับ', { exact: true }).first().click();
  89  |     await expect(page.getByText(new RegExp(`${nBL} B/L · \\d+ ตู้ · กางอยู่ 0`))).toBeVisible();
  90  |   });
  91  | 
  92  |   // @tc_id 69E-MMAN-015 @req_code FR-MM-03
  93  |   test('69E-MMAN-015: ตรวจสอบการคำนวณยอดรวมในการ์ดสรุปเมื่อมีการลบรายการ B/L ออกจากตาราง', async ({ page }) => {
  94  |     test.setTimeout(240_000);
  95  |     await openList(page);
  96  |     await createDraft(page, td('69E-MMAN-009', 'RCN'));
  97  |     await goStep(page, 'รายการ B/L');
  98  |     const a = uniqueBL('A'), b = uniqueBL('B');
  99  |     await addBL(page, { no: a, weight: '1000' });
  100 |     await addBL(page, { no: b, weight: '250' });
  101 |     // the cards count saved B/L only: save, then compare cards with the table
  102 |     await saveMgt(page);
  103 |     const before = await blCards(page);
  104 |     expect(await rows(page).count()).toBe(before.totalBL);
  105 |     expect(before.totalBL).toBe(2);
  106 |     // delete one B/L with Batch Delete
  107 |     await batchDeleteBL(page, [b]);
  108 |     await expect(rowOf(page, b)).toHaveCount(0, { timeout: 20000 });
  109 |     await saveMgt(page);
  110 |     const after = await blCards(page);
  111 |     expect(after.totalBL).toBe(before.totalBL - 1);
  112 |     expect(after.grossWeight).toBeCloseTo(before.grossWeight - 250, 3);
  113 |     expect(await rows(page).count()).toBe(after.totalBL);
  114 |   });
  115 | 
  116 |   // @tc_id 69E-MMAN-016 @req_code FR-MM-03
  117 |   test('69E-MMAN-016: ตรวจสอบการแสดงผล Port of Discharge เมื่อข้อมูลจาก VSED เป็นค่าว่าง', async ({ page }) => {
  118 |     await openList(page);
  119 |     const noPort = rows(page).filter({ hasText: /\t-\t|POD\s*-/ });
  120 |     test.skip(await noPort.count() === 0, 'ไม่มีข้อมูล VSED ที่ Port ว่างในระบบทดสอบ — ต้องให้ทีม VSED สร้างเรือที่ไม่ส่ง Port มาก่อน');
  121 |     await rowAction(page, noPort.first(), 'View');
  122 |     await goStep(page, 'รายการ B/L');
  123 |     await expect(page.getByText(/Port of Discharge\s*-/).first()).toBeVisible();
  124 |   });
  125 | });
  126 | 
```