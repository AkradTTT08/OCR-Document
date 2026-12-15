# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_041_048.spec.ts >> Master Sea Cargo Manifest >> 69E-MMAN-044: ทดสอบ Negative Case ของ Modal Timeline เมื่อข้อมูลสถานะผิดพลาด
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_041_048.spec.ts:108:3

# Error details

```
Error: ต้องแจ้งเตือนเมื่อข้อมูลสถานะผิดพลาด

expect(locator).toBeVisible() failed

Locator: locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-modal-content:visible').filter({ hasText: /ผิดพลาด|ไม่สำเร็จ|ไม่ถูกต้อง|error|ไม่พบข้อมูล|No data/i }).first()
Expected: visible
Timeout: 5000ms
Error: element(s) not found

Call log:
  - ต้องแจ้งเตือนเมื่อข้อมูลสถานะผิดพลาด locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-modal-content:visible').filter({ hasText: /ผิดพลาด|ไม่สำเร็จ|ไม่ถูกต้อง|error|ไม่พบข้อมูล|No data/i }).first() with timeout 5000ms
  - waiting for locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-modal-content:visible').filter({ hasText: /ผิดพลาด|ไม่สำเร็จ|ไม่ถูกต้อง|error|ไม่พบข้อมูล|No data/i }).first()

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
  - navigation:
    - list:
      - listitem: Manifest
      - listitem: Sea Manifest
      - listitem: Inbound (VSED)
      - listitem: Master Sea Cargo Manifest (Inbound)
  - heading "Master Sea Cargo Manifest (Inbound)" [level=1]
  - button "plus Add Master Sea Cargo Manifest":
    - img "plus"
    - text: Add Master Sea Cargo Manifest
  - region "กลุ่มสถานะ 1":
    - text: Draft / Error / Sent
    - 'button "Draft: 1"'
    - 'button "Error: 0"'
    - 'button "Sent: 0"'
  - region "กลุ่มสถานะ 2":
    - text: Accept / Partial Accept
    - 'button "Accept: 1"'
    - 'button "Partial Accept: 1"'
  - region "กลุ่มสถานะ 3":
    - text: Cancel
    - 'button "Cancel: 1"'
  - img "search"
  - textbox "ค้นหาด้วย Vessel Name / Callsign / Voyage No.": KM005M
  - button "Search"
  - button "Clear"
  - img "table"
  - text: ตารางรายละเอียด Master Sea Cargo Manifest
  - button "filter Filter 12":
    - img "filter"
    - text: Filter 12
  - table:
    - rowgroup:
      - row "ลำดับ VESSEL INFORMATION REFERENCE CARGO SUMMARY ใบขนฯ RESPONSE Created By Action":
        - columnheader
        - columnheader "ลำดับ"
        - columnheader "VESSEL INFORMATION"
        - columnheader "REFERENCE"
        - columnheader "CARGO SUMMARY"
        - columnheader "ใบขนฯ"
        - columnheader "RESPONSE"
        - columnheader "Created By":
          - text: Created By
          - button "search":
            - img "search"
        - columnheader "Action"
      - row "Vessel Name / Voyage No. / RCN No. ETA/ATA POD Reference No. B/L Cont. Gross Weight ตัดบัญชี TCD MD Port":
        - columnheader "Vessel Name / Voyage No. / RCN No.":
          - text: Vessel Name / Voyage No. / RCN No.
          - button "search":
            - img "search"
        - columnheader "ETA/ATA":
          - text: ETA/ATA
          - button "calendar":
            - img "calendar"
        - columnheader "POD":
          - text: POD
          - button "search":
            - img "search"
        - columnheader "Reference No.":
          - text: Reference No.
          - button "search":
            - img "search"
        - columnheader "B/L":
          - text: B/L
          - button "search":
            - img "search"
        - columnheader "Cont.":
          - text: Cont.
          - button "search":
            - img "search"
        - columnheader "Gross Weight":
          - text: Gross Weight
          - button "search":
            - img "search"
        - columnheader "ตัดบัญชี"
        - columnheader "TCD":
          - text: TCD
          - button "filter":
            - img "filter"
        - columnheader "MD":
          - text: MD
          - button "filter":
            - img "filter"
        - columnheader "Port":
          - text: Port
          - button "filter":
            - img "filter"
  - table:
    - rowgroup:
      - row "1 KUO MING Voy. KM005M 23691203100000016 ATA 18/12/2026 17:00:00 THBKK HDVJ000000017 10 5 5,000.000 KGM - Accept 3/10 Accept 3/10 Accept 3/10 Papinpikul TF more":
        - cell
        - cell "1"
        - cell "KUO MING Voy. KM005M 23691203100000016"
        - cell "ATA 18/12/2026 17:00:00"
        - cell "THBKK"
        - cell "HDVJ000000017"
        - cell "10"
        - cell "5"
        - cell "5,000.000 KGM"
        - cell "-"
        - cell "Accept 3/10":
          - button "Accept"
          - text: 3/10
        - cell "Accept 3/10":
          - button "Accept"
          - text: 3/10
        - cell "Accept 3/10":
          - button "Accept"
          - text: 3/10
        - cell "Papinpikul TF"
        - cell "more":
          - img "more"
      - row "2 KUO MING Voy. KM005M 23691203100000018 ETA 19/12/2026 17:00:00 THBKK HDVJ000000016 10 5 5,000.000 KGM - Cancel 0/10 Cancel 0/10 Cancel 0/10 Papinpikul TF more":
        - cell
        - cell "2"
        - cell "KUO MING Voy. KM005M 23691203100000018"
        - cell "ETA 19/12/2026 17:00:00"
        - cell "THBKK"
        - cell "HDVJ000000016"
        - cell "10"
        - cell "5"
        - cell "5,000.000 KGM"
        - cell "-"
        - cell "Cancel 0/10":
          - button "Cancel"
          - text: 0/10
        - cell "Cancel 0/10":
          - button "Cancel"
          - text: 0/10
        - cell "Cancel 0/10":
          - button "Cancel"
          - text: 0/10
        - cell "Papinpikul TF"
        - cell "more":
          - img "more"
      - row "3 KUO MING Voy. KM005M 23691203100000017 ETA 20/12/2026 17:00:00 THBKK HDVJ000000015 10 5 5,000.000 KGM - Partial Accept 5/10 Partial Accept 5/10 Partial Accept 5/10 Papinpikul TF more":
        - cell
        - cell "3"
        - cell "KUO MING Voy. KM005M 23691203100000017"
        - cell "ETA 20/12/2026 17:00:00"
        - cell "THBKK"
        - cell "HDVJ000000015"
        - cell "10"
        - cell "5"
        - cell "5,000.000 KGM"
        - cell "-"
        - cell "Partial Accept 5/10":
          - button "Partial Accept"
          - text: 5/10
        - cell "Partial Accept 5/10":
          - button "Partial Accept"
          - text: 5/10
        - cell "Partial Accept 5/10":
          - button "Partial Accept"
          - text: 5/10
        - cell "Papinpikul TF"
        - cell "more":
          - img "more"
      - row "4 KUO MING Voy. KM005M 23691203100000007 ETA 16/12/2026 02:00:00 THBKK HDVJ000000013 10 10 5,000.000 KGM - Draft 8/10 Draft 8/10 Draft 8/10 Papinpikul TF more":
        - cell:
          - checkbox
        - cell "4"
        - cell "KUO MING Voy. KM005M 23691203100000007"
        - cell "ETA 16/12/2026 02:00:00"
        - cell "THBKK"
        - cell "HDVJ000000013"
        - cell "10"
        - cell "10"
        - cell "5,000.000 KGM"
        - cell "-"
        - cell "Draft 8/10":
          - button "Draft"
          - text: 8/10
        - cell "Draft 8/10":
          - button "Draft"
          - text: 8/10
        - cell "Draft 8/10":
          - button "Draft"
          - text: 8/10
        - cell "Papinpikul TF"
        - cell "more":
          - img "more"
  - status
  - list:
    - listitem: Total 4 items
    - listitem "Previous Page":
      - button "left" [disabled]:
        - img "left"
    - listitem "1"
    - listitem "Next Page":
      - button "right" [disabled]:
        - img "right"
    - listitem:
      - combobox "Page Size"
      - text: 25 / page
- dialog:
  - button "Close": ×
  - text: สถานะ MMAN TCD
  - list:
    - listitem:
      - button "-"
      - text: "- -"
```

# Test source

```ts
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
  104 |       .filter({ hasText: /กรุณาเลือก|อย่างน้อย 1/ }).first()).toBeVisible({ timeout: 8000 });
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
> 115 |     await expect(errorShown(page), 'ต้องแจ้งเตือนเมื่อข้อมูลสถานะผิดพลาด').toBeVisible();
      |                                                                            ^ Error: ต้องแจ้งเตือนเมื่อข้อมูลสถานะผิดพลาด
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