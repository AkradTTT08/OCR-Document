# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_041_048.spec.ts >> Master Sea Cargo Manifest >> 69E-MMAN-043: ทดสอบ Negative Case: การ Batch Update โดยไม่เลือกรายการ
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_041_048.spec.ts:99:3

# Error details

```
Error: expect(locator).toBeVisible() failed

Locator: locator('.ant-message, .ant-notification, .alert-overlay:visible').filter({ hasText: /กรุณาเลือก|อย่างน้อย 1/ }).first()
Expected: visible
Timeout: 8000ms
Error: element(s) not found

Call log:
  - Expect "toBeVisible" locator('.ant-message, .ant-notification, .alert-overlay:visible').filter({ hasText: /กรุณาเลือก|อย่างน้อย 1/ }).first() with timeout 8000ms
  - waiting for locator('.ant-message, .ant-notification, .alert-overlay:visible').filter({ hasText: /กรุณาเลือก|อย่างน้อย 1/ }).first()

```

```yaml
- alert
- complementary:
  - img "logo"
  - text: EzySuite
  - button "menu-fold":
    - img "menu-fold"
  - text: MENU
  - menu:
    - menuitem "home Home":
      - img "home"
      - text: Home
    - menuitem "System Control System Control":
      - img "System Control"
      - text: System Control
    - menuitem "CIS CIS":
      - img "CIS"
      - text: CIS
    - menuitem "Master Reference File Master Reference File":
      - img "Master Reference File"
      - text: Master Reference File
    - menuitem "Declaration Declaration":
      - img "Declaration"
      - text: Declaration
    - menuitem "Smart Tools Smart Tools":
      - img "Smart Tools"
      - text: Smart Tools
    - menuitem "Open API Open API":
      - img "Open API"
      - text: Open API
    - menuitem "Manifest Manifest" [expanded]:
      - img "Manifest"
      - text: Manifest
    - menu:
      - menuitem "• Air Manifest"
      - menuitem "• Sea Manifest" [expanded]
      - menu:
        - menuitem "o Inbound (VSED)" [expanded]
        - menu:
          - menuitem "▪ Vessel Schedule (Inbound)"
          - menuitem "▪ Ship Agent Operator (Inbound)"
          - menuitem "▪ Container List (Inbound)"
          - menuitem "▪ Master Sea Cargo Manifest (Inbound)"
        - menuitem "o Outbound (VSED)"
        - menuitem "o Sending Port"
      - menuitem "• Car Manifest"
  - text: Copyright © 2025 EzySuite by TIFFA EDI Services Co., Ltd. All rights reserved. Version (Click)
- banner:
  - combobox
  - text: HECE - Customs Broker - AT
  - strong: Akrad TF
  - img "logo"
- main:
  - navigation "breadcrumb": Master Sea Cargo Manifest (Inbound) / Edit Master Sea Cargo Manifest (Inbound)
  - button "ย้อนกลับ":
    - img "arrow-left"
  - heading "Edit Master Sea Cargo Manifest (Inbound)" [level=1]
  - button "Cargo Manifest"
  - button "Refresh":
    - img "reload"
    - text: Refresh
  - button "XML":
    - img "file-text"
    - text: XML
  - button "ยกเลิก"
  - button "บันทึก"
  - button "ส่งข้อมูล" [disabled]
  - img
  - text: รายการ Bill of Lading รูปแบบเดียวกับแบบฟอร์ม Cargo Manifest
  - button "close-circle ส่ง Cancel":
    - img "close-circle"
    - text: ส่ง Cancel
  - button "Cancel List"
  - button "download Import Excel / CSV / EDI / XML":
    - img "download"
    - text: Import Excel / CSV / EDI / XML
  - button "reload Batch update":
    - img "reload"
    - text: Batch update
  - button "delete Batch Delete":
    - img "delete"
    - text: Batch Delete
  - button "printer พิมพ์ Cargo Manifest":
    - img "printer"
    - text: พิมพ์ Cargo Manifest
  - button "plus เพิ่ม B/L":
    - img "plus"
    - text: เพิ่ม B/L
  - text: STATUS RTC Draft 0 Sent 0 Accept 0 Error 0 Partial Accept 0 Cancel 0 Total B/L 0 Total Container 0 ตู้ Total Package - Gross Weight - Measurement - ความละเอียด กระชับ เต็ม 0 B/L · 0 ตู้ · กางอยู่ 0 Ship Agent 0105542003108 Vessel Name / Callsign KUO JANE · KUO JANE Voyage KJ005M ETA/ATA ETA 2026-12-17 17:00 Port of Discharge THLCH
  - table:
    - rowgroup:
      - row "B/L No. ผลลัพธ์ Shipper / Consignee search Description of Goods search Package Gross Weight Measurement Shed search Movement filter Action":
        - columnheader
        - columnheader:
          - checkbox
        - columnheader "B/L No.":
          - text: B/L No.
          - button "search":
            - img "search"
        - columnheader "ผลลัพธ์"
        - columnheader "Shipper / Consignee search":
          - text: Shipper / Consignee
          - button "search":
            - img "search"
        - columnheader "Description of Goods search":
          - text: Description of Goods
          - button "search":
            - img "search"
        - columnheader "Package"
        - columnheader "Gross Weight"
        - columnheader "Measurement"
        - columnheader "Shed search":
          - text: Shed
          - button "search":
            - img "search"
        - columnheader "Movement filter":
          - text: Movement
          - button "filter":
            - img "filter"
        - columnheader "Action"
  - table:
    - rowgroup:
      - row "No data No data":
        - cell "No data No data":
          - img "No data"
          - text: No data
  - status
  - list:
    - listitem: Total 0 items
    - listitem "Previous Page":
      - button "left" [disabled]:
        - img "left"
    - listitem "1"
    - listitem "Next Page":
      - button "right" [disabled]:
        - img "right"
    - listitem:
      - combobox "Page Size"
      - text: 10 / page
  - group "ลำดับการทำ MMAN":
    - button "ย้อนกลับ":
      - img "arrow-left"
      - text: ย้อนกลับ
    - button "ถัดไป":
      - text: ถัดไป
      - img "arrow-right"
  - complementary:
    - heading "ข้อมูลคงที่" [level=2]
    - text: "Reference No.:"
    - strong: DF-MMAN261215000128
    - text: "Receive Control No. (RCN):"
    - strong: "23691203100000015"
    - heading "ลำดับการทำ MMAN" [level=2]
    - navigation "ลำดับการทำ MMAN":
      - button "ข้อมูล Manifest"
      - button "รายการ B/L"
      - button "ตู้สินค้าใน B/L"
      - button "สรุป / ตัดบัญชี"
    - text: "สถานะปัจจุบัน:"
    - strong: Draft
    - region "สถานะ MMAN":
      - list:
        - listitem: Draft 15-12-2026 09:32 Master Sea Cargo Manifest Created.
    - button "ตรวจสอบความถูกต้อง MMAN"
    - status: "ตรวจสอบล่าสุด: - ผลการตรวจสอบ: -"
- dialog "ปรับข้อมูล B/L หลายใบพร้อมกัน Update Auto B/L · ปรับค่าเดียวกันให้ทุกรายการในช่วงที่เลือก — เฉพาะฟิลด์ที่ติ๊กเท่านั้น":
  - button "Close":
    - img "close"
  - heading "ปรับข้อมูล B/L หลายใบพร้อมกัน" [level=2]
  - text: Update Auto B/L · ปรับค่าเดียวกันให้ทุกรายการในช่วงที่เลือก — เฉพาะฟิลด์ที่ติ๊กเท่านั้น
  - region "ช่วงรายการที่จะปรับ":
    - heading "ช่วงรายการที่จะปรับ 0 รายการ" [level=3]
    - text: From B/L
    - combobox
    - text: เลือกข้อมูล To B/L
    - combobox
    - text: เลือกข้อมูล
    - button "ดูตู้ที่เลือก (0)" [disabled]
  - region "ท่าเรือ / สถานที่":
    - heading "ท่าเรือ / สถานที่" [level=3]
    - checkbox "Port of Loading"
    - text: Port of Loading
    - combobox "Port of Loading" [disabled]
    - text: เลือกข้อมูล
    - checkbox "Port of Discharge"
    - text: Port of Discharge
    - combobox "Port of Discharge" [disabled]
    - text: เลือกข้อมูล
    - checkbox "Place of Delivery"
    - text: Place of Delivery
    - combobox "Place of Delivery" [disabled]
    - text: เลือกข้อมูล
    - checkbox "Shed Number"
    - text: Shed Number
    - combobox "Shed Number" [disabled]
    - text: เลือกข้อมูล
  - region "หีบห่อ / น้ำหนัก":
    - heading "หีบห่อ / น้ำหนัก" [level=3]
    - checkbox "Total Package Amount"
    - text: Total Package Amount
    - textbox "Total Package Amount" [disabled]:
      - /placeholder: กรอกข้อมูล
    - text: 0/8
    - checkbox "Total Package Amount Unit"
    - text: Total Package Amount Unit
    - combobox "Total Package Amount Unit" [disabled]
    - text: เลือกข้อมูล
    - checkbox "Total Gross Weight"
    - text: Total Gross Weight
    - textbox "Total Gross Weight" [disabled]:
      - /placeholder: กรอกข้อมูล
    - text: 0/11
    - checkbox "Total Gross Weight Unit"
    - text: Total Gross Weight Unit
    - combobox "Total Gross Weight Unit" [disabled]
    - text: เลือกข้อมูล
  - region "ประเภทสินค้า / การเคลื่อนย้าย":
    - heading "ประเภทสินค้า / การเคลื่อนย้าย" [level=3]
    - checkbox "Cargo Movement"
    - text: Cargo Movement
    - combobox "Cargo Movement" [disabled]
    - text: เลือกข้อมูล
    - checkbox "Goods Cargo Type"
    - text: Goods Cargo Type
    - combobox "Goods Cargo Type" [disabled]
    - text: เลือกข้อมูล
  - region "สินค้าอันตราย (Dangerous Goods)":
    - heading "สินค้าอันตราย (Dangerous Goods) เปิดใช้งาน" [level=3]:
      - text: สินค้าอันตราย (Dangerous Goods)
      - checkbox "เปิดใช้งาน"
      - text: เปิดใช้งาน
    - checkbox "UNDG Number" [disabled]
    - text: UNDG Number
    - combobox "UNDG Number" [disabled]
    - text: เลือกข้อมูล
    - checkbox "IMO Class" [disabled]
    - text: IMO Class
    - combobox "IMO Class" [disabled]
    - text: เลือกข้อมูล
    - paragraph: ติ๊ก เปิดใช้งาน ก่อน จึงจะปรับฟิลด์ในกลุ่มนี้ได้
  - region "Transshipment Applicant":
    - heading "Transshipment Applicant เปิดใช้งาน" [level=3]:
      - text: Transshipment Applicant
      - checkbox "เปิดใช้งาน"
      - text: เปิดใช้งาน
    - checkbox "Name" [disabled]
    - text: Name
    - textbox "Name" [disabled]:
      - /placeholder: กรอกข้อมูล
    - text: 0/70
    - checkbox "Company Tax Number" [disabled]
    - text: Company Tax Number
    - textbox "Company Tax Number" [disabled]:
      - /placeholder: กรอกข้อมูล
    - text: 0/17
    - checkbox "Company Branch" [disabled]
    - text: Company Branch
    - textbox "Company Branch" [disabled]:
      - /placeholder: กรอกข้อมูล
    - text: 0/6
    - checkbox "ISO Country Code" [disabled]
    - text: ISO Country Code
    - combobox "ISO Country Code" [disabled]
    - text: เลือกข้อมูล
    - checkbox "Street and Number" [disabled]
    - text: Street and Number
    - textbox "Street and Number" [disabled]:
      - /placeholder: กรอกข้อมูล
    - text: 0/70
    - checkbox "District" [disabled]
    - text: District
    - textbox "District" [disabled]:
      - /placeholder: กรอกข้อมูล
    - text: 0/35
    - checkbox "Sub Province" [disabled]
    - text: Sub Province
    - textbox "Sub Province" [disabled]:
      - /placeholder: กรอกข้อมูล
    - text: 0/35
    - checkbox "Province" [disabled]
    - text: Province
    - textbox "Province" [disabled]:
      - /placeholder: กรอกข้อมูล
    - text: 0/35
    - checkbox "Postcode" [disabled]
    - text: Postcode
    - textbox "Postcode" [disabled]:
      - /placeholder: กรอกข้อมูล
    - text: 0/9
    - paragraph: ติ๊ก เปิดใช้งาน ก่อน จึงจะปรับฟิลด์ในกลุ่มนี้ได้
  - button "reload Reset":
    - img "reload"
    - text: Reset
  - button "Select All"
  - button "Deselect All"
  - text: เลือกแล้ว 0 ฟิลด์ · จะปรับ 0 รายการ
  - button "Cancel"
  - button "save Set Data" [disabled]:
    - img "save"
    - text: Set Data
```

# Test source

```ts
  4   |   rowOf, rows, goStep, createDraft, importFile, addBLWith, uniqueBL, saveMgt, isoContainer, modal, btn,
  5   |   batchDialog, batchField, pickOption, RCN_OUT, OUT_BL, openList, findRow, rowAction, settle,
  6   | } from './mman_helpers';
  7   | import { markKnownDefect } from './known_defects';
  8   | 
  9   | // a known defect of the system runs as test.fail() (see known_defects.ts)
  10  | test.beforeEach(async ({}, info) => markKnownDefect(info));
  11  | 
  12  | const RCN_IN = '23691203100000015';
  13  | const file = (name: string) => `${__dirname}/test-files/${name}`;
  14  | 
  15  | async function draftOnBL(page: Page, dir: 'inbound' | 'outbound' = 'inbound') {
  16  |   await login(page);
  17  |   const d = await createDraft(page, dir === 'inbound' ? RCN_IN : RCN_OUT, dir);
  18  |   await goStep(page, 'รายการ B/L');
  19  |   return d;
  20  | }
  21  | 
  22  | 
  23  | const TIMELINE = '**/master-sea-cargo-manifest/get-timeline**';
  24  | const BAD_TEXT = /\b(null|undefined|NaN|Invalid Date|\[object Object\])\b/;
  25  | const errorShown = (page: Page) => page.locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-modal-content:visible')
  26  |   .filter({ hasText: /ผิดพลาด|ไม่สำเร็จ|ไม่ถูกต้อง|error|ไม่พบข้อมูล|No data/i }).first();
  27  | 
  28  | /** Open the status Timeline of the accepted MMAN from the list (TCD column). */
  29  | async function openTimeline(page: Page) {
  30  |   await openList(page, 'inbound');
  31  |   const row = await findRow(page, td('69E-MMAN-045', 'Reference No'), td('69E-MMAN-045', 'Voyage'));
  32  |   await row.getByRole('button', { name: /Accept|Draft|Sent|Error|Cancel/ }).first().click();
  33  |   const dlg = page.locator('.ant-modal-content:visible').last();
  34  |   await expect(dlg).toBeVisible({ timeout: 15000 });
  35  |   await settle(page, 1200);
  36  |   return { row, dlg };
  37  | }
  38  | 
  39  | /** Answer the timeline API with `body` (or a status code) instead of the server. */
  40  | async function fakeTimeline(page: Page, status: number, body: unknown) {
  41  |   await page.route(TIMELINE, route => route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) }));
  42  | }
  43  | const entry = (over: Record<string, unknown>) => ({
  44  |   smt_id: 'x1', smt_doc_type: 'MMAN', smt_send_typ: 'TCD', smt_status_name: 'Accept', smt_message: 'ok',
  45  |   smt_message_data: null, smt_stamp_date: '2026-12-08T10:35:34.943Z', smt_created_date: '2026-12-08T10:35:34.943Z',
  46  |   ms_color: '["#ecf8ef","#12b76a"]', ...over,
  47  | });
  48  | 
  49  | test.describe('Master Sea Cargo Manifest', () => {
  50  |   // @tc_id 69E-MMAN-041 @req_code FR-MM-08
  51  |   test('69E-MMAN-041: ทดสอบการ Batch Update ข้อมูล B/L ขาออกในขั้นตอนที่ 2', async ({ page }) => {
  52  |     await draftOnBL(page, 'outbound');
  53  |     const conts = [isoContainer(), isoContainer()];
  54  |     await addBLWith(page, { no: uniqueBL('S'), weight: '800', ...OUT_BL }, { manual: [conts[0]] });
  55  |     await addBLWith(page, { no: uniqueBL('S'), weight: '900', ...OUT_BL }, { manual: [conts[1]] });
  56  |     await saveMgt(page);
  57  |     await goStep(page, 'ตู้สินค้าใน B/L');
  58  |     await btn(page, 'Batch Update').first().click();
  59  |     const dlg = batchDialog(page);
  60  |     await expect(dlg).toBeVisible();
  61  |     // range: from the first to the last container
  62  |     // the dialog may already offer the whole range (1 … last); otherwise pick From and To
  63  |     if (!(await dlg.innerText()).includes('2 รายการ')) {
  64  |       const sel = dlg.locator('.ant-select');
  65  |       await pickOption(page, sel.nth(0).locator('input'), conts[0]);
  66  |       await pickOption(page, sel.nth(1).locator('input'), conts[1]);
  67  |       // the list may order the two containers the other way: From must come before To
  68  |       if ((await dlg.innerText()).includes('จุดเริ่มต้องอยู่ก่อนจุดจบ')) {
  69  |         await pickOption(page, sel.nth(0).locator('input'), conts[1]);
  70  |         await pickOption(page, sel.nth(1).locator('input'), conts[0]);
  71  |       }
  72  |     }
  73  |     await expect(dlg).toContainText('2 รายการ');
  74  |     for (const c of conts) await expect(dlg).toContainText(c);
  75  |     // the Test Data names the size in trade terms (40HC); the system lists ISO 6346 size-type codes
  76  |     const ISO: Record<string, string> = { '20GP': '22G1', '40GP': '42G1', '40HC': '45G1', '45HC': 'L5G1' };
  77  |     const given = td('69E-MMAN-041', 'Container Size');
  78  |     const size = ISO[given.toUpperCase()] || given;
  79  |     test.info().annotations.push({ type: 'evidence', description: `Container Size ${given} = รหัส ISO ${size}` });
  80  |     await batchField(page, 'Container Size', size);
  81  |     await btn(dlg, 'Set Data').click();
  82  |     await expect(dlg).toBeHidden({ timeout: 10000 });
  83  |     for (const c of conts) await expect(rowOf(page, c)).toContainText(size);
  84  |   });
  85  | 
  86  |   // @tc_id 69E-MMAN-042 @req_code FR-MM-08
  87  |   test('69E-MMAN-042: ทดสอบการ Batch Update ข้อมูล B/L ขาออกในขั้นตอนที่ 3', async ({ page }) => {
  88  |     await draftOnBL(page, 'outbound');
  89  |     await importFile(page, file('TIFFA-MMAN-Export-Template.xlsx'));
  90  |     await btn(page, 'Batch update').first().click();
  91  |     await expect(batchDialog(page)).toContainText('2 รายการ');
  92  |     const name = td('69E-MMAN-042', 'Consignee Name');
  93  |     await batchField(page, 'Consignee Name', name);
  94  |     await btn(batchDialog(page), 'Set Data').click();
  95  |     for (const row of await rows(page).all()) await expect(row).toContainText(name);
  96  |   });
  97  | 
  98  |   // @tc_id 69E-MMAN-043 @req_code FR-MM-08
  99  |   test('69E-MMAN-043: ทดสอบ Negative Case: การ Batch Update โดยไม่เลือกรายการ', async ({ page }) => {
  100 |     await draftOnBL(page);                                  // a new draft: no B/L to select
  101 |     await expect(rows(page)).toHaveCount(0);
  102 |     await btn(page, 'Batch update').first().click();
  103 |     await expect(page.locator('.ant-message, .ant-notification, .alert-overlay:visible')
> 104 |       .filter({ hasText: /กรุณาเลือก|อย่างน้อย 1/ }).first()).toBeVisible({ timeout: 8000 });
      |                                                               ^ Error: expect(locator).toBeVisible() failed
  105 |     await expect(batchDialog(page)).toBeHidden();
  106 |   });
  107 |   // @tc_id 69E-MMAN-044 @req_code FR-MM-09
  108 |   test('69E-MMAN-044: ทดสอบ Negative Case ของ Modal Timeline เมื่อข้อมูลสถานะผิดพลาด', async ({ page }) => {
  109 |     test.setTimeout(150_000);
  110 |     await login(page);
  111 |     await fakeTimeline(page, 200, { status_code: 200, message: 'success',
  112 |       data: [entry({ smt_status_name: null, smt_message: null, smt_stamp_date: null, smt_created_date: null, ms_color: 'not json' })] });
  113 |     const { dlg } = await openTimeline(page);
  114 |     await expect(dlg).not.toContainText(BAD_TEXT);
  115 |     await expect(errorShown(page), 'ต้องแจ้งเตือนเมื่อข้อมูลสถานะผิดพลาด').toBeVisible();
  116 |   });
  117 | 
  118 |   // @tc_id 69E-MMAN-045 @req_code FR-MM-09
  119 |   test('69E-MMAN-045: ทดสอบการแสดง Modal Timeline จากตาราง MMAN และ B/L ราย Item', async ({ page }) => {
  120 |     test.setTimeout(150_000);
  121 |     const { row, dlg } = await openTimeline(page);
  122 |     await expect(dlg).toContainText('สถานะ MMAN');
  123 |     await expect(dlg).toContainText(/TCD|MD|PORT/);
  124 |     await expect(dlg).toContainText(/\d{2}-\d{2}-\d{4} \d{2}:\d{2}/);
  125 |     await expect(dlg).toContainText(/Accept|Sent|Draft/);
  126 |     await page.keyboard.press('Escape');
  127 |     // the B/L item timeline on step 2
  128 |     await rowAction(page, row, 'View');
  129 |     await goStep(page, 'รายการ B/L');
  130 |     await rows(page).first().getByRole('button', { name: /Accept|Draft|Sent|Error|Cancel/ }).first().click();
  131 |     const bl = page.locator('.ant-modal-content:visible').last();
  132 |     await expect(bl).toContainText('สถานะ B/L');
  133 |     await expect(bl).toContainText(/\d{2}-\d{2}-\d{4} \d{2}:\d{2}/);
  134 |     await expect(bl).toContainText(/Bill of Lading Created|Master Bill of Lading/);
  135 |   });
  136 | 
  137 |   // @tc_id 69E-MMAN-046 @req_code FR-MM-09
  138 |   test('69E-MMAN-046: ทดสอบ Negative Case ของการแสดงผลสถานะผ่าน Modal Timeline', async ({ page }) => {
  139 |     test.setTimeout(150_000);
  140 |     await login(page);
  141 |     await fakeTimeline(page, 500, { status_code: 500, message: 'Internal Server Error' });
  142 |     const { dlg } = await openTimeline(page);
  143 |     await expect(dlg).not.toContainText(BAD_TEXT);
  144 |     await expect(errorShown(page), 'ต้องแจ้ง Error เมื่อเรียกข้อมูลสถานะไม่สำเร็จ').toBeVisible();
  145 |   });
  146 | 
  147 |   // @tc_id 69E-MMAN-047 @req_code FR-MM-09
  148 |   test('69E-MMAN-047: ทดสอบ Negative Case: Modal Timeline เมื่อข้อมูลสถานะไม่สมบูรณ์', async ({ page }) => {
  149 |     test.setTimeout(150_000);
  150 |     await login(page);
  151 |     await fakeTimeline(page, 200, { status_code: 200, message: 'success', data: [] });
  152 |     const { dlg } = await openTimeline(page);
  153 |     await expect(dlg).not.toContainText(BAD_TEXT);
  154 |     await expect(dlg).toContainText(/ไม่พบข้อมูล|ไม่มีข้อมูล|No data/i);
  155 |   });
  156 | 
  157 |   // @tc_id 69E-MMAN-048 @req_code FR-MM-09
  158 |   test('69E-MMAN-048: ทดสอบ Negative Case: Modal Timeline เมื่อข้อมูลสถานะผิดรูปแบบ', async ({ page }) => {
  159 |     test.setTimeout(150_000);
  160 |     await login(page);
  161 |     await fakeTimeline(page, 200, { status_code: 200, message: 'success',
  162 |       data: [entry({ smt_stamp_date: '2099-99-99T99:99:99Z', smt_created_date: 'not-a-date', smt_send_typ: 'XYZ' })] });
  163 |     const { dlg } = await openTimeline(page);
  164 |     await expect(dlg, 'วันที่ผิดรูปแบบต้องไม่แสดงเป็น Invalid Date / NaN').not.toContainText(BAD_TEXT);
  165 |   });
  166 | });
  167 | 
```