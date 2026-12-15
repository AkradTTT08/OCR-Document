# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_017_024.spec.ts >> Master Sea Cargo Manifest >> 69E-MMAN-019: ทดสอบการลบ B/L ที่มีตู้สินค้าผูกอยู่
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_017_024.spec.ts:49:3

# Error details

```
Error: expect(locator).toContainText(expected) failed

Locator: locator('.alert-overlay:visible, .ant-message-notice, .ant-notification-notice').first()
Expected pattern: /ตู้|container/i
Timeout: 15000ms
Error: element(s) not found

Call log:
  - Expect "toContainText" locator('.alert-overlay:visible, .ant-message-notice, .ant-notification-notice').first() with timeout 15000ms
  - waiting for locator('.alert-overlay:visible, .ant-message-notice, .ant-notification-notice').first()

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
  - button "ส่งข้อมูล"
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
  - text: STATUS RTC Draft 1 Sent 0 Accept 0 Error 0 Partial Accept 0 Cancel 0 Total B/L 1 Total Container 1 ตู้ Total Package 10.000 PK Gross Weight 800.000 KGM Measurement - ความละเอียด กระชับ เต็ม 1 B/L · 1 ตู้ · กางอยู่ 0 Ship Agent 0105542003108 Vessel Name / Callsign KUO JANE · KUO JANE Voyage KJ005M ETA/ATA ETA 2026-12-17 17:00 Port of Discharge THLCH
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
    - strong: DF-MMAN261215000112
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
        - listitem: Draft 15-12-2026 09:23 Master Sea Cargo Manifest Created.
    - button "ตรวจสอบความถูกต้อง MMAN"
    - status: "ตรวจสอบล่าสุด: - ผลการตรวจสอบ: -"
```

# Test source

```ts
  1   | import { test, expect } from '@playwright/test';
  2   | import { login, td } from './spectra_auth';
  3   | import {
  4   |   openList, rows, rowOf, rowAction, goStep, createDraft, alertBox, blCards, addBL, addBLWith, uniqueBL,
  5   |   saveMgt, batchDeleteBL, isoContainer, listRowOfRef, listUrl, RCN_OUT, OUT_BL, findRow,
  6   |   expectClisContainerLocked,
  7   | } from './mman_helpers';
  8   | import { markKnownDefect } from './known_defects';
  9   | 
  10  | // a known defect of the system runs as test.fail() (see known_defects.ts)
  11  | test.beforeEach(async ({}, info) => markKnownDefect(info));
  12  | 
  13  | const RCN_IN = '23691203100000015';
  14  | const blCountInList = async (row: any, ref: string) => Number(((await row.innerText()).match(new RegExp(ref + '\\s+(\\d+)')) || [])[1]);
  15  | 
  16  | test.describe('Master Sea Cargo Manifest', () => {
  17  |   // @tc_id 69E-MMAN-017 @req_code FR-MM-03
  18  |   test('69E-MMAN-017: ตรวจสอบการคำนวณยอดรวมเมื่อเพิ่มรายการ B/L ใหม่', async ({ page }) => {
  19  |     await login(page);
  20  |     await createDraft(page, RCN_IN);
  21  |     await goStep(page, 'รายการ B/L');
  22  |     await addBL(page, { no: uniqueBL('A'), weight: '1000', pkg: '10' });
  23  |     await saveMgt(page);
  24  |     const before = await blCards(page);
  25  |     expect(before.totalBL).toBe(1);
  26  |     await addBL(page, { no: uniqueBL('N'), weight: '500', pkg: '5' });
  27  |     await saveMgt(page);
  28  |     const after = await blCards(page);
  29  |     expect(after.totalBL).toBe(before.totalBL + 1);
  30  |     expect(after.grossWeight).toBeCloseTo(before.grossWeight + 500, 3);
  31  |     expect(after.totalPackage).toBeCloseTo(before.totalPackage + 5, 3);
  32  |     expect(await rows(page).count()).toBe(after.totalBL);
  33  |   });
  34  | 
  35  |   // @tc_id 69E-MMAN-018 @req_code FR-MM-04
  36  |   test('69E-MMAN-018: ทดสอบการเพิ่ม B/L ใหม่โดยไม่กรอกข้อมูลแท็บค่าระวาง', async ({ page }) => {
  37  |     await login(page);
  38  |     await createDraft(page, RCN_IN);
  39  |     await goStep(page, 'รายการ B/L');
  40  |     const no = uniqueBL('F');
  41  |     await addBLWith(page, { no, weight: td('69E-MMAN-018', 'Weight') }, { manual: [isoContainer()] });
  42  |     await expect(alertBox(page)).toHaveCount(0);
  43  |     await saveMgt(page);
  44  |     await expect(rowOf(page, no)).toBeVisible();
  45  |     await expect(rowOf(page, no)).toContainText('สมบูรณ์');
  46  |   });
  47  | 
  48  |   // @tc_id 69E-MMAN-019 @req_code FR-MM-04
  49  |   test('69E-MMAN-019: ทดสอบการลบ B/L ที่มีตู้สินค้าผูกอยู่', async ({ page }) => {
  50  |     await login(page);
  51  |     await createDraft(page, RCN_IN);
  52  |     await goStep(page, 'รายการ B/L');
  53  |     const no = uniqueBL('K');
  54  |     await addBLWith(page, { no, weight: '800' }, { clis: 1 });
  55  |     await saveMgt(page);
  56  |     await expect(rowOf(page, no)).toContainText(/1 ตู้/);
  57  |     await batchDeleteBL(page, [no]);
  58  |     const left = await rowOf(page, no).count();
  59  |     const said = (await page.locator('.alert-overlay:visible, .ant-message-notice, .ant-notification-notice').allInnerTexts()).join(' | ');
  60  |     test.info().annotations.push({ type: 'evidence', description: `หลัง Batch Delete: B/L ${left ? 'ยังอยู่' : 'ถูกลบไปแล้ว ทั้งที่มีตู้ผูกอยู่'} · ข้อความ: ${said || '-'}` });
  61  |     // the B/L with a container must stay, with a warning about the linked container
> 62  |     await expect(page.locator('.alert-overlay:visible, .ant-message-notice, .ant-notification-notice').first()).toContainText(/ตู้|container/i, { timeout: 15000 });
      |                                                                                                                 ^ Error: expect(locator).toContainText(expected) failed
  63  |     await expect(rowOf(page, no)).toBeVisible();
  64  |   });
  65  | 
  66  |   // @tc_id 69E-MMAN-020 @req_code FR-MM-04
  67  |   test('69E-MMAN-020: ทดสอบการเพิ่ม B/L ในโหมดขาเข้า (Inbound)', async ({ page }) => {
  68  |     await login(page);
  69  |     const { ref } = await createDraft(page, RCN_IN, 'inbound');
  70  |     await goStep(page, 'รายการ B/L');
  71  |     const no = uniqueBL('I');
  72  |     await addBLWith(page, { no, weight: td('69E-MMAN-020', 'Weight'), consignee: 'SPECTRA QA INBOUND CO., LTD.' });
  73  |     await saveMgt(page);
  74  |     await expect(rowOf(page, no)).toContainText('SPECTRA QA INBOUND CO., LTD.');
  75  |     const row = await listRowOfRef(page, ref, 'inbound');
  76  |     await expect(row).toBeVisible();
  77  |     expect(await blCountInList(row, ref)).toBe(1);
  78  |   });
  79  | 
  80  |   // @tc_id 69E-MMAN-021 @req_code FR-MM-04
  81  |   test('69E-MMAN-021: ทดสอบการเพิ่ม B/L ในโหมดขาออก (Outbound)', async ({ page }) => {
  82  |     await login(page);
  83  |     const { ref } = await createDraft(page, RCN_OUT, 'outbound');
  84  |     await goStep(page, 'รายการ B/L');
  85  |     const no = uniqueBL('O');
  86  |     await addBLWith(page, { no, weight: td('69E-MMAN-021', 'Weight'), ...OUT_BL, consignee: 'SPECTRA QA OUTBOUND CO., LTD.' });
  87  |     await saveMgt(page);
  88  |     await expect(rowOf(page, no)).toBeVisible();
  89  |     const row = await listRowOfRef(page, ref, 'outbound');
  90  |     await expect(row).toBeVisible();
  91  |     expect(await blCountInList(row, ref)).toBe(1);
  92  |   });
  93  | 
  94  |   // @tc_id 69E-MMAN-022 @req_code FR-MM-04
  95  |   test('69E-MMAN-022: ทดสอบการบันทึก B/L โดยเว้นว่างข้อมูลในแท็บค่าระวาง', async ({ page }) => {
  96  |     await login(page);
  97  |     await createDraft(page, RCN_IN);
  98  |     await goStep(page, 'รายการ B/L');
  99  |     const no = uniqueBL('R');
  100 |     const cont = isoContainer();
  101 |     await addBLWith(page, { no, weight: td('69E-MMAN-022', 'น้ำหนัก') }, { manual: [cont] });
  102 |     await expect(alertBox(page)).toHaveCount(0);
  103 |     await saveMgt(page);
  104 |     await expect(rowOf(page, no)).toContainText('1 ตู้');
  105 |     await expect(rowOf(page, no)).toContainText('สมบูรณ์');
  106 |   });
  107 | 
  108 |   // @tc_id 69E-MMAN-023 @req_code FR-MM-05
  109 |   test('69E-MMAN-023: ทดสอบการพยายามแก้ไขตู้สินค้าที่ดึงมาจาก CLIS', async ({ page }) => {
  110 |     test.setTimeout(150_000);
  111 |     await openList(page);
  112 |     await rowAction(page, await findRow(page, td('69E-MMAN-023', 'RCN')), 'Edit');
  113 |     await goStep(page, 'ตู้สินค้าใน B/L');
  114 |     const clisRow = rows(page).filter({ hasText: 'พบใน CLIS' }).filter({ hasNotText: 'ไม่พบใน CLIS' }).first();
  115 |     await expect(clisRow).toBeVisible();
  116 |     // BR-16: data that came from CLIS cannot be changed
  117 |     test.info().annotations.push({ type: 'evidence', description: await expectClisContainerLocked(page, clisRow) });
  118 |   });
  119 | 
  120 |   // @tc_id 69E-MMAN-024 @req_code FR-MM-05
  121 |   test('69E-MMAN-024: ทดสอบการลบตู้สินค้าที่ดึงมาจาก CLIS ออกจาก B/L ในสถานะ Partial Accept', async ({ page }) => {
  122 |     test.skip(true, 'ต้องมี MMAN สถานะ Partial Accept ที่เป็นของชุดทดสอบเอง (ตอนนี้มีแต่ของผู้ทดสอบคนอื่น) และต้องรอผลตอบกลับจากกรมศุลฯ — ยังสร้างข้อมูลตั้งต้นแบบอัตโนมัติไม่ได้');
  123 |   });
  124 | });
  125 | 
```