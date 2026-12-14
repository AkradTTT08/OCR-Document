# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_036_043.spec.ts >> Vessel Schedule — ปุ่มจัดการ ปฏิทิน และการเพิ่มข้อมูลเรือ >> 69E-VSED-039: ตรวจสอบสีของ Popup ข้อมูลเรือในปฏิทิน
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_036_043.spec.ts:111:3

# Error details

```
Error: คลิกเรือในปฏิทินแล้วไม่มี Popup ข้อมูลเรือ — ระบบเปิดหน้า "sea_manifest/inbound/vessel_schedule/mgt/view/01a207db-d2a7-7253-a048-b6639a7090ea" แทน

expect(received).toBeGreaterThan(expected)

Expected: > 0
Received:   0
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
            - text: View Vessel Schedule
          - generic [ref=f2e111]:
            - generic [ref=f2e112]:
              - button "ย้อนกลับ" [ref=f2e113] [cursor=pointer]:
                - img "arrow-left" [ref=f2e114]
              - heading "View Vessel Schedule" [level=1] [ref=f2e117]
            - generic [ref=f2e118]:
              - button "XML" [ref=f2e119] [cursor=pointer]:
                - img "file-text" [ref=f2e121]
              - button "Cancel" [ref=f2e125] [cursor=pointer]
          - generic [ref=f2e127]:
            - generic [ref=f2e128]:
              - region "ข้อมูลเรือ" [ref=f2e130]:
                - heading "flag ข้อมูลเรือ Vessel Schedule — Control Section" [level=2] [ref=f2e131]:
                  - img "flag" [ref=f2e132]
                  - generic [ref=f2e135]: ข้อมูลเรือ
                  - generic [ref=f2e136]: Vessel Schedule — Control Section
                - generic [ref=f2e137]:
                  - generic [ref=f2e139]:
                    - generic "Processing Indicator" [ref=f2e140]: Processing Indicator *
                    - generic [ref=f2e145]:
                      - combobox [disabled] [ref=f2e147]
                      - generic "23 - Import" [ref=f2e148]
                  - generic [ref=f2e150]:
                    - generic [ref=f2e151]: Vessel Name *
                    - textbox "กรอกข้อมูล" [disabled] [ref=f2e153]: OOCL AMERICA
                    - generic [ref=f2e154]: 12/35
                  - generic [ref=f2e156]:
                    - generic [ref=f2e157]: Callsign *
                    - textbox "กรอกข้อมูล" [disabled] [ref=f2e159]: VRWE8
                    - generic [ref=f2e160]: 5/35
                  - generic [ref=f2e162]:
                    - generic "Type of Transport" [ref=f2e163]:
                      - generic [ref=f2e164]: Type of Transport *
                      - generic [ref=f2e165]:
                        - generic:
                          - checkbox "มีสินค้า" [checked] [disabled]
                        - generic [ref=f2e166]: มีสินค้า
                    - generic [ref=f2e170]:
                      - combobox [disabled] [ref=f2e172]
                      - generic "1 - เรือหรือรถไฟ Container" [ref=f2e173]
                  - generic [ref=f2e175]:
                    - generic [ref=f2e176]: Ship Agent *
                    - textbox "กรอกข้อมูล" [disabled] [ref=f2e178]: "0105542003108"
                    - generic [ref=f2e179]: 13/17
                  - generic [ref=f2e181]:
                    - generic [ref=f2e182]: Ship Agent Branch *
                    - textbox "กรอกข้อมูล" [disabled] [ref=f2e184]: "000000"
                    - generic [ref=f2e185]: 6/6
                  - generic [ref=f2e187]:
                    - generic "Nationality / Flag" [ref=f2e188]: Nationality / Flag *
                    - generic [ref=f2e193]:
                      - combobox [disabled] [ref=f2e195]
                      - generic "SG - SINGAPORE" [ref=f2e196]
                  - generic [ref=f2e198]:
                    - generic [ref=f2e199]: Master Name *
                    - textbox "กรอกข้อมูล" [disabled] [ref=f2e201]: MS.PAPINPIKUN
                    - generic [ref=f2e202]: 13/70
                  - generic [ref=f2e204]:
                    - generic [ref=f2e205]: Net Tonnage *
                    - textbox "กรอกข้อมูล" [disabled] [ref=f2e207]: 10,000,000,000.000
                    - generic [ref=f2e208]: 14/14
                  - generic [ref=f2e210]:
                    - generic [ref=f2e211]: Gross Tonnage *
                    - textbox "กรอกข้อมูล" [disabled] [ref=f2e213]: 10,000,000,000.000
                    - generic [ref=f2e214]: 14/14
                  - generic [ref=f2e216]:
                    - generic [ref=f2e217]: Dead Weight Tonnage *
                    - textbox "กรอกข้อมูล" [disabled] [ref=f2e219]: 10,000,000,000.000
                    - generic [ref=f2e220]: 14/14
                  - generic [ref=f2e222]:
                    - generic [ref=f2e223]: Ship IMO Number
                    - textbox "กรอกข้อมูล" [disabled] [ref=f2e224]
                    - generic [ref=f2e225]: 0/10
                - separator [ref=f2e226]
                - 'heading "environment ท่าที่ขนถ่าย / รับบรรทุก Port of Call — 1 เที่ยวเรือ : 1 ท่า" [level=2] [ref=f2e227]':
                  - img "environment" [ref=f2e228]
                  - generic [ref=f2e231]: ท่าที่ขนถ่าย / รับบรรทุก
                  - generic [ref=f2e232]: "Port of Call — 1 เที่ยวเรือ : 1 ท่า"
                - generic [ref=f2e233]:
                  - generic [ref=f2e235]:
                    - generic "Message Function" [ref=f2e236]: Message Function *
                    - generic [ref=f2e241]:
                      - combobox [disabled] [ref=f2e243]
                      - generic "2 - Pre Arrival" [ref=f2e244]
                  - generic [ref=f2e246]:
                    - generic [ref=f2e247]: Voyage Number *
                    - textbox "กรอกข้อมูล" [disabled] [ref=f2e249]: OA013M
                    - generic [ref=f2e250]: 6/17
                - generic [ref=f2e251]:
                  - generic [ref=f2e253]:
                    - generic "Port of Discharge" [ref=f2e254]: Port of Discharge *
                    - generic [ref=f2e259]:
                      - combobox [disabled] [ref=f2e261]
                      - generic "THBKK - Bangkok" [ref=f2e262]
                  - generic [ref=f2e264]:
                    - generic [ref=f2e265]: Expected to Arrival Date *
                    - generic [ref=f2e268]:
                      - textbox "กรอกข้อมูล" [disabled] [ref=f2e269]: 01-12-2026
                      - generic:
                        - img "calendar"
                  - generic [ref=f2e271]:
                    - generic [ref=f2e272]: Expected to Arrival Time *
                    - generic [ref=f2e275]:
                      - textbox "กรอกข้อมูล" [disabled] [ref=f2e276]: 01:00
                      - generic:
                        - img "clock-circle"
                  - generic [ref=f2e278]:
                    - generic "Last Port" [ref=f2e279]: Last Port *
                    - generic [ref=f2e284]:
                      - combobox [disabled] [ref=f2e286]
                      - generic "SGSIN - Singapore" [ref=f2e287]
                  - generic [ref=f2e289]:
                    - generic "Berth Number" [ref=f2e290]: Berth Number *
                    - generic [ref=f2e295]:
                      - combobox [disabled] [ref=f2e297]
                      - generic "BK20A - ท่าเรือกรุงเทพ (ท่า 20 A)" [ref=f2e298]
                  - generic [ref=f2e300]:
                    - generic [ref=f2e301]: Estimate to Berth Date *
                    - generic [ref=f2e304]:
                      - textbox "กรอกข้อมูล" [disabled] [ref=f2e305]: 01-12-2026
                      - generic:
                        - img "calendar"
                  - generic [ref=f2e307]:
                    - generic [ref=f2e308]: Estimate to Berth Time *
                    - generic [ref=f2e311]:
                      - textbox "กรอกข้อมูล" [disabled] [ref=f2e312]: 01:00
                      - generic:
                        - img "clock-circle"
                  - generic [ref=f2e314]:
                    - generic "Next Port" [ref=f2e315]: Next Port *
                    - generic [ref=f2e320]:
                      - combobox [disabled] [ref=f2e322]
                      - generic "SGSIN - Singapore" [ref=f2e323]
                  - generic [ref=f2e325]:
                    - generic [ref=f2e326]: Number of Containers
                    - textbox "กรอกข้อมูล" [disabled] [ref=f2e327]: 100,000
                    - generic [ref=f2e328]: 6/6
                  - generic [ref=f2e330]:
                    - generic [ref=f2e331]: Total Gross Weight *
                    - textbox "กรอกข้อมูล" [disabled] [ref=f2e333]: 100,000.000
                    - generic [ref=f2e334]: 9/11
                  - generic [ref=f2e336]:
                    - generic "Total Gross Weight Unit" [ref=f2e337]: Total Gross Weight Unit *
                    - generic [ref=f2e342]:
                      - combobox [disabled] [ref=f2e344]
                      - generic "KGM - Kilogram" [ref=f2e345]
                  - generic [ref=f2e347]:
                    - generic "ส่งข้อมูลให้ (ตาม Berth Number)" [ref=f2e348]
                    - generic [ref=f2e350]:
                      - generic [ref=f2e351]: TCD
                      - generic [ref=f2e352]: MD
                      - generic [ref=f2e353]: Port
              - group "ลำดับการทำ VSED" [ref=f2e354]:
                - generic [ref=f2e355]: ผู้ใช้สามารถกด Tab เพื่อย้ายไปยังช่องถัดไป
                - button "ถัดไป" [ref=f2e357] [cursor=pointer]:
                  - img "arrow-right" [ref=f2e359]
            - complementary [ref=f2e362]:
              - generic [ref=f2e364]:
                - heading "ข้อมูลคงที่" [level=2] [ref=f2e365]
                - generic [ref=f2e366]:
                  - generic [ref=f2e367]: "Reference No.:"
                  - strong [ref=f2e368]: HDVJ700000055
                - generic [ref=f2e369]:
                  - generic [ref=f2e370]: "Receive Control No.:"
                  - strong [ref=f2e371]: "23691123100000006"
                - generic [ref=f2e372]:
                  - generic [ref=f2e373]: "Cancel Reference No.:"
                  - strong [ref=f2e374]: "-"
                - heading "ลำดับการทำ VSED" [level=2] [ref=f2e375]
                - navigation "ลำดับการทำ VSED" [ref=f2e376]:
                  - button "ข้อมูลเรือ" [ref=f2e377] [cursor=pointer]
                  - button "สรุป" [ref=f2e378] [cursor=pointer]
                - generic [ref=f2e379]:
                  - generic [ref=f2e380]: "สถานะปัจจุบัน:"
                  - strong [ref=f2e381]: Accept
                - region "สถานะ VSED" [ref=f2e382]:
                  - list [ref=f2e384]:
                    - listitem [ref=f2e385]:
                      - generic "Accept" [ref=f2e387]:
                        - img "Accept" [ref=f2e388]
                      - generic [ref=f2e393]:
                        - generic [ref=f2e394]: 25-11-2026 15:05
                        - generic [ref=f2e395]:
                          - text: "\"VESSEL/FLIGHT SCHEDULE (NEW) ACCEPT\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e396] [cursor=pointer]:
                            - img "info-circle" [ref=f2e397]
                    - listitem [ref=f2e401]:
                      - generic "Accept" [ref=f2e403]:
                        - img "Accept" [ref=f2e404]
                      - generic [ref=f2e409]:
                        - generic [ref=f2e410]: 25-11-2026 15:05
                        - generic [ref=f2e411]:
                          - text: "\"VESSEL/FLIGHT SCHEDULE (NEW) ACCEPT\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e412] [cursor=pointer]:
                            - img "info-circle" [ref=f2e413]
                    - listitem [ref=f2e417]:
                      - generic "Sent" [ref=f2e419]:
                        - img "Sent" [ref=f2e420]
                      - generic [ref=f2e425]:
                        - generic [ref=f2e426]: 25-11-2026 15:05
                        - generic [ref=f2e427]: VSED Document Sent.
                    - listitem [ref=f2e428]:
                      - generic "Draft" [ref=f2e430]:
                        - img "Draft" [ref=f2e431]
                      - generic [ref=f2e436]:
                        - generic [ref=f2e437]: 25-11-2026 15:00
                        - generic [ref=f2e438]: Vessel Schedule Updated.
                    - listitem [ref=f2e439]:
                      - generic "Accept" [ref=f2e441]:
                        - img "Accept" [ref=f2e442]
                      - generic [ref=f2e447]:
                        - generic [ref=f2e448]: 23-11-2026 17:10
                        - generic [ref=f2e449]:
                          - text: "\"VESSEL/FLIGHT SCHEDULE (NEW) ACCEPT\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e450] [cursor=pointer]:
                            - img "info-circle" [ref=f2e451]
                    - listitem [ref=f2e455]:
                      - generic "Accept" [ref=f2e457]:
                        - img "Accept" [ref=f2e458]
                      - generic [ref=f2e463]:
                        - generic [ref=f2e464]: 23-11-2026 17:03
                        - generic [ref=f2e465]:
                          - text: "\"VESSEL/FLIGHT SCHEDULE (NEW) ACCEPT\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e466] [cursor=pointer]:
                            - img "info-circle" [ref=f2e467]
                    - listitem [ref=f2e471]:
                      - generic "Sent" [ref=f2e473]:
                        - img "Sent" [ref=f2e474]
                      - generic [ref=f2e479]:
                        - generic [ref=f2e480]: 23-11-2026 17:03
                        - generic [ref=f2e481]: VSED Document Sent.
                    - listitem [ref=f2e482]:
                      - generic "Draft" [ref=f2e484]:
                        - img "Draft" [ref=f2e485]
                      - generic [ref=f2e489]:
                        - generic [ref=f2e490]: 23-11-2026 17:02
                        - generic [ref=f2e491]: Vessel Schedule Created.
                - generic [ref=f2e492]:
                  - button "ตรวจสอบความถูกต้อง VSED" [disabled] [ref=f2e493]
                  - status [ref=f2e494]:
                    - generic [ref=f2e495]:
                      - generic [ref=f2e496]: "ผลการตรวจสอบ:"
                      - generic [ref=f2e497]: "-"
                    - generic [ref=f2e498]:
                      - generic [ref=f2e499]: "ตรวจสอบล่าสุด:"
                      - generic [ref=f2e500]: "-"
```

# Test source

```ts
  24  |   await openVsed(page);
  25  |   await page.getByRole('button', { name: 'ปฏิทิน' }).click();
  26  |   await expect(page.locator('.calendar-event').first()).toBeVisible({ timeout: 20000 });
  27  |   await settle(page, 800);
  28  | }
  29  | 
  30  | const events = (page: Page) => page.locator('.calendar-event:visible');
  31  | const monthCount = async (page: Page) => Number(((await page.getByText(/เรือในเดือนนี้\s*\d+\s*ลำ/).innerText()).match(/(\d+)\s*ลำ/) || ['', '0'])[1]);
  32  | 
  33  | /** Pick a value in one of the calendar's filter boxes (Port of Discharge / Message Function / TCD Status). */
  34  | async function calendarFilter(page: Page, box: string, value: string) {
  35  |   const sel = page.locator(`.ant-select[aria-label="${box}"]`).first();
  36  |   await sel.click();
  37  |   const dd = page.locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden)').last();
  38  |   await expect(dd.locator('.ant-select-item-option').first()).toBeVisible({ timeout: 15000 });
  39  |   // typing the port code finds nothing (the box searches the hidden id, not the label):
  40  |   // note it as evidence and pick the option by scrolling the list instead
  41  |   await sel.locator('input').fill(value);
  42  |   await page.waitForTimeout(1200);
  43  |   const typed = await dd.locator('.ant-select-item-option').count();
  44  |   if (!typed) {
  45  |     test.info().annotations.push({ type: 'evidence', description: `พิมพ์ "${value}" ในตัวกรอง ${box} แล้วไม่พบตัวเลือก (ค้นด้วยรหัสท่าเรือไม่ได้) — เลือกจากรายการแทน` });
  46  |     await sel.locator('input').fill('');
  47  |     await page.waitForTimeout(800);
  48  |   }
  49  |   const opt = dd.locator(`.ant-select-item-option[title^="${value} "], .ant-select-item-option[title="${value}"]`).first();
  50  |   const holder = dd.locator('.rc-virtual-list-holder').first();
  51  |   const seen = new Set<string>();
  52  |   const hb = await holder.boundingBox();
  53  |   if (hb) await page.mouse.move(hb.x + 40, hb.y + 40);
  54  |   for (let i = 0; i < 80 && !(await opt.count()); i++) {
  55  |     for (const t of await dd.locator('.ant-select-item-option').evaluateAll(es => es.map(e => e.getAttribute('title') || ''))) seen.add(t);
  56  |     await page.mouse.wheel(0, 200);
  57  |     await page.waitForTimeout(120);
  58  |   }
  59  |   const thai = [...seen].filter(t => /^TH/.test(t));
  60  |   await expect(opt, `ตัวกรอง ${box} ไม่มี "${value}" — มีตัวเลือก ${seen.size} รายการ` +
  61  |     (thai.length ? ` (ท่าเรือไทย: ${thai.join(', ')})` : ' และไม่มีท่าเรือไทยเลย') + (typed ? '' : ', พิมพ์รหัสค้นหาไม่ได้')).toBeVisible({ timeout: 5000 });
  62  |   await opt.click();
  63  |   await page.keyboard.press('Escape');
  64  |   await settle(page, 2000);
  65  | }
  66  | 
  67  | async function calendarFilterCase(page: Page, tc: string) {
  68  |   const port = td(tc, 'Port');
  69  |   await openCalendar(page);
  70  |   const before = await monthCount(page);
  71  |   const all = (await events(page).allInnerTexts()).map(s => s.replace(/\s+/g, ' '));
  72  |   await calendarFilter(page, 'Port of Discharge', port);
  73  |   const after = await monthCount(page);
  74  |   const shown = (await events(page).allInnerTexts()).map(s => s.replace(/\s+/g, ' '));
  75  |   expect(after, `หลังกรอง Port ${port} ต้องเหลือเรือน้อยลง (${before} → ${after})`).toBeLessThan(before);
  76  |   expect(shown.length).toBeGreaterThan(0);
  77  |   // every vessel left really calls at that port: check them in the table
  78  |   for (const v of [...new Set(shown.map(s => s.split(' · ')[0]))].slice(0, 3)) {
  79  |     await gotoRetry(page, vsedUrl());
  80  |     await page.getByPlaceholder(/ค้นหาด้วย Vessel Name/).fill(v);
  81  |     await page.getByRole('button', { name: 'Search', exact: true }).click();
  82  |     await settle(page, 1500);
  83  |     const pods = await rows(page).evaluateAll(trs => trs.map(tr => (tr.querySelectorAll(':scope > td')[5]?.textContent || '').trim()));
  84  |     expect(pods, `เรือ ${v} ในปฏิทินต้องมีเที่ยวที่ Port ${port}`).toContain(port);
  85  |   }
  86  |   test.info().annotations.push({ type: 'evidence', description: `ก่อนกรอง ${before} ลำ (${all.length} รายการบนจอ) → ${after} ลำ` });
  87  | }
  88  | 
  89  | test.describe('Vessel Schedule — ปุ่มจัดการ ปฏิทิน และการเพิ่มข้อมูลเรือ', () => {
  90  |   // @tc_id 69E-VSED-036 @req_code FR-VS-05
  91  |   test('69E-VSED-036: ตรวจสอบปุ่มจัดการสำหรับสถานะ Close Vessel', async ({ page }) => {
  92  |     expect(kinds(await menuOf(page, 'Close Vessel')), 'Close Vessel ต้องมีเฉพาะ View, XML').toEqual(['View', 'XML']);
  93  |   });
  94  | 
  95  |   // @tc_id 69E-VSED-037 @req_code FR-VS-05
  96  |   test('69E-VSED-037: ตรวจสอบปุ่มจัดการสำหรับสถานะ Cancel', async ({ page }) => {
  97  |     expect(kinds(await menuOf(page, 'Cancel')), 'Cancel ต้องมีเฉพาะ View, XML').toEqual(['View', 'XML']);
  98  |   });
  99  | 
  100 |   // @tc_id 69E-VSED-038 @req_code FR-VS-06
  101 |   test('69E-VSED-038: ตรวจสอบการสลับมุมมองปฏิทิน', async ({ page }) => {
  102 |     await openCalendar(page);
  103 |     await expect(page.locator('thead th').filter({ hasText: 'VESSEL INFORMATION' })).toHaveCount(0);
  104 |     await expect(page.getByText(/เรือในเดือนนี้\s*\d+\s*ลำ/)).toBeVisible();
  105 |     expect(await events(page).count()).toBeGreaterThan(0);
  106 |     await page.getByRole('button', { name: 'ตาราง' }).click();
  107 |     await expect(rows(page).first()).toBeVisible({ timeout: 20000 });
  108 |   });
  109 | 
  110 |   // @tc_id 69E-VSED-039 @req_code FR-VS-06
  111 |   test('69E-VSED-039: ตรวจสอบสีของ Popup ข้อมูลเรือในปฏิทิน', async ({ page }) => {
  112 |     await openCalendar(page);
  113 |     const ev = events(page).first();
  114 |     const color = await ev.evaluate(e => getComputedStyle(e).color);
  115 |     await ev.hover();
  116 |     await page.waitForTimeout(1500);
  117 |     const popup = page.locator('.ant-popover:visible, .ant-tooltip:visible, .ant-modal-content:visible').last();
  118 |     if (!(await popup.count())) {
  119 |       await ev.click();
  120 |       await page.waitForTimeout(1500);
  121 |     }
  122 |     const shown = page.locator('.ant-popover:visible, .ant-tooltip:visible, .ant-modal-content:visible').last();
  123 |     expect(await shown.count(),
> 124 |       `คลิกเรือในปฏิทินแล้วไม่มี Popup ข้อมูลเรือ — ระบบเปิดหน้า "${page.url().split('/manifest/')[1] || page.url()}" แทน`).toBeGreaterThan(0);
      |                                                                                                                             ^ Error: คลิกเรือในปฏิทินแล้วไม่มี Popup ข้อมูลเรือ — ระบบเปิดหน้า "sea_manifest/inbound/vessel_schedule/mgt/view/01a207db-d2a7-7253-a048-b6639a7090ea" แทน
  125 |     const pc = await shown.evaluate(e => {
  126 |       const all = [e, ...Array.from(e.querySelectorAll('*'))] as HTMLElement[];
  127 |       return all.map(x => [getComputedStyle(x).color, getComputedStyle(x).borderTopColor, getComputedStyle(x).backgroundColor].join('|')).join(' ');
  128 |     });
  129 |     expect(pc, `Popup ต้องใช้สีเดียวกับรายการในปฏิทิน (${color})`).toContain(color.replace(')', '').replace('rgb(', ''));
  130 |   });
  131 | 
  132 |   // @tc_id 69E-VSED-040 @req_code FR-VS-06
  133 |   test('69E-VSED-040: ตรวจสอบการทำงานของตัวกรองในมุมมองปฏิทิน', async ({ page }) => {
  134 |     await calendarFilterCase(page, '69E-VSED-040');
  135 |   });
  136 | 
  137 |   // @tc_id 69E-VSED-041 @req_code FR-VS-06
  138 |   test('69E-VSED-041: ตรวจสอบการทำงานของตัวกรอง (Filter) ในมุมมองปฏิทิน', async ({ page }) => {
  139 |     await calendarFilterCase(page, '69E-VSED-041');
  140 |   });
  141 | 
  142 |   // @tc_id 69E-VSED-042 @req_code FR-VS-07
  143 |   test('69E-VSED-042: ทดสอบการบันทึกข้อมูลเรือและสร้างเลข Draft ตามรูปแบบที่กำหนด', async ({ page }) => {
  144 |     const { ref } = await createVsedDraft(page);
  145 |     const d = new Date();
  146 |     const ymd = `${String(d.getFullYear()).slice(2)}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`;
  147 |     expect(ref, 'เลข Draft ต้องเป็น DF-VSYYMMDDXXXXXX ของวันนี้').toMatch(new RegExp(`^DF-VS${ymd}\\d{6}$`));
  148 |     await expect(page.getByText('Vessel Schedule Created.')).toBeVisible();
  149 |   });
  150 | 
  151 |   // @tc_id 69E-VSED-043 @req_code FR-VS-07
  152 |   test('69E-VSED-043: ทดสอบค่าเริ่มต้น Message Function และการซ่อน Sender Registration ID', async ({ page }) => {
  153 |     await openVsed(page);
  154 |     await page.getByRole('button', { name: /Add Vessel Schedule/ }).click();
  155 |     const mf = page.locator('#vsed_inbound_message_function');
  156 |     await expect(mf).toBeVisible({ timeout: 30000 });
  157 |     await expect(mf).toBeDisabled();
  158 |     await expect(page.locator('.ant-select').filter({ has: mf })).toContainText('2 - Pre Arrival');
  159 |     await expect(page.getByText(/Sender Registration/i)).toHaveCount(0);
  160 |   });
  161 | });
  162 | 
```