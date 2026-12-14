# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_053_060.spec.ts >> Vessel Schedule — ตรวจสอบข้อมูลก่อนบันทึก/ส่ง >> 69E-VSED-057: Negative: ตรวจสอบการกรอกข้อมูลผิดรูปแบบในขั้นตอนที่ 1
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_053_060.spec.ts:82:3

# Error details

```
Error: บันทึกชื่อเรือ "!!!@@@###" ได้โดยไม่แจ้ง Invalid Format

expect(received).toBe(expected) // Object.is equality

Expected: true
Received: false
```

# Page snapshot

```yaml
- generic [active] [ref=f2e1]:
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
                    - textbox "กรอกข้อมูล" [ref=f2e161]: "!!!@@@###"
                    - generic [ref=f2e162]: 9/35
                  - generic [ref=f2e164]:
                    - generic [ref=f2e165]: Callsign *
                    - textbox "กรอกข้อมูล" [ref=f2e167]: SQAQ1V3C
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
                    - textbox "กรอกข้อมูล" [ref=f2e268]: QQ1V3CN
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
                  - strong [ref=f2e423]: DF-VS261215000029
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
                        - generic [ref=f2e448]: 15-12-2026 02:21
                        - generic [ref=f2e449]: Vessel Schedule Created.
                - generic [ref=f2e450]:
                  - button "ตรวจสอบความถูกต้อง VSED" [ref=f2e451] [cursor=pointer]
                  - status [ref=f2e453]:
                    - generic [ref=f2e454]:
                      - generic [ref=f2e455]: "ผลการตรวจสอบ:"
                      - generic [ref=f2e456]: "-"
                    - generic [ref=f2e457]:
                      - generic [ref=f2e458]: "ตรวจสอบล่าสุด:"
                      - generic [ref=f2e459]: "-"
```

# Test source

```ts
  1   | import { test, expect, Page } from '@playwright/test';
  2   | import { login } from './spectra_auth';
  3   | import { createVsedDraft, vsedUrl, gotoRetry, settle, saveVsed, fillVessel, validateVsed, fieldCounter } from './vsed_helpers';
  4   | import { markKnownDefect } from './known_defects';
  5   | 
  6   | // a known defect of the system runs as test.fail() (see known_defects.ts)
  7   | test.beforeEach(async ({}, info) => markKnownDefect(info));
  8   | 
  9   | // Vessel Schedule — MGT page checks and validation (FR-VS-08, FR-VS-09)
  10  | 
  11  | const P = 'vsed_inbound_';
  12  | const warning = (page: Page) => page.locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-form-item-explain-error');
  13  | 
  14  | async function openAdd(page: Page) {
  15  |   await login(page);
  16  |   await gotoRetry(page, vsedUrl('inbound', '/mgt/add'));
  17  |   await expect(page.locator(`#input_text_${P}vessel_name`)).toBeVisible({ timeout: 30000 });
  18  | }
  19  | 
  20  | /** The field's own error, or a message naming it. */
  21  | async function expectFieldError(page: Page, label: RegExp, what: string) {
  22  |   const own = page.locator('.ant-form-item').filter({ hasText: label }).locator('.ant-form-item-explain-error');
  23  |   const named = warning(page).filter({ hasText: label });
  24  |   await expect(own.or(named).first(), what).toBeVisible({ timeout: 10000 });
  25  | }
  26  | 
  27  | test.describe('Vessel Schedule — ตรวจสอบข้อมูลก่อนบันทึก/ส่ง', () => {
  28  |   // @tc_id 69E-VSED-053 @req_code FR-VS-08
  29  |   test('69E-VSED-053: ตรวจสอบการแสดงผลของ Timeline และปุ่ม ตรวจสอบความถูกต้อง VSED', async ({ page }) => {
  30  |     await createVsedDraft(page);
  31  |     await expect(page.getByText(/สถานะปัจจุบัน:\s*Draft/)).toBeVisible();
  32  |     const tl = page.getByText('Vessel Schedule Created.');
  33  |     const btn = page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง VSED' });
  34  |     await expect(tl).toBeVisible();
  35  |     await expect(btn).toBeVisible();
  36  |     const [a, b] = [await tl.boundingBox(), await btn.boundingBox()];
  37  |     expect(b!.y, 'ปุ่มตรวจสอบต้องอยู่ใต้ Timeline').toBeGreaterThan(a!.y);
  38  |   });
  39  | 
  40  |   // @tc_id 69E-VSED-054 @req_code FR-VS-08
  41  |   test('69E-VSED-054: Negative: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลผิดรูปแบบในขั้นตอนที่ 1', async ({ page }) => {
  42  |     await openAdd(page);
  43  |     await fillVessel(page);
  44  |     // letters in a number field
  45  |     const net = page.locator(`#input_numberformat_${P}net_tonnage`);
  46  |     await net.fill('');
  47  |     await net.pressSequentially('ABC');
  48  |     expect(await net.inputValue(), 'ช่องตัวเลขต้องไม่รับตัวอักษร').not.toMatch(/[A-Z]/i);
  49  |     await saveVsed(page);
  50  |     await expect(warning(page).filter({ hasText: /Net Tonnage|กรอกข้อมูลไม่ครบ|ไม่ถูกต้อง/ }).first()).toBeVisible();
  51  |     expect(page.url(), 'ข้อมูลผิดรูปแบบต้องบันทึกไม่ได้').toContain('/mgt/add');
  52  |   });
  53  | 
  54  |   // @tc_id 69E-VSED-055 @req_code FR-VS-08
  55  |   test('69E-VSED-055: Negative: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลเกินขอบเขตในขั้นตอนที่ 1', async ({ page }) => {
  56  |     await openAdd(page);
  57  |     const name = page.locator(`#input_text_${P}vessel_name`);
  58  |     await name.fill('');
  59  |     await name.pressSequentially('V'.repeat(40));
  60  |     const v = await name.inputValue();
  61  |     // the box stops at 35 characters (counter "35 / 35"), or the save is refused with a message
  62  |     if (v.length > 35) {
  63  |       await fillVessel(page, { name: v });
  64  |       await saveVsed(page);
  65  |       await expectFieldError(page, /Vessel Name/, 'Vessel Name เกิน 35 ตัวอักษรต้องแจ้งเตือน');
  66  |     } else {
  67  |       expect(v.length).toBe(35);
  68  |       expect(await fieldCounter(page, name), 'ตัวนับต้องแสดง 35/35').toEqual({ n: 35, max: 35 });
  69  |     }
  70  |   });
  71  | 
  72  |   // @tc_id 69E-VSED-056 @req_code FR-VS-08
  73  |   test('69E-VSED-056: Negative: ตรวจสอบการแจ้งเตือน Error เมื่อข้อมูลในขั้นตอนที่ 2 ไม่ครบถ้วน', async ({ page }) => {
  74  |     // our own draft: clear a mandatory field and save — the save must name the empty field
  75  |     await createVsedDraft(page);
  76  |     await page.locator(`#input_text_${P}master_name`).fill('');
  77  |     await saveVsed(page);
  78  |     await expectFieldError(page, /Master Name/, 'ต้องแจ้งว่า Master Name ยังไม่ได้กรอก');
  79  |   });
  80  | 
  81  |   // @tc_id 69E-VSED-057 @req_code FR-VS-08
  82  |   test('69E-VSED-057: Negative: ตรวจสอบการกรอกข้อมูลผิดรูปแบบในขั้นตอนที่ 1', async ({ page }) => {
  83  |     await openAdd(page);
  84  |     await fillVessel(page, { name: '!!!@@@###' });
  85  |     const kept = await page.locator(`#input_text_${P}vessel_name`).inputValue();
  86  |     await saveVsed(page);
  87  |     const saved = /\/mgt\/edit\//.test(page.url());
> 88  |     expect(!saved || kept !== '!!!@@@###', `บันทึกชื่อเรือ "!!!@@@###" ได้โดยไม่แจ้ง Invalid Format`).toBe(true);
      |                                                                                                       ^ Error: บันทึกชื่อเรือ "!!!@@@###" ได้โดยไม่แจ้ง Invalid Format
  89  |     if (!saved) await expectFieldError(page, /Vessel Name/, 'ต้องแจ้งรูปแบบ Vessel Name ไม่ถูกต้อง');
  90  |   });
  91  | 
  92  |   // @tc_id 69E-VSED-058 @req_code FR-VS-08
  93  |   test('69E-VSED-058: Negative: ตรวจสอบการกรอกข้อมูลเกินขอบเขตในขั้นตอนที่ 1', async ({ page }) => {
  94  |     await openAdd(page);
  95  |     const voyage = page.locator(`#input_text_${P}voyage_number`);
  96  |     const max = (await fieldCounter(page, voyage))?.max || 0;
  97  |     await voyage.pressSequentially('123456789012345678901');
  98  |     const v = await voyage.inputValue();
  99  |     test.info().annotations.push({ type: 'evidence', description: `Voyage Number รับได้สูงสุด ${max} ตัว (ตัวนับ) — พิมพ์ 21 ตัวแล้วช่องมี ${v.length} ตัว` });
  100 |     expect(v.length, 'Voyage Number ต้องไม่รับเกินขนาดที่กำหนด').toBeLessThanOrEqual(max || 17);
  101 |     // note: the test case assumes 10 digits; the screen (and the VSED flat file) allow 17
  102 |   });
  103 | 
  104 |   // @tc_id 69E-VSED-059 @req_code FR-VS-08
  105 |   test('69E-VSED-059: Negative: ตรวจสอบการสรุปข้อมูลขั้นตอนที่ 2 เมื่อข้อมูลไม่ครบถ้วน', async ({ page }) => {
  106 |     await createVsedDraft(page);
  107 |     // clear the ETA date and save: the saved document then misses a mandatory field
  108 |     await page.locator(`#date_${P}expected_arrival_date`).hover();
  109 |     await page.locator('.ant-picker').filter({ has: page.locator(`#date_${P}expected_arrival_date`) }).locator('.ant-picker-clear').click();
  110 |     await saveVsed(page);
  111 |     const blocked = await warning(page).filter({ hasText: /Expected to Arrival Date/ }).count();
  112 |     const dlg = await validateVsed(page);
  113 |     const text = (await dlg.innerText()).replace(/\s+/g, ' ');
  114 |     expect(blocked > 0 || /Expected to Arrival|ETA/i.test(text),
  115 |       `ลบ ETA Date แล้วต้องแจ้ง Required field และระบุช่อง — ผลตรวจ: "${text.slice(0, 160)}"`).toBe(true);
  116 |   });
  117 | 
  118 |   // @tc_id 69E-VSED-060 @req_code FR-VS-09
  119 |   test('69E-VSED-060: ทดสอบการตรวจสอบความถูกต้อง VSED', async ({ page }) => {
  120 |     await createVsedDraft(page);
  121 |     const dlg = await validateVsed(page);
  122 |     await expect(dlg).toContainText(/ตรวจสอบข้อมูลไม่ผ่าน \(\d+\)/);
  123 |     await page.keyboard.press('Escape');
  124 |     await expect(page.locator('body')).toContainText(/ผลการตรวจสอบ:\s*\d{2}\/\d{2}\/\d{4} \d{2}:\d{2}/);
  125 |     await expect(page.locator('body')).toContainText(/ตรวจสอบล่าสุด:\s*(ผ่าน|ไม่ผ่าน)/);
  126 |   });
  127 | });
  128 | 
```