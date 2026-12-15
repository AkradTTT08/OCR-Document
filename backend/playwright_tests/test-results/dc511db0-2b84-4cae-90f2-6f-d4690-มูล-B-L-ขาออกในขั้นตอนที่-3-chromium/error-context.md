# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_041_048.spec.ts >> Master Sea Cargo Manifest >> 69E-MMAN-042: ทดสอบการ Batch Update ข้อมูล B/L ขาออกในขั้นตอนที่ 3
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_041_048.spec.ts:87:3

# Error details

```
Error: ไม่มีฟิลด์ "Consignee Name" ใน Batch update

expect(locator).toBeVisible() failed

Locator: locator('.ant-modal-content:visible').filter({ hasText: /หลายใบพร้อมกัน/ }).last().locator('label.ant-checkbox-wrapper').filter({ hasText: /^\s*Consignee Name\s*$/ }).first()
Expected: visible
Timeout: 5000ms
Error: element(s) not found

Call log:
  - ไม่มีฟิลด์ "Consignee Name" ใน Batch update locator('.ant-modal-content:visible').filter({ hasText: /หลายใบพร้อมกัน/ }).last().locator('label.ant-checkbox-wrapper').filter({ hasText: /^\s*Consignee Name\s*$/ }).first() with timeout 5000ms
  - waiting for locator('.ant-modal-content:visible').filter({ hasText: /หลายใบพร้อมกัน/ }).last().locator('label.ant-checkbox-wrapper').filter({ hasText: /^\s*Consignee Name\s*$/ }).first()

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
        - menuitem "o Inbound (VSED)"
        - menuitem "o Outbound (VSED)" [expanded]
        - menu:
          - menuitem "▪ Vessel Schedule (Outbound)"
          - menuitem "▪ Ship Agent Operator (Outbound)"
          - menuitem "▪ Container List (Outbound)"
          - menuitem "▪ Master Sea Cargo Manifest (Outbound)"
        - menuitem "o Sending Port"
      - menuitem "• Car Manifest"
  - text: Copyright © 2025 EzySuite by TIFFA EDI Services Co., Ltd. All rights reserved. Version (Click)
- banner:
  - combobox
  - text: HECE - Customs Broker - AT
  - strong: Akrad TF
  - img "logo"
- main:
  - navigation "breadcrumb": Master Sea Cargo Manifest (Outbound) / Edit Master Sea Cargo Manifest (Outbound)
  - button "ย้อนกลับ":
    - img "arrow-left"
  - heading "Edit Master Sea Cargo Manifest (Outbound)" [level=1]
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
  - text: STATUS RTC Draft 2 Sent 0 Accept 0 Error 0 Partial Accept 0 Cancel 0 Total B/L 2 Total Container 0 ตู้ Total Package 10.000 PK Gross Weight 1,000.000 KGM Measurement - ความละเอียด กระชับ เต็ม 2 B/L · 0 ตู้ · กางอยู่ 0 Ship Agent 0105542003108 Vessel Name / Callsign KUO JANE · KUO JANE Voyage KM005E ETD/ATD ETD 2026-12-19 17:00 Port of Loading THLCH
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
      - row "SQAE98O6AF001 Draft 0 ตู้ สมบูรณ์ S SPECTRA QA EXPORTER CO., LTD. TH C SPECTRA QA OVERSEAS BUYER LTD. CN ELECTRONIC COMPONENTS AND SPARE PARTS 5.000 PK 500.000 KGM - - O - Other Action":
        - cell
        - cell:
          - checkbox
        - cell "SQAE98O6AF001 Draft 0 ตู้":
          - text: SQAE98O6AF001
          - button "Draft" [disabled]
          - text: 0 ตู้
        - cell "สมบูรณ์"
        - cell "S SPECTRA QA EXPORTER CO., LTD. TH C SPECTRA QA OVERSEAS BUYER LTD. CN"
        - cell "ELECTRONIC COMPONENTS AND SPARE PARTS"
        - cell "5.000 PK"
        - cell "500.000 KGM"
        - cell "-"
        - cell "-"
        - cell "O - Other"
        - cell "Action":
          - button "Action":
            - img "more"
      - row "SQAE98O6AF002 Draft 0 ตู้ สมบูรณ์ S SPECTRA QA EXPORTER CO., LTD. TH C SPECTRA QA OVERSEAS BUYER LTD. CN ELECTRONIC COMPONENTS AND SPARE PARTS 5.000 PK 500.000 KGM - - O - Other Action":
        - cell
        - cell:
          - checkbox
        - cell "SQAE98O6AF002 Draft 0 ตู้":
          - text: SQAE98O6AF002
          - button "Draft" [disabled]
          - text: 0 ตู้
        - cell "สมบูรณ์"
        - cell "S SPECTRA QA EXPORTER CO., LTD. TH C SPECTRA QA OVERSEAS BUYER LTD. CN"
        - cell "ELECTRONIC COMPONENTS AND SPARE PARTS"
        - cell "5.000 PK"
        - cell "500.000 KGM"
        - cell "-"
        - cell "-"
        - cell "O - Other"
        - cell "Action":
          - button "Action":
            - img "more"
  - status
  - list:
    - listitem: Total 2 items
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
    - strong: DF-MMAN261215000127
    - text: "Receive Control No. (RCN):"
    - strong: "22691203100000011"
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
        - listitem: Draft 15-12-2026 09:31 Master Sea Cargo Manifest Created.
    - button "ตรวจสอบความถูกต้อง MMAN"
    - status: "ตรวจสอบล่าสุด: - ผลการตรวจสอบ: -"
- dialog "ปรับข้อมูล B/L หลายใบพร้อมกัน Update Auto B/L · ปรับค่าเดียวกันให้ทุกรายการในช่วงที่เลือก — เฉพาะฟิลด์ที่ติ๊กเท่านั้น":
  - button "Close":
    - img "close"
  - heading "ปรับข้อมูล B/L หลายใบพร้อมกัน" [level=2]
  - text: Update Auto B/L · ปรับค่าเดียวกันให้ทุกรายการในช่วงที่เลือก — เฉพาะฟิลด์ที่ติ๊กเท่านั้น
  - region "ช่วงรายการที่จะปรับ":
    - heading "ช่วงรายการที่จะปรับ 2 รายการ" [level=3]
    - text: From B/L
    - combobox
    - text: 1. SQAE98O6AF001 To B/L
    - combobox
    - text: 2. SQAE98O6AF002
    - button "ดูตู้ที่เลือก (2)"
  - region "ท่าเรือ / สถานที่":
    - heading "ท่าเรือ / สถานที่" [level=3]
    - checkbox "Port of Loading"
    - text: Port of Loading
    - combobox "Port of Loading" [disabled]
    - text: THLCH - Laem Chabang
    - checkbox "Port of Discharge"
    - text: Port of Discharge
    - combobox "Port of Discharge" [disabled]
    - text: CNSHA - Shanghai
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
      - text: "5"
    - text: 1/8
    - checkbox "Total Package Amount Unit"
    - text: Total Package Amount Unit
    - combobox "Total Package Amount Unit" [disabled]
    - text: PK - Package
    - checkbox "Total Gross Weight"
    - text: Total Gross Weight
    - textbox "Total Gross Weight" [disabled]:
      - /placeholder: กรอกข้อมูล
      - text: "500"
    - text: 3/11
    - checkbox "Total Gross Weight Unit"
    - text: Total Gross Weight Unit
    - combobox "Total Gross Weight Unit" [disabled]
    - text: KGM - Kilogram
  - region "ประเภทสินค้า / การเคลื่อนย้าย":
    - heading "ประเภทสินค้า / การเคลื่อนย้าย" [level=3]
    - checkbox "Cargo Movement"
    - text: Cargo Movement
    - combobox "Cargo Movement" [disabled]
    - text: O - Other
    - checkbox "Goods Cargo Type"
    - text: Goods Cargo Type
    - combobox "Goods Cargo Type" [disabled]
    - text: 1 - General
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
  - text: เลือกแล้ว 0 ฟิลด์ · จะปรับ 2 รายการ
  - button "Cancel"
  - button "save Set Data" [disabled]:
    - img "save"
    - text: Set Data
```

# Test source

```ts
  307 | /** Open "เพิ่ม B/L", fill the B/L tab, optionally add containers, then บันทึก B/L. */
  308 | export async function addBLWith(page: Page, bl: BL, opts: { clis?: number; manual?: string[] } = {}) {
  309 |   await page.getByRole('button', { name: 'เพิ่ม B/L' }).first().click();
  310 |   await expect(modal(page)).toBeVisible();
  311 |   await fillBL(page, bl);
  312 |   let clis: string[] = [];
  313 |   if (opts.clis) clis = await pullFromClis(page, opts.clis);
  314 |   for (const no of opts.manual || []) await addManualContainer(page, no);
  315 |   await modal(page).getByRole('button', { name: 'บันทึก B/L' }).click();
  316 |   await expect(rowOf(page, bl.no)).toBeVisible({ timeout: 30000 });
  317 |   return clis;
  318 | }
  319 | 
  320 | /** Row of our Reference No. in the list (searching by vessel would return many). */
  321 | export async function listRowOfRef(page: Page, ref: string, dir: Dir = 'inbound') {
  322 |   await settle(page, 1000);
  323 |   await gotoRetry(page, listUrl(dir));
  324 |   return findRow(page, ref);
  325 | }
  326 | 
  327 | /** A row of the list. Tries the loaded rows (scrolling for more), then the page's search box
  328 |  *  ("ค้นหาด้วย Vessel Name / Callsign / Voyage No.") with `search` or `text`. */
  329 | export async function findRow(page: Page, text: string | RegExp, search?: string): Promise<Locator> {
  330 |   const row = rowOf(page, text);
  331 |   await expect(rows(page).first()).toBeVisible({ timeout: 30000 });
  332 |   for (let i = 0; i < 4 && (await row.count()) === 0; i++) {
  333 |     await rows(page).last().scrollIntoViewIfNeeded();
  334 |     await page.mouse.wheel(0, 5000);
  335 |     await settle(page, 700);
  336 |   }
  337 |   if ((await row.count()) === 0) {
  338 |     const box = page.getByPlaceholder(/ค้นหาด้วย Vessel Name/);
  339 |     for (const term of [search, typeof text === 'string' ? text : undefined].filter(Boolean) as string[]) {
  340 |       await box.fill(term);
  341 |       await page.getByRole('button', { name: 'Search', exact: true }).click();
  342 |       await settle(page, 1200);
  343 |       if (await row.count()) break;
  344 |     }
  345 |   }
  346 |   await expect(row, `ไม่พบแถว "${text}" ในตาราง`).toBeVisible();
  347 |   return row;
  348 | }
  349 | 
  350 | /** A button by its visible text; Ant icons add a word before or after it ("ถัดไป right", "save บันทึก"). */
  351 | export function btn(scope: Page | Locator, text: string): Locator {
  352 |   return scope.getByRole('button', { name: new RegExp(`^([\\w-]+\\s+)?${escapeRe(text)}(\\s+[\\w-]+)?$`) });
  353 | }
  354 | 
  355 | /** Import an Excel/CSV/EDI/XML file through the 4-step wizard on the รายการ B/L step.
  356 |  *  Returns the text of the check step (3) and of the result step (4). `flagBad` keeps
  357 |  *  incomplete B/L (flagged in MGT) instead of refusing the file. */
  358 | export async function importFile(page: Page, file: string, opts: { flagBad?: boolean; sameKeys?: boolean } = {}) {
  359 |   await btn(page, 'Import Excel / CSV / EDI / XML').first().click();
  360 |   const dlg = page.locator('.ant-modal-content:visible').filter({ hasText: 'นำเข้าไฟล์' }).last();
  361 |   await expect(dlg).toBeVisible();
  362 |   // A file made from a recipe gets new B/L numbers for every import (the site skips B/L numbers
  363 |   // already used by another draft of the same RCN); sameKeys keeps the file as it is.
  364 |   const fresh = opts.sameKeys ? null : freshCopy(file);
  365 |   await page.locator('input[type=file]').setInputFiles(fresh || file);
  366 |   await expect(dlg).toContainText('ชีตที่พบ', { timeout: 20000 });
  367 |   await btn(dlg, 'ถัดไป').last().click();                         // 1 → 2 จับคู่คอลัมน์
  368 |   await btn(dlg, 'ตรวจสอบข้อมูล').last().click();                  // 2 → 3 ตรวจสอบข้อมูล
  369 |   await expect(dlg).toContainText(/B\/L ทั้งหมด/, { timeout: 30000 });
  370 |   const checkText = (await dlg.innerText()).replace(/\s+/g, ' ');
  371 |   if (opts.flagBad) await dlg.getByRole('button', { name: /^นำเข้าทั้งหมด แล้วติดธงแถวที่ผิด/ }).click();
  372 |   const go = dlg.getByRole('button', { name: /^([\w-]+\s+)?นำเข้า \d+ B\/L(\s+[\w-]+)?$/ });
  373 |   let resultText = '';
  374 |   if (await go.count() && await go.last().isEnabled()) {
  375 |     await go.last().click();
  376 |     await expect(dlg).toContainText('สรุปผลการนำเข้า', { timeout: 30000 });
  377 |     resultText = (await dlg.innerText()).replace(/\s+/g, ' ');
  378 |     await btn(dlg, 'ปิด').last().click();
  379 |   } else {
  380 |     await btn(dlg, 'ย้อนกลับ').last().click().catch(() => {});
  381 |     await page.keyboard.press('Escape');
  382 |   }
  383 |   await settle(page, 1000);
  384 |   return { checkText, resultText };
  385 | }
  386 | 
  387 | /** The open "ปรับข้อมูล … หลายใบพร้อมกัน" (Batch update) dialog. */
  388 | export const batchDialog = (page: Page) =>
  389 |   page.locator('.ant-modal-content:visible').filter({ hasText: /หลายใบพร้อมกัน/ }).last();
  390 | 
  391 | /** Pick the first option of an Ant select (by its search input) whose text matches `text`. */
  392 | export async function pickOption(page: Page, input: Locator, text: string) {
  393 |   await input.click({ force: true });
  394 |   await input.fill(text);
  395 |   const opt = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option:visible');
  396 |   await expect(opt.first()).toBeVisible({ timeout: 15000 });
  397 |   const hit = opt.filter({ hasText: text });
  398 |   await expect(hit.first(), `ไม่มีตัวเลือก "${text}" ในรายการ`).toBeVisible({ timeout: 10000 });
  399 |   await hit.first().click();
  400 |   await page.waitForTimeout(300);
  401 | }
  402 | 
  403 | /** Tick a field of the Batch update dialog and give it a value (text box or select). */
  404 | export async function batchField(page: Page, label: string, value: string) {
  405 |   const dlg = batchDialog(page);
  406 |   const cb = dlg.locator('label.ant-checkbox-wrapper').filter({ hasText: new RegExp(`^\\s*${escapeRe(label)}\\s*$`) }).first();
> 407 |   await expect(cb, `ไม่มีฟิลด์ "${label}" ใน Batch update`).toBeVisible();
      |                                                             ^ Error: ไม่มีฟิลด์ "Consignee Name" ใน Batch update
  408 |   if (!(await cb.locator('input').isChecked())) await cb.click();
  409 |   const item = cb.locator('xpath=ancestor::*[.//input[not(@type="checkbox")]][1]');
  410 |   const input = item.locator('input:not([type=checkbox])').first();
  411 |   if ((await input.getAttribute('type')) === 'search') await pickOption(page, input, value);
  412 |   else await input.fill(value);
  413 | }
  414 | 
  415 | /** Text drawn in an (uncompressed) PDF report: literal strings and the hex glyph strings of the
  416 |  *  embedded font (glyph id = character code - 29, as jsPDF writes them). */
  417 | export function pdfText(pdf: Buffer): string {
  418 |   const src = pdf.toString('latin1');
  419 |   const out: string[] = [];
  420 |   for (const m of src.matchAll(/(\((?:\\.|[^\\)])*\)|<[0-9a-fA-F]*>)\s*Tj/g)) {
  421 |     const s = m[1];
  422 |     if (s.startsWith('(')) out.push(s.slice(1, -1).replace(/\\(.)/g, '$1'));
  423 |     else out.push((s.slice(1, -1).match(/.{4}/g) || []).map(h => String.fromCharCode(parseInt(h, 16) + 29)).join(''));
  424 |   }
  425 |   return out.join('\n');
  426 | }
  427 | 
  428 | /** The B/L number written first in a B/L-step row. */
  429 | export async function blNoOf(row: Locator): Promise<string> {
  430 |   return ((await row.innerText()).trim().match(/^\S+/) || [''])[0];
  431 | }
  432 | /** B/L numbers of all rows on the B/L step. */
  433 | export async function blNos(page: Page): Promise<string[]> {
  434 |   return (await rows(page).allInnerTexts()).map(t => (t.trim().match(/^\S+/) || [''])[0]).filter(Boolean);
  435 | }
  436 | 
  437 | export type SendResult = {
  438 |   confirm: string;                      // text of the "ส่ง B/L … ใช่หรือไม่?" confirmation
  439 |   attempts: number;                     // e_custom/submit calls made
  440 |   ok: boolean;                          // the submit answer said success
  441 |   error: string;                        // its error, if any
  442 |   recipients: string[];                 // hubs in the order the request lists them
  443 |   skipValidation: boolean;
  444 |   message: string;                      // what the user is shown afterwards
  445 | };
  446 | 
  447 | /** Press ส่งข้อมูล (row menu, or `button` on the MGT page), confirm, and wait for the submit answer. */
  448 | export async function sendData(page: Page, from: Locator | 'page', waitMs = 180_000): Promise<SendResult> {
  449 |   let attempts = 0;
  450 |   const count = (r: any) => { if (/e_custom\/submit/.test(r.url())) attempts++; };
  451 |   page.on('request', count);
  452 |   if (from === 'page') await btn(page, 'ส่งข้อมูล').first().click();
  453 |   else await rowAction(page, from, 'ส่งข้อมูล');
  454 |   const box = page.locator('.ant-modal-content:visible, .alert-overlay:visible').filter({ hasText: /ใช่หรือไม่|ต้องการส่ง/ }).last();
  455 |   await expect(box).toBeVisible({ timeout: 15000 });
  456 |   const confirm = (await box.innerText()).replace(/\s+/g, ' ');
  457 |   const answer = page.waitForResponse(r => /e_custom\/submit/.test(r.url()), { timeout: waitMs }).catch(() => null);
  458 |   await box.getByRole('button', { name: /^(Confirm|ยืนยัน|ตกลง)$/ }).click();
  459 |   const resp = await answer;
  460 |   let body: any = {}, req: any = {};
  461 |   try { body = resp ? await resp.json() : {}; } catch { /* not json */ }
  462 |   try { req = JSON.parse(resp?.request().postData() || '{}'); } catch { /* not json */ }
  463 |   await settle(page, 1500);
  464 |   const message = (await page.locator('.ant-message, .ant-notification').allInnerTexts()).join(' | ').replace(/\s+/g, ' ');
  465 |   page.off('request', count);
  466 |   const d = body?.data || {};
  467 |   const firstErr = (d?.data?.results || []).find((x: any) => !x.success)?.error || (d.success === false ? d.message : '');
  468 |   return {
  469 |     confirm, attempts, ok: !!resp && resp.ok() && d.success !== false, error: firstErr || (resp ? '' : 'ไม่มีคำตอบจาก e_custom/submit'),
  470 |     recipients: (req.recipient || []).map((x: any) => x.name), skipValidation: !!req.skip_validation, message,
  471 |   };
  472 | }
  473 | 
  474 | /** Send our MMAN from its row in the list (the MGT page's own ส่งข้อมูล button stays inert right
  475 |  *  after a save; the row menu always asks for confirmation). */
  476 | export async function sendByRef(page: Page, ref: string, waitMs = 180_000): Promise<SendResult> {
  477 |   return sendData(page, await listRowOfRef(page, ref), waitMs);
  478 | }
  479 | 
  480 | /** Old name used by the 073-076 specs. */
  481 | export async function sendFromList(page: Page, row: Locator) { return sendData(page, row); }
  482 | 
  483 | /** The test site's Ezybus/hub does not answer (seen 14/12/2026: "timeout of 30000ms exceeded").
  484 |  *  A case that needs a real send to go through cannot run then: mark it blocked, with the evidence. */
  485 | export function skipIfHubDown(r: SendResult) {
  486 |   const down = !r.ok && /timeout|ECONN|ETIMEDOUT|socket hang up|Network Error|Bad Gateway|503|504/i.test(`${r.error} ${r.message}`);
  487 |   test.skip(down, `BLOCKED: ระบบทดสอบส่งต่อไป Ezybus ไม่ได้ — "${r.error || r.message}" (ส่งไป ${r.recipients.join(', ')})`);
  488 | }
  489 | 
  490 | /** Make our own Draft MMAN with 2 complete B/L, saved, ready to send. Saving gives it its real
  491 |  *  Reference No (e.g. HECE000000004) in place of the DF-MMAN… draft number: that one is returned. */
  492 | export async function readyDraft(page: Page, rcn = '23691203100000015', file = 'TIFFA-MMAN-Import-Template.xlsx'): Promise<string> {
  493 |   const { ref: draftRef } = await createDraft(page, rcn);
  494 |   await goStep(page, 'รายการ B/L');
  495 |   await importFile(page, `${__dirname}/test-files/${file}`, { flagBad: true });
  496 |   await expect(page.locator('tbody tr.ant-table-row').first()).toBeVisible();
  497 |   await saveMgt(page);
  498 |   await settle(page, 1000);
  499 |   const text = await page.locator('body').innerText();
  500 |   return (text.match(/\b[A-Z]{4}\d{9}\b/) || [draftRef])[0];
  501 | }
  502 | 
  503 | 
  504 | // ---------------------------------------------------------------------------------------------
  505 | // Fresh keys for a generated .xlsx, in memory: the recipe's last keys (test-file-recipes.json)
  506 | // are swapped for new ones in the worksheets and the workbook is zipped again.
  507 | // ---------------------------------------------------------------------------------------------
```