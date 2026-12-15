# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_001_008.spec.ts >> Master Sea Cargo Manifest >> 69E-MMAN-003: ตรวจสอบการแสดงผลตารางข้อมูลแบบ Lazy Load และคอลัมน์ตามทิศทางขาเข้า/ขาออก
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_001_008.spec.ts:47:3

# Error details

```
Error: เลื่อนหน้าจอแล้วต้องโหลดข้อมูลเพิ่มจนครบ 227 รายการ — ตารางใช้การแบ่งหน้าแทน ("Total 227 items 1 2 3 ••• 10 25 / page")

expect(received).toBe(expected) // Object.is equality

Expected: 227
Received: 25
```

# Page snapshot

```yaml
- generic [active] [ref=f1e1]:
  - alert [ref=f1e2]
  - generic [ref=f1e4]:
    - complementary [ref=f1e6]:
      - generic [ref=f1e7]:
        - generic [ref=f1e8]:
          - generic [ref=f1e9] [cursor=pointer]:
            - img "logo" [ref=f1e10]
            - generic [ref=f1e11]: EzySuite
          - button [ref=f1e12] [cursor=pointer]:
            - img "menu-fold" [ref=f1e14]
        - generic [ref=f1e17]: MENU
        - menu [ref=f1e19]:
          - menuitem "home Home" [ref=f1e20] [cursor=pointer]:
            - img "home" [ref=f1e21]
            - generic [ref=f1e24]: Home
          - menuitem "System Control System Control" [ref=f1e26] [cursor=pointer]:
            - img "System Control" [ref=f1e27]
            - generic [ref=f1e28]: System Control
          - menuitem "CIS CIS" [ref=f1e30] [cursor=pointer]:
            - img "CIS" [ref=f1e31]
            - generic [ref=f1e32]: CIS
          - menuitem "Master Reference File Master Reference File" [ref=f1e34] [cursor=pointer]:
            - img "Master Reference File" [ref=f1e35]
            - generic [ref=f1e36]: Master Reference File
          - menuitem "Declaration Declaration" [ref=f1e38] [cursor=pointer]:
            - img "Declaration" [ref=f1e39]
            - generic [ref=f1e40]: Declaration
          - menuitem "Smart Tools Smart Tools" [ref=f1e42] [cursor=pointer]:
            - img "Smart Tools" [ref=f1e43]
            - generic [ref=f1e44]: Smart Tools
          - menuitem "Open API Open API" [ref=f1e46] [cursor=pointer]:
            - img "Open API" [ref=f1e47]
            - generic [ref=f1e48]: Open API
          - menuitem "Manifest Manifest" [expanded] [ref=f1e50] [cursor=pointer]:
            - img "Manifest" [ref=f1e51]
            - generic [ref=f1e52]: Manifest
          - menu [ref=f1e54]:
            - menuitem "• Air Manifest" [ref=f1e55] [cursor=pointer]:
              - generic: •
              - generic [ref=f1e56]: Air Manifest
            - menuitem "• Sea Manifest" [expanded] [ref=f1e58] [cursor=pointer]:
              - generic: •
              - generic [ref=f1e59]: Sea Manifest
            - menu [ref=f1e61]:
              - menuitem "o Inbound (VSED)" [expanded] [ref=f1e62] [cursor=pointer]:
                - generic: o
                - generic [ref=f1e63]: Inbound (VSED)
              - menu [ref=f1e65]:
                - menuitem "▪ Vessel Schedule (Inbound)" [ref=f1e66] [cursor=pointer]:
                  - generic: ▪
                  - generic [ref=f1e67]: Vessel Schedule (Inbound)
                - menuitem "▪ Ship Agent Operator (Inbound)" [ref=f1e69] [cursor=pointer]:
                  - generic: ▪
                  - generic [ref=f1e70]: Ship Agent Operator (Inbound)
                - menuitem "▪ Container List (Inbound)" [ref=f1e72] [cursor=pointer]:
                  - generic: ▪
                  - generic [ref=f1e73]: Container List (Inbound)
                - menuitem "▪ Master Sea Cargo Manifest (Inbound)" [ref=f1e75] [cursor=pointer]:
                  - generic: ▪
                  - generic [ref=f1e76]: Master Sea Cargo Manifest (Inbound)
              - menuitem "o Outbound (VSED)" [ref=f1e78] [cursor=pointer]:
                - generic: o
                - generic [ref=f1e79]: Outbound (VSED)
              - menuitem "o Sending Port" [ref=f1e81] [cursor=pointer]:
                - generic: o
                - generic [ref=f1e82]: Sending Port
            - menuitem "• Car Manifest" [ref=f1e84] [cursor=pointer]:
              - generic: •
              - generic [ref=f1e85]: Car Manifest
        - generic [ref=f1e87]: Copyright © 2025 EzySuite by TIFFA EDI Services Co., Ltd. All rights reserved. Version (Click)
    - generic [ref=f1e89]:
      - banner [ref=f1e90]:
        - generic [ref=f1e92]:
          - generic [ref=f1e97]:
            - combobox [ref=f1e99]
            - generic "HECE - Customs Broker -" [ref=f1e100]
          - generic [ref=f1e101]: AT
          - strong [ref=f1e105]: Akrad TF
          - img "logo" [ref=f1e106] [cursor=pointer]
      - main [ref=f1e107]:
        - generic [ref=f1e108]:
          - generic [ref=f1e109]:
            - generic [ref=f1e110]:
              - navigation [ref=f1e112]:
                - list [ref=f1e113]:
                  - listitem [ref=f1e114]: Manifest
                  - listitem [aria-hidden] [ref=f1e115]: /
                  - listitem [ref=f1e116]: Sea Manifest
                  - listitem [aria-hidden] [ref=f1e117]: /
                  - listitem [ref=f1e118]: Inbound (VSED)
                  - listitem [aria-hidden] [ref=f1e119]: /
                  - listitem [ref=f1e120]: Master Sea Cargo Manifest (Inbound)
              - heading "Master Sea Cargo Manifest (Inbound)" [level=1] [ref=f1e122]
            - button "plus Add Master Sea Cargo Manifest" [ref=f1e124] [cursor=pointer]:
              - img "plus" [ref=f1e125]
              - generic [ref=f1e129]: Add Master Sea Cargo Manifest
          - generic [ref=f1e130]:
            - region "กลุ่มสถานะ 1" [ref=f1e131]:
              - generic [ref=f1e132]: Draft / Error / Sent
              - generic [ref=f1e133]:
                - 'button "Draft: 218" [ref=f1e134] [cursor=pointer]'
                - 'button "Error: 2" [ref=f1e138] [cursor=pointer]'
                - 'button "Sent: 0" [ref=f1e142] [cursor=pointer]'
            - region "กลุ่มสถานะ 2" [ref=f1e146]:
              - generic [ref=f1e147]: Accept / Partial Accept
              - generic [ref=f1e148]:
                - 'button "Accept: 3" [ref=f1e149] [cursor=pointer]'
                - 'button "Partial Accept: 1" [ref=f1e153] [cursor=pointer]'
            - region "กลุ่มสถานะ 3" [ref=f1e157]:
              - generic [ref=f1e158]: Cancel
              - 'button "Cancel: 3" [ref=f1e160] [cursor=pointer]'
          - generic [ref=f1e165]:
            - generic [ref=f1e167]:
              - generic [ref=f1e168]:
                - img "search" [ref=f1e170]
                - textbox "ค้นหาด้วย Vessel Name / Callsign / Voyage No." [ref=f1e173]
              - button "Search" [ref=f1e174] [cursor=pointer]
              - button "Clear" [ref=f1e176] [cursor=pointer]
            - generic [ref=f1e178]:
              - generic [ref=f1e179]:
                - img "table" [ref=f1e180]
                - text: ตารางรายละเอียด Master Sea Cargo Manifest
              - button "filter Filter 12" [ref=f1e185] [cursor=pointer]:
                - generic [ref=f1e186]:
                  - generic [ref=f1e187]:
                    - img "filter" [ref=f1e188]
                    - text: Filter
                  - generic [ref=f1e191]: "12"
            - generic [ref=f1e192]:
              - generic [ref=f1e194]:
                - generic [ref=f1e199]:
                  - table [ref=f1e201]:
                    - rowgroup [ref=f1e218]:
                      - row [ref=f1e219]:
                        - columnheader [ref=f1e220]
                        - columnheader "ลำดับ" [ref=f1e221]
                        - columnheader "VESSEL INFORMATION" [ref=f1e222]
                        - columnheader "REFERENCE" [ref=f1e223]
                        - columnheader "CARGO SUMMARY" [ref=f1e224]
                        - columnheader "ใบขนฯ" [ref=f1e225]
                        - columnheader "RESPONSE" [ref=f1e226]
                        - columnheader "Created By" [ref=f1e227] [cursor=pointer]:
                          - generic [ref=f1e228]:
                            - generic [ref=f1e229]: Created By
                            - button [ref=f1e240]:
                              - img "search" [ref=f1e241]
                        - columnheader "Action" [ref=f1e244]
                      - row [ref=f1e245]:
                        - columnheader "Vessel Name / Voyage No. / RCN No." [ref=f1e246] [cursor=pointer]:
                          - generic [ref=f1e247]:
                            - generic [ref=f1e248]: Vessel Name / Voyage No. / RCN No.
                            - button [ref=f1e259]:
                              - img "search" [ref=f1e260]
                        - columnheader "ETA/ATA" [ref=f1e263] [cursor=pointer]:
                          - generic [ref=f1e264]:
                            - generic [ref=f1e265]: ETA/ATA
                            - button [ref=f1e276]:
                              - img "calendar" [ref=f1e277]
                        - columnheader "POD" [ref=f1e280] [cursor=pointer]:
                          - generic [ref=f1e281]:
                            - generic [ref=f1e282]: POD
                            - button [ref=f1e293]:
                              - img "search" [ref=f1e294]
                        - columnheader "Reference No." [ref=f1e297] [cursor=pointer]:
                          - generic [ref=f1e298]:
                            - generic [ref=f1e299]: Reference No.
                            - button [ref=f1e310]:
                              - img "search" [ref=f1e311]
                        - columnheader "B/L" [ref=f1e314] [cursor=pointer]:
                          - generic [ref=f1e315]:
                            - generic [ref=f1e316]: B/L
                            - button [ref=f1e327]:
                              - img "search" [ref=f1e328]
                        - columnheader "Cont." [ref=f1e331] [cursor=pointer]:
                          - generic [ref=f1e332]:
                            - generic [ref=f1e333]: Cont.
                            - button [ref=f1e344]:
                              - img "search" [ref=f1e345]
                        - columnheader "Gross Weight" [ref=f1e348] [cursor=pointer]:
                          - generic [ref=f1e349]:
                            - generic [ref=f1e350]: Gross Weight
                            - button [ref=f1e361]:
                              - img "search" [ref=f1e362]
                        - columnheader "ตัดบัญชี" [ref=f1e365] [cursor=pointer]
                        - columnheader "TCD" [ref=f1e376] [cursor=pointer]:
                          - generic [ref=f1e377]:
                            - generic [ref=f1e378]: TCD
                            - button [ref=f1e389]:
                              - img "filter" [ref=f1e390]
                        - columnheader "MD" [ref=f1e393] [cursor=pointer]:
                          - generic [ref=f1e394]:
                            - generic [ref=f1e395]: MD
                            - button [ref=f1e406]:
                              - img "filter" [ref=f1e407]
                        - columnheader "Port" [ref=f1e410] [cursor=pointer]:
                          - generic [ref=f1e411]:
                            - generic [ref=f1e412]: Port
                            - button [ref=f1e423]:
                              - img "filter" [ref=f1e424]
                  - table [ref=f1e428]:
                    - rowgroup [ref=f1e445]:
                      - row [ref=f1e446]:
                        - cell [ref=f1e447]:
                          - checkbox [ref=f1e450] [cursor=pointer]
                        - cell "1" [ref=f1e452]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e453]:
                          - generic [ref=f1e454]:
                            - generic [ref=f1e455]: KUO JANE
                            - generic [ref=f1e456]: Voy. KJ005M
                            - generic [ref=f1e457]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e458]:
                          - generic [ref=f1e461]:
                            - generic [ref=f1e462]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e463]
                        - cell "DF-MMAN261215000106" [ref=f1e464]
                        - cell "2" [ref=f1e465]
                        - cell "0" [ref=f1e466]
                        - cell "2,000.000 KGM" [ref=f1e467]
                        - cell "-" [ref=f1e470]
                        - cell "Draft 0/2" [ref=f1e471]:
                          - generic [ref=f1e472]:
                            - generic "ดู Timeline สถานะ" [ref=f1e473] [cursor=pointer]:
                              - button "Draft" [ref=f1e474]
                            - generic [ref=f1e477]: 0/2
                        - cell "Draft 0/2" [ref=f1e478]:
                          - generic [ref=f1e479]:
                            - generic "ดู Timeline สถานะ" [ref=f1e480] [cursor=pointer]:
                              - button "Draft" [ref=f1e481]
                            - generic [ref=f1e484]: 0/2
                        - cell "Draft 0/2" [ref=f1e485]:
                          - generic [ref=f1e486]:
                            - generic "ดู Timeline สถานะ" [ref=f1e487] [cursor=pointer]:
                              - button "Draft" [ref=f1e488]
                            - generic [ref=f1e491]: 0/2
                        - cell "Akrad TF" [ref=f1e492]
                        - cell [ref=f1e493]:
                          - img "more" [ref=f1e495] [cursor=pointer]
                      - row [ref=f1e498]:
                        - cell [ref=f1e499]:
                          - checkbox [ref=f1e502] [cursor=pointer]
                        - cell "2" [ref=f1e504]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e505]:
                          - generic [ref=f1e506]:
                            - generic [ref=f1e507]: KUO JANE
                            - generic [ref=f1e508]: Voy. KJ005M
                            - generic [ref=f1e509]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e510]:
                          - generic [ref=f1e513]:
                            - generic [ref=f1e514]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e515]
                        - cell "DF-MMAN261215000105" [ref=f1e516]
                        - cell "2" [ref=f1e517]
                        - cell "0" [ref=f1e518]
                        - cell "2,000.000 KGM" [ref=f1e519]
                        - cell "-" [ref=f1e522]
                        - cell "Draft 0/2" [ref=f1e523]:
                          - generic [ref=f1e524]:
                            - generic "ดู Timeline สถานะ" [ref=f1e525] [cursor=pointer]:
                              - button "Draft" [ref=f1e526]
                            - generic [ref=f1e529]: 0/2
                        - cell "Draft 0/2" [ref=f1e530]:
                          - generic [ref=f1e531]:
                            - generic "ดู Timeline สถานะ" [ref=f1e532] [cursor=pointer]:
                              - button "Draft" [ref=f1e533]
                            - generic [ref=f1e536]: 0/2
                        - cell "Draft 0/2" [ref=f1e537]:
                          - generic [ref=f1e538]:
                            - generic "ดู Timeline สถานะ" [ref=f1e539] [cursor=pointer]:
                              - button "Draft" [ref=f1e540]
                            - generic [ref=f1e543]: 0/2
                        - cell "Akrad TF" [ref=f1e544]
                        - cell [ref=f1e545]:
                          - img "more" [ref=f1e547] [cursor=pointer]
                      - row [ref=f1e550]:
                        - cell [ref=f1e551]:
                          - checkbox [ref=f1e554] [cursor=pointer]
                        - cell "3" [ref=f1e556]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e557]:
                          - generic [ref=f1e558]:
                            - generic [ref=f1e559]: KUO JANE
                            - generic [ref=f1e560]: Voy. KJ005M
                            - generic [ref=f1e561]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e562]:
                          - generic [ref=f1e565]:
                            - generic [ref=f1e566]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e567]
                        - cell "DF-MMAN261215000104" [ref=f1e568]
                        - cell "2" [ref=f1e569]
                        - cell "0" [ref=f1e570]
                        - cell "2,000.000 KGM" [ref=f1e571]
                        - cell "-" [ref=f1e574]
                        - cell "Draft 0/2" [ref=f1e575]:
                          - generic [ref=f1e576]:
                            - generic "ดู Timeline สถานะ" [ref=f1e577] [cursor=pointer]:
                              - button "Draft" [ref=f1e578]
                            - generic [ref=f1e581]: 0/2
                        - cell "Draft 0/2" [ref=f1e582]:
                          - generic [ref=f1e583]:
                            - generic "ดู Timeline สถานะ" [ref=f1e584] [cursor=pointer]:
                              - button "Draft" [ref=f1e585]
                            - generic [ref=f1e588]: 0/2
                        - cell "Draft 0/2" [ref=f1e589]:
                          - generic [ref=f1e590]:
                            - generic "ดู Timeline สถานะ" [ref=f1e591] [cursor=pointer]:
                              - button "Draft" [ref=f1e592]
                            - generic [ref=f1e595]: 0/2
                        - cell "Akrad TF" [ref=f1e596]
                        - cell [ref=f1e597]:
                          - img "more" [ref=f1e599] [cursor=pointer]
                      - row [ref=f1e602]:
                        - cell [ref=f1e603]:
                          - checkbox [ref=f1e606] [cursor=pointer]
                        - cell "4" [ref=f1e608]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e609]:
                          - generic [ref=f1e610]:
                            - generic [ref=f1e611]: KUO JANE
                            - generic [ref=f1e612]: Voy. KJ005M
                            - generic [ref=f1e613]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e614]:
                          - generic [ref=f1e617]:
                            - generic [ref=f1e618]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e619]
                        - cell "HECE000000018" [ref=f1e620]
                        - cell "2" [ref=f1e621]
                        - cell "0" [ref=f1e622]
                        - cell "2,000.000 KGM" [ref=f1e623]
                        - cell "-" [ref=f1e626]
                        - cell "Draft 0/2" [ref=f1e627]:
                          - generic [ref=f1e628]:
                            - generic "ดู Timeline สถานะ" [ref=f1e629] [cursor=pointer]:
                              - button "Draft" [ref=f1e630]
                            - generic [ref=f1e633]: 0/2
                        - cell "Draft 0/2" [ref=f1e634]:
                          - generic [ref=f1e635]:
                            - generic "ดู Timeline สถานะ" [ref=f1e636] [cursor=pointer]:
                              - button "Draft" [ref=f1e637]
                            - generic [ref=f1e640]: 0/2
                        - cell "Draft 0/2" [ref=f1e641]:
                          - generic [ref=f1e642]:
                            - generic "ดู Timeline สถานะ" [ref=f1e643] [cursor=pointer]:
                              - button "Draft" [ref=f1e644]
                            - generic [ref=f1e647]: 0/2
                        - cell "Akrad TF" [ref=f1e648]
                        - cell [ref=f1e649]:
                          - img "more" [ref=f1e651] [cursor=pointer]
                      - row [ref=f1e654]:
                        - cell [ref=f1e655]:
                          - checkbox [ref=f1e658] [cursor=pointer]
                        - cell "5" [ref=f1e660]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e661]:
                          - generic [ref=f1e662]:
                            - generic [ref=f1e663]: KUO JANE
                            - generic [ref=f1e664]: Voy. KJ005M
                            - generic [ref=f1e665]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e666]:
                          - generic [ref=f1e669]:
                            - generic [ref=f1e670]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e671]
                        - cell "DF-MMAN261215000102" [ref=f1e672]
                        - cell "2" [ref=f1e673]
                        - cell "0" [ref=f1e674]
                        - cell "2,000.000 KGM" [ref=f1e675]
                        - cell "-" [ref=f1e678]
                        - cell "Draft 0/2" [ref=f1e679]:
                          - generic [ref=f1e680]:
                            - generic "ดู Timeline สถานะ" [ref=f1e681] [cursor=pointer]:
                              - button "Draft" [ref=f1e682]
                            - generic [ref=f1e685]: 0/2
                        - cell "Draft 0/2" [ref=f1e686]:
                          - generic [ref=f1e687]:
                            - generic "ดู Timeline สถานะ" [ref=f1e688] [cursor=pointer]:
                              - button "Draft" [ref=f1e689]
                            - generic [ref=f1e692]: 0/2
                        - cell "Draft 0/2" [ref=f1e693]:
                          - generic [ref=f1e694]:
                            - generic "ดู Timeline สถานะ" [ref=f1e695] [cursor=pointer]:
                              - button "Draft" [ref=f1e696]
                            - generic [ref=f1e699]: 0/2
                        - cell "Akrad TF" [ref=f1e700]
                        - cell [ref=f1e701]:
                          - img "more" [ref=f1e703] [cursor=pointer]
                      - row [ref=f1e706]:
                        - cell [ref=f1e707]:
                          - checkbox [ref=f1e710] [cursor=pointer]
                        - cell "6" [ref=f1e712]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e713]:
                          - generic [ref=f1e714]:
                            - generic [ref=f1e715]: KUO JANE
                            - generic [ref=f1e716]: Voy. KJ005M
                            - generic [ref=f1e717]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e718]:
                          - generic [ref=f1e721]:
                            - generic [ref=f1e722]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e723]
                        - cell "DF-MMAN261215000101" [ref=f1e724]
                        - cell "1" [ref=f1e725]
                        - cell "0" [ref=f1e726]
                        - cell "1,000.000 KGM" [ref=f1e727]
                        - cell "-" [ref=f1e730]
                        - cell "Draft 0/1" [ref=f1e731]:
                          - generic [ref=f1e732]:
                            - generic "ดู Timeline สถานะ" [ref=f1e733] [cursor=pointer]:
                              - button "Draft" [ref=f1e734]
                            - generic [ref=f1e737]: 0/1
                        - cell "Draft 0/1" [ref=f1e738]:
                          - generic [ref=f1e739]:
                            - generic "ดู Timeline สถานะ" [ref=f1e740] [cursor=pointer]:
                              - button "Draft" [ref=f1e741]
                            - generic [ref=f1e744]: 0/1
                        - cell "Draft 0/1" [ref=f1e745]:
                          - generic [ref=f1e746]:
                            - generic "ดู Timeline สถานะ" [ref=f1e747] [cursor=pointer]:
                              - button "Draft" [ref=f1e748]
                            - generic [ref=f1e751]: 0/1
                        - cell "Akrad TF" [ref=f1e752]
                        - cell [ref=f1e753]:
                          - img "more" [ref=f1e755] [cursor=pointer]
                      - row [ref=f1e758]:
                        - cell [ref=f1e759]:
                          - checkbox [ref=f1e762] [cursor=pointer]
                        - cell "7" [ref=f1e764]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e765]:
                          - generic [ref=f1e766]:
                            - generic [ref=f1e767]: KUO JANE
                            - generic [ref=f1e768]: Voy. KJ005M
                            - generic [ref=f1e769]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e770]:
                          - generic [ref=f1e773]:
                            - generic [ref=f1e774]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e775]
                        - cell "DF-MMAN261215000100" [ref=f1e776]
                        - cell "2" [ref=f1e777]
                        - cell "0" [ref=f1e778]
                        - cell "2,000.000 KGM" [ref=f1e779]
                        - cell "-" [ref=f1e782]
                        - cell "Draft 0/2" [ref=f1e783]:
                          - generic [ref=f1e784]:
                            - generic "ดู Timeline สถานะ" [ref=f1e785] [cursor=pointer]:
                              - button "Draft" [ref=f1e786]
                            - generic [ref=f1e789]: 0/2
                        - cell "Draft 0/2" [ref=f1e790]:
                          - generic [ref=f1e791]:
                            - generic "ดู Timeline สถานะ" [ref=f1e792] [cursor=pointer]:
                              - button "Draft" [ref=f1e793]
                            - generic [ref=f1e796]: 0/2
                        - cell "Draft 0/2" [ref=f1e797]:
                          - generic [ref=f1e798]:
                            - generic "ดู Timeline สถานะ" [ref=f1e799] [cursor=pointer]:
                              - button "Draft" [ref=f1e800]
                            - generic [ref=f1e803]: 0/2
                        - cell "Akrad TF" [ref=f1e804]
                        - cell [ref=f1e805]:
                          - img "more" [ref=f1e807] [cursor=pointer]
                      - row [ref=f1e810]:
                        - cell [ref=f1e811]:
                          - checkbox [ref=f1e814] [cursor=pointer]
                        - cell "8" [ref=f1e816]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e817]:
                          - generic [ref=f1e818]:
                            - generic [ref=f1e819]: KUO JANE
                            - generic [ref=f1e820]: Voy. KJ005M
                            - generic [ref=f1e821]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e822]:
                          - generic [ref=f1e825]:
                            - generic [ref=f1e826]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e827]
                        - cell "DF-MMAN261215000099" [ref=f1e828]
                        - cell "0" [ref=f1e829]
                        - cell "0" [ref=f1e830]
                        - cell "-" [ref=f1e831]
                        - cell "-" [ref=f1e832]
                        - cell "Draft 0/0" [ref=f1e833]:
                          - generic [ref=f1e834]:
                            - generic "ดู Timeline สถานะ" [ref=f1e835] [cursor=pointer]:
                              - button "Draft" [ref=f1e836]
                            - generic [ref=f1e839]: 0/0
                        - cell "Draft 0/0" [ref=f1e840]:
                          - generic [ref=f1e841]:
                            - generic "ดู Timeline สถานะ" [ref=f1e842] [cursor=pointer]:
                              - button "Draft" [ref=f1e843]
                            - generic [ref=f1e846]: 0/0
                        - cell "Draft 0/0" [ref=f1e847]:
                          - generic [ref=f1e848]:
                            - generic "ดู Timeline สถานะ" [ref=f1e849] [cursor=pointer]:
                              - button "Draft" [ref=f1e850]
                            - generic [ref=f1e853]: 0/0
                        - cell "Akrad TF" [ref=f1e854]
                        - cell [ref=f1e855]:
                          - img "more" [ref=f1e857] [cursor=pointer]
                      - row [ref=f1e860]:
                        - cell [ref=f1e861]:
                          - checkbox [ref=f1e864] [cursor=pointer]
                        - cell "9" [ref=f1e866]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e867]:
                          - generic [ref=f1e868]:
                            - generic [ref=f1e869]: KUO JANE
                            - generic [ref=f1e870]: Voy. KJ005M
                            - generic [ref=f1e871]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e872]:
                          - generic [ref=f1e875]:
                            - generic [ref=f1e876]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e877]
                        - cell "DF-MMAN261215000098" [ref=f1e878]
                        - cell "0" [ref=f1e879]
                        - cell "0" [ref=f1e880]
                        - cell "-" [ref=f1e881]
                        - cell "-" [ref=f1e882]
                        - cell "Draft 0/0" [ref=f1e883]:
                          - generic [ref=f1e884]:
                            - generic "ดู Timeline สถานะ" [ref=f1e885] [cursor=pointer]:
                              - button "Draft" [ref=f1e886]
                            - generic [ref=f1e889]: 0/0
                        - cell "Draft 0/0" [ref=f1e890]:
                          - generic [ref=f1e891]:
                            - generic "ดู Timeline สถานะ" [ref=f1e892] [cursor=pointer]:
                              - button "Draft" [ref=f1e893]
                            - generic [ref=f1e896]: 0/0
                        - cell "Draft 0/0" [ref=f1e897]:
                          - generic [ref=f1e898]:
                            - generic "ดู Timeline สถานะ" [ref=f1e899] [cursor=pointer]:
                              - button "Draft" [ref=f1e900]
                            - generic [ref=f1e903]: 0/0
                        - cell "Akrad TF" [ref=f1e904]
                        - cell [ref=f1e905]:
                          - img "more" [ref=f1e907] [cursor=pointer]
                      - row [ref=f1e910]:
                        - cell [ref=f1e911]:
                          - checkbox [ref=f1e914] [cursor=pointer]
                        - cell "10" [ref=f1e916]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e917]:
                          - generic [ref=f1e918]:
                            - generic [ref=f1e919]: KUO JANE
                            - generic [ref=f1e920]: Voy. KJ005M
                            - generic [ref=f1e921]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e922]:
                          - generic [ref=f1e925]:
                            - generic [ref=f1e926]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e927]
                        - cell "DF-MMAN261215000095" [ref=f1e928]
                        - cell "1" [ref=f1e929]
                        - cell "64" [ref=f1e930]
                        - cell "600.000 KGM" [ref=f1e931]
                        - cell "-" [ref=f1e934]
                        - cell "Draft 0/1" [ref=f1e935]:
                          - generic [ref=f1e936]:
                            - generic "ดู Timeline สถานะ" [ref=f1e937] [cursor=pointer]:
                              - button "Draft" [ref=f1e938]
                            - generic [ref=f1e941]: 0/1
                        - cell "Draft 0/1" [ref=f1e942]:
                          - generic [ref=f1e943]:
                            - generic "ดู Timeline สถานะ" [ref=f1e944] [cursor=pointer]:
                              - button "Draft" [ref=f1e945]
                            - generic [ref=f1e948]: 0/1
                        - cell "Draft 0/1" [ref=f1e949]:
                          - generic [ref=f1e950]:
                            - generic "ดู Timeline สถานะ" [ref=f1e951] [cursor=pointer]:
                              - button "Draft" [ref=f1e952]
                            - generic [ref=f1e955]: 0/1
                        - cell "Akrad TF" [ref=f1e956]
                        - cell [ref=f1e957]:
                          - img "more" [ref=f1e959] [cursor=pointer]
                      - row [ref=f1e962]:
                        - cell [ref=f1e963]:
                          - checkbox [ref=f1e966] [cursor=pointer]
                        - cell "11" [ref=f1e968]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e969]:
                          - generic [ref=f1e970]:
                            - generic [ref=f1e971]: KUO JANE
                            - generic [ref=f1e972]: Voy. KJ005M
                            - generic [ref=f1e973]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e974]:
                          - generic [ref=f1e977]:
                            - generic [ref=f1e978]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e979]
                        - cell "DF-MMAN261215000094" [ref=f1e980]
                        - cell "1" [ref=f1e981]
                        - cell "64" [ref=f1e982]
                        - cell "700.000 KGM" [ref=f1e983]
                        - cell "-" [ref=f1e986]
                        - cell "Draft 0/1" [ref=f1e987]:
                          - generic [ref=f1e988]:
                            - generic "ดู Timeline สถานะ" [ref=f1e989] [cursor=pointer]:
                              - button "Draft" [ref=f1e990]
                            - generic [ref=f1e993]: 0/1
                        - cell "Draft 0/1" [ref=f1e994]:
                          - generic [ref=f1e995]:
                            - generic "ดู Timeline สถานะ" [ref=f1e996] [cursor=pointer]:
                              - button "Draft" [ref=f1e997]
                            - generic [ref=f1e1000]: 0/1
                        - cell "Draft 0/1" [ref=f1e1001]:
                          - generic [ref=f1e1002]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1003] [cursor=pointer]:
                              - button "Draft" [ref=f1e1004]
                            - generic [ref=f1e1007]: 0/1
                        - cell "Akrad TF" [ref=f1e1008]
                        - cell [ref=f1e1009]:
                          - img "more" [ref=f1e1011] [cursor=pointer]
                      - row [ref=f1e1014]:
                        - cell [ref=f1e1015]:
                          - checkbox [ref=f1e1018] [cursor=pointer]
                        - cell "12" [ref=f1e1020]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1021]:
                          - generic [ref=f1e1022]:
                            - generic [ref=f1e1023]: KUO JANE
                            - generic [ref=f1e1024]: Voy. KJ005M
                            - generic [ref=f1e1025]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1026]:
                          - generic [ref=f1e1029]:
                            - generic [ref=f1e1030]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1031]
                        - cell "DF-MMAN261215000093" [ref=f1e1032]
                        - cell "1" [ref=f1e1033]
                        - cell "64" [ref=f1e1034]
                        - cell "900.000 KGM" [ref=f1e1035]
                        - cell "-" [ref=f1e1038]
                        - cell "Draft 0/1" [ref=f1e1039]:
                          - generic [ref=f1e1040]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1041] [cursor=pointer]:
                              - button "Draft" [ref=f1e1042]
                            - generic [ref=f1e1045]: 0/1
                        - cell "Draft 0/1" [ref=f1e1046]:
                          - generic [ref=f1e1047]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1048] [cursor=pointer]:
                              - button "Draft" [ref=f1e1049]
                            - generic [ref=f1e1052]: 0/1
                        - cell "Draft 0/1" [ref=f1e1053]:
                          - generic [ref=f1e1054]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1055] [cursor=pointer]:
                              - button "Draft" [ref=f1e1056]
                            - generic [ref=f1e1059]: 0/1
                        - cell "Akrad TF" [ref=f1e1060]
                        - cell [ref=f1e1061]:
                          - img "more" [ref=f1e1063] [cursor=pointer]
                      - row [ref=f1e1066]:
                        - cell [ref=f1e1067]:
                          - checkbox [ref=f1e1070] [cursor=pointer]
                        - cell "13" [ref=f1e1072]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1073]:
                          - generic [ref=f1e1074]:
                            - generic [ref=f1e1075]: KUO JANE
                            - generic [ref=f1e1076]: Voy. KJ005M
                            - generic [ref=f1e1077]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1078]:
                          - generic [ref=f1e1081]:
                            - generic [ref=f1e1082]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1083]
                        - cell "DF-MMAN261215000092" [ref=f1e1084]
                        - cell "1" [ref=f1e1085]
                        - cell "64" [ref=f1e1086]
                        - cell "800.000 KGM" [ref=f1e1087]
                        - cell "-" [ref=f1e1090]
                        - cell "Draft 0/1" [ref=f1e1091]:
                          - generic [ref=f1e1092]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1093] [cursor=pointer]:
                              - button "Draft" [ref=f1e1094]
                            - generic [ref=f1e1097]: 0/1
                        - cell "Draft 0/1" [ref=f1e1098]:
                          - generic [ref=f1e1099]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1100] [cursor=pointer]:
                              - button "Draft" [ref=f1e1101]
                            - generic [ref=f1e1104]: 0/1
                        - cell "Draft 0/1" [ref=f1e1105]:
                          - generic [ref=f1e1106]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1107] [cursor=pointer]:
                              - button "Draft" [ref=f1e1108]
                            - generic [ref=f1e1111]: 0/1
                        - cell "Akrad TF" [ref=f1e1112]
                        - cell [ref=f1e1113]:
                          - img "more" [ref=f1e1115] [cursor=pointer]
                      - row [ref=f1e1118]:
                        - cell [ref=f1e1119]:
                          - checkbox [ref=f1e1122] [cursor=pointer]
                        - cell "14" [ref=f1e1124]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1125]:
                          - generic [ref=f1e1126]:
                            - generic [ref=f1e1127]: KUO JANE
                            - generic [ref=f1e1128]: Voy. KJ005M
                            - generic [ref=f1e1129]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1130]:
                          - generic [ref=f1e1133]:
                            - generic [ref=f1e1134]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1135]
                        - cell "DF-MMAN261215000091" [ref=f1e1136]
                        - cell "2" [ref=f1e1137]
                        - cell "0" [ref=f1e1138]
                        - cell "1,545.500 KGM" [ref=f1e1139]
                        - cell "-" [ref=f1e1142]
                        - cell "Draft 0/2" [ref=f1e1143]:
                          - generic [ref=f1e1144]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1145] [cursor=pointer]:
                              - button "Draft" [ref=f1e1146]
                            - generic [ref=f1e1149]: 0/2
                        - cell "Draft 0/2" [ref=f1e1150]:
                          - generic [ref=f1e1151]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1152] [cursor=pointer]:
                              - button "Draft" [ref=f1e1153]
                            - generic [ref=f1e1156]: 0/2
                        - cell "Draft 0/2" [ref=f1e1157]:
                          - generic [ref=f1e1158]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1159] [cursor=pointer]:
                              - button "Draft" [ref=f1e1160]
                            - generic [ref=f1e1163]: 0/2
                        - cell "Akrad TF" [ref=f1e1164]
                        - cell [ref=f1e1165]:
                          - img "more" [ref=f1e1167] [cursor=pointer]
                      - row [ref=f1e1170]:
                        - cell [ref=f1e1171]:
                          - checkbox [ref=f1e1174] [cursor=pointer]
                        - cell "15" [ref=f1e1176]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1177]:
                          - generic [ref=f1e1178]:
                            - generic [ref=f1e1179]: KUO JANE
                            - generic [ref=f1e1180]: Voy. KJ005M
                            - generic [ref=f1e1181]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1182]:
                          - generic [ref=f1e1185]:
                            - generic [ref=f1e1186]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1187]
                        - cell "DF-MMAN261215000090" [ref=f1e1188]
                        - cell "1" [ref=f1e1189]
                        - cell "64" [ref=f1e1190]
                        - cell "700.000 KGM" [ref=f1e1191]
                        - cell "-" [ref=f1e1194]
                        - cell "Draft 0/1" [ref=f1e1195]:
                          - generic [ref=f1e1196]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1197] [cursor=pointer]:
                              - button "Draft" [ref=f1e1198]
                            - generic [ref=f1e1201]: 0/1
                        - cell "Draft 0/1" [ref=f1e1202]:
                          - generic [ref=f1e1203]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1204] [cursor=pointer]:
                              - button "Draft" [ref=f1e1205]
                            - generic [ref=f1e1208]: 0/1
                        - cell "Draft 0/1" [ref=f1e1209]:
                          - generic [ref=f1e1210]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1211] [cursor=pointer]:
                              - button "Draft" [ref=f1e1212]
                            - generic [ref=f1e1215]: 0/1
                        - cell "Akrad TF" [ref=f1e1216]
                        - cell [ref=f1e1217]:
                          - img "more" [ref=f1e1219] [cursor=pointer]
                      - row [ref=f1e1222]:
                        - cell [ref=f1e1223]:
                          - checkbox [ref=f1e1226] [cursor=pointer]
                        - cell "16" [ref=f1e1228]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1229]:
                          - generic [ref=f1e1230]:
                            - generic [ref=f1e1231]: KUO JANE
                            - generic [ref=f1e1232]: Voy. KJ005M
                            - generic [ref=f1e1233]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1234]:
                          - generic [ref=f1e1237]:
                            - generic [ref=f1e1238]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1239]
                        - cell "DF-MMAN261215000089" [ref=f1e1240]
                        - cell "1" [ref=f1e1241]
                        - cell "64" [ref=f1e1242]
                        - cell "600.000 KGM" [ref=f1e1243]
                        - cell "-" [ref=f1e1246]
                        - cell "Draft 0/1" [ref=f1e1247]:
                          - generic [ref=f1e1248]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1249] [cursor=pointer]:
                              - button "Draft" [ref=f1e1250]
                            - generic [ref=f1e1253]: 0/1
                        - cell "Draft 0/1" [ref=f1e1254]:
                          - generic [ref=f1e1255]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1256] [cursor=pointer]:
                              - button "Draft" [ref=f1e1257]
                            - generic [ref=f1e1260]: 0/1
                        - cell "Draft 0/1" [ref=f1e1261]:
                          - generic [ref=f1e1262]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1263] [cursor=pointer]:
                              - button "Draft" [ref=f1e1264]
                            - generic [ref=f1e1267]: 0/1
                        - cell "Akrad TF" [ref=f1e1268]
                        - cell [ref=f1e1269]:
                          - img "more" [ref=f1e1271] [cursor=pointer]
                      - row [ref=f1e1274]:
                        - cell [ref=f1e1275]:
                          - checkbox [ref=f1e1278] [cursor=pointer]
                        - cell "17" [ref=f1e1280]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1281]:
                          - generic [ref=f1e1282]:
                            - generic [ref=f1e1283]: KUO JANE
                            - generic [ref=f1e1284]: Voy. KJ005M
                            - generic [ref=f1e1285]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1286]:
                          - generic [ref=f1e1289]:
                            - generic [ref=f1e1290]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1291]
                        - cell "DF-MMAN261215000088" [ref=f1e1292]
                        - cell "1" [ref=f1e1293]
                        - cell "64" [ref=f1e1294]
                        - cell "700.000 KGM" [ref=f1e1295]
                        - cell "-" [ref=f1e1298]
                        - cell "Draft 0/1" [ref=f1e1299]:
                          - generic [ref=f1e1300]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1301] [cursor=pointer]:
                              - button "Draft" [ref=f1e1302]
                            - generic [ref=f1e1305]: 0/1
                        - cell "Draft 0/1" [ref=f1e1306]:
                          - generic [ref=f1e1307]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1308] [cursor=pointer]:
                              - button "Draft" [ref=f1e1309]
                            - generic [ref=f1e1312]: 0/1
                        - cell "Draft 0/1" [ref=f1e1313]:
                          - generic [ref=f1e1314]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1315] [cursor=pointer]:
                              - button "Draft" [ref=f1e1316]
                            - generic [ref=f1e1319]: 0/1
                        - cell "Akrad TF" [ref=f1e1320]
                        - cell [ref=f1e1321]:
                          - img "more" [ref=f1e1323] [cursor=pointer]
                      - row [ref=f1e1326]:
                        - cell [ref=f1e1327]:
                          - checkbox [ref=f1e1330] [cursor=pointer]
                        - cell "18" [ref=f1e1332]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1333]:
                          - generic [ref=f1e1334]:
                            - generic [ref=f1e1335]: KUO JANE
                            - generic [ref=f1e1336]: Voy. KJ005M
                            - generic [ref=f1e1337]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1338]:
                          - generic [ref=f1e1341]:
                            - generic [ref=f1e1342]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1343]
                        - cell "DF-MMAN261215000087" [ref=f1e1344]
                        - cell "1" [ref=f1e1345]
                        - cell "64" [ref=f1e1346]
                        - cell "900.000 KGM" [ref=f1e1347]
                        - cell "-" [ref=f1e1350]
                        - cell "Draft 0/1" [ref=f1e1351]:
                          - generic [ref=f1e1352]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1353] [cursor=pointer]:
                              - button "Draft" [ref=f1e1354]
                            - generic [ref=f1e1357]: 0/1
                        - cell "Draft 0/1" [ref=f1e1358]:
                          - generic [ref=f1e1359]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1360] [cursor=pointer]:
                              - button "Draft" [ref=f1e1361]
                            - generic [ref=f1e1364]: 0/1
                        - cell "Draft 0/1" [ref=f1e1365]:
                          - generic [ref=f1e1366]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1367] [cursor=pointer]:
                              - button "Draft" [ref=f1e1368]
                            - generic [ref=f1e1371]: 0/1
                        - cell "Akrad TF" [ref=f1e1372]
                        - cell [ref=f1e1373]:
                          - img "more" [ref=f1e1375] [cursor=pointer]
                      - row [ref=f1e1378]:
                        - cell [ref=f1e1379]:
                          - checkbox [ref=f1e1382] [cursor=pointer]
                        - cell "19" [ref=f1e1384]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1385]:
                          - generic [ref=f1e1386]:
                            - generic [ref=f1e1387]: KUO JANE
                            - generic [ref=f1e1388]: Voy. KJ005M
                            - generic [ref=f1e1389]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1390]:
                          - generic [ref=f1e1393]:
                            - generic [ref=f1e1394]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1395]
                        - cell "DF-MMAN261215000085" [ref=f1e1396]
                        - cell "1" [ref=f1e1397]
                        - cell "64" [ref=f1e1398]
                        - cell "600.000 KGM" [ref=f1e1399]
                        - cell "-" [ref=f1e1402]
                        - cell "Draft 0/1" [ref=f1e1403]:
                          - generic [ref=f1e1404]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1405] [cursor=pointer]:
                              - button "Draft" [ref=f1e1406]
                            - generic [ref=f1e1409]: 0/1
                        - cell "Draft 0/1" [ref=f1e1410]:
                          - generic [ref=f1e1411]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1412] [cursor=pointer]:
                              - button "Draft" [ref=f1e1413]
                            - generic [ref=f1e1416]: 0/1
                        - cell "Draft 0/1" [ref=f1e1417]:
                          - generic [ref=f1e1418]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1419] [cursor=pointer]:
                              - button "Draft" [ref=f1e1420]
                            - generic [ref=f1e1423]: 0/1
                        - cell "Akrad TF" [ref=f1e1424]
                        - cell [ref=f1e1425]:
                          - img "more" [ref=f1e1427] [cursor=pointer]
                      - row [ref=f1e1430]:
                        - cell [ref=f1e1431]:
                          - checkbox [ref=f1e1434] [cursor=pointer]
                        - cell "20" [ref=f1e1436]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1437]:
                          - generic [ref=f1e1438]:
                            - generic [ref=f1e1439]: KUO JANE
                            - generic [ref=f1e1440]: Voy. KJ005M
                            - generic [ref=f1e1441]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1442]:
                          - generic [ref=f1e1445]:
                            - generic [ref=f1e1446]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1447]
                        - cell "DF-MMAN261215000084" [ref=f1e1448]
                        - cell "1" [ref=f1e1449]
                        - cell "64" [ref=f1e1450]
                        - cell "700.000 KGM" [ref=f1e1451]
                        - cell "-" [ref=f1e1454]
                        - cell "Draft 0/1" [ref=f1e1455]:
                          - generic [ref=f1e1456]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1457] [cursor=pointer]:
                              - button "Draft" [ref=f1e1458]
                            - generic [ref=f1e1461]: 0/1
                        - cell "Draft 0/1" [ref=f1e1462]:
                          - generic [ref=f1e1463]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1464] [cursor=pointer]:
                              - button "Draft" [ref=f1e1465]
                            - generic [ref=f1e1468]: 0/1
                        - cell "Draft 0/1" [ref=f1e1469]:
                          - generic [ref=f1e1470]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1471] [cursor=pointer]:
                              - button "Draft" [ref=f1e1472]
                            - generic [ref=f1e1475]: 0/1
                        - cell "Akrad TF" [ref=f1e1476]
                        - cell [ref=f1e1477]:
                          - img "more" [ref=f1e1479] [cursor=pointer]
                      - row [ref=f1e1482]:
                        - cell [ref=f1e1483]:
                          - checkbox [ref=f1e1486] [cursor=pointer]
                        - cell "21" [ref=f1e1488]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1489]:
                          - generic [ref=f1e1490]:
                            - generic [ref=f1e1491]: KUO JANE
                            - generic [ref=f1e1492]: Voy. KJ005M
                            - generic [ref=f1e1493]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1494]:
                          - generic [ref=f1e1497]:
                            - generic [ref=f1e1498]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1499]
                        - cell "DF-MMAN261215000083" [ref=f1e1500]
                        - cell "1" [ref=f1e1501]
                        - cell "64" [ref=f1e1502]
                        - cell "900.000 KGM" [ref=f1e1503]
                        - cell "-" [ref=f1e1506]
                        - cell "Draft 0/1" [ref=f1e1507]:
                          - generic [ref=f1e1508]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1509] [cursor=pointer]:
                              - button "Draft" [ref=f1e1510]
                            - generic [ref=f1e1513]: 0/1
                        - cell "Draft 0/1" [ref=f1e1514]:
                          - generic [ref=f1e1515]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1516] [cursor=pointer]:
                              - button "Draft" [ref=f1e1517]
                            - generic [ref=f1e1520]: 0/1
                        - cell "Draft 0/1" [ref=f1e1521]:
                          - generic [ref=f1e1522]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1523] [cursor=pointer]:
                              - button "Draft" [ref=f1e1524]
                            - generic [ref=f1e1527]: 0/1
                        - cell "Akrad TF" [ref=f1e1528]
                        - cell [ref=f1e1529]:
                          - img "more" [ref=f1e1531] [cursor=pointer]
                      - row [ref=f1e1534]:
                        - cell [ref=f1e1535]:
                          - checkbox [ref=f1e1538] [cursor=pointer]
                        - cell "22" [ref=f1e1540]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1541]:
                          - generic [ref=f1e1542]:
                            - generic [ref=f1e1543]: KUO JANE
                            - generic [ref=f1e1544]: Voy. KJ005M
                            - generic [ref=f1e1545]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1546]:
                          - generic [ref=f1e1549]:
                            - generic [ref=f1e1550]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1551]
                        - cell "DF-MMAN261215000082" [ref=f1e1552]
                        - cell "1" [ref=f1e1553]
                        - cell "64" [ref=f1e1554]
                        - cell "800.000 KGM" [ref=f1e1555]
                        - cell "-" [ref=f1e1558]
                        - cell "Draft 0/1" [ref=f1e1559]:
                          - generic [ref=f1e1560]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1561] [cursor=pointer]:
                              - button "Draft" [ref=f1e1562]
                            - generic [ref=f1e1565]: 0/1
                        - cell "Draft 0/1" [ref=f1e1566]:
                          - generic [ref=f1e1567]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1568] [cursor=pointer]:
                              - button "Draft" [ref=f1e1569]
                            - generic [ref=f1e1572]: 0/1
                        - cell "Draft 0/1" [ref=f1e1573]:
                          - generic [ref=f1e1574]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1575] [cursor=pointer]:
                              - button "Draft" [ref=f1e1576]
                            - generic [ref=f1e1579]: 0/1
                        - cell "Akrad TF" [ref=f1e1580]
                        - cell [ref=f1e1581]:
                          - img "more" [ref=f1e1583] [cursor=pointer]
                      - row [ref=f1e1586]:
                        - cell [ref=f1e1587]:
                          - checkbox [ref=f1e1590] [cursor=pointer]
                        - cell "23" [ref=f1e1592]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1593]:
                          - generic [ref=f1e1594]:
                            - generic [ref=f1e1595]: KUO JANE
                            - generic [ref=f1e1596]: Voy. KJ005M
                            - generic [ref=f1e1597]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1598]:
                          - generic [ref=f1e1601]:
                            - generic [ref=f1e1602]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1603]
                        - cell "DF-MMAN261215000081" [ref=f1e1604]
                        - cell "2" [ref=f1e1605]
                        - cell "0" [ref=f1e1606]
                        - cell "1,545.500 KGM" [ref=f1e1607]
                        - cell "-" [ref=f1e1610]
                        - cell "Draft 0/2" [ref=f1e1611]:
                          - generic [ref=f1e1612]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1613] [cursor=pointer]:
                              - button "Draft" [ref=f1e1614]
                            - generic [ref=f1e1617]: 0/2
                        - cell "Draft 0/2" [ref=f1e1618]:
                          - generic [ref=f1e1619]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1620] [cursor=pointer]:
                              - button "Draft" [ref=f1e1621]
                            - generic [ref=f1e1624]: 0/2
                        - cell "Draft 0/2" [ref=f1e1625]:
                          - generic [ref=f1e1626]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1627] [cursor=pointer]:
                              - button "Draft" [ref=f1e1628]
                            - generic [ref=f1e1631]: 0/2
                        - cell "Akrad TF" [ref=f1e1632]
                        - cell [ref=f1e1633]:
                          - img "more" [ref=f1e1635] [cursor=pointer]
                      - row [ref=f1e1638]:
                        - cell [ref=f1e1639]:
                          - checkbox [ref=f1e1642] [cursor=pointer]
                        - cell "24" [ref=f1e1644]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1645]:
                          - generic [ref=f1e1646]:
                            - generic [ref=f1e1647]: KUO JANE
                            - generic [ref=f1e1648]: Voy. KJ005M
                            - generic [ref=f1e1649]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1650]:
                          - generic [ref=f1e1653]:
                            - generic [ref=f1e1654]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1655]
                        - cell "DF-MMAN261215000080" [ref=f1e1656]
                        - cell "1" [ref=f1e1657]
                        - cell "64" [ref=f1e1658]
                        - cell "700.000 KGM" [ref=f1e1659]
                        - cell "-" [ref=f1e1662]
                        - cell "Draft 0/1" [ref=f1e1663]:
                          - generic [ref=f1e1664]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1665] [cursor=pointer]:
                              - button "Draft" [ref=f1e1666]
                            - generic [ref=f1e1669]: 0/1
                        - cell "Draft 0/1" [ref=f1e1670]:
                          - generic [ref=f1e1671]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1672] [cursor=pointer]:
                              - button "Draft" [ref=f1e1673]
                            - generic [ref=f1e1676]: 0/1
                        - cell "Draft 0/1" [ref=f1e1677]:
                          - generic [ref=f1e1678]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1679] [cursor=pointer]:
                              - button "Draft" [ref=f1e1680]
                            - generic [ref=f1e1683]: 0/1
                        - cell "Akrad TF" [ref=f1e1684]
                        - cell [ref=f1e1685]:
                          - img "more" [ref=f1e1687] [cursor=pointer]
                      - row [ref=f1e1690]:
                        - cell [ref=f1e1691]:
                          - checkbox [ref=f1e1694] [cursor=pointer]
                        - cell "25" [ref=f1e1696]
                        - cell "KUO JANE Voy. KJ005M 23691203100000015" [ref=f1e1697]:
                          - generic [ref=f1e1698]:
                            - generic [ref=f1e1699]: KUO JANE
                            - generic [ref=f1e1700]: Voy. KJ005M
                            - generic [ref=f1e1701]: "23691203100000015"
                        - cell "ETA 17/12/2026 17:00:00" [ref=f1e1702]:
                          - generic [ref=f1e1705]:
                            - generic [ref=f1e1706]: ETA
                            - text: 17/12/2026 17:00:00
                        - cell "THLCH" [ref=f1e1707]
                        - cell "DF-MMAN261215000079" [ref=f1e1708]
                        - cell "1" [ref=f1e1709]
                        - cell "64" [ref=f1e1710]
                        - cell "900.000 KGM" [ref=f1e1711]
                        - cell "-" [ref=f1e1714]
                        - cell "Draft 0/1" [ref=f1e1715]:
                          - generic [ref=f1e1716]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1717] [cursor=pointer]:
                              - button "Draft" [ref=f1e1718]
                            - generic [ref=f1e1721]: 0/1
                        - cell "Draft 0/1" [ref=f1e1722]:
                          - generic [ref=f1e1723]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1724] [cursor=pointer]:
                              - button "Draft" [ref=f1e1725]
                            - generic [ref=f1e1728]: 0/1
                        - cell "Draft 0/1" [ref=f1e1729]:
                          - generic [ref=f1e1730]:
                            - generic "ดู Timeline สถานะ" [ref=f1e1731] [cursor=pointer]:
                              - button "Draft" [ref=f1e1732]
                            - generic [ref=f1e1735]: 0/1
                        - cell "Akrad TF" [ref=f1e1736]
                        - cell [ref=f1e1737]:
                          - img "more" [ref=f1e1739] [cursor=pointer]
                - status [ref=f1e1742]
              - list [ref=f1e1745]:
                - listitem [ref=f1e1746]: Total 227 items
                - listitem "Previous Page" [ref=f1e1747]:
                  - button [disabled] [ref=f1e1748]:
                    - img "left" [ref=f1e1749]
                - listitem "1" [ref=f1e1752] [cursor=pointer]
                - listitem "2" [ref=f1e1754] [cursor=pointer]
                - listitem "3" [ref=f1e1756] [cursor=pointer]
                - listitem "Next 3 Pages" [ref=f1e1758] [cursor=pointer]:
                  - generic [ref=f1e1760]:
                    - img "double-right" [ref=f1e1761]
                    - generic [ref=f1e1764]: •••
                - listitem "10" [ref=f1e1765] [cursor=pointer]
                - listitem "Next Page" [ref=f1e1767] [cursor=pointer]:
                  - button [ref=f1e1768]:
                    - img "right" [ref=f1e1769]
                - listitem [ref=f1e1772]:
                  - generic "Page Size" [ref=f1e1773] [cursor=pointer]:
                    - generic [ref=f1e1775]:
                      - combobox "Page Size" [ref=f1e1777]
                      - generic "25 / page" [ref=f1e1778]
```

# Test source

```ts
  1   | import { test, expect } from '@playwright/test';
  2   | import { login, td } from './spectra_auth';
  3   | import { openList, rows, rowOf, filterStatus, statusCount, rowMenuItems, closeMenu, goStep, rowAction, listUrl, fetchRcn, settle, gotoRetry,
  4   | } from './mman_helpers';
  5   | import { markKnownDefect } from './known_defects';
  6   | 
  7   | // a known defect of the system runs as test.fail() (see known_defects.ts)
  8   | test.beforeEach(async ({}, info) => markKnownDefect(info));
  9   | 
  10  | test.describe('Master Sea Cargo Manifest', () => {
  11  |   // @tc_id 69E-MMAN-001 @req_code FR-MM-01
  12  |   test('69E-MMAN-001: ตรวจสอบการแสดงผลตารางและปุ่มจัดการตามสถานะเอกสาร', async ({ page }) => {
  13  |     await openList(page);
  14  |     for (const h of ['VESSEL INFORMATION', 'REFERENCE', 'CARGO SUMMARY', 'RESPONSE', 'Action']) {
  15  |       await expect(page.getByRole('columnheader', { name: h, exact: true }).first()).toBeVisible();
  16  |     }
  17  |     // Draft: View, Edit, ส่งข้อมูล, Cargo Manifest, XML — a Draft that has B/L to send
  18  |     await filterStatus(page, 'Draft');
  19  |     const draftWithBL = rows(page).filter({ hasText: /Draft\s*\d+\/[1-9]\d*/ }).first();
  20  |     await expect(draftWithBL).toBeVisible();
  21  |     const draftMenu = await rowMenuItems(page, draftWithBL);
  22  |     for (const item of ['View', 'Edit', 'ส่งข้อมูล', 'Cargo Manifest', 'XML (MMAN)']) expect(draftMenu).toContain(item);
  23  |     await closeMenu(page);
  24  |     // Sent: View, Cargo Manifest, XML only
  25  |     const sent = await statusCount(page, 'Sent');
  26  |     test.skip(sent === 0, 'ข้อมูลทดสอบไม่มีรายการสถานะ Sent (Sent: 0) — ตรวจส่วน Draft ผ่านแล้ว ส่วน Sent ยังตรวจไม่ได้');
  27  |     await filterStatus(page, 'Sent');
  28  |     const sentMenu = await rowMenuItems(page, rows(page).first());
  29  |     for (const item of ['View', 'Cargo Manifest', 'XML (MMAN)']) expect(sentMenu).toContain(item);
  30  |     expect(sentMenu).not.toContain('Edit');
  31  |   });
  32  | 
  33  |   // @tc_id 69E-MMAN-002 @req_code FR-MM-01
  34  |   test('69E-MMAN-002: ตรวจสอบการจำกัดสิทธิ์แก้ไขเมื่อสถานะเป็น Original Accept', async ({ page }) => {
  35  |     await openList(page);
  36  |     const n = await filterStatus(page, 'Accept');
  37  |     expect(n, 'ต้องมีรายการสถานะ Accept ในระบบทดสอบ').toBeGreaterThan(0);
  38  |     const row = rows(page).first();
  39  |     await row.locator('td').last().locator('button, [role=button], svg, span').first().click();
  40  |     const edit = page.locator('.ant-dropdown:not(.ant-dropdown-hidden) .ant-dropdown-menu-item').filter({ hasText: /^\s*Edit\s*$/ });
  41  |     // BR-03: an accepted manifest must not be editable — Edit hidden or disabled
  42  |     const visible = await edit.count();
  43  |     if (visible) await expect(edit.first()).toHaveClass(/ant-dropdown-menu-item-disabled/);
  44  |   });
  45  | 
  46  |   // @tc_id 69E-MMAN-003 @req_code FR-MM-01
  47  |   test('69E-MMAN-003: ตรวจสอบการแสดงผลตารางข้อมูลแบบ Lazy Load และคอลัมน์ตามทิศทางขาเข้า/ขาออก', async ({ page }) => {
  48  |     const common = ['Vessel Name / Voyage No. / RCN No.', 'Reference No.', 'B/L', 'Cont.', 'Gross Weight', 'TCD', 'MD', 'Port', 'Created By'];
  49  |     await openList(page, 'inbound');
  50  |     for (const h of [...common, 'ETA/ATA', 'POD']) await expect(page.getByRole('columnheader', { name: h, exact: true }).first()).toBeVisible();
  51  |     // every record of the list is reachable by scrolling (lazy load): rows == sum of the status chips
  52  |     let total = 0;
  53  |     for (const s of ['Draft', 'Error', 'Sent', 'Accept', 'Partial Accept', 'Cancel']) total += await statusCount(page, s);
  54  |     for (let i = 0, stuck = 0; i < Math.ceil(total / 10) + 10 && stuck < 4 && (await rows(page).count()) < total; i++) {
  55  |       const before = await rows(page).count();
  56  |       await rows(page).last().scrollIntoViewIfNeeded();
  57  |       await page.mouse.wheel(0, 4000);
  58  |       await page.locator('.ant-table-body').evaluateAll(es => es.forEach(e => e.scrollTo(0, e.scrollHeight))).catch(() => {});
  59  |       await settle(page, 1200);
  60  |       stuck = (await rows(page).count()) === before ? stuck + 1 : 0;
  61  |     }
  62  |     const pager = page.locator('.ant-pagination-options, .ant-pagination-total-text').first();
  63  |     const paged = (await pager.count()) ? (await page.locator('.ant-pagination').first().innerText()).replace(/\s+/g, ' ') : '';
  64  |     expect(await rows(page).count(), `เลื่อนหน้าจอแล้วต้องโหลดข้อมูลเพิ่มจนครบ ${total} รายการ` +
> 65  |       (paged ? ` — ตารางใช้การแบ่งหน้าแทน ("${paged}")` : '')).toBe(total);
      |                                                                ^ Error: เลื่อนหน้าจอแล้วต้องโหลดข้อมูลเพิ่มจนครบ 227 รายการ — ตารางใช้การแบ่งหน้าแทน ("Total 227 items 1 2 3 ••• 10 25 / page")
  66  |     await gotoRetry(page, listUrl('outbound'));
  67  |     await expect(rows(page).first()).toBeVisible({ timeout: 30000 });
  68  |     for (const h of [...common, 'ETD/ATD', 'POL']) await expect(page.getByRole('columnheader', { name: h, exact: true }).first()).toBeVisible();
  69  |   });
  70  | 
  71  |   // @tc_id 69E-MMAN-004 @req_code FR-MM-01
  72  |   test('69E-MMAN-004: ตรวจสอบการแสดงผลการ์ดสรุป 3 ใบ และตัวนับถอยหลัง 48 ชม. ตามกฎ BR-10', async ({ page }) => {
  73  |     await openList(page);
  74  |     for (const s of ['Draft', 'Error', 'Sent', 'Accept', 'Partial Accept', 'Cancel']) {
  75  |       await expect(page.getByRole('button', { name: new RegExp(`^${s}: \\d+$`) })).toBeVisible();
  76  |     }
  77  |     // a record whose ETA has not come yet shows the 48-hour window state on its summary
  78  |     const row = rows(page).filter({ hasText: /ETA\s*\d{2}\/12\/2026/ }).first();
  79  |     await rowAction(page, row, 'View');
  80  |     await goStep(page, 'สรุป / ตัดบัญชี');
  81  |     await expect(page.getByText('อยู่ในกรอบแก้ไข 48 ชม. หลัง ETA')).toBeVisible();
  82  |     await expect(page.getByText(/กรอบ 48 ชม\.|เหลือ \d+ ชม\./).first()).toBeVisible();
  83  |   });
  84  | 
  85  |   // @tc_id 69E-MMAN-005 @req_code FR-MM-01
  86  |   test('69E-MMAN-005: ตรวจสอบการแสดงผลปุ่มจัดการสำหรับสถานะ Error', async ({ page }) => {
  87  |     await openList(page);
  88  |     expect(await filterStatus(page, td('69E-MMAN-005', 'สถานะ'))).toBeGreaterThan(0);
  89  |     const items = await rowMenuItems(page, rows(page).first());
  90  |     for (const item of ['View', 'Edit', 'Cargo Manifest', 'XML (MMAN)']) expect(items).toContain(item);
  91  |     for (const item of ['ส่งข้อมูล', 'ส่ง Cancel', 'Delete', 'ลบ']) expect(items).not.toContain(item);
  92  |   });
  93  | 
  94  |   // @tc_id 69E-MMAN-006 @req_code FR-MM-01
  95  |   test('69E-MMAN-006: ตรวจสอบการจำกัดปุ่มจัดการสำหรับสถานะ Sent', async ({ page }) => {
  96  |     await openList(page);
  97  |     test.skip(await statusCount(page, 'Sent') === 0, 'ข้อมูลทดสอบไม่มีรายการสถานะ Sent (Sent: 0) — สถานะ Sent อยู่แค่ช่วงสั้นๆ ระหว่างรอกรมศุลฯ ตอบกลับ');
  98  |     await filterStatus(page, 'Sent');
  99  |     const items = await rowMenuItems(page, rows(page).first());
  100 |     for (const item of ['View', 'Cargo Manifest', 'XML (MMAN)']) expect(items).toContain(item);
  101 |     expect(items).not.toContain('Edit');
  102 |   });
  103 | 
  104 |   // @tc_id 69E-MMAN-007 @req_code FR-MM-02
  105 |   test('69E-MMAN-007: ตรวจสอบการดึงข้อมูล RCN และการล็อกช่องข้อมูล', async ({ page }) => {
  106 |     await login(page);
  107 |     await gotoRetry(page, listUrl() + '/mgt/add');
  108 |     await fetchRcn(page, td('69E-MMAN-007', 'RCN'));
  109 |     for (const id of ['vessel-name', 'callsign', 'voyage-number', 'eta']) {
  110 |       const f = page.locator(`#mscm-inbound-${id}`);
  111 |       await expect(f).not.toHaveValue('', { timeout: 20000 });
  112 |       await expect(f).not.toBeEditable();
  113 |     }
  114 |   });
  115 | 
  116 |   // @tc_id 69E-MMAN-008 @req_code FR-MM-02
  117 |   test('69E-MMAN-008: ตรวจสอบการตัดช่องข้อมูลตามทิศทางขาเข้า/ขาออก', async ({ page }) => {
  118 |     await login(page);
  119 |     await gotoRetry(page, listUrl('inbound') + '/mgt/add');
  120 |     await expect(page.getByText('Receive Control No. (RCN)').first()).toBeVisible({ timeout: 30000 });
  121 |     await expect(page.locator('label', { hasText: /^Shed No\.?$/ })).toHaveCount(0);
  122 |     await gotoRetry(page, listUrl('outbound') + '/mgt/add');
  123 |     await expect(page.getByText('Receive Control No. (RCN)').first()).toBeVisible({ timeout: 30000 });
  124 |     await expect(page.locator('label', { hasText: /^Cargo Movement$/ })).toHaveCount(0);
  125 |   });
  126 | });
  127 | 
```