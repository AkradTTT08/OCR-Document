# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_061_069.spec.ts >> Vessel Schedule — ตรวจสอบความถูกต้อง และ Timeline >> 69E-VSED-061: ทดสอบความถูกต้องของ XML ที่สร้างจากการตรวจสอบ
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_061_069.spec.ts:23:3

# Error details

```
Error: รูปแบบวันที่/เวลาใน XML ต้องตรงกับ XML จากหน้า MGT

expect(received).toEqual(expected) // deep equality

- Expected  - 2
+ Received  + 9

  Array [
    "0105542003108",
-   "2026-12-20",
-   "2026-12-20",
+   "20261220",
+   "10000000",
+   "20261220",
+   "10000000",
+   "0105542003108",
+   "20261220",
+   "10000000",
+   "20261220",
+   "10000000",
  ]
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
            - text: Edit Vessel Schedule
          - generic [ref=f2e111]:
            - generic [ref=f2e112]:
              - button "ย้อนกลับ" [ref=f2e113] [cursor=pointer]:
                - img "arrow-left" [ref=f2e114]
              - heading "Edit Vessel Schedule" [level=1] [ref=f2e117]
            - generic [ref=f2e118]:
              - button "XML" [ref=f2e119] [cursor=pointer]:
                - img "file-text" [ref=f2e121]
              - button "ยกเลิก" [ref=f2e125] [cursor=pointer]
              - button "บันทึก" [ref=f2e127] [cursor=pointer]
              - button "ส่งข้อมูล" [ref=f2e129] [cursor=pointer]
          - generic [ref=f2e131]:
            - generic [ref=f2e132]:
              - region "ข้อมูลเรือ" [ref=f2e134]:
                - heading "flag ข้อมูลเรือ Vessel Schedule — Control Section" [level=2] [ref=f2e135]:
                  - img "flag" [ref=f2e136]
                  - generic [ref=f2e139]: ข้อมูลเรือ
                  - generic [ref=f2e140]: Vessel Schedule — Control Section
                - generic [ref=f2e141]:
                  - generic [ref=f2e143]:
                    - generic "Processing Indicator" [ref=f2e144]: Processing Indicator *
                    - generic [ref=f2e149]:
                      - combobox [ref=f2e151]
                      - generic "23 - Import" [ref=f2e152]
                  - generic [ref=f2e158]:
                    - generic [ref=f2e159]: Vessel Name *
                    - textbox "กรอกข้อมูล" [ref=f2e161]: SPECTRA QA Q1V4Z
                    - generic [ref=f2e162]: 16/35
                  - generic [ref=f2e164]:
                    - generic [ref=f2e165]: Callsign *
                    - textbox "กรอกข้อมูล" [ref=f2e167]: SQAQ1V4Z
                    - generic [ref=f2e168]: 8/35
                  - generic [ref=f2e170]:
                    - generic "Type of Transport" [ref=f2e171]:
                      - generic [ref=f2e172]: Type of Transport *
                      - generic [ref=f2e173] [cursor=pointer]:
                        - checkbox "มีสินค้า" [ref=f2e175]
                        - generic [ref=f2e177]: มีสินค้า
                    - generic [ref=f2e181]:
                      - combobox [ref=f2e183]
                      - generic "1 - เรือหรือรถไฟ Container" [ref=f2e184]
                  - generic [ref=f2e190]:
                    - generic [ref=f2e191]: Ship Agent *
                    - textbox "กรอกข้อมูล" [ref=f2e193]: "0105542003108"
                    - generic [ref=f2e194]: 13/17
                  - generic [ref=f2e196]:
                    - generic [ref=f2e197]: Ship Agent Branch *
                    - textbox "กรอกข้อมูล" [ref=f2e199]: "000000"
                    - generic [ref=f2e200]: 6/6
                  - generic [ref=f2e202]:
                    - generic "Nationality / Flag" [ref=f2e203]: Nationality / Flag *
                    - generic [ref=f2e208]:
                      - combobox [ref=f2e210]
                      - generic "TH - THAILAND" [ref=f2e211]
                  - generic [ref=f2e217]:
                    - generic [ref=f2e218]: Master Name *
                    - textbox "กรอกข้อมูล" [ref=f2e220]: SPECTRA QA MASTER
                    - generic [ref=f2e221]: 17/70
                  - generic [ref=f2e223]:
                    - generic [ref=f2e224]: Net Tonnage *
                    - textbox "กรอกข้อมูล" [ref=f2e226]: 1,000.000
                    - generic [ref=f2e227]: 7/14
                  - generic [ref=f2e229]:
                    - generic [ref=f2e230]: Gross Tonnage *
                    - textbox "กรอกข้อมูล" [ref=f2e232]: 1,000.000
                    - generic [ref=f2e233]: 7/14
                  - generic [ref=f2e235]:
                    - generic [ref=f2e236]: Dead Weight Tonnage *
                    - textbox "กรอกข้อมูล" [ref=f2e238]: 1,000.000
                    - generic [ref=f2e239]: 7/14
                  - generic [ref=f2e241]:
                    - generic [ref=f2e242]: Ship IMO Number
                    - textbox "กรอกข้อมูล" [ref=f2e243]: N/A
                    - generic [ref=f2e244]: 3/10
                - separator [ref=f2e245]
                - 'heading "environment ท่าที่ขนถ่าย / รับบรรทุก Port of Call — 1 เที่ยวเรือ : 1 ท่า" [level=2] [ref=f2e246]':
                  - img "environment" [ref=f2e247]
                  - generic [ref=f2e250]: ท่าที่ขนถ่าย / รับบรรทุก
                  - generic [ref=f2e251]: "Port of Call — 1 เที่ยวเรือ : 1 ท่า"
                - generic [ref=f2e252]:
                  - generic [ref=f2e254]:
                    - generic "Message Function" [ref=f2e255]: Message Function *
                    - generic [ref=f2e260]:
                      - combobox [disabled] [ref=f2e262]
                      - generic "2 - Pre Arrival" [ref=f2e263]
                  - generic [ref=f2e265]:
                    - generic [ref=f2e266]: Voyage Number *
                    - textbox "กรอกข้อมูล" [ref=f2e268]: QQ1V4ZN
                    - generic [ref=f2e269]: 7/17
                - generic [ref=f2e270]:
                  - generic [ref=f2e272]:
                    - generic "Port of Discharge" [ref=f2e273]: Port of Discharge *
                    - generic [ref=f2e278]:
                      - combobox [ref=f2e280]
                      - generic "THLCH - Laem Chabang" [ref=f2e281]
                  - generic [ref=f2e287]:
                    - generic [ref=f2e288]: Expected to Arrival Date *
                    - generic [ref=f2e291]:
                      - textbox "กรอกข้อมูล" [ref=f2e292]: 20-12-2026
                      - generic:
                        - img "calendar"
                      - button [ref=f2e293] [cursor=pointer]:
                        - img "close-circle" [ref=f2e294]
                  - generic [ref=f2e298]:
                    - generic [ref=f2e299]: Expected to Arrival Time *
                    - generic [ref=f2e302]:
                      - textbox "กรอกข้อมูล" [ref=f2e303]: 10:00
                      - generic:
                        - img "clock-circle"
                      - button [ref=f2e304] [cursor=pointer]:
                        - img "close-circle" [ref=f2e305]
                  - generic [ref=f2e309]:
                    - generic "Last Port" [ref=f2e310]: Last Port *
                    - generic [ref=f2e315]:
                      - combobox [ref=f2e317]
                      - generic "SGSIN - Singapore" [ref=f2e318]
                  - generic [ref=f2e324]:
                    - generic "Berth Number" [ref=f2e325]: Berth Number *
                    - generic [ref=f2e330]:
                      - combobox [ref=f2e332]
                      - generic "LCBA0 - LAEMCHABANG A 0" [ref=f2e333]
                  - generic [ref=f2e339]:
                    - generic [ref=f2e340]: Estimate to Berth Date *
                    - generic [ref=f2e343]:
                      - textbox "กรอกข้อมูล" [ref=f2e344]: 20-12-2026
                      - generic:
                        - img "calendar"
                      - button [ref=f2e345] [cursor=pointer]:
                        - img "close-circle" [ref=f2e346]
                  - generic [ref=f2e350]:
                    - generic [ref=f2e351]: Estimate to Berth Time *
                    - generic [ref=f2e354]:
                      - textbox "กรอกข้อมูล" [ref=f2e355]: 10:00
                      - generic:
                        - img "clock-circle"
                      - button [ref=f2e356] [cursor=pointer]:
                        - img "close-circle" [ref=f2e357]
                  - generic [ref=f2e361]:
                    - generic "Next Port" [ref=f2e362]: Next Port *
                    - generic [ref=f2e367]:
                      - combobox [ref=f2e369]
                      - generic "THBKK - Bangkok" [ref=f2e370]
                  - generic [ref=f2e376]:
                    - generic [ref=f2e377]: Number of Containers
                    - textbox "กรอกข้อมูล" [ref=f2e378]
                    - generic [ref=f2e379]: 0/6
                  - generic [ref=f2e381]:
                    - generic [ref=f2e382]: Total Gross Weight *
                    - textbox "กรอกข้อมูล" [ref=f2e384]: 5,000.000
                    - generic [ref=f2e385]: 7/11
                  - generic [ref=f2e387]:
                    - generic "Total Gross Weight Unit" [ref=f2e388]: Total Gross Weight Unit *
                    - generic [ref=f2e393]:
                      - combobox [ref=f2e395]
                      - generic "KGM - Kilogram" [ref=f2e396]
                  - generic [ref=f2e402]:
                    - generic "ส่งข้อมูลให้ (ตาม Berth Number)" [ref=f2e403]
                    - generic [ref=f2e405]:
                      - generic [ref=f2e406]: TCD
                      - generic [ref=f2e407]: MD
                      - generic [ref=f2e408]: Port
              - group "ลำดับการทำ VSED" [ref=f2e409]:
                - generic [ref=f2e410]: ผู้ใช้สามารถกด Tab เพื่อย้ายไปยังช่องถัดไป
                - button "ถัดไป" [ref=f2e412] [cursor=pointer]:
                  - img "arrow-right" [ref=f2e414]
            - complementary [ref=f2e417]:
              - generic [ref=f2e419]:
                - heading "ข้อมูลคงที่" [level=2] [ref=f2e420]
                - generic [ref=f2e421]:
                  - generic [ref=f2e422]: "Reference No.:"
                  - strong [ref=f2e423]: DF-VS261215000032
                - generic [ref=f2e424]:
                  - generic [ref=f2e425]: "Receive Control No.:"
                  - strong [ref=f2e426]: "-"
                - generic [ref=f2e427]:
                  - generic [ref=f2e428]: "Cancel Reference No.:"
                  - strong [ref=f2e429]: "-"
                - heading "ลำดับการทำ VSED" [level=2] [ref=f2e430]
                - navigation "ลำดับการทำ VSED" [ref=f2e431]:
                  - button "ข้อมูลเรือ" [ref=f2e432] [cursor=pointer]
                  - button "สรุป" [ref=f2e433] [cursor=pointer]
                - generic [ref=f2e434]:
                  - generic [ref=f2e435]: "สถานะปัจจุบัน:"
                  - strong [ref=f2e436]: Draft
                - region "สถานะ VSED" [ref=f2e437]:
                  - list [ref=f2e439]:
                    - listitem [ref=f2e440]:
                      - generic "Draft" [ref=f2e442]:
                        - img "Draft" [ref=f2e443]
                      - generic [ref=f2e447]:
                        - generic [ref=f2e448]: 15-12-2026 02:22
                        - generic [ref=f2e449]: Vessel Schedule Created.
                - generic [ref=f2e450]:
                  - button "ตรวจสอบความถูกต้อง VSED" [ref=f2e451] [cursor=pointer]
                  - status [ref=f2e453]:
                    - generic [ref=f2e454]:
                      - generic [ref=f2e455]: "ผลการตรวจสอบ:"
                      - generic [ref=f2e456]: 15/12/2026 02:22 น.
                    - generic [ref=f2e457]:
                      - generic [ref=f2e458]: "ตรวจสอบล่าสุด:"
                      - generic [ref=f2e459]: ผ่าน
  - generic [ref=f2e460]:
    - dialog "ตรวจสอบความถูกต้อง VSED":
      - generic [ref=f2e461]:
        - button "Close" [ref=f2e462] [cursor=pointer]:
          - generic "Close" [ref=f2e463]:
            - img "close" [ref=f2e464]
        - generic [ref=f2e467]: ตรวจสอบความถูกต้อง VSED
        - generic [ref=f2e470]:
          - button "ตรวจสอบข้อมูลไม่ผ่าน (0)" [ref=f2e472]
          - generic [ref=f2e473]: ไม่มีรายการที่ไม่ผ่าน
        - button "ดู XML" [active] [ref=f2e479] [cursor=pointer]
```

# Test source

```ts
  1   | import { test, expect, Page } from '@playwright/test';
  2   | import {
  3   |   createVsedDraft, validateVsed, lastCheck, downloadXml, settle, openVsed, rows, clickChip, openRowTimeline, openOwnDraft, parseDmy,
  4   |   colTexts, filterColumn,
  5   | } from './vsed_helpers';
  6   | import { markKnownDefect } from './known_defects';
  7   | 
  8   | // a known defect of the system runs as test.fail() (see known_defects.ts)
  9   | test.beforeEach(async ({}, info) => markKnownDefect(info));
  10  | 
  11  | // Vessel Schedule — validation (FR-VS-09) and the status Timeline (FR-VS-10)
  12  | 
  13  | const P = 'vsed_inbound_';
  14  | 
  15  | /** Dates in a timeline, top to bottom. */
  16  | async function timelineDates(dlg: ReturnType<Page['locator']>): Promise<number[]> {
  17  |   const t = (await dlg.innerText()).replace(/\s+/g, ' ');
  18  |   return [...t.matchAll(/(\d{2}-\d{2}-\d{4} \d{2}:\d{2})/g)].map(m => parseDmy(m[1])!.getTime());
  19  | }
  20  | 
  21  | test.describe('Vessel Schedule — ตรวจสอบความถูกต้อง และ Timeline', () => {
  22  |   // @tc_id 69E-VSED-061 @req_code FR-VS-09
  23  |   test('69E-VSED-061: ทดสอบความถูกต้องของ XML ที่สร้างจากการตรวจสอบ', async ({ page, context }) => {
  24  |     const { ref } = await createVsedDraft(page);
  25  |     const mgt = await downloadXml(page, 'page');
  26  |     const dlg = await validateVsed(page);
  27  |     // ดู XML: a new tab, a download or the XML shown in the dialog
  28  |     const tab = context.waitForEvent('page', { timeout: 8000 }).catch(() => null);
  29  |     const file = page.waitForEvent('download', { timeout: 8000 }).catch(() => null);
  30  |     await dlg.getByRole('button', { name: /ดู XML/ }).click();
  31  |     const [p, d] = await Promise.all([tab, file]);
  32  |     let xml = '';
  33  |     if (d) { const c: Buffer[] = []; for await (const x of await d.createReadStream()) c.push(Buffer.from(x)); xml = Buffer.concat(c).toString('utf8'); }
  34  |     else if (p) { await p.waitForLoadState(); xml = await p.content(); }
  35  |     else xml = (await page.locator('.ant-modal-content:visible pre, .ant-modal-content:visible code, .ant-modal-content:visible textarea').allInnerTexts()).join('\n');
  36  |     expect(xml, 'กด "ดู XML" ในหน้าตรวจสอบแล้วต้องแสดง XML').toMatch(/<\?xml|<[A-Za-z]/);
  37  |     expect(xml).toContain(ref);
  38  |     const dates = (s: string) => [...s.matchAll(/>(\d{4}-?\d{2}-?\d{2}[T ]?[\d:]*)</g)].map(m => m[1]);
> 39  |     expect(dates(xml), 'รูปแบบวันที่/เวลาใน XML ต้องตรงกับ XML จากหน้า MGT').toEqual(dates(mgt.xml));
      |                                                                              ^ Error: รูปแบบวันที่/เวลาใน XML ต้องตรงกับ XML จากหน้า MGT
  40  |   });
  41  | 
  42  |   // @tc_id 69E-VSED-062 @req_code FR-VS-09
  43  |   test('69E-VSED-062: ตรวจสอบการบันทึกวันที่และเวลาที่ตรวจล่าสุด', async ({ page }) => {
  44  |     test.setTimeout(300_000);
  45  |     await createVsedDraft(page);
  46  |     await validateVsed(page);
  47  |     await page.keyboard.press('Escape');
  48  |     const first = await lastCheck(page);
  49  |     expect(first, 'ต้องแสดงวันที่และเวลาที่ตรวจล่าสุด').toMatch(/\d{2}\/\d{2}\/\d{4} \d{2}:\d{2}/);
  50  |     await page.waitForTimeout(61_000);
  51  |     await validateVsed(page);
  52  |     await page.keyboard.press('Escape');
  53  |     await settle(page, 1000);
  54  |     const second = await lastCheck(page);
  55  |     expect(second, 'กดตรวจใหม่แล้วเวลาต้องอัปเดต').not.toBe(first);
  56  |   });
  57  | 
  58  |   // @tc_id 69E-VSED-063 @req_code FR-VS-09
  59  |   test('69E-VSED-063: ตรวจสอบการบันทึกวันที่และเวลาที่ตรวจล่าสุดเมื่อกดปุ่มตรวจสอบความถูกต้อง VSED', async ({ page }) => {
  60  |     await createVsedDraft(page);
  61  |     const before = Date.now();
  62  |     await validateVsed(page);
  63  |     await page.keyboard.press('Escape');
  64  |     const t = await lastCheck(page);
  65  |     const when = parseDmy(t);
  66  |     expect(when, `อ่านเวลาตรวจล่าสุดไม่ได้: "${t}"`).not.toBeNull();
  67  |     expect(Math.abs(when!.getTime() - before), 'เวลาตรวจล่าสุดต้องเป็นเวลาที่เพิ่งกด').toBeLessThan(3 * 60_000);
  68  |   });
  69  | 
  70  |   // @tc_id 69E-VSED-064 @req_code FR-VS-09
  71  |   test('69E-VSED-064: ตรวจสอบการแจ้งเตือนเมื่อพบข้อมูลไม่ผ่านเกณฑ์ Mandatory ใน FF', async ({ page }) => {
  72  |     await createVsedDraft(page);
  73  |     await page.locator(`#input_text_${P}vessel_name`).fill('');
  74  |     const dlg = await validateVsed(page);
  75  |     const text = (await dlg.innerText()).replace(/\s+/g, ' ');
  76  |     const n = Number((text.match(/ไม่ผ่าน \((\d+)\)/) || ['', '0'])[1]);
  77  |     expect(n, `ลบ Vessel Name แล้วตรวจ ต้องพบช่องที่ไม่ผ่าน — ผล: "${text.slice(0, 160)}"`).toBeGreaterThan(0);
  78  |     expect(text).toMatch(/Vessel Name/i);
  79  |   });
  80  | 
  81  |   // @tc_id 69E-VSED-065 @req_code FR-VS-10
  82  |   test('69E-VSED-065: ทดสอบการแสดง Modal Timeline เมื่อคลิกสถานะ TCD/MD/Port', async ({ page }) => {
  83  |     await openVsed(page);
  84  |     await clickChip(page, 'Pre Arrival Accept');
  85  |     const row = rows(page).first();
  86  |     for (const [i, who] of [[0, 'TCD'], [1, 'MD'], [2, 'Port']] as const) {
  87  |       const dlg = await openRowTimeline(page, row, i);
  88  |       await expect(dlg).toContainText(new RegExp(`Timeline สถานะ ${who}`, 'i'));
  89  |       expect((await timelineDates(dlg)).length, `Timeline ${who} ต้องมีประวัติ`).toBeGreaterThan(0);
  90  |       await page.keyboard.press('Escape');
  91  |       await page.waitForTimeout(500);
  92  |     }
  93  |   });
  94  | 
  95  |   // @tc_id 69E-VSED-066 @req_code FR-VS-10
  96  |   test('69E-VSED-066: ทดสอบการเรียงลำดับสถานะใน Modal Timeline', async ({ page }) => {
  97  |     await openVsed(page);
  98  |     await clickChip(page, 'Pre Arrival Accept');
  99  |     let checked = 0;
  100 |     for (let i = 0; i < Math.min(8, await rows(page).count()) && checked < 3; i++) {
  101 |       const dlg = await openRowTimeline(page, rows(page).nth(i), 0);
  102 |       const d = await timelineDates(dlg);
  103 |       await page.keyboard.press('Escape');
  104 |       await page.waitForTimeout(400);
  105 |       if (d.length < 2) continue;
  106 |       expect(d, 'สถานะล่าสุดต้องอยู่บนสุด').toEqual([...d].sort((a, b) => b - a));
  107 |       checked++;
  108 |     }
  109 |     expect(checked, 'ต้องมีเอกสารที่มีประวัติหลายสถานะ').toBeGreaterThan(0);
  110 |   });
  111 | 
  112 |   // @tc_id 69E-VSED-067 @req_code FR-VS-10
  113 |   test('69E-VSED-067: ทดสอบการแสดงสถานะ Draft สีแดงใน Modal Timeline', async ({ page }) => {
  114 |     test.setTimeout(240_000);
  115 |     await openVsed(page);
  116 |     // a document edited after it was accepted: TCD is Draft again and it already has an RCN
  117 |     await filterColumn(page, 'TCD', ['Draft']);
  118 |     const rcn = await colTexts(page, 'RCN No./Reference No.');
  119 |     const idx = rcn.findIndex(r => /^\d{17}/.test(r));
  120 |     test.skip(idx < 0, 'BLOCKED: ไม่มีเอกสารที่ถูกแก้กลับเป็น Draft หลัง Accept/Reject (ต้องได้ผลตอบกลับจากกรมศุลฯ ก่อน ซึ่งระบบทดสอบส่งต่อไป Ezybus ไม่ได้)');
  121 |     const dlg = await openRowTimeline(page, rows(page).nth(idx), 0);
  122 |     const draft = dlg.getByText(/^Draft$/).first();
  123 |     const color = await draft.evaluate(e => getComputedStyle(e).color);
  124 |     const [r, g, b] = (color.match(/\d+/g) || []).map(Number);
  125 |     expect(r > 150 && g < 100 && b < 100, `Draft หลัง Accept ต้องเป็นสีแดง (ได้ ${color})`).toBe(true);
  126 |   });
  127 | 
  128 |   // @tc_id 69E-VSED-069 @req_code FR-VS-10
  129 |   test('69E-VSED-069: ตรวจสอบการแสดง Modal Timeline สำหรับรายการใหม่ (New Draft)', async ({ page }) => {
  130 |     const { ref } = await createVsedDraft(page);
  131 |     const row = await openOwnDraft(page, ref, '');
  132 |     const dlg = await openRowTimeline(page, row, 0);
  133 |     await expect(dlg).toContainText('Draft');
  134 |     await expect(dlg).toContainText('Vessel Schedule Created.');
  135 |     expect((await timelineDates(dlg)).length, 'รายการใหม่ต้องมีแค่สถานะเริ่มต้น').toBe(1);
  136 |   });
  137 | });
  138 | 
```