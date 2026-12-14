# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_018_025.spec.ts >> Vessel Schedule — ปิดลำเรือ และการ์ดสถานะ >> 69E-VSED-024: ตรวจสอบการแสดงชื่อสถานะ Sent
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_018_025.spec.ts:118:3

# Error details

```
Error: ต้องไม่ใช้คำว่า Send เป็นชื่อสถานะ — พบใน 1 แถว เช่น " 4 L1 LLL001 · เรือ Semi-Container 12312313123123213 ETA 10/10/2026 05:00:00 THBKK - - HDVJ700000001 นอกระบบ 2 - Pre Arrival Send Send Draft - ✓ 10,000.000 KGM "

expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 3

- Array []
+ Array [
+   " 4 L1 LLL001 · เรือ Semi-Container 12312313123123213 ETA 10/10/2026 05:00:00 THBKK - - HDVJ700000001 นอกระบบ 2 - Pre Arrival Send Send Draft - ✓ 10,000.000 KGM 0/0 0/0 0/0 pattamananine ",
+ ]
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
          - generic [ref=f2e109]:
            - generic [ref=f2e110]:
              - navigation [ref=f2e112]:
                - list [ref=f2e113]:
                  - listitem [ref=f2e114]: Manifest
                  - listitem [aria-hidden] [ref=f2e115]: /
                  - listitem [ref=f2e116]: Sea Manifest
                  - listitem [aria-hidden] [ref=f2e117]: /
                  - listitem [ref=f2e118]: Inbound (VSED)
                  - listitem [aria-hidden] [ref=f2e119]: /
                  - listitem [ref=f2e120]: Vessel Schedule (Inbound)
              - heading "Vessel Schedule (Inbound)" [level=1] [ref=f2e122]
            - button "plus Add Vessel Schedule" [ref=f2e124] [cursor=pointer]:
              - img "plus" [ref=f2e125]
              - generic [ref=f2e129]: Add Vessel Schedule
          - generic [ref=f2e130]:
            - region "กลุ่มสถานะ 1" [ref=f2e131]:
              - generic [ref=f2e132]: Draft / Error / Sent
              - generic [ref=f2e133]:
                - 'button "Draft: 0" [ref=f2e134] [cursor=pointer]'
                - 'button "Error: 0" [ref=f2e138] [cursor=pointer]'
                - 'button "Sent: 4" [active] [pressed] [ref=f2e142] [cursor=pointer]'
            - region "กลุ่มสถานะ 2" [ref=f2e146]:
              - generic [ref=f2e147]: Pre Arrival Accept / Close Vessel
              - generic [ref=f2e148]:
                - 'button "Pre Arrival Accept: 0" [ref=f2e149] [cursor=pointer]'
                - 'button "Close Vessel: 0" [ref=f2e153] [cursor=pointer]'
            - region "กลุ่มสถานะ 3" [ref=f2e157]:
              - generic [ref=f2e158]: Cancel
              - 'button "Cancel: 0" [ref=f2e160] [cursor=pointer]'
          - generic [ref=f2e165]:
            - generic [ref=f2e166]:
              - generic [ref=f2e167]:
                - generic [ref=f2e168]:
                  - img "search" [ref=f2e170]
                  - textbox "ค้นหาด้วย Vessel Name / Callsign / Voyage No." [ref=f2e173]
                - button "Search" [ref=f2e174] [cursor=pointer]
                - button "Clear" [ref=f2e176] [cursor=pointer]
                - button "field-time ต้องปิดลำเรือ (≤ 12 ชม.)" [ref=f2e178] [cursor=pointer]:
                  - img "field-time" [ref=f2e180]
                  - generic [ref=f2e184]: ต้องปิดลำเรือ (≤ 12 ชม.)
              - generic [ref=f2e185]:
                - button "table ตาราง" [ref=f2e186] [cursor=pointer]:
                  - img "table" [ref=f2e188]
                  - generic [ref=f2e191]: ตาราง
                - button "calendar ปฏิทิน" [ref=f2e192] [cursor=pointer]:
                  - img "calendar" [ref=f2e194]
                  - generic [ref=f2e197]: ปฏิทิน
            - generic [ref=f2e198]:
              - generic [ref=f2e199]:
                - img "table" [ref=f2e200]
                - text: ตารางรายละเอียด Vessel Schedule
              - button "filter Filter 17" [ref=f2e205] [cursor=pointer]:
                - generic [ref=f2e206]:
                  - generic [ref=f2e207]:
                    - img "filter" [ref=f2e208]
                    - text: Filter
                  - generic [ref=f2e211]: "17"
            - generic [ref=f2e212]:
              - generic [ref=f2e214]:
                - generic [ref=f2e219]:
                  - table [ref=f2e221]:
                    - rowgroup [ref=f2e243]:
                      - row [ref=f2e244]:
                        - columnheader [ref=f2e245]
                        - columnheader "ลำดับ" [ref=f2e246]
                        - columnheader "VESSEL INFORMATION" [ref=f2e247]
                        - columnheader "REFERENCE" [ref=f2e248]
                        - columnheader "RESPONSE" [ref=f2e249]
                        - columnheader "CARGO SUMMARY" [ref=f2e250]
                        - columnheader "DOCUMENT STATUS" [ref=f2e251]
                        - columnheader "Create By" [ref=f2e252] [cursor=pointer]:
                          - generic [ref=f2e253]:
                            - generic [ref=f2e254]: Create By
                            - button [ref=f2e265]:
                              - img "search" [ref=f2e266]
                        - columnheader "Action" [ref=f2e269]
                      - row [ref=f2e270]:
                        - columnheader "Vessel Name/Callsign" [ref=f2e271] [cursor=pointer]:
                          - generic [ref=f2e272]:
                            - generic [ref=f2e273]: Vessel Name/Callsign
                            - button [ref=f2e284]:
                              - img "search" [ref=f2e285]
                        - columnheader "Voyage No." [ref=f2e288] [cursor=pointer]:
                          - generic [ref=f2e289]:
                            - generic [ref=f2e290]: Voyage No.
                            - button [ref=f2e301]:
                              - img "search" [ref=f2e302]
                        - columnheader "ETA/ATA" [ref=f2e305] [cursor=pointer]:
                          - generic [ref=f2e306]:
                            - generic [ref=f2e307]: ETA/ATA
                            - button [ref=f2e318]:
                              - img "calendar" [ref=f2e319]
                        - columnheader "POD" [ref=f2e322] [cursor=pointer]:
                          - generic [ref=f2e323]:
                            - generic [ref=f2e324]: POD
                            - button [ref=f2e335]:
                              - img "search" [ref=f2e336]
                        - columnheader "Berth" [ref=f2e339] [cursor=pointer]:
                          - generic [ref=f2e340]:
                            - generic [ref=f2e341]: Berth
                            - button [ref=f2e352]:
                              - img "search" [ref=f2e353]
                        - columnheader "RCN No./Reference No." [ref=f2e356] [cursor=pointer]:
                          - generic [ref=f2e357]:
                            - generic [ref=f2e358]: RCN No./Reference No.
                            - button [ref=f2e369]:
                              - img "search" [ref=f2e370]
                        - columnheader "Message Function" [ref=f2e373] [cursor=pointer]:
                          - generic [ref=f2e374]:
                            - generic [ref=f2e375]: Message Function
                            - button [ref=f2e386]:
                              - img "filter" [ref=f2e387]
                        - columnheader "TCD" [ref=f2e390] [cursor=pointer]:
                          - generic [ref=f2e391]:
                            - generic [ref=f2e392]: TCD
                            - button [ref=f2e403]:
                              - img "filter" [ref=f2e404]
                        - columnheader "MD" [ref=f2e407] [cursor=pointer]:
                          - generic [ref=f2e408]:
                            - generic [ref=f2e409]: MD
                            - button [ref=f2e420]:
                              - img "filter" [ref=f2e421]
                        - columnheader "Port" [ref=f2e424] [cursor=pointer]:
                          - generic [ref=f2e425]:
                            - generic [ref=f2e426]: Port
                            - button [ref=f2e437]:
                              - img "filter" [ref=f2e438]
                        - columnheader "สถานะ" [ref=f2e441] [cursor=pointer]:
                          - generic [ref=f2e442]:
                            - generic [ref=f2e443]: สถานะ
                            - button [ref=f2e454]:
                              - img "filter" [ref=f2e455]
                        - columnheader "Cargo" [ref=f2e458] [cursor=pointer]:
                          - generic [ref=f2e459]:
                            - generic [ref=f2e460]: Cargo
                            - button [ref=f2e471]:
                              - img "filter" [ref=f2e472]
                        - columnheader "Gross Weight" [ref=f2e475] [cursor=pointer]
                        - columnheader "SAOPER" [ref=f2e486] [cursor=pointer]
                        - columnheader "CLIS" [ref=f2e497] [cursor=pointer]
                        - columnheader "MMAN" [ref=f2e508] [cursor=pointer]
                  - table [ref=f2e520]:
                    - rowgroup [ref=f2e542]:
                      - row [ref=f2e543]:
                        - cell [ref=f2e544]
                        - cell "1" [ref=f2e545]
                        - cell "KUO JANE KUO JANE · เรือหรือรถไฟ Container" [ref=f2e546]:
                          - generic [ref=f2e547]:
                            - generic [ref=f2e548]: KUO JANE
                            - generic [ref=f2e549]: KUO JANE · เรือหรือรถไฟ Container
                        - cell "KJ005M" [ref=f2e550]
                        - cell "ETA 15/12/2026 01:00:00" [ref=f2e551]:
                          - generic [ref=f2e553]:
                            - generic [ref=f2e554]: ETA
                            - text: 15/12/2026 01:00:00
                        - cell "THLCH" [ref=f2e555]
                        - cell "LCBA0" [ref=f2e556]
                        - cell "- HDVJ700000097" [ref=f2e557]:
                          - generic [ref=f2e558]:
                            - generic [ref=f2e559]: "-"
                            - generic [ref=f2e560]: HDVJ700000097
                        - cell "2 - Pre Arrival" [ref=f2e561]
                        - cell [ref=f2e562]:
                          - generic "ดู Timeline สถานะ" [ref=f2e563] [cursor=pointer]:
                            - button "Sent" [ref=f2e564]
                        - cell [ref=f2e567]:
                          - generic "ดู Timeline สถานะ" [ref=f2e568] [cursor=pointer]:
                            - button "Sent" [ref=f2e569]
                        - cell [ref=f2e572]:
                          - generic "ดู Timeline สถานะ" [ref=f2e573] [cursor=pointer]:
                            - button "Sent" [ref=f2e574]
                        - cell "-" [ref=f2e577]
                        - cell "มีสินค้า" [ref=f2e578]:
                          - generic "มีสินค้า" [ref=f2e579]: ✓
                        - cell "100,000.000 KGM" [ref=f2e580]
                        - cell [ref=f2e581]:
                          - button "0/0" [ref=f2e583] [cursor=pointer]
                        - cell [ref=f2e584]:
                          - button "0/0" [ref=f2e586] [cursor=pointer]
                        - cell [ref=f2e587]:
                          - button "0/0" [ref=f2e589] [cursor=pointer]
                        - cell "papinintara" [ref=f2e590]
                        - cell [ref=f2e591]:
                          - img "more" [ref=f2e593] [cursor=pointer]
                      - row [ref=f2e596]:
                        - cell [ref=f2e597]
                        - cell "2" [ref=f2e598]
                        - cell "KUO HSIUNG KUO HSIUNG · เรือหรือรถไฟ Container" [ref=f2e599]:
                          - generic [ref=f2e600]:
                            - generic [ref=f2e601]: KUO HSIUNG
                            - generic [ref=f2e602]: KUO HSIUNG · เรือหรือรถไฟ Container
                        - cell "KH001M" [ref=f2e603]
                        - cell "ETA 28/11/2026 03:00:00" [ref=f2e604]:
                          - generic [ref=f2e606]:
                            - generic [ref=f2e607]: ETA
                            - text: 28/11/2026 03:00:00
                        - cell "THLCH" [ref=f2e608]
                        - cell "KSSP1" [ref=f2e609]
                        - cell "23691127100000010 HDVJ700000069" [ref=f2e610]:
                          - generic [ref=f2e611]:
                            - generic [ref=f2e612]: "23691127100000010"
                            - generic [ref=f2e613]: HDVJ700000069
                        - cell "2 - Pre Arrival" [ref=f2e614]
                        - cell [ref=f2e615]:
                          - generic "ดู Timeline สถานะ" [ref=f2e616] [cursor=pointer]:
                            - button "Sent" [ref=f2e617]
                        - cell [ref=f2e620]:
                          - generic "ดู Timeline สถานะ" [ref=f2e621] [cursor=pointer]:
                            - button "Sent" [ref=f2e622]
                        - cell [ref=f2e625]:
                          - generic "ดู Timeline สถานะ" [ref=f2e626] [cursor=pointer]:
                            - button "Sent" [ref=f2e627]
                        - cell "-" [ref=f2e630]
                        - cell "มีสินค้า" [ref=f2e631]:
                          - generic "มีสินค้า" [ref=f2e632]: ✓
                        - cell "100,000.000 KGM" [ref=f2e633]
                        - cell [ref=f2e634]:
                          - button "0/0" [ref=f2e636] [cursor=pointer]
                        - cell [ref=f2e637]:
                          - button "0/0" [ref=f2e639] [cursor=pointer]
                        - cell [ref=f2e640]:
                          - button "0/0" [ref=f2e642] [cursor=pointer]
                        - cell "papinintara" [ref=f2e643]
                        - cell [ref=f2e644]:
                          - img "more" [ref=f2e646] [cursor=pointer]
                      - row [ref=f2e649]:
                        - cell [ref=f2e650]
                        - cell "3" [ref=f2e651]
                        - cell "OOCL AMERICA VRWE8 · เรือหรือรถไฟ Container" [ref=f2e652]:
                          - generic [ref=f2e653]:
                            - generic [ref=f2e654]: OOCL AMERICA
                            - generic [ref=f2e655]: VRWE8 · เรือหรือรถไฟ Container
                        - cell "S004" [ref=f2e656]
                        - cell "ETA 01/11/2026 01:00:00" [ref=f2e657]:
                          - generic [ref=f2e659]:
                            - generic [ref=f2e660]: ETA
                            - text: 01/11/2026 01:00:00
                        - cell "THLCH" [ref=f2e661]
                        - cell "LCBA5" [ref=f2e662]
                        - cell "23691030100000002 HDVJ700000009" [ref=f2e663]:
                          - generic [ref=f2e664]:
                            - generic [ref=f2e665]: "23691030100000002"
                            - generic [ref=f2e666]: HDVJ700000009
                        - cell "1 - Cancellation" [ref=f2e667]
                        - cell [ref=f2e668]:
                          - generic "ดู Timeline สถานะ" [ref=f2e669] [cursor=pointer]:
                            - button "Sent" [ref=f2e670]
                        - cell [ref=f2e673]:
                          - generic "ดู Timeline สถานะ" [ref=f2e674] [cursor=pointer]:
                            - button "Sent" [ref=f2e675]
                        - cell [ref=f2e678]:
                          - generic "ดู Timeline สถานะ" [ref=f2e679] [cursor=pointer]:
                            - button "Draft" [ref=f2e680]
                        - cell "-" [ref=f2e683]
                        - cell "มีสินค้า" [ref=f2e684]:
                          - generic "มีสินค้า" [ref=f2e685]: ✓
                        - cell "100,000.000 KGM" [ref=f2e686]
                        - cell [ref=f2e687]:
                          - button "0/1" [ref=f2e689] [cursor=pointer]
                        - cell [ref=f2e690]:
                          - button "0/1" [ref=f2e692] [cursor=pointer]
                        - cell [ref=f2e693]:
                          - button "0/0" [ref=f2e695] [cursor=pointer]
                        - cell "papinintara" [ref=f2e696]
                        - cell [ref=f2e697]:
                          - img "more" [ref=f2e699] [cursor=pointer]
                      - row [ref=f2e702]:
                        - cell [ref=f2e703]
                        - cell "4" [ref=f2e704]
                        - cell "L1 LLL001 · เรือ Semi-Container" [ref=f2e705]:
                          - generic [ref=f2e706]:
                            - generic [ref=f2e707]: L1
                            - generic [ref=f2e708]: LLL001 · เรือ Semi-Container
                        - cell "12312313123123213" [ref=f2e709]
                        - cell "ETA 10/10/2026 05:00:00" [ref=f2e710]:
                          - generic [ref=f2e712]:
                            - generic [ref=f2e713]: ETA
                            - text: 10/10/2026 05:00:00
                        - cell "THBKK" [ref=f2e714]
                        - cell "-" [ref=f2e715]
                        - cell "- HDVJ700000001 นอกระบบ" [ref=f2e716]:
                          - generic [ref=f2e717]:
                            - generic [ref=f2e718]: "-"
                            - generic [ref=f2e719]: HDVJ700000001
                            - generic [ref=f2e720]: นอกระบบ
                        - cell "2 - Pre Arrival" [ref=f2e721]
                        - cell [ref=f2e722]:
                          - generic "ดู Timeline สถานะ" [ref=f2e723] [cursor=pointer]:
                            - button "Send" [ref=f2e724]
                        - cell [ref=f2e727]:
                          - generic "ดู Timeline สถานะ" [ref=f2e728] [cursor=pointer]:
                            - button "Send" [ref=f2e729]
                        - cell [ref=f2e732]:
                          - generic "ดู Timeline สถานะ" [ref=f2e733] [cursor=pointer]:
                            - button "Draft" [ref=f2e734]
                        - cell "-" [ref=f2e737]
                        - cell "มีสินค้า" [ref=f2e738]:
                          - generic "มีสินค้า" [ref=f2e739]: ✓
                        - cell "10,000.000 KGM" [ref=f2e740]
                        - cell [ref=f2e741]:
                          - button "0/0" [ref=f2e743] [cursor=pointer]
                        - cell [ref=f2e744]:
                          - button "0/0" [ref=f2e746] [cursor=pointer]
                        - cell [ref=f2e747]:
                          - button "0/0" [ref=f2e749] [cursor=pointer]
                        - cell "pattamananine" [ref=f2e750]
                        - cell [ref=f2e751]:
                          - img "more" [ref=f2e753] [cursor=pointer]
                - status [ref=f2e758]
              - list [ref=f2e761]:
                - listitem [ref=f2e762]: Total 4 items
                - listitem "Previous Page" [ref=f2e763]:
                  - button [disabled] [ref=f2e764]:
                    - img "left" [ref=f2e765]
                - listitem "1" [ref=f2e768] [cursor=pointer]
                - listitem "Next Page" [ref=f2e770]:
                  - button [disabled] [ref=f2e771]:
                    - img "right" [ref=f2e772]
                - listitem [ref=f2e775]:
                  - generic "Page Size" [ref=f2e776] [cursor=pointer]:
                    - generic [ref=f2e778]:
                      - combobox "Page Size" [ref=f2e780]
                      - generic "25 / page" [ref=f2e781]
```

# Test source

```ts
  27  |     'ต้องไม่แสดง Error ทางเทคนิค').toBe(0);
  28  | }
  29  | 
  30  | test.describe('Vessel Schedule — ปิดลำเรือ และการ์ดสถานะ', () => {
  31  |   // @tc_id 69E-VSED-018 @req_code FR-VS-03
  32  |   test('69E-VSED-018: ตรวจสอบการทำงานของตัวกรอง ETA < 12 ชม. และการปลดสีแถว', async ({ page }) => {
  33  |     await openVsed(page);
  34  |     await closingBtn(page).click();
  35  |     await settle(page, 2000);
  36  |     const etas = await colTexts(page, 'ETA/ATA');
  37  |     expect(etas.length, 'ต้องมีเรือที่ต้องปิดลำ').toBeGreaterThan(0);
  38  |     for (const e of etas) {
  39  |       const h = hoursLeft(e);
  40  |       expect(h, `แถว "${e}" ต้องมีเวลานับถอยหลัง`).not.toBeNull();
  41  |       expect(h!, `แถว "${e}" ต้องเหลือไม่เกิน 12 ชม.`).toBeLessThanOrEqual(12);
  42  |     }
  43  |     // the rows are highlighted (red when overdue, yellow when close)
  44  |     const marks = await rows(page).evaluateAll(trs => trs.map(tr => tr.className + '|' + getComputedStyle(tr.querySelector('td')!).backgroundColor));
  45  |     for (const m of marks) expect(m, 'แถวที่ต้องปิดลำต้องมีสีเตือน').toMatch(/danger|warning|rgb\((2[3-5]\d), (2[0-4]\d|1\d\d), /);
  46  |   });
  47  | 
  48  |   // @tc_id 69E-VSED-019 @req_code FR-VS-03
  49  |   test('69E-VSED-019: ตรวจสอบการทำงานของตัวกรอง ≤ 12 ชม. เมื่อไม่มีข้อมูลเรือที่มี RCN', async ({ page }) => {
  50  |     await openVsed(page);
  51  |     await closingBtn(page).click();
  52  |     await settle(page, 2000);
  53  |     const rcn = await colTexts(page, 'RCN No./Reference No.');
  54  |     expect(rcn.length).toBeGreaterThan(0);
  55  |     for (const r of rcn) expect(r, 'BR-14: นับถอยหลังเฉพาะเรือที่มี RCN').toMatch(/^\d{17}/);
  56  |   });
  57  | 
  58  |   // @tc_id 69E-VSED-020 @req_code FR-VS-03
  59  |   test('69E-VSED-020: ตรวจสอบการแสดงสี ETA/ATA เมื่อข้อมูลวันที่ผิดรูปแบบ', async ({ page }) => {
  60  |     const bad = td('69E-VSED-020', 'Invalid Date');
  61  |     const { ref, url } = await createVsedDraft(page);
  62  |     const eta = page.locator('#date_vsed_inbound_expected_arrival_date');
  63  |     const before = await eta.inputValue();
  64  |     await eta.click(); await eta.fill(bad); await page.keyboard.press('Tab');
  65  |     await saveVsed(page);
  66  |     expect(await eta.inputValue(), 'วันที่ผิดรูปแบบต้องไม่ถูกเก็บ').not.toContain(bad);
  67  |     // the list still shows a real date (with its colour) for our draft
  68  |     await gotoRetry(page, vsedUrl());
  69  |     await clickChip(page, 'Draft');
  70  |     const row = rows(page).filter({ hasText: ref }).first();
  71  |     await expect(row).toBeVisible();
  72  |     const cell = (await row.locator(':scope > td').nth(4).innerText()).replace(/\s+/g, ' ');
  73  |     expect(cell).toMatch(/ETA \d{2}\/\d{2}\/\d{4}/);
  74  |     expect(cell).toContain(before.replace(/-/g, '/'));
  75  |     expect(page.url()).not.toBe(url);
  76  |   });
  77  | 
  78  |   // @tc_id 69E-VSED-021 @req_code FR-VS-03
  79  |   test('69E-VSED-021: ตรวจสอบการจัดการ Error เมื่อกรองข้อมูล ≤ 12 ชม. ด้วยค่า Input ที่ผิดรูปแบบ', async ({ page }) => {
  80  |     await openVsed(page);
  81  |     const all = await totalItems(page);
  82  |     for (const bad of [-1, 'ABC']) {
  83  |       await tamperListRequest(page, b => { if (b.filters?.vss_closing_due !== undefined) b.filters.vss_closing_due = bad; });
  84  |       const answer = page.waitForResponse(r => /filter-data-vessel-schedule/.test(r.url()));
  85  |       await closingBtn(page).click();
  86  |       const res = await answer;
  87  |       await settle(page, 1500);
  88  |       await noTechnicalError(page);
  89  |       expect(res.status(), `ค่าตัวกรอง ${bad} ต้องไม่ทำให้ระบบหลังบ้านล่ม`).toBeLessThan(500);
  90  |       // either a clear warning, or the bad value is ignored (no wrong filtering)
  91  |       const warned = await page.locator('.ant-message, .ant-notification').filter({ hasText: /Invalid filter|ไม่ถูกต้อง/i }).count();
  92  |       const shown = await totalItems(page);
  93  |       expect(warned > 0 || shown <= all, `ค่าตัวกรอง ${bad}: แสดง ${shown} รายการ`).toBe(true);
  94  |       await page.unroute('**/filter-data-vessel-schedule');
  95  |       await closingBtn(page).click();
  96  |       await settle(page, 1500);
  97  |     }
  98  |   });
  99  | 
  100 |   // @tc_id 69E-VSED-022 @req_code FR-VS-04
  101 |   test('69E-VSED-022: ตรวจสอบการแสดงผลการ์ดสรุปสถานะ 3 ใบ', async ({ page }) => {
  102 |     await openVsed(page);
  103 |     for (const title of ['Draft / Error / Sent', 'Pre Arrival Accept / Close Vessel', 'Cancel']) {
  104 |       await expect(page.getByText(title, { exact: true }).first(), `ต้องมีการ์ด "${title}"`).toBeVisible();
  105 |     }
  106 |     for (const c of CHIPS) expect(await chipCount(page, c)).toBeGreaterThanOrEqual(0);
  107 |   });
  108 | 
  109 |   // @tc_id 69E-VSED-023 @req_code FR-VS-04
  110 |   test('69E-VSED-023: ตรวจสอบการกรองข้อมูลตารางด้วยการกดการ์ดสถานะ', async ({ page }) => {
  111 |     await openVsed(page);
  112 |     const n = await clickChip(page, 'Draft');
  113 |     expect(await totalItems(page), 'จำนวนรายการต้องตรงกับการ์ด Draft').toBe(n);
  114 |     for (const t of await colTexts(page, 'TCD')) expect(t).toContain('Draft');
  115 |   });
  116 | 
  117 |   // @tc_id 69E-VSED-024 @req_code FR-VS-04
  118 |   test('69E-VSED-024: ตรวจสอบการแสดงชื่อสถานะ Sent', async ({ page }) => {
  119 |     await openVsed(page);
  120 |     await expect(page.getByRole('button', { name: /^Sent: \d+$/ })).toBeVisible();
  121 |     expect(await page.getByRole('button', { name: /^Send: \d+$/ }).count()).toBe(0);
  122 |     await clickChip(page, 'Sent');
  123 |     const body = (await page.locator('main, body').first().innerText());
  124 |     expect(body).toContain('Sent');
  125 |     // status words in the table (TCD / MD / Port columns) must also say Sent, never Send
  126 |     const bad = (await rows(page).allInnerTexts()).map(s => s.replace(/\s+/g, ' ')).filter(s => /\bSend\b/.test(s));
> 127 |     expect(bad, `ต้องไม่ใช้คำว่า Send เป็นชื่อสถานะ — พบใน ${bad.length} แถว เช่น "${(bad[0] || '').slice(0, 160)}"`).toEqual([]);
      |                                                                                                                       ^ Error: ต้องไม่ใช้คำว่า Send เป็นชื่อสถานะ — พบใน 1 แถว เช่น " 4 L1 LLL001 · เรือ Semi-Container 12312313123123213 ETA 10/10/2026 05:00:00 THBKK - - HDVJ700000001 นอกระบบ 2 - Pre Arrival Send Send Draft - ✓ 10,000.000 KGM "
  128 |     expect(body).not.toMatch(/\bSend\b/);
  129 |   });
  130 | 
  131 |   // @tc_id 69E-VSED-025 @req_code FR-VS-04
  132 |   test('69E-VSED-025: ตรวจสอบการแจ้งเตือนเมื่อส่งค่า Filter สถานะผิดพลาด', async ({ page }) => {
  133 |     await openVsed(page);
  134 |     const all = await totalItems(page);
  135 |     const bad = td('69E-VSED-025', 'Status');
  136 |     await tamperListRequest(page, b => { b.cardStatusIds = [bad]; b.cardFilterKeys = [bad]; });
  137 |     const answer = page.waitForResponse(r => /filter-data-vessel-schedule/.test(r.url()));
  138 |     await page.getByRole('button', { name: /^Draft: \d+$/ }).click();
  139 |     const res = await answer;
  140 |     await settle(page, 1500);
  141 |     expect(res.status(), `สถานะ "${bad}" ต้องไม่ทำให้ระบบหลังบ้านล่ม`).toBeLessThan(500);
  142 |     await noTechnicalError(page);
  143 |     const warned = await page.locator('.ant-message, .ant-notification').filter({ hasText: /Invalid status|ไม่ถูกต้อง/i }).count();
  144 |     const shown = await totalItems(page);
  145 |     // an unknown status must not return the wrong rows
  146 |     expect(warned > 0 || shown === 0 || shown === all, `สถานะ "${bad}" แสดง ${shown} รายการ โดยไม่แจ้งเตือน`).toBe(true);
  147 |   });
  148 | });
  149 | 
```