# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_036_043.spec.ts >> Vessel Schedule — ปุ่มจัดการ ปฏิทิน และการเพิ่มข้อมูลเรือ >> 69E-VSED-036: ตรวจสอบปุ่มจัดการสำหรับสถานะ Close Vessel
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_036_043.spec.ts:91:3

# Error details

```
Error: Close Vessel ต้องมีเฉพาะ View, XML

expect(received).toEqual(expected) // deep equality

- Expected  - 0
+ Received  + 3

  Array [
    "View",
    "XML",
+   "Create SAOPER",
+   "Create CLIS",
+   "Create MMAN",
  ]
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
                - 'button "Sent: 0" [ref=f2e142] [cursor=pointer]'
            - region "กลุ่มสถานะ 2" [ref=f2e146]:
              - generic [ref=f2e147]: Pre Arrival Accept / Close Vessel
              - generic [ref=f2e148]:
                - 'button "Pre Arrival Accept: 0" [ref=f2e149] [cursor=pointer]'
                - 'button "Close Vessel: 18" [pressed] [ref=f2e153] [cursor=pointer]'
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
                        - cell "MV-TEST-01 MV-TEST-01 · -" [ref=f2e546]:
                          - generic [ref=f2e547]:
                            - generic [ref=f2e548]: MV-TEST-01
                            - generic [ref=f2e549]: MV-TEST-01 · -
                        - cell "001A" [ref=f2e550]
                        - cell "ATA 20/12/2026 10:00:00 175 ชม. 45 น." [ref=f2e551]:
                          - generic [ref=f2e552]:
                            - generic [ref=f2e553]:
                              - generic [ref=f2e554]: ATA
                              - text: 20/12/2026 10:00:00
                            - generic [ref=f2e555]: 175 ชม. 45 น.
                        - cell "THLCH" [ref=f2e556]
                        - cell "-" [ref=f2e557]
                        - cell "SQ7275284684 DF-VS261215000017 นอกระบบ" [ref=f2e558]:
                          - generic [ref=f2e559]:
                            - generic [ref=f2e560]: SQ7275284684
                            - generic [ref=f2e561]: DF-VS261215000017
                            - generic [ref=f2e562]: นอกระบบ
                        - cell "9 - Original" [ref=f2e563]
                        - cell [ref=f2e564]:
                          - generic "ดู Timeline สถานะ" [ref=f2e565] [cursor=pointer]:
                            - button "Accept" [ref=f2e566]
                        - cell [ref=f2e569]:
                          - generic "ดู Timeline สถานะ" [ref=f2e570] [cursor=pointer]:
                            - button "Accept" [ref=f2e571]
                        - cell [ref=f2e574]:
                          - generic "ดู Timeline สถานะ" [ref=f2e575] [cursor=pointer]:
                            - button "Accept" [ref=f2e576]
                        - cell "Close Vessel" [ref=f2e579]
                        - cell "-" [ref=f2e580]
                        - cell "0.000 KGM" [ref=f2e581]
                        - cell [ref=f2e582]:
                          - button "0/0" [ref=f2e584] [cursor=pointer]
                        - cell [ref=f2e585]:
                          - button "0/1" [ref=f2e587] [cursor=pointer]
                        - cell [ref=f2e588]:
                          - button "0/0" [ref=f2e590] [cursor=pointer]
                        - cell "akrad123456e" [ref=f2e591]
                        - cell [ref=f2e592]:
                          - img "more" [ref=f2e594] [cursor=pointer]
                      - row [ref=f2e597]:
                        - cell [ref=f2e598]
                        - cell "2" [ref=f2e599]
                        - cell "MV-TEST-01 MV-TEST-01 · -" [ref=f2e600]:
                          - generic [ref=f2e601]:
                            - generic [ref=f2e602]: MV-TEST-01
                            - generic [ref=f2e603]: MV-TEST-01 · -
                        - cell "001A" [ref=f2e604]
                        - cell "ATA 20/12/2026 10:00:00 175 ชม. 45 น." [ref=f2e605]:
                          - generic [ref=f2e606]:
                            - generic [ref=f2e607]:
                              - generic [ref=f2e608]: ATA
                              - text: 20/12/2026 10:00:00
                            - generic [ref=f2e609]: 175 ชม. 45 น.
                        - cell "THLCH" [ref=f2e610]
                        - cell "-" [ref=f2e611]
                        - cell "SQ7272939901 DF-VS261215000011 นอกระบบ" [ref=f2e612]:
                          - generic [ref=f2e613]:
                            - generic [ref=f2e614]: SQ7272939901
                            - generic [ref=f2e615]: DF-VS261215000011
                            - generic [ref=f2e616]: นอกระบบ
                        - cell "9 - Original" [ref=f2e617]
                        - cell [ref=f2e618]:
                          - generic "ดู Timeline สถานะ" [ref=f2e619] [cursor=pointer]:
                            - button "Accept" [ref=f2e620]
                        - cell [ref=f2e623]:
                          - generic "ดู Timeline สถานะ" [ref=f2e624] [cursor=pointer]:
                            - button "Accept" [ref=f2e625]
                        - cell [ref=f2e628]:
                          - generic "ดู Timeline สถานะ" [ref=f2e629] [cursor=pointer]:
                            - button "Accept" [ref=f2e630]
                        - cell "Close Vessel" [ref=f2e633]
                        - cell "-" [ref=f2e634]
                        - cell "0.000 KGM" [ref=f2e635]
                        - cell [ref=f2e636]:
                          - button "0/0" [ref=f2e638] [cursor=pointer]
                        - cell [ref=f2e639]:
                          - button "0/1" [ref=f2e641] [cursor=pointer]
                        - cell [ref=f2e642]:
                          - button "0/0" [ref=f2e644] [cursor=pointer]
                        - cell "akrad123456e" [ref=f2e645]
                        - cell [ref=f2e646]:
                          - img "more" [ref=f2e648] [cursor=pointer]
                      - row [ref=f2e651]:
                        - cell [ref=f2e652]
                        - cell "3" [ref=f2e653]
                        - cell "MV-TEST-01 MV-TEST-01 · -" [ref=f2e654]:
                          - generic [ref=f2e655]:
                            - generic [ref=f2e656]: MV-TEST-01
                            - generic [ref=f2e657]: MV-TEST-01 · -
                        - cell "001A" [ref=f2e658]
                        - cell "ATA 20/12/2026 10:00:00 175 ชม. 45 น." [ref=f2e659]:
                          - generic [ref=f2e660]:
                            - generic [ref=f2e661]:
                              - generic [ref=f2e662]: ATA
                              - text: 20/12/2026 10:00:00
                            - generic [ref=f2e663]: 175 ชม. 45 น.
                        - cell "THLCH" [ref=f2e664]
                        - cell "-" [ref=f2e665]
                        - cell "SQ7272927459 DF-VS261215000010 นอกระบบ" [ref=f2e666]:
                          - generic [ref=f2e667]:
                            - generic [ref=f2e668]: SQ7272927459
                            - generic [ref=f2e669]: DF-VS261215000010
                            - generic [ref=f2e670]: นอกระบบ
                        - cell "9 - Original" [ref=f2e671]
                        - cell [ref=f2e672]:
                          - generic "ดู Timeline สถานะ" [ref=f2e673] [cursor=pointer]:
                            - button "Accept" [ref=f2e674]
                        - cell [ref=f2e677]:
                          - generic "ดู Timeline สถานะ" [ref=f2e678] [cursor=pointer]:
                            - button "Accept" [ref=f2e679]
                        - cell [ref=f2e682]:
                          - generic "ดู Timeline สถานะ" [ref=f2e683] [cursor=pointer]:
                            - button "Accept" [ref=f2e684]
                        - cell "Close Vessel" [ref=f2e687]
                        - cell "-" [ref=f2e688]
                        - cell "0.000 KGM" [ref=f2e689]
                        - cell [ref=f2e690]:
                          - button "0/0" [ref=f2e692] [cursor=pointer]
                        - cell [ref=f2e693]:
                          - button "0/1" [ref=f2e695] [cursor=pointer]
                        - cell [ref=f2e696]:
                          - button "0/0" [ref=f2e698] [cursor=pointer]
                        - cell "akrad123456e" [ref=f2e699]
                        - cell [ref=f2e700]:
                          - img "more" [ref=f2e702] [cursor=pointer]
                      - row [ref=f2e705]:
                        - cell [ref=f2e706]
                        - cell "4" [ref=f2e707]
                        - cell "MV-TEST-01 MV-TEST-01 · -" [ref=f2e708]:
                          - generic [ref=f2e709]:
                            - generic [ref=f2e710]: MV-TEST-01
                            - generic [ref=f2e711]: MV-TEST-01 · -
                        - cell "001A" [ref=f2e712]
                        - cell "ATA 20/12/2026 10:00:00 175 ชม. 45 น." [ref=f2e713]:
                          - generic [ref=f2e714]:
                            - generic [ref=f2e715]:
                              - generic [ref=f2e716]: ATA
                              - text: 20/12/2026 10:00:00
                            - generic [ref=f2e717]: 175 ชม. 45 น.
                        - cell "THLCH" [ref=f2e718]
                        - cell "-" [ref=f2e719]
                        - cell "123456 DF-VS261215000007 นอกระบบ" [ref=f2e720]:
                          - generic [ref=f2e721]:
                            - generic [ref=f2e722]: "123456"
                            - generic [ref=f2e723]: DF-VS261215000007
                            - generic [ref=f2e724]: นอกระบบ
                        - cell "9 - Original" [ref=f2e725]
                        - cell [ref=f2e726]:
                          - generic "ดู Timeline สถานะ" [ref=f2e727] [cursor=pointer]:
                            - button "Accept" [ref=f2e728]
                        - cell [ref=f2e731]:
                          - generic "ดู Timeline สถานะ" [ref=f2e732] [cursor=pointer]:
                            - button "Accept" [ref=f2e733]
                        - cell [ref=f2e736]:
                          - generic "ดู Timeline สถานะ" [ref=f2e737] [cursor=pointer]:
                            - button "Accept" [ref=f2e738]
                        - cell "Close Vessel" [ref=f2e741]
                        - cell "-" [ref=f2e742]
                        - cell "0.000 KGM" [ref=f2e743]
                        - cell [ref=f2e744]:
                          - button "0/0" [ref=f2e746] [cursor=pointer]
                        - cell [ref=f2e747]:
                          - button "0/1" [ref=f2e749] [cursor=pointer]
                        - cell [ref=f2e750]:
                          - button "0/0" [ref=f2e752] [cursor=pointer]
                        - cell "akrad123456e" [ref=f2e753]
                        - cell [ref=f2e754]:
                          - img "more" [ref=f2e756] [cursor=pointer]
                      - row [ref=f2e759]:
                        - cell [ref=f2e760]
                        - cell "5" [ref=f2e761]
                        - cell "TIFFA_TEST_01 TIFFA_TEST_01 · -" [ref=f2e762]:
                          - generic [ref=f2e763]:
                            - generic [ref=f2e764]: TIFFA_TEST_01
                            - generic [ref=f2e765]: TIFFA_TEST_01 · -
                        - cell "TIFFA_TEST_01" [ref=f2e766]
                        - cell "ATA 20/12/2026 10:00:00 175 ชม. 45 น." [ref=f2e767]:
                          - generic [ref=f2e768]:
                            - generic [ref=f2e769]:
                              - generic [ref=f2e770]: ATA
                              - text: 20/12/2026 10:00:00
                            - generic [ref=f2e771]: 175 ชม. 45 น.
                        - cell "THLCH" [ref=f2e772]
                        - cell "-" [ref=f2e773]
                        - cell "123456 DF-VS261215000001 นอกระบบ" [ref=f2e774]:
                          - generic [ref=f2e775]:
                            - generic [ref=f2e776]: "123456"
                            - generic [ref=f2e777]: DF-VS261215000001
                            - generic [ref=f2e778]: นอกระบบ
                        - cell "9 - Original" [ref=f2e779]
                        - cell [ref=f2e780]:
                          - generic "ดู Timeline สถานะ" [ref=f2e781] [cursor=pointer]:
                            - button "Accept" [ref=f2e782]
                        - cell [ref=f2e785]:
                          - generic "ดู Timeline สถานะ" [ref=f2e786] [cursor=pointer]:
                            - button "Accept" [ref=f2e787]
                        - cell [ref=f2e790]:
                          - generic "ดู Timeline สถานะ" [ref=f2e791] [cursor=pointer]:
                            - button "Accept" [ref=f2e792]
                        - cell "Close Vessel" [ref=f2e795]
                        - cell "-" [ref=f2e796]
                        - cell "0.000 KGM" [ref=f2e797]
                        - cell [ref=f2e798]:
                          - button "0/0" [ref=f2e800] [cursor=pointer]
                        - cell [ref=f2e801]:
                          - button "0/1" [ref=f2e803] [cursor=pointer]
                        - cell [ref=f2e804]:
                          - button "0/0" [ref=f2e806] [cursor=pointer]
                        - cell "akrad123456e" [ref=f2e807]
                        - cell [ref=f2e808]:
                          - img "more" [ref=f2e810] [cursor=pointer]
                      - row [ref=f2e813]:
                        - cell [ref=f2e814]
                        - cell "6" [ref=f2e815]
                        - cell "ZR ZHEJIANG V7B3915 · -" [ref=f2e816]:
                          - generic [ref=f2e817]:
                            - generic [ref=f2e818]: ZR ZHEJIANG
                            - generic [ref=f2e819]: V7B3915 · -
                        - cell "S001" [ref=f2e820]
                        - cell "ATA 01/12/2026 01:00:00 0 ชม. 0 น." [ref=f2e821]:
                          - generic [ref=f2e822]:
                            - generic [ref=f2e823]:
                              - generic [ref=f2e824]: ATA
                              - text: 01/12/2026 01:00:00
                            - generic [ref=f2e825]: 0 ชม. 0 น.
                        - cell "THBKK" [ref=f2e826]
                        - cell "-" [ref=f2e827]
                        - cell "23690819100000088 DF-VS261208000002 นอกระบบ" [ref=f2e828]:
                          - generic [ref=f2e829]:
                            - generic [ref=f2e830]: "23690819100000088"
                            - generic [ref=f2e831]: DF-VS261208000002
                            - generic [ref=f2e832]: นอกระบบ
                        - cell "9 - Original" [ref=f2e833]
                        - cell [ref=f2e834]:
                          - generic "ดู Timeline สถานะ" [ref=f2e835] [cursor=pointer]:
                            - button "Accept" [ref=f2e836]
                        - cell [ref=f2e839]:
                          - generic "ดู Timeline สถานะ" [ref=f2e840] [cursor=pointer]:
                            - button "Accept" [ref=f2e841]
                        - cell [ref=f2e844]:
                          - generic "ดู Timeline สถานะ" [ref=f2e845] [cursor=pointer]:
                            - button "Accept" [ref=f2e846]
                        - cell "Close Vessel" [ref=f2e849]
                        - cell "-" [ref=f2e850]
                        - cell "0.000 KGM" [ref=f2e851]
                        - cell [ref=f2e852]:
                          - button "0/0" [ref=f2e854] [cursor=pointer]
                        - cell [ref=f2e855]:
                          - button "0/0" [ref=f2e857] [cursor=pointer]
                        - cell [ref=f2e858]:
                          - button "0/2" [ref=f2e860] [cursor=pointer]
                        - cell "papinintara" [ref=f2e861]
                        - cell [ref=f2e862]:
                          - img "more" [ref=f2e864] [cursor=pointer]
                      - row [ref=f2e867]:
                        - cell [ref=f2e868]
                        - cell "7" [ref=f2e869]
                        - cell "KUO HUNG 3FRS7 · -" [ref=f2e870]:
                          - generic [ref=f2e871]:
                            - generic [ref=f2e872]: KUO HUNG
                            - generic [ref=f2e873]: 3FRS7 · -
                        - cell "S001" [ref=f2e874]
                        - cell "ATA 13/12/2026 17:00:00 14 ชม. 45 น." [ref=f2e875]:
                          - generic [ref=f2e876]:
                            - generic [ref=f2e877]:
                              - generic [ref=f2e878]: ATA
                              - text: 13/12/2026 17:00:00
                            - generic [ref=f2e879]: 14 ชม. 45 น.
                        - cell "THBKK" [ref=f2e880]
                        - cell "-" [ref=f2e881]
                        - cell "23691203100000008 DF-VS261204000001 นอกระบบ" [ref=f2e882]:
                          - generic [ref=f2e883]:
                            - generic [ref=f2e884]: "23691203100000008"
                            - generic [ref=f2e885]: DF-VS261204000001
                            - generic [ref=f2e886]: นอกระบบ
                        - cell "9 - Original" [ref=f2e887]
                        - cell [ref=f2e888]:
                          - generic "ดู Timeline สถานะ" [ref=f2e889] [cursor=pointer]:
                            - button "Accept" [ref=f2e890]
                        - cell [ref=f2e893]:
                          - generic "ดู Timeline สถานะ" [ref=f2e894] [cursor=pointer]:
                            - button "Accept" [ref=f2e895]
                        - cell [ref=f2e898]:
                          - generic "ดู Timeline สถานะ" [ref=f2e899] [cursor=pointer]:
                            - button "Accept" [ref=f2e900]
                        - cell "Close Vessel" [ref=f2e903]
                        - cell "-" [ref=f2e904]
                        - cell "0.000 KGM" [ref=f2e905]
                        - cell [ref=f2e906]:
                          - button "0/0" [ref=f2e908] [cursor=pointer]
                        - cell [ref=f2e909]:
                          - button "0/1" [ref=f2e911] [cursor=pointer]
                        - cell [ref=f2e912]:
                          - button "0/0" [ref=f2e914] [cursor=pointer]
                        - cell "papinintara" [ref=f2e915]
                        - cell [ref=f2e916]:
                          - img "more" [ref=f2e918] [cursor=pointer]
                      - row [ref=f2e921]:
                        - cell [ref=f2e922]
                        - cell "8" [ref=f2e923]
                        - cell "KUO MING KUO MING · เรือหรือรถไฟ Container" [ref=f2e924]:
                          - generic [ref=f2e925]:
                            - generic [ref=f2e926]: KUO MING
                            - generic [ref=f2e927]: KUO MING · เรือหรือรถไฟ Container
                        - cell "KM005M" [ref=f2e928]
                        - cell "ATA 18/12/2026 17:00:00 134 ชม. 45 น." [ref=f2e929]:
                          - generic [ref=f2e930]:
                            - generic [ref=f2e931]:
                              - generic [ref=f2e932]: ATA
                              - text: 18/12/2026 17:00:00
                            - generic [ref=f2e933]: 134 ชม. 45 น.
                        - cell "THBKK" [ref=f2e934]
                        - cell "BKK19" [ref=f2e935]
                        - cell "23691203100000016 HDVJ700000107" [ref=f2e936]:
                          - generic [ref=f2e937]:
                            - generic [ref=f2e938]: "23691203100000016"
                            - generic [ref=f2e939]: HDVJ700000107
                        - cell "9 - Original" [ref=f2e940]
                        - cell [ref=f2e941]:
                          - generic "ดู Timeline สถานะ" [ref=f2e942] [cursor=pointer]:
                            - button "Accept" [ref=f2e943]
                        - cell [ref=f2e946]:
                          - generic "ดู Timeline สถานะ" [ref=f2e947] [cursor=pointer]:
                            - button "Accept" [ref=f2e948]
                        - cell [ref=f2e951]:
                          - generic "ดู Timeline สถานะ" [ref=f2e952] [cursor=pointer]:
                            - button "Accept" [ref=f2e953]
                        - cell "Close Vessel" [ref=f2e956]
                        - cell "มีสินค้า" [ref=f2e957]:
                          - generic "มีสินค้า" [ref=f2e958]: ✓
                        - cell "100,000.000 KGM" [ref=f2e959]
                        - cell [ref=f2e960]:
                          - button "1/1" [ref=f2e962] [cursor=pointer]
                        - cell [ref=f2e963]:
                          - button "1/1" [ref=f2e965] [cursor=pointer]
                        - cell [ref=f2e966]:
                          - button "1/1" [ref=f2e968] [cursor=pointer]
                        - cell "papinintara" [ref=f2e969]
                        - cell [ref=f2e970]:
                          - img "more" [ref=f2e972] [cursor=pointer]
                      - row [ref=f2e975]:
                        - cell [ref=f2e976]
                        - cell "9" [ref=f2e977]
                        - cell "KUO FU 3EPY5 · เรือหรือรถไฟ Container" [ref=f2e978]:
                          - generic [ref=f2e979]:
                            - generic [ref=f2e980]: KUO FU
                            - generic [ref=f2e981]: 3EPY5 · เรือหรือรถไฟ Container
                        - cell "N191" [ref=f2e982]
                        - cell "ATA 03/12/2026 22:00:00 0 ชม. 0 น." [ref=f2e983]:
                          - generic [ref=f2e984]:
                            - generic [ref=f2e985]:
                              - generic [ref=f2e986]: ATA
                              - text: 03/12/2026 22:00:00
                            - generic [ref=f2e987]: 0 ชม. 0 น.
                        - cell "THMAT" [ref=f2e988]
                        - cell "MTT01" [ref=f2e989]
                        - cell "23691203100000005 HDVJ700000096" [ref=f2e990]:
                          - generic [ref=f2e991]:
                            - generic [ref=f2e992]: "23691203100000005"
                            - generic [ref=f2e993]: HDVJ700000096
                        - cell "9 - Original" [ref=f2e994]
                        - cell [ref=f2e995]:
                          - generic "ดู Timeline สถานะ" [ref=f2e996] [cursor=pointer]:
                            - button "Accept" [ref=f2e997]
                        - cell [ref=f2e1000]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1001] [cursor=pointer]:
                            - button "Accept" [ref=f2e1002]
                        - cell [ref=f2e1005]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1006] [cursor=pointer]:
                            - button "Error" [ref=f2e1007]
                        - cell "Close Vessel" [ref=f2e1010]
                        - cell "มีสินค้า" [ref=f2e1011]:
                          - generic "มีสินค้า" [ref=f2e1012]: ✓
                        - cell "99,999,999.999 KGM" [ref=f2e1013]
                        - cell [ref=f2e1014]:
                          - button "0/0" [ref=f2e1016] [cursor=pointer]
                        - cell [ref=f2e1017]:
                          - button "0/0" [ref=f2e1019] [cursor=pointer]
                        - cell [ref=f2e1020]:
                          - button "0/0" [ref=f2e1022] [cursor=pointer]
                        - cell "toey.suphitcha.55" [ref=f2e1023]
                        - cell [ref=f2e1024]:
                          - img "more" [ref=f2e1026] [cursor=pointer]
                      - row [ref=f2e1029]:
                        - cell [ref=f2e1030]
                        - cell "10" [ref=f2e1031]
                        - cell "CELSIUS ESSEN CQ3001 · -" [ref=f2e1032]:
                          - generic [ref=f2e1033]:
                            - generic [ref=f2e1034]: CELSIUS ESSEN
                            - generic [ref=f2e1035]: CQ3001 · -
                        - cell "017N" [ref=f2e1036]
                        - cell "ATA 02/12/2026 05:00:00 0 ชม. 0 น." [ref=f2e1037]:
                          - generic [ref=f2e1038]:
                            - generic [ref=f2e1039]:
                              - generic [ref=f2e1040]: ATA
                              - text: 02/12/2026 05:00:00
                            - generic [ref=f2e1041]: 0 ชม. 0 น.
                        - cell "THLCH" [ref=f2e1042]
                        - cell "-" [ref=f2e1043]
                        - cell "23691202100000006 DF-VS261202000001 นอกระบบ" [ref=f2e1044]:
                          - generic [ref=f2e1045]:
                            - generic [ref=f2e1046]: "23691202100000006"
                            - generic [ref=f2e1047]: DF-VS261202000001
                            - generic [ref=f2e1048]: นอกระบบ
                        - cell "9 - Original" [ref=f2e1049]
                        - cell [ref=f2e1050]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1051] [cursor=pointer]:
                            - button "Accept" [ref=f2e1052]
                        - cell [ref=f2e1055]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1056] [cursor=pointer]:
                            - button "Accept" [ref=f2e1057]
                        - cell [ref=f2e1060]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1061] [cursor=pointer]:
                            - button "Accept" [ref=f2e1062]
                        - cell "Close Vessel" [ref=f2e1065]
                        - cell "-" [ref=f2e1066]
                        - cell "0.000 KGM" [ref=f2e1067]
                        - cell [ref=f2e1068]:
                          - button "0/0" [ref=f2e1070] [cursor=pointer]
                        - cell [ref=f2e1071]:
                          - button "0/1" [ref=f2e1073] [cursor=pointer]
                        - cell [ref=f2e1074]:
                          - button "0/0" [ref=f2e1076] [cursor=pointer]
                        - cell "lovelyorapan" [ref=f2e1077]
                        - cell [ref=f2e1078]:
                          - img "more" [ref=f2e1080] [cursor=pointer]
                      - row [ref=f2e1083]:
                        - cell [ref=f2e1084]
                        - cell "11" [ref=f2e1085]
                        - cell "OOCL AMERICA VRWE8 · เรือหรือรถไฟ Container" [ref=f2e1086]:
                          - generic [ref=f2e1087]:
                            - generic [ref=f2e1088]: OOCL AMERICA
                            - generic [ref=f2e1089]: VRWE8 · เรือหรือรถไฟ Container
                        - cell "OA014M" [ref=f2e1090]
                        - cell "ATA 14/12/2026 01:00:00 22 ชม. 45 น." [ref=f2e1091]:
                          - generic [ref=f2e1092]:
                            - generic [ref=f2e1093]:
                              - generic [ref=f2e1094]: ATA
                              - text: 14/12/2026 01:00:00
                            - generic [ref=f2e1095]: 22 ชม. 45 น.
                        - cell "THLCH" [ref=f2e1096]
                        - cell "LCBA5" [ref=f2e1097]
                        - cell "23691127100000004 HDVJ700000062" [ref=f2e1098]:
                          - generic [ref=f2e1099]:
                            - generic [ref=f2e1100]: "23691127100000004"
                            - generic [ref=f2e1101]: HDVJ700000062
                        - cell "9 - Original" [ref=f2e1102]
                        - cell [ref=f2e1103]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1104] [cursor=pointer]:
                            - button "Accept" [ref=f2e1105]
                        - cell [ref=f2e1108]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1109] [cursor=pointer]:
                            - button "Accept" [ref=f2e1110]
                        - cell [ref=f2e1113]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1114] [cursor=pointer]:
                            - button "Sent" [ref=f2e1115]
                        - cell "Close Vessel" [ref=f2e1118]
                        - cell "มีสินค้า" [ref=f2e1119]:
                          - generic "มีสินค้า" [ref=f2e1120]: ✓
                        - cell "100,000.000 KGM" [ref=f2e1121]
                        - cell [ref=f2e1122]:
                          - button "1/1" [ref=f2e1124] [cursor=pointer]
                        - cell [ref=f2e1125]:
                          - button "0/0" [ref=f2e1127] [cursor=pointer]
                        - cell [ref=f2e1128]:
                          - button "0/0" [ref=f2e1130] [cursor=pointer]
                        - cell "papinintara" [ref=f2e1131]
                        - cell [ref=f2e1132]:
                          - img "more" [ref=f2e1134] [cursor=pointer]
                      - row [ref=f2e1137]:
                        - cell [ref=f2e1138]
                        - cell "12" [ref=f2e1139]
                        - cell "OOCL AMERICA VRWE8 · -" [ref=f2e1140]:
                          - generic [ref=f2e1141]:
                            - generic [ref=f2e1142]: OOCL AMERICA
                            - generic [ref=f2e1143]: VRWE8 · -
                        - cell "S001" [ref=f2e1144]
                        - cell "ATA 02/11/2026 04:08:00 0 ชม. 0 น." [ref=f2e1145]:
                          - generic [ref=f2e1146]:
                            - generic [ref=f2e1147]:
                              - generic [ref=f2e1148]: ATA
                              - text: 02/11/2026 04:08:00
                            - generic [ref=f2e1149]: 0 ชม. 0 น.
                        - cell "ADENC" [ref=f2e1150]
                        - cell "-" [ref=f2e1151]
                        - cell "23690819100000045 DF-VS261125000009 นอกระบบ" [ref=f2e1152]:
                          - generic [ref=f2e1153]:
                            - generic [ref=f2e1154]: "23690819100000045"
                            - generic [ref=f2e1155]: DF-VS261125000009
                            - generic [ref=f2e1156]: นอกระบบ
                        - cell "9 - Original" [ref=f2e1157]
                        - cell [ref=f2e1158]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1159] [cursor=pointer]:
                            - button "Accept" [ref=f2e1160]
                        - cell [ref=f2e1163]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1164] [cursor=pointer]:
                            - button "Accept" [ref=f2e1165]
                        - cell [ref=f2e1168]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1169] [cursor=pointer]:
                            - button "Accept" [ref=f2e1170]
                        - cell "Close Vessel" [ref=f2e1173]
                        - cell "-" [ref=f2e1174]
                        - cell "0.000 KGM" [ref=f2e1175]
                        - cell [ref=f2e1176]:
                          - button "0/0" [ref=f2e1178] [cursor=pointer]
                        - cell [ref=f2e1179]:
                          - button "0/0" [ref=f2e1181] [cursor=pointer]
                        - cell [ref=f2e1182]:
                          - button "0/0" [ref=f2e1184] [cursor=pointer]
                        - cell "papinintara" [ref=f2e1185]
                        - cell [ref=f2e1186]:
                          - img "more" [ref=f2e1188] [cursor=pointer]
                      - row [ref=f2e1191]:
                        - cell [ref=f2e1192]
                        - cell "13" [ref=f2e1193]
                        - cell "VJT492 VJT492 · -" [ref=f2e1194]:
                          - generic [ref=f2e1195]:
                            - generic [ref=f2e1196]: VJT492
                            - generic [ref=f2e1197]: VJT492 · -
                        - cell "102N" [ref=f2e1198]
                        - cell "ATA 25/11/2026 05:05:00 0 ชม. 0 น." [ref=f2e1199]:
                          - generic [ref=f2e1200]:
                            - generic [ref=f2e1201]:
                              - generic [ref=f2e1202]: ATA
                              - text: 25/11/2026 05:05:00
                            - generic [ref=f2e1203]: 0 ชม. 0 น.
                        - cell "SGSIN" [ref=f2e1204]
                        - cell "-" [ref=f2e1205]
                        - cell "22691125400000266 DF-VS261125000002 นอกระบบ" [ref=f2e1206]:
                          - generic [ref=f2e1207]:
                            - generic [ref=f2e1208]: "22691125400000266"
                            - generic [ref=f2e1209]: DF-VS261125000002
                            - generic [ref=f2e1210]: นอกระบบ
                        - cell "9 - Original" [ref=f2e1211]
                        - cell [ref=f2e1212]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1213] [cursor=pointer]:
                            - button "Accept" [ref=f2e1214]
                        - cell [ref=f2e1217]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1218] [cursor=pointer]:
                            - button "Accept" [ref=f2e1219]
                        - cell [ref=f2e1222]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1223] [cursor=pointer]:
                            - button "Accept" [ref=f2e1224]
                        - cell "Close Vessel" [ref=f2e1227]
                        - cell "-" [ref=f2e1228]
                        - cell "0.000 KGM" [ref=f2e1229]
                        - cell [ref=f2e1230]:
                          - button "0/0" [ref=f2e1232] [cursor=pointer]
                        - cell [ref=f2e1233]:
                          - button "0/1" [ref=f2e1235] [cursor=pointer]
                        - cell [ref=f2e1236]:
                          - button "0/0" [ref=f2e1238] [cursor=pointer]
                        - cell "sanond.jivi" [ref=f2e1239]
                        - cell [ref=f2e1240]:
                          - img "more" [ref=f2e1242] [cursor=pointer]
                      - row [ref=f2e1245]:
                        - cell [ref=f2e1246]
                        - cell "14" [ref=f2e1247]
                        - cell "VJT492 VJT492 · -" [ref=f2e1248]:
                          - generic [ref=f2e1249]:
                            - generic [ref=f2e1250]: VJT492
                            - generic [ref=f2e1251]: VJT492 · -
                        - cell "102N" [ref=f2e1252]
                        - cell "ATA 25/11/2026 05:05:00 0 ชม. 0 น." [ref=f2e1253]:
                          - generic [ref=f2e1254]:
                            - generic [ref=f2e1255]:
                              - generic [ref=f2e1256]: ATA
                              - text: 25/11/2026 05:05:00
                            - generic [ref=f2e1257]: 0 ชม. 0 น.
                        - cell "THHKT" [ref=f2e1258]
                        - cell "-" [ref=f2e1259]
                        - cell "22691125400000267 DF-VS261125000001 นอกระบบ" [ref=f2e1260]:
                          - generic [ref=f2e1261]:
                            - generic [ref=f2e1262]: "22691125400000267"
                            - generic [ref=f2e1263]: DF-VS261125000001
                            - generic [ref=f2e1264]: นอกระบบ
                        - cell "9 - Original" [ref=f2e1265]
                        - cell [ref=f2e1266]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1267] [cursor=pointer]:
                            - button "Accept" [ref=f2e1268]
                        - cell [ref=f2e1271]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1272] [cursor=pointer]:
                            - button "Accept" [ref=f2e1273]
                        - cell [ref=f2e1276]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1277] [cursor=pointer]:
                            - button "Accept" [ref=f2e1278]
                        - cell "Close Vessel" [ref=f2e1281]
                        - cell "-" [ref=f2e1282]
                        - cell "0.000 KGM" [ref=f2e1283]
                        - cell [ref=f2e1284]:
                          - button "0/0" [ref=f2e1286] [cursor=pointer]
                        - cell [ref=f2e1287]:
                          - button "0/1" [ref=f2e1289] [cursor=pointer]
                        - cell [ref=f2e1290]:
                          - button "0/0" [ref=f2e1292] [cursor=pointer]
                        - cell "sanond.jivi" [ref=f2e1293]
                        - cell [ref=f2e1294]:
                          - img "more" [ref=f2e1296] [cursor=pointer]
                      - row [ref=f2e1299]:
                        - cell [ref=f2e1300]
                        - cell "15" [ref=f2e1301]
                        - cell "OOCL AMERICA VRWE8 · -" [ref=f2e1302]:
                          - generic [ref=f2e1303]:
                            - generic [ref=f2e1304]: OOCL AMERICA
                            - generic [ref=f2e1305]: VRWE8 · -
                        - cell "S001" [ref=f2e1306]
                        - cell "ATA 25/11/2026 01:00:00 0 ชม. 0 น." [ref=f2e1307]:
                          - generic [ref=f2e1308]:
                            - generic [ref=f2e1309]:
                              - generic [ref=f2e1310]: ATA
                              - text: 25/11/2026 01:00:00
                            - generic [ref=f2e1311]: 0 ชม. 0 น.
                        - cell "THLCH" [ref=f2e1312]
                        - cell "-" [ref=f2e1313]
                        - cell "99999999999999999 DF-VS261124000001 นอกระบบ" [ref=f2e1314]:
                          - generic [ref=f2e1315]:
                            - generic [ref=f2e1316]: "99999999999999999"
                            - generic [ref=f2e1317]: DF-VS261124000001
                            - generic [ref=f2e1318]: นอกระบบ
                        - cell "9 - Original" [ref=f2e1319]
                        - cell [ref=f2e1320]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1321] [cursor=pointer]:
                            - button "Accept" [ref=f2e1322]
                        - cell [ref=f2e1325]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1326] [cursor=pointer]:
                            - button "Accept" [ref=f2e1327]
                        - cell [ref=f2e1330]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1331] [cursor=pointer]:
                            - button "Accept" [ref=f2e1332]
                        - cell "Close Vessel" [ref=f2e1335]
                        - cell "-" [ref=f2e1336]
                        - cell "0.000 KGM" [ref=f2e1337]
                        - cell [ref=f2e1338]:
                          - button "0/0" [ref=f2e1340] [cursor=pointer]
                        - cell [ref=f2e1341]:
                          - button "0/0" [ref=f2e1343] [cursor=pointer]
                        - cell [ref=f2e1344]:
                          - button "0/0" [ref=f2e1346] [cursor=pointer]
                        - cell "papinintara" [ref=f2e1347]
                        - cell [ref=f2e1348]:
                          - img "more" [ref=f2e1350] [cursor=pointer]
                      - row [ref=f2e1353]:
                        - cell [ref=f2e1354]
                        - cell "16" [ref=f2e1355]
                        - cell "RTCSHIP RTCSHIP · -" [ref=f2e1356]:
                          - generic [ref=f2e1357]:
                            - generic [ref=f2e1358]: RTCSHIP
                            - generic [ref=f2e1359]: RTCSHIP · -
                        - cell "S001" [ref=f2e1360]
                        - cell "ATA 23/11/2026 01:00:00 0 ชม. 0 น." [ref=f2e1361]:
                          - generic [ref=f2e1362]:
                            - generic [ref=f2e1363]:
                              - generic [ref=f2e1364]: ATA
                              - text: 23/11/2026 01:00:00
                            - generic [ref=f2e1365]: 0 ชม. 0 น.
                        - cell "THLCH" [ref=f2e1366]
                        - cell "-" [ref=f2e1367]
                        - cell "23111111111111111111111111111111111 DF-VS261123000006 นอกระบบ" [ref=f2e1368]:
                          - generic [ref=f2e1369]:
                            - generic [ref=f2e1370]: "23111111111111111111111111111111111"
                            - generic [ref=f2e1371]: DF-VS261123000006
                            - generic [ref=f2e1372]: นอกระบบ
                        - cell "9 - Original" [ref=f2e1373]
                        - cell [ref=f2e1374]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1375] [cursor=pointer]:
                            - button "Accept" [ref=f2e1376]
                        - cell [ref=f2e1379]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1380] [cursor=pointer]:
                            - button "Accept" [ref=f2e1381]
                        - cell [ref=f2e1384]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1385] [cursor=pointer]:
                            - button "Accept" [ref=f2e1386]
                        - cell "Close Vessel" [ref=f2e1389]
                        - cell "-" [ref=f2e1390]
                        - cell "0.000 KGM" [ref=f2e1391]
                        - cell [ref=f2e1392]:
                          - button "0/0" [ref=f2e1394] [cursor=pointer]
                        - cell [ref=f2e1395]:
                          - button "0/0" [ref=f2e1397] [cursor=pointer]
                        - cell [ref=f2e1398]:
                          - button "0/0" [ref=f2e1400] [cursor=pointer]
                        - cell "papinintara" [ref=f2e1401]
                        - cell [ref=f2e1402]:
                          - img "more" [ref=f2e1404] [cursor=pointer]
                      - row [ref=f2e1407]:
                        - cell [ref=f2e1408]
                        - cell "17" [ref=f2e1409]
                        - cell "OOCL AMERICA VRWE8 · เรือหรือรถไฟ Container" [ref=f2e1410]:
                          - generic [ref=f2e1411]:
                            - generic [ref=f2e1412]: OOCL AMERICA
                            - generic [ref=f2e1413]: VRWE8 · เรือหรือรถไฟ Container
                        - cell "S004" [ref=f2e1414]
                        - cell "ATA 23/10/2026 01:00:00 0 ชม. 0 น." [ref=f2e1415]:
                          - generic [ref=f2e1416]:
                            - generic [ref=f2e1417]:
                              - generic [ref=f2e1418]: ATA
                              - text: 23/10/2026 01:00:00
                            - generic [ref=f2e1419]: 0 ชม. 0 น.
                        - cell "THLCH" [ref=f2e1420]
                        - cell "LCBA0" [ref=f2e1421]
                        - cell "23691022100000003 HDVJ700000008" [ref=f2e1422]:
                          - generic [ref=f2e1423]:
                            - generic [ref=f2e1424]: "23691022100000003"
                            - generic [ref=f2e1425]: HDVJ700000008
                        - cell "9 - Original" [ref=f2e1426]
                        - cell [ref=f2e1427]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1428] [cursor=pointer]:
                            - button "Accept" [ref=f2e1429]
                        - cell [ref=f2e1432]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1433] [cursor=pointer]:
                            - button "Send" [ref=f2e1434]
                        - cell [ref=f2e1437]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1438] [cursor=pointer]:
                            - button "Draft" [ref=f2e1439]
                        - cell "Close Vessel" [ref=f2e1442]
                        - cell "มีสินค้า" [ref=f2e1443]:
                          - generic "มีสินค้า" [ref=f2e1444]: ✓
                        - cell "100,000.000 KGM" [ref=f2e1445]
                        - cell [ref=f2e1446]:
                          - button "1/1" [ref=f2e1448] [cursor=pointer]
                        - cell [ref=f2e1449]:
                          - button "0/0" [ref=f2e1451] [cursor=pointer]
                        - cell [ref=f2e1452]:
                          - button "0/0" [ref=f2e1454] [cursor=pointer]
                        - cell "papinintara" [ref=f2e1455]
                        - cell [ref=f2e1456]:
                          - img "more" [ref=f2e1458] [cursor=pointer]
                      - row [ref=f2e1461]:
                        - cell [ref=f2e1462]
                        - cell "18" [ref=f2e1463]
                        - cell "RTCSHIP RTCSHIP · เรือหรือรถไฟ Container" [ref=f2e1464]:
                          - generic [ref=f2e1465]:
                            - generic [ref=f2e1466]: RTCSHIP
                            - generic [ref=f2e1467]: RTCSHIP · เรือหรือรถไฟ Container
                        - cell "S003" [ref=f2e1468]
                        - cell "ATA 21/10/2026 01:00:00 0 ชม. 0 น." [ref=f2e1469]:
                          - generic [ref=f2e1470]:
                            - generic [ref=f2e1471]:
                              - generic [ref=f2e1472]: ATA
                              - text: 21/10/2026 01:00:00
                            - generic [ref=f2e1473]: 0 ชม. 0 น.
                        - cell "THBKK" [ref=f2e1474]
                        - cell "BKK02" [ref=f2e1475]
                        - cell "23691013100000003 HDVJ700000005" [ref=f2e1476]:
                          - generic [ref=f2e1477]:
                            - generic [ref=f2e1478]: "23691013100000003"
                            - generic [ref=f2e1479]: HDVJ700000005
                        - cell "9 - Original" [ref=f2e1480]
                        - cell [ref=f2e1481]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1482] [cursor=pointer]:
                            - button "Accept" [ref=f2e1483]
                        - cell [ref=f2e1486]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1487] [cursor=pointer]:
                            - button "Send" [ref=f2e1488]
                        - cell [ref=f2e1491]:
                          - generic "ดู Timeline สถานะ" [ref=f2e1492] [cursor=pointer]:
                            - button "Draft" [ref=f2e1493]
                        - cell "Close Vessel" [ref=f2e1496]
                        - cell "มีสินค้า" [ref=f2e1497]:
                          - generic "มีสินค้า" [ref=f2e1498]: ✓
                        - cell "100,000.000 KGM" [ref=f2e1499]
                        - cell [ref=f2e1500]:
                          - button "0/1" [ref=f2e1502] [cursor=pointer]
                        - cell [ref=f2e1503]:
                          - button "0/0" [ref=f2e1505] [cursor=pointer]
                        - cell [ref=f2e1506]:
                          - button "0/0" [ref=f2e1508] [cursor=pointer]
                        - cell "papinintara" [ref=f2e1509]
                        - cell [ref=f2e1510]:
                          - img "more" [ref=f2e1512] [cursor=pointer]
                - status [ref=f2e1517]
              - list [ref=f2e1520]:
                - listitem [ref=f2e1521]: Total 18 items
                - listitem "Previous Page" [ref=f2e1522]:
                  - button [disabled] [ref=f2e1523]:
                    - img "left" [ref=f2e1524]
                - listitem "1" [ref=f2e1527] [cursor=pointer]
                - listitem "Next Page" [ref=f2e1529]:
                  - button [disabled] [ref=f2e1530]:
                    - img "right" [ref=f2e1531]
                - listitem [ref=f2e1534]:
                  - generic "Page Size" [ref=f2e1535] [cursor=pointer]:
                    - generic [ref=f2e1537]:
                      - combobox "Page Size" [ref=f2e1539]
                      - generic "25 / page" [ref=f2e1540]
```

# Test source

```ts
  1   | import { test, expect, Page } from '@playwright/test';
  2   | import { td } from './spectra_auth';
  3   | import { openVsed, rows, settle, clickChip, rowMenuItems, closeMenu, createVsedDraft, vsedUrl, gotoRetry } from './vsed_helpers';
  4   | import { markKnownDefect } from './known_defects';
  5   | 
  6   | // a known defect of the system runs as test.fail() (see known_defects.ts)
  7   | test.beforeEach(async ({}, info) => markKnownDefect(info));
  8   | 
  9   | // Vessel Schedule — row menu (FR-VS-05), calendar view (FR-VS-06), add/save (FR-VS-07)
  10  | 
  11  | const kinds = (items: string[]) => [...new Set(items.map(i => (/^XML/.test(i) ? 'XML' : i)))];
  12  | 
  13  | async function menuOf(page: Page, chip: string) {
  14  |   await openVsed(page);
  15  |   const n = await clickChip(page, chip);
  16  |   test.skip(n === 0, `BLOCKED: ระบบทดสอบไม่มีเอกสารสถานะ ${chip}`);
  17  |   const items = await rowMenuItems(page, rows(page).first());
  18  |   await closeMenu(page);
  19  |   test.info().annotations.push({ type: 'evidence', description: `${chip}: ${items.join(', ')}` });
  20  |   return items;
  21  | }
  22  | 
  23  | async function openCalendar(page: Page) {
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
> 92  |     expect(kinds(await menuOf(page, 'Close Vessel')), 'Close Vessel ต้องมีเฉพาะ View, XML').toEqual(['View', 'XML']);
      |                                                                                             ^ Error: Close Vessel ต้องมีเฉพาะ View, XML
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
  124 |       `คลิกเรือในปฏิทินแล้วไม่มี Popup ข้อมูลเรือ — ระบบเปิดหน้า "${page.url().split('/manifest/')[1] || page.url()}" แทน`).toBeGreaterThan(0);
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