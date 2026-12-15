# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_025_032.spec.ts >> Master Sea Cargo Manifest >> 69E-MMAN-032: ทดสอบฟังก์ชัน ใบขนฯถ่ายลำ ในโหมดขาออก
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_025_032.spec.ts:140:3

# Error details

```
Error: expect(locator).toBeVisible() failed

Locator: getByRole('button', { name: /ใบขนฯ?ถ่ายลำ/ })
Expected: visible
Timeout: 5000ms
Error: element(s) not found

Call log:
  - Expect "toBeVisible" getByRole('button', { name: /ใบขนฯ?ถ่ายลำ/ }) with timeout 5000ms
  - waiting for getByRole('button', { name: /ใบขนฯ?ถ่ายลำ/ })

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
  - navigation "breadcrumb": Master Sea Cargo Manifest (Outbound) / View Master Sea Cargo Manifest (Outbound)
  - button "ย้อนกลับ":
    - img "arrow-left"
  - heading "View Master Sea Cargo Manifest (Outbound)" [level=1]
  - button "Cargo Manifest"
  - button "Refresh":
    - img "reload"
    - text: Refresh
  - button "XML":
    - img "file-text"
    - text: XML
  - strong: สรุป MMAN ขาออก / การตัดบัญชี
  - text: Summary · Matching ใบขนขาออก Reference No. DF-MMAN261215000114 Receive Control No. (RCN) 22691203100000011 Vessel / Voyage KUO JANE · KM005E Departure Date (ETD) 19-12-2026 17:00 Port of Loading THLCH · Laem Chabang Container Operator TIFFA EDI SERVICES CO., LTD. B/L / ตู้ 1 / 0 Gross Weight รวม 500.000 KGM
  - table:
    - rowgroup:
      - row "Item No. Master Bill of Lading Cargo Movement Status Customs Response":
        - columnheader "Item No.":
          - text: Item No.
          - button "search":
            - img "search"
        - columnheader "Master Bill of Lading":
          - text: Master Bill of Lading
          - button "search":
            - img "search"
        - columnheader "Cargo Movement":
          - text: Cargo Movement
          - button "search":
            - img "search"
        - columnheader "Status":
          - text: Status
          - button "filter":
            - img "filter"
        - columnheader "Customs Response":
          - text: Customs Response
          - button "search":
            - img "search"
    - rowgroup:
      - row "1 SQAOMXO2VXFIWW O — Other Draft -":
        - cell "1"
        - cell "SQAOMXO2VXFIWW"
        - cell "O — Other"
        - cell "Draft":
          - button "Draft"
        - cell "-"
  - strong: RCN อ้างอิง VSED ที่ Accepted
  - text: "22691203100000011"
  - strong: Container Operator มีใน SAOPER
  - text: 0105542003108 · 000000
  - strong: อยู่ในกรอบแก้ไข 48 ชม. หลัง ETD
  - text: ยังไม่ถึง ETD 19-12-2026 17:00 · กรอบ 48 ชม. ยังไม่เริ่ม
  - group "ลำดับการทำ MMAN":
    - button "ย้อนกลับ":
      - img "arrow-left"
      - text: ย้อนกลับ
  - complementary:
    - heading "ข้อมูลคงที่" [level=2]
    - text: "Reference No.:"
    - strong: DF-MMAN261215000114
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
        - listitem: Draft 15-12-2026 09:24 Master Sea Cargo Manifest Created.
    - button "ตรวจสอบความถูกต้อง MMAN" [disabled]
    - status: "ตรวจสอบล่าสุด: - ผลการตรวจสอบ: -"
```

# Test source

```ts
  44  |     await goStep(page, 'รายการ B/L');
  45  |     const no = uniqueBL('E');
  46  |     const cont = isoContainer();
  47  |     await addBLWith(page, { no, weight: '2000' }, { manual: [cont] });
  48  |     await saveMgt(page);
  49  |     await goStep(page, 'ตู้สินค้าใน B/L');
  50  |     await rowAction(page, rowOf(page, cont), 'Edit');
  51  |     const dlg = page.locator('.ant-modal-content:visible').last();
  52  |     // a container added by hand stays editable: change its Goods Cargo Type and save
  53  |     const cargo = dlg.locator('input[id*=cargoType]').first();
  54  |     await expect(cargo).toBeEnabled();
  55  |     await cargo.click({ force: true });
  56  |     await cargo.fill('7');
  57  |     await page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option:visible').first().click();
  58  |     await dlg.getByRole('button', { name: /^(save\s*)?บันทึก$/ }).click();
  59  |     await expect(dlg).toBeHidden({ timeout: 10000 });
  60  |     await saveMgt(page);
  61  |     await expect(rowOf(page, cont)).toContainText(/7 - /);
  62  |   });
  63  | 
  64  |   // @tc_id 69E-MMAN-027 @req_code FR-MM-05
  65  |   test('69E-MMAN-027: ทดสอบการลบตู้สินค้าออกจาก B/L', async ({ page }) => {
  66  |     await login(page);
  67  |     await createDraft(page, RCN_IN);
  68  |     await goStep(page, 'รายการ B/L');
  69  |     const no = uniqueBL('X');
  70  |     const [cont] = await addBLWith(page, { no, weight: '700' }, { clis: 1 });
  71  |     await saveMgt(page);
  72  |     await expect(rowOf(page, no)).toContainText('1 ตู้');
  73  |     // edit the B/L, move the container back out of it (→), save
  74  |     await rowAction(page, rowOf(page, no), 'แก้ไข B/L');
  75  |     await expect(modal(page)).toBeVisible();
  76  |     const m = modal(page);
  77  |     await m.getByRole('tab', { name: /ตู้สินค้า/ }).click();
  78  |     await m.getByRole('button', { name: new RegExp(`^${cont}`) }).first().click();
  79  |     await m.locator('button').filter({ hasText: /^\s*1\s*$/ }).last().click();
  80  |     // "นำตู้สินค้าออกจาก B/L ใช่หรือไม่? จำนวน 1 รายการ"
  81  |     const ask = alertBox(page).filter({ hasText: /นำตู้สินค้าออกจาก B\/L/ });
  82  |     await expect(ask).toBeVisible();
  83  |     await ask.getByRole('button', { name: 'ยืนยัน' }).click();
  84  |     await expect(m.getByRole('tab', { name: /ตู้สินค้า\s*0/ })).toBeVisible();
  85  |     await m.getByRole('button', { name: /บันทึก B\/L/ }).click();
  86  |     await expect(modal(page)).toBeHidden({ timeout: 15000 });
  87  |     await saveMgt(page);
  88  |     await expect(rowOf(page, no)).toContainText('0 ตู้');
  89  |     // the container itself is still in CLIS (it is offered again in ตู้สินค้ากลาง)
  90  |     await rowAction(page, rowOf(page, no), 'แก้ไข B/L');
  91  |     await modal(page).getByRole('tab', { name: /ตู้สินค้า/ }).click();
  92  |     await modal(page).getByRole('button', { name: 'ดึงจาก CLIS' }).click();
  93  |     // ตู้สินค้ากลาง is paged (all CLIS containers of the RCN): search it for the container
  94  |     const central = modal(page).locator('[aria-label="ค้นหา ตู้สินค้ากลาง"]');
  95  |     await modal(page).getByRole('textbox', { name: 'ค้นหา ตู้สินค้ากลาง' }).fill(cont);
  96  |     await central.getByRole('button', { name: 'ค้นหา', exact: true }).click();
  97  |     await expect(modal(page).getByRole('button', { name: new RegExp(`^${cont}`) })).toBeVisible({ timeout: 20000 });
  98  |   });
  99  | 
  100 |   // @tc_id 69E-MMAN-028 @req_code FR-MM-05
  101 |   test('69E-MMAN-028: ทดสอบการป้องกันการแก้ไขข้อมูลตู้สินค้าที่ดึงมาจาก CLIS', async ({ page }) => {
  102 |     await login(page);
  103 |     await createDraft(page, RCN_IN);
  104 |     await goStep(page, 'รายการ B/L');
  105 |     const [cont] = await addBLWith(page, { no: uniqueBL('P'), weight: '600' }, { clis: 1 });
  106 |     await saveMgt(page);
  107 |     await goStep(page, 'ตู้สินค้าใน B/L');
  108 |     test.info().annotations.push({ type: 'evidence', description: await expectClisContainerLocked(page, await containerRow(page, cont)) });
  109 |   });
  110 | 
  111 |   // @tc_id 69E-MMAN-029 @req_code FR-MM-06
  112 |   test('69E-MMAN-029: ทดสอบการตรวจสอบเงื่อนไขกรอบเวลา 48 ชม. หลังเรือเข้า', async ({ page }) => {
  113 |     // a manifest whose ETA was weeks ago: the 48-hour window is over
  114 |     await openSummary(page, td('69E-MMAN-029', 'RCN'), td('69E-MMAN-029', 'Voyage'));
  115 |     const card = checkCard(page, /กรอบแก้ไข 48 ชม\./);
  116 |     await expect(card).toBeVisible();
  117 |     await expect(card).toHaveClass(/failure/);
  118 |     await expect(card).toContainText(/เหลือ 0 ชม\. 0 น\./);
  119 |   });
  120 | 
  121 |   // @tc_id 69E-MMAN-030 @req_code FR-MM-06
  122 |   test('69E-MMAN-030: ทดสอบการแสดงรายการตรวจสอบ 4 ข้อในหน้าสรุป', async ({ page }) => {
  123 |     await openSummary(page, 'HDVJ000000017', 'KM005M');
  124 |     const cards = page.locator('[class*=checkCard]');
  125 |     for (const t of [/RCN/, /Container Operator/, /CLIS/, /48 ชม\./]) {
  126 |       await expect(cards.filter({ has: page.locator('strong', { hasText: t }) }), `ต้องมีรายการตรวจสอบ ${t}`).toHaveCount(1);
  127 |     }
  128 |     await expect(cards).toHaveCount(4);
  129 |     for (const c of await cards.all()) await expect(c).toHaveClass(/success|failure/);
  130 |   });
  131 | 
  132 |   // @tc_id 69E-MMAN-031 @req_code FR-MM-06
  133 |   test('69E-MMAN-031: ทดสอบฟังก์ชัน ตัดบัญชี ในโหมดขาเข้า', async ({ page }) => {
  134 |     await openSummary(page, 'HDVJ000000017', 'KM005M');
  135 |     await expect(page.getByText('สรุป MMAN ขาเข้า / การตัดบัญชี')).toBeVisible();
  136 |     await expect(page.getByRole('button', { name: /ตัดบัญชี$/ }).filter({ hasNotText: 'สรุป' })).toBeVisible();
  137 |   });
  138 | 
  139 |   // @tc_id 69E-MMAN-032 @req_code FR-MM-06
  140 |   test('69E-MMAN-032: ทดสอบฟังก์ชัน ใบขนฯถ่ายลำ ในโหมดขาออก', async ({ page }) => {
  141 |     await openList(page, 'outbound');
  142 |     await rowAction(page, rows(page).first(), 'View');
  143 |     await goStep(page, 'สรุป / ตัดบัญชี');
> 144 |     await expect(page.getByRole('button', { name: /ใบขนฯ?ถ่ายลำ/ })).toBeVisible();
      |                                                                      ^ Error: expect(locator).toBeVisible() failed
  145 |   });
  146 | });
  147 | 
```