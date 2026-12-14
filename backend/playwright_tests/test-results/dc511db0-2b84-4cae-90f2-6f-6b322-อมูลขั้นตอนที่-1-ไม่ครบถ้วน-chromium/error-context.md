# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_044_052.spec.ts >> Vessel Schedule — ข้อมูลเรือ และสรุป >> 69E-VSED-051: ทดสอบการแจ้งเตือน Error เมื่อข้อมูลขั้นตอนที่ 1 ไม่ครบถ้วน
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_044_052.spec.ts:117:3

# Error details

```
Error: ยังไม่บันทึกต้องสรุปข้อมูลไม่ได้

expect(locator).toHaveCount(expected) failed

Locator:  getByText('Summary before Submit')
Expected: 0
Received: 1
Timeout:  5000ms

Call log:
  - ยังไม่บันทึกต้องสรุปข้อมูลไม่ได้ getByText('Summary before Submit') with timeout 5000ms
  - waiting for getByText('Summary before Submit')
    14 × locator resolved to 1 element
       - unexpected value "1"

```

# Page snapshot

```yaml
- generic [ref=f2e1]:
  - alert [ref=f2e2]
  - generic [ref=f2e4]:
    - complementary [ref=f2e6]:
      - generic [ref=f2e7]:
        - generic [ref=f2e8]:
          - generic [ref=f2e9] [cursor=pointer]:
            - img "logo" [ref=f2e10]
            - generic [ref=f2e11]: EzySuite
          - button [ref=f2e12] [cursor=pointer]:
            - img "menu-fold" [ref=f2e14]
        - generic [ref=f2e17]: MENU
        - menu [ref=f2e19]:
          - menuitem "home Home" [ref=f2e20] [cursor=pointer]:
            - img "home" [ref=f2e21]
            - generic [ref=f2e24]: Home
          - menuitem "System Control System Control" [ref=f2e26] [cursor=pointer]:
            - img "System Control" [ref=f2e27]
            - generic [ref=f2e28]: System Control
          - menuitem "CIS CIS" [ref=f2e30] [cursor=pointer]:
            - img "CIS" [ref=f2e31]
            - generic [ref=f2e32]: CIS
          - menuitem "Master Reference File Master Reference File" [ref=f2e34] [cursor=pointer]:
            - img "Master Reference File" [ref=f2e35]
            - generic [ref=f2e36]: Master Reference File
          - menuitem "Declaration Declaration" [ref=f2e38] [cursor=pointer]:
            - img "Declaration" [ref=f2e39]
            - generic [ref=f2e40]: Declaration
          - menuitem "Smart Tools Smart Tools" [ref=f2e42] [cursor=pointer]:
            - img "Smart Tools" [ref=f2e43]
            - generic [ref=f2e44]: Smart Tools
          - menuitem "Open API Open API" [ref=f2e46] [cursor=pointer]:
            - img "Open API" [ref=f2e47]
            - generic [ref=f2e48]: Open API
          - menuitem "Manifest Manifest" [expanded] [ref=f2e50] [cursor=pointer]:
            - img "Manifest" [ref=f2e51]
            - generic [ref=f2e52]: Manifest
          - menu [ref=f2e54]:
            - menuitem "• Air Manifest" [ref=f2e55] [cursor=pointer]:
              - generic: •
              - generic [ref=f2e56]: Air Manifest
            - menuitem "• Sea Manifest" [expanded] [ref=f2e58] [cursor=pointer]:
              - generic: •
              - generic [ref=f2e59]: Sea Manifest
            - menu [ref=f2e61]:
              - menuitem "o Inbound (VSED)" [expanded] [ref=f2e62] [cursor=pointer]:
                - generic: o
                - generic [ref=f2e63]: Inbound (VSED)
              - menu [ref=f2e65]:
                - menuitem "▪ Vessel Schedule (Inbound)" [ref=f2e66] [cursor=pointer]:
                  - generic: ▪
                  - generic [ref=f2e67]: Vessel Schedule (Inbound)
                - menuitem "▪ Ship Agent Operator (Inbound)" [ref=f2e69] [cursor=pointer]:
                  - generic: ▪
                  - generic [ref=f2e70]: Ship Agent Operator (Inbound)
                - menuitem "▪ Container List (Inbound)" [ref=f2e72] [cursor=pointer]:
                  - generic: ▪
                  - generic [ref=f2e73]: Container List (Inbound)
                - menuitem "▪ Master Sea Cargo Manifest (Inbound)" [ref=f2e75] [cursor=pointer]:
                  - generic: ▪
                  - generic [ref=f2e76]: Master Sea Cargo Manifest (Inbound)
              - menuitem "o Outbound (VSED)" [ref=f2e78] [cursor=pointer]:
                - generic: o
                - generic [ref=f2e79]: Outbound (VSED)
              - menuitem "o Sending Port" [ref=f2e81] [cursor=pointer]:
                - generic: o
                - generic [ref=f2e82]: Sending Port
            - menuitem "• Car Manifest" [ref=f2e84] [cursor=pointer]:
              - generic: •
              - generic [ref=f2e85]: Car Manifest
        - generic [ref=f2e87]: Copyright © 2025 EzySuite by TIFFA EDI Services Co., Ltd. All rights reserved. Version (Click)
    - generic [ref=f2e89]:
      - banner [ref=f2e90]:
        - generic [ref=f2e92]:
          - generic [ref=f2e97]:
            - combobox [ref=f2e99]
            - generic "HECE - Customs Broker -" [ref=f2e100]
          - generic [ref=f2e101]: AT
          - strong [ref=f2e105]: Akrad TF
          - img "logo" [ref=f2e106] [cursor=pointer]
      - main [ref=f2e107]:
        - generic [ref=f2e108]:
          - navigation "breadcrumb" [ref=f2e109]:
            - generic [ref=f2e110]: Vessel Schedule /
            - text: Add Vessel Schedule
          - generic [ref=f2e111]:
            - generic [ref=f2e112]:
              - button "ย้อนกลับ" [ref=f2e113] [cursor=pointer]:
                - img "arrow-left" [ref=f2e114]
              - heading "Add Vessel Schedule" [level=1] [ref=f2e117]
            - generic [ref=f2e118]:
              - button "XML" [disabled] [ref=f2e119]:
                - generic:
                  - img "file-text"
              - button "ยกเลิก" [ref=f2e120] [cursor=pointer]
              - button "บันทึก" [ref=f2e122] [cursor=pointer]
          - generic [ref=f2e124]:
            - generic [ref=f2e125]:
              - region "สรุป" [ref=f2e127]:
                - heading "file-text สรุป Summary before Submit" [level=2] [ref=f2e128]:
                  - img "file-text" [ref=f2e129]
                  - generic [ref=f2e132]: สรุป
                  - generic [ref=f2e133]: Summary before Submit
                - generic [ref=f2e134]:
                  - generic [ref=f2e136]:
                    - generic [ref=f2e137]: Reference No.
                    - generic [ref=f2e138]: "-"
                  - generic [ref=f2e140]:
                    - generic [ref=f2e141]: Receive Control No.
                    - generic [ref=f2e142]: "-"
                  - generic [ref=f2e144]:
                    - generic [ref=f2e145]: Vessel Name / Callsign
                    - generic [ref=f2e146]: SQAQ1V01
                  - generic [ref=f2e148]:
                    - generic [ref=f2e149]: Voyage Number
                    - generic [ref=f2e150]: QQ1V01N
                  - generic [ref=f2e152]:
                    - generic [ref=f2e153]: Type of Transport
                    - generic [ref=f2e154]: 1 — เรือหรือรถไฟ Container · ไม่มีสินค้า
                  - generic [ref=f2e156]:
                    - generic [ref=f2e157]: Nationality / Flag
                    - generic [ref=f2e158]: TH — THAILAND
                  - generic [ref=f2e160]:
                    - generic [ref=f2e161]: Port of Discharge
                    - generic [ref=f2e162]: THLCH — Laem Chabang
                  - generic [ref=f2e164]:
                    - generic [ref=f2e165]: Expected to Arrival Date
                    - generic [ref=f2e166]: 20-12-2026 10:00
                  - generic [ref=f2e168]:
                    - generic [ref=f2e169]: Message Function
                    - generic [ref=f2e170]: 2 — Pre Arrival
                  - generic [ref=f2e172]:
                    - generic [ref=f2e173]: Last Port / Next Port
                    - generic [ref=f2e174]: SGSIN → THBKK
                  - generic [ref=f2e176]:
                    - generic [ref=f2e177]: Number of Containers
                    - generic [ref=f2e178]: "-"
                  - generic [ref=f2e180]:
                    - generic [ref=f2e181]: Total Gross Weight
                    - generic [ref=f2e182]: 5,000.000 KGM
                - table [ref=f2e184]:
                  - rowgroup [ref=f2e191]:
                    - row [ref=f2e192]:
                      - columnheader "ผู้รับข้อมูล" [ref=f2e193]
                      - columnheader "MessageType" [ref=f2e194]
                      - columnheader "ETA" [ref=f2e195]
                      - columnheader "สถานะปัจจุบัน" [ref=f2e196]
                      - columnheader "ข้อความตอบกลับ" [ref=f2e197]
                  - rowgroup [ref=f2e198]:
                    - row [ref=f2e199]:
                      - cell "กรมศุลกากร (TCD)" [ref=f2e200]
                      - cell "-" [ref=f2e201]
                      - cell "20-12-2026 10:00" [ref=f2e202]
                      - cell "-" [ref=f2e203]
                      - cell "-" [ref=f2e204]
                    - row [ref=f2e205]:
                      - cell "กรมเจ้าท่า (MD)" [ref=f2e206]
                      - cell "-" [ref=f2e207]
                      - cell "20-12-2026 10:00" [ref=f2e208]
                      - cell "-" [ref=f2e209]
                      - cell "-" [ref=f2e210]
                    - row [ref=f2e211]:
                      - cell "การท่าเรือ" [ref=f2e212]
                      - cell "-" [ref=f2e213]
                      - cell "20-12-2026 10:00" [ref=f2e214]
                      - cell "-" [ref=f2e215]
                      - cell "-" [ref=f2e216]
              - group "ลำดับการทำ VSED" [ref=f2e217]:
                - button "ย้อนกลับ" [ref=f2e219] [cursor=pointer]:
                  - img "arrow-left" [ref=f2e220]
            - complementary [ref=f2e224]:
              - generic [ref=f2e226]:
                - heading "ข้อมูลคงที่" [level=2] [ref=f2e227]
                - generic [ref=f2e228]:
                  - generic [ref=f2e229]: "Reference No.:"
                  - strong [ref=f2e230]: "-"
                - generic [ref=f2e231]:
                  - generic [ref=f2e232]: "Receive Control No.:"
                  - strong [ref=f2e233]: "-"
                - generic [ref=f2e234]:
                  - generic [ref=f2e235]: "Cancel Reference No.:"
                  - strong [ref=f2e236]: "-"
                - heading "ลำดับการทำ VSED" [level=2] [ref=f2e237]
                - navigation "ลำดับการทำ VSED" [ref=f2e238]:
                  - button "ข้อมูลเรือ" [ref=f2e239] [cursor=pointer]
                  - button "สรุป" [active] [ref=f2e240] [cursor=pointer]
                - generic [ref=f2e241]:
                  - generic [ref=f2e242]: "สถานะปัจจุบัน:"
                  - strong [ref=f2e243]: "-"
                - region "สถานะ VSED" [ref=f2e244]:
                  - generic [ref=f2e245]: ไม่มีข้อมูล
                - generic [ref=f2e246]:
                  - button "ตรวจสอบความถูกต้อง VSED" [ref=f2e247] [cursor=pointer]
                  - status [ref=f2e249]:
                    - generic [ref=f2e250]:
                      - generic [ref=f2e251]: "ผลการตรวจสอบ:"
                      - generic [ref=f2e252]: "-"
                    - generic [ref=f2e253]:
                      - generic [ref=f2e254]: "ตรวจสอบล่าสุด:"
                      - generic [ref=f2e255]: "-"
```

# Test source

```ts
  28  | 
  29  | async function goSummary(page: Page) {
  30  |   await page.getByRole('button', { name: 'สรุป', exact: true }).click();
  31  |   await expect(page.getByText('Summary before Submit')).toBeVisible({ timeout: 15000 });
  32  |   await settle(page, 800);
  33  | }
  34  | 
  35  | test.describe('Vessel Schedule — ข้อมูลเรือ และสรุป', () => {
  36  |   // @tc_id 69E-VSED-044 @req_code FR-VS-07
  37  |   test('69E-VSED-044: ทดสอบการแสดงผลชื่อท่าเรือและ Berth Number เมื่อกลับมาแก้ไข', async ({ page }) => {
  38  |     const { ref } = await createVsedDraft(page);
  39  |     await gotoRetry(page, vsedUrl());
  40  |     await clickChip(page, 'Draft');
  41  |     await rowItem(page, rows(page).filter({ hasText: ref }).first(), 'Edit');
  42  |     await expect(page.locator(`#input_text_${P}vessel_name`)).toBeVisible({ timeout: 30000 });
  43  |     await settle(page, 1500);
  44  |     const uuid = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;
  45  |     for (const [id, want] of [[`${P}port_of_discharge`, 'THLCH - Laem Chabang'], [`${P}berth_number`, 'LCBA0'], [`${P}last_port_of_call`, 'SGSIN'], [`${P}next_port`, 'THBKK']]) {
  46  |       const t = await selectText(page, id).innerText();
  47  |       expect(t, `${id} ต้องแสดงชื่อ ไม่ใช่ UUID`).not.toMatch(uuid);
  48  |       expect(t).toContain(want);
  49  |     }
  50  |   });
  51  | 
  52  |   // @tc_id 69E-VSED-046 @req_code FR-VS-07
  53  |   test('69E-VSED-046: ตรวจสอบว่าระบบไม่แสดง Sender Registration ID ในหน้าจอการเพิ่ม/แก้ไขข้อมูลเรือ', async ({ page }) => {
  54  |     await openAdd(page);
  55  |     await expect(page.getByText(/Sender Registration/i)).toHaveCount(0);
  56  |     await createVsedDraft(page);
  57  |     await expect(page.getByText(/Sender Registration/i)).toHaveCount(0);
  58  |   });
  59  | 
  60  |   // @tc_id 69E-VSED-047 @req_code FR-VS-07
  61  |   test('69E-VSED-047: ตรวจสอบว่า Berth Number แสดงข้อมูลอิงตาม Port of Loading ที่เลือก', async ({ page }) => {
  62  |     await openAdd(page);
  63  |     // inbound: the berth list follows the Port of Discharge
  64  |     await expect(page.locator(`#${P}berth_number`), 'ก่อนเลือกท่าเรือ Berth ต้องเลือกไม่ได้').toBeDisabled();
  65  |     await selectIn(page, `${P}port_of_discharge`, 'THBKK - Bangkok');
  66  |     const bkk = await berthOptions(page);
  67  |     await selectIn(page, `${P}port_of_discharge`, 'THLCH - Laem Chabang');
  68  |     const lch = await berthOptions(page);
  69  |     expect(bkk.length).toBeGreaterThan(0);
  70  |     expect(lch.length).toBeGreaterThan(0);
  71  |     expect(lch, 'เปลี่ยนท่าเรือแล้วรายการ Berth ต้องเปลี่ยนตาม').not.toEqual(bkk);
  72  |     expect(lch.filter(b => bkk.includes(b)), 'Berth ของกรุงเทพต้องไม่อยู่ในรายการของแหลมฉบัง').toEqual([]);
  73  |     expect(lch.some(b => /LAEMCHABANG/i.test(b)), 'รายการของแหลมฉบังต้องมีท่า LAEMCHABANG').toBe(true);
  74  |     test.info().annotations.push({ type: 'evidence', description: `THBKK: ${bkk.join(', ')} | THLCH: ${lch.join(', ')}` });
  75  |   });
  76  | 
  77  |   // @tc_id 69E-VSED-048 @req_code FR-VS-07
  78  |   test('69E-VSED-048: ตรวจสอบความสัมพันธ์ของ Berth Number ตาม Port of Loading', async ({ page }) => {
  79  |     await openAdd(page);
  80  |     await selectIn(page, `${P}port_of_discharge`, 'THBKK - Bangkok');
  81  |     const bkk = await berthOptions(page);
  82  |     await selectIn(page, `${P}port_of_discharge`, 'THLCH - Laem Chabang');
  83  |     const lch = await berthOptions(page);
  84  |     expect(lch.length).toBeGreaterThan(0);
  85  |     // berths of another port must not be offered (UNITH - Unithai Shipyard is in Laem Chabang)
  86  |     expect(lch.filter(b => bkk.includes(b)), 'Berth ต้องเป็นของ Laem Chabang เท่านั้น').toEqual([]);
  87  |     expect(lch.filter(b => /LAEMCHABANG/i.test(b)).length, 'ต้องมีท่าของ Laem Chabang').toBeGreaterThan(0);
  88  |     test.info().annotations.push({ type: 'evidence', description: `THLCH: ${lch.join(', ')}` });
  89  |   });
  90  | 
  91  |   // @tc_id 69E-VSED-049 @req_code FR-VS-08
  92  |   test('69E-VSED-049: ทดสอบแท็บสรุปข้อมูลแบบอ่านอย่างเดียว', async ({ page }) => {
  93  |     await createVsedDraft(page);
  94  |     await goSummary(page);
  95  |     const card = page.locator('main').filter({ hasText: 'Summary before Submit' }).first();
  96  |     const editable = await page.locator('main input:visible:not([disabled]):not([readonly]), main textarea:visible:not([disabled]):not([readonly])')
  97  |       .evaluateAll(es => es.filter(e => !e.closest('header, .ant-layout-header, [class*=search]') && (e as HTMLInputElement).type !== 'checkbox').map(e => e.id || (e as HTMLInputElement).placeholder));
  98  |     expect(editable.filter(id => !/rc_select_0|ค้นหา/.test(id)), 'แท็บสรุปต้องไม่มีช่องให้แก้ไข').toEqual([]);
  99  |     await expect(card).toContainText('SPECTRA QA');
  100 |   });
  101 | 
  102 |   // @tc_id 69E-VSED-050 @req_code FR-VS-08
  103 |   test('69E-VSED-050: ทดสอบการแสดงผลประเภทข้อความตอบกลับสำหรับ Draft ที่ยังไม่ส่ง', async ({ page }) => {
  104 |     await createVsedDraft(page);
  105 |     await goSummary(page);
  106 |     for (const who of ['กรมศุลกากร (TCD)', 'กรมเจ้าท่า (MD)', 'การท่าเรือ']) {
  107 |       const row = page.locator('tr').filter({ hasText: who }).first();
  108 |       await expect(row, `ต้องมีรายการส่งข้อมูล ${who}`).toBeVisible();
  109 |       const cells = (await row.locator('td').allInnerTexts()).map(s => s.trim());
  110 |       expect(cells[1], `${who}: MessageType ต้องว่าง (ยังไม่ส่ง)`).toBe('-');
  111 |       expect(cells[cells.length - 1], `${who}: ข้อความตอบกลับต้องว่าง`).toBe('-');
  112 |       expect(cells.join(' ')).toContain('Draft');
  113 |     }
  114 |   });
  115 | 
  116 |   // @tc_id 69E-VSED-051 @req_code FR-VS-08
  117 |   test('69E-VSED-051: ทดสอบการแจ้งเตือน Error เมื่อข้อมูลขั้นตอนที่ 1 ไม่ครบถ้วน', async ({ page }) => {
  118 |     await openAdd(page);
  119 |     await fillVessel(page);
  120 |     await page.locator(`#input_text_${P}vessel_name`).fill('');
  121 |     await saveVsed(page);
  122 |     await expect(page.locator('.ant-message, .ant-notification, .alert-overlay:visible').filter({ hasText: /กรอกข้อมูลไม่ครบ|ให้ครบถ้วน/ }).first()).toBeVisible();
  123 |     await expect(page.locator('body')).toContainText(/Vessel Name/);
  124 |     expect(page.url(), 'ข้อมูลไม่ครบต้องบันทึกไม่ได้').toContain('/mgt/add');
  125 |     await dismissAlert(page);
  126 |     await page.getByRole('button', { name: 'สรุป', exact: true }).click();
  127 |     await settle(page, 1000);
> 128 |     await expect(page.getByText('Summary before Submit'), 'ยังไม่บันทึกต้องสรุปข้อมูลไม่ได้').toHaveCount(0);
      |                                                                                               ^ Error: ยังไม่บันทึกต้องสรุปข้อมูลไม่ได้
  129 |   });
  130 | 
  131 |   // @tc_id 69E-VSED-052 @req_code FR-VS-08
  132 |   test('69E-VSED-052: ตรวจสอบการแสดงสถานะ มีสินค้า/ไม่มีสินค้า ในแท็บสรุป', async ({ page }) => {
  133 |     test.setTimeout(300_000);
  134 |     await createVsedDraft(page, { haveItem: true });
  135 |     await goSummary(page);
  136 |     await expect(page.locator('main')).toContainText(/· มีสินค้า/);
  137 |     await createVsedDraft(page, { haveItem: false });
  138 |     await goSummary(page);
  139 |     await expect(page.locator('main')).toContainText(/ไม่มีสินค้า/);
  140 |   });
  141 | });
  142 | 
```