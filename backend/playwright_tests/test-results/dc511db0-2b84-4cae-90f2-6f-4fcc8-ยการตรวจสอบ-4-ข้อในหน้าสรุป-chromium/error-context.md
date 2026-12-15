# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_025_032.spec.ts >> Master Sea Cargo Manifest >> 69E-MMAN-030: ทดสอบการแสดงรายการตรวจสอบ 4 ข้อในหน้าสรุป
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_025_032.spec.ts:122:3

# Error details

```
Error: ต้องมีรายการตรวจสอบ /CLIS/

expect(locator).toHaveCount(expected) failed

Locator:  locator('[class*=checkCard]').filter({ has: locator('strong').filter({ hasText: /CLIS/ }) })
Expected: 1
Received: 0
Timeout:  5000ms

Call log:
  - ต้องมีรายการตรวจสอบ /CLIS/ locator('[class*=checkCard]').filter({ has: locator('strong').filter({ hasText: /CLIS/ }) }) with timeout 5000ms
  - waiting for locator('[class*=checkCard]').filter({ has: locator('strong').filter({ hasText: /CLIS/ }) })
    14 × locator resolved to 0 elements
       - unexpected value "0"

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
            - generic [ref=f2e110]: Master Sea Cargo Manifest (Inbound) / View Master Sea Cargo Manifest (Inbound)
          - generic [ref=f2e111]:
            - generic [ref=f2e112]:
              - button "ย้อนกลับ" [ref=f2e113] [cursor=pointer]:
                - img "arrow-left" [ref=f2e114]
              - heading "View Master Sea Cargo Manifest (Inbound)" [level=1] [ref=f2e117]
            - generic [ref=f2e118]:
              - button "Cargo Manifest" [ref=f2e119] [cursor=pointer]
              - button "Refresh" [ref=f2e121] [cursor=pointer]:
                - img "reload" [ref=f2e123]
              - button "XML" [ref=f2e127] [cursor=pointer]:
                - img "file-text" [ref=f2e129]
          - generic [ref=f2e133]:
            - generic [ref=f2e134]:
              - generic [ref=f2e136]:
                - generic [ref=f2e137]:
                  - strong [ref=f2e141]: สรุป MMAN ขาเข้า / การตัดบัญชี
                  - generic [ref=f2e142]: Summary · Matching ใบขนขาเข้า
                - generic [ref=f2e143]:
                  - generic [ref=f2e145]:
                    - generic [ref=f2e146]: Reference No.
                    - generic [ref=f2e147]: HDVJ000000017
                  - generic [ref=f2e149]:
                    - generic [ref=f2e150]: Receive Control No. (RCN)
                    - generic [ref=f2e151]: "23691203100000016"
                  - generic [ref=f2e153]:
                    - generic [ref=f2e154]: Vessel / Voyage
                    - generic [ref=f2e155]: KUO MING · KM005M
                  - generic [ref=f2e157]:
                    - generic [ref=f2e158]: Arrival Date (ETA)
                    - generic [ref=f2e159]: 18-12-2026 17:00
                  - generic [ref=f2e161]:
                    - generic [ref=f2e162]: Port of Discharge
                    - generic [ref=f2e163]: THBKK · Bangkok
                  - generic [ref=f2e165]:
                    - generic [ref=f2e166]: Container Operator
                    - generic [ref=f2e167]: TIFFA EDI SERVICES CO., LTD.
                  - generic [ref=f2e169]:
                    - generic [ref=f2e170]: B/L / ตู้
                    - generic [ref=f2e171]: 10 / 5
                  - generic [ref=f2e173]:
                    - generic [ref=f2e174]: Gross Weight รวม
                    - generic [ref=f2e175]: 5,000.000 KGM
                - table [ref=f2e184]:
                  - rowgroup [ref=f2e187]:
                    - row [ref=f2e188]:
                      - columnheader "Item No." [ref=f2e189] [cursor=pointer]:
                        - generic [ref=f2e190]:
                          - generic [ref=f2e191]: Item No.
                          - button [ref=f2e202]:
                            - img "search" [ref=f2e203]
                      - columnheader "Master Bill of Lading" [ref=f2e206] [cursor=pointer]:
                        - generic [ref=f2e207]:
                          - generic [ref=f2e208]: Master Bill of Lading
                          - button [ref=f2e219]:
                            - img "search" [ref=f2e220]
                      - columnheader "Cargo Movement" [ref=f2e223] [cursor=pointer]:
                        - generic [ref=f2e224]:
                          - generic [ref=f2e225]: Cargo Movement
                          - button [ref=f2e236]:
                            - img "search" [ref=f2e237]
                      - columnheader "Status" [ref=f2e240] [cursor=pointer]:
                        - generic [ref=f2e241]:
                          - generic [ref=f2e242]: Status
                          - button [ref=f2e253]:
                            - img "filter" [ref=f2e254]
                      - columnheader "Customs Response" [ref=f2e257] [cursor=pointer]:
                        - generic [ref=f2e258]:
                          - generic [ref=f2e259]: Customs Response
                          - button [ref=f2e270]:
                            - img "search" [ref=f2e271]
                  - rowgroup [ref=f2e274]:
                    - row [aria-hidden] [ref=f2e275]:
                      - cell [ref=f2e276]
                      - cell [ref=f2e277]
                      - cell [ref=f2e278]
                      - cell [ref=f2e279]
                      - cell [ref=f2e280]
                    - row [ref=f2e281]:
                      - cell "1" [ref=f2e282]
                      - cell "274564391" [ref=f2e283]
                      - cell "O — Other" [ref=f2e284]
                      - cell [ref=f2e285]:
                        - button "Cancel" [ref=f2e286]
                      - 'cell "MMAN : CANCEL MASTER SEA CARGO MANIFEST ACCEPT" [ref=f2e289]'
                    - row [ref=f2e290]:
                      - cell "2" [ref=f2e291]
                      - cell "274564392" [ref=f2e292]
                      - cell "O — Other" [ref=f2e293]
                      - cell [ref=f2e294]:
                        - button "Cancel" [ref=f2e295]
                      - 'cell "MMAN : CANCEL MASTER SEA CARGO MANIFEST ACCEPT" [ref=f2e298]'
                    - row [ref=f2e299]:
                      - cell "3" [ref=f2e300]
                      - cell "274564393" [ref=f2e301]
                      - cell "O — Other" [ref=f2e302]
                      - cell [ref=f2e303]:
                        - button "Cancel" [ref=f2e304]
                      - 'cell "MMAN : CANCEL MASTER SEA CARGO MANIFEST ACCEPT" [ref=f2e307]'
                    - row [ref=f2e308]:
                      - cell "4" [ref=f2e309]
                      - cell "274564394" [ref=f2e310]
                      - cell "O — Other" [ref=f2e311]
                      - cell [ref=f2e312]:
                        - button "Cancel" [ref=f2e313]
                      - 'cell "MMAN : CANCEL MASTER SEA CARGO MANIFEST ACCEPT" [ref=f2e316]'
                    - row [ref=f2e317]:
                      - cell "5" [ref=f2e318]
                      - cell "274564395" [ref=f2e319]
                      - cell "O — Other" [ref=f2e320]
                      - cell [ref=f2e321]:
                        - button "Cancel" [ref=f2e322]
                      - 'cell "MMAN : CANCEL MASTER SEA CARGO MANIFEST ACCEPT" [ref=f2e325]'
                    - row [ref=f2e326]:
                      - cell "6" [ref=f2e327]
                      - cell "274564396" [ref=f2e328]
                      - cell "O — Other" [ref=f2e329]
                      - cell [ref=f2e330]:
                        - button "Cancel" [ref=f2e331]
                      - 'cell "MMAN : CANCEL MASTER SEA CARGO MANIFEST ACCEPT" [ref=f2e334]'
                    - row [ref=f2e335]:
                      - cell "7" [ref=f2e336]
                      - cell "274564397" [ref=f2e337]
                      - cell "O — Other" [ref=f2e338]
                      - cell [ref=f2e339]:
                        - button "Cancel" [ref=f2e340]
                      - 'cell "MMAN : CANCEL MASTER SEA CARGO MANIFEST ACCEPT" [ref=f2e343]'
                    - row [ref=f2e344]:
                      - cell "8" [ref=f2e345]
                      - cell "274564398" [ref=f2e346]
                      - cell "O — Other" [ref=f2e347]
                      - cell [ref=f2e348]:
                        - button "Accept" [ref=f2e349]
                      - cell "MASTER SEA CARGO MANIFEST ACCEPT" [ref=f2e352]
                    - row [ref=f2e353]:
                      - cell "9" [ref=f2e354]
                      - cell "274564399" [ref=f2e355]
                      - cell "O — Other" [ref=f2e356]
                      - cell [ref=f2e357]:
                        - button "Accept" [ref=f2e358]
                      - cell "MASTER SEA CARGO MANIFEST ACCEPT" [ref=f2e361]
                    - row [ref=f2e362]:
                      - cell "10" [ref=f2e363]
                      - cell "274564400" [ref=f2e364]
                      - cell "O — Other" [ref=f2e365]
                      - cell [ref=f2e366]:
                        - button "Accept" [ref=f2e367]
                      - cell "MASTER SEA CARGO MANIFEST ACCEPT" [ref=f2e370]
                - generic [ref=f2e371]:
                  - generic [ref=f2e377]:
                    - strong [ref=f2e378]: RCN อ้างอิง VSED ที่ Accepted
                    - generic [ref=f2e379]: "23691203100000016"
                  - generic [ref=f2e385]:
                    - strong [ref=f2e386]: Container Operator มีใน SAOPER
                    - generic [ref=f2e387]: 0105542003108 · 000000
                  - generic [ref=f2e393]:
                    - strong [ref=f2e394]: อยู่ในกรอบแก้ไข 48 ชม. หลัง ETA
                    - generic [ref=f2e395]: ยังไม่ถึง ETA 18-12-2026 17:00 · กรอบ 48 ชม. ยังไม่เริ่ม
              - group "ลำดับการทำ MMAN" [ref=f2e396]:
                - button "ย้อนกลับ" [ref=f2e398] [cursor=pointer]:
                  - img "arrow-left" [ref=f2e399]
            - complementary [ref=f2e403]:
              - generic [ref=f2e405]:
                - heading "ข้อมูลคงที่" [level=2] [ref=f2e406]
                - generic [ref=f2e407]:
                  - generic [ref=f2e408]: "Reference No.:"
                  - strong [ref=f2e409]: HDVJ000000017
                - generic [ref=f2e410]:
                  - generic [ref=f2e411]: "Receive Control No. (RCN):"
                  - strong [ref=f2e412]: "23691203100000016"
                - heading "ลำดับการทำ MMAN" [level=2] [ref=f2e413]
                - navigation "ลำดับการทำ MMAN" [ref=f2e414]:
                  - button "ข้อมูล Manifest" [ref=f2e415] [cursor=pointer]
                  - button "รายการ B/L" [ref=f2e416] [cursor=pointer]
                  - button "ตู้สินค้าใน B/L" [ref=f2e417] [cursor=pointer]
                  - button "สรุป / ตัดบัญชี" [active] [ref=f2e418] [cursor=pointer]
                - generic [ref=f2e419]:
                  - generic [ref=f2e420]: "สถานะปัจจุบัน:"
                  - strong [ref=f2e421]: Accept
                - region "สถานะ MMAN" [ref=f2e422]:
                  - list [ref=f2e424]:
                    - listitem [ref=f2e425]:
                      - generic "Accept" [ref=f2e427]
                      - generic [ref=f2e432]:
                        - generic [ref=f2e433]: 08-12-2026 17:35
                        - generic [ref=f2e434]:
                          - text: "\"Master Sea Cargo Manifest Accept\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e435] [cursor=pointer]:
                            - img "info-circle" [ref=f2e436]
                    - listitem [ref=f2e440]:
                      - generic "Sent" [ref=f2e442]
                      - generic [ref=f2e447]:
                        - generic [ref=f2e448]: 08-12-2026 17:35
                        - generic [ref=f2e449]:
                          - text: "\"Master Sea Cargo Manifest Send\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e450] [cursor=pointer]:
                            - img "info-circle" [ref=f2e451]
                    - listitem [ref=f2e455]:
                      - generic "Sent" [ref=f2e457]
                      - generic [ref=f2e462]:
                        - generic [ref=f2e463]: 08-12-2026 17:35
                        - generic [ref=f2e464]:
                          - text: CANMAN Document Sent.
                          - button "ดูรายละเอียดข้อความ" [ref=f2e465] [cursor=pointer]:
                            - img "info-circle" [ref=f2e466]
                    - listitem [ref=f2e470]:
                      - generic "Sent" [ref=f2e472]
                      - generic [ref=f2e477]:
                        - generic [ref=f2e478]: 08-12-2026 17:35
                        - generic [ref=f2e479]:
                          - text: CANMAN Document Sent.
                          - button "ดูรายละเอียดข้อความ" [ref=f2e480] [cursor=pointer]:
                            - img "info-circle" [ref=f2e481]
                    - listitem [ref=f2e485]:
                      - generic "Accept" [ref=f2e487]
                      - generic [ref=f2e492]:
                        - generic [ref=f2e493]: 08-12-2026 16:02
                        - generic [ref=f2e494]:
                          - text: "\"Master Sea Cargo Manifest Accept\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e495] [cursor=pointer]:
                            - img "info-circle" [ref=f2e496]
                    - listitem [ref=f2e500]:
                      - generic "Sent" [ref=f2e502]
                      - generic [ref=f2e507]:
                        - generic [ref=f2e508]: 08-12-2026 16:02
                        - generic [ref=f2e509]:
                          - text: Master Sea Cargo Manifest 2 B/L Document Sent.
                          - button "ดูรายละเอียดข้อความ" [ref=f2e510] [cursor=pointer]:
                            - img "info-circle" [ref=f2e511]
                    - listitem [ref=f2e515]:
                      - generic "Draft" [ref=f2e517]
                      - generic [ref=f2e522]:
                        - generic [ref=f2e523]: 08-12-2026 15:05
                        - generic [ref=f2e524]: Master Sea Cargo Manifest Updated.
                    - listitem [ref=f2e525]:
                      - generic "Accept" [ref=f2e527]
                      - generic [ref=f2e532]:
                        - generic [ref=f2e533]: 08-12-2026 14:54
                        - generic [ref=f2e534]:
                          - text: "\"Master Sea Cargo Manifest Accept\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e535] [cursor=pointer]:
                            - img "info-circle" [ref=f2e536]
                    - listitem [ref=f2e540]:
                      - generic "Sent" [ref=f2e542]
                      - generic [ref=f2e547]:
                        - generic [ref=f2e548]: 08-12-2026 14:54
                        - generic [ref=f2e549]:
                          - text: "\"Master Sea Cargo Manifest Send\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e550] [cursor=pointer]:
                            - img "info-circle" [ref=f2e551]
                    - listitem [ref=f2e555]:
                      - generic "Sent" [ref=f2e557]
                      - generic [ref=f2e562]:
                        - generic [ref=f2e563]: 08-12-2026 14:53
                        - generic [ref=f2e564]:
                          - text: CANMAN Document Sent.
                          - button "ดูรายละเอียดข้อความ" [ref=f2e565] [cursor=pointer]:
                            - img "info-circle" [ref=f2e566]
                    - listitem [ref=f2e570]:
                      - generic "Sent" [ref=f2e572]
                      - generic [ref=f2e577]:
                        - generic [ref=f2e578]: 08-12-2026 14:53
                        - generic [ref=f2e579]:
                          - text: CANMAN Document Sent.
                          - button "ดูรายละเอียดข้อความ" [ref=f2e580] [cursor=pointer]:
                            - img "info-circle" [ref=f2e581]
                    - listitem [ref=f2e585]:
                      - generic "Accept" [ref=f2e587]
                      - generic [ref=f2e592]:
                        - generic [ref=f2e593]: 08-12-2026 14:52
                        - generic [ref=f2e594]:
                          - text: "\"Master Sea Cargo Manifest Accept\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e595] [cursor=pointer]:
                            - img "info-circle" [ref=f2e596]
                    - listitem [ref=f2e600]:
                      - generic "Sent" [ref=f2e602]
                      - generic [ref=f2e607]:
                        - generic [ref=f2e608]: 08-12-2026 14:45
                        - generic [ref=f2e609]:
                          - text: "\"Master Sea Cargo Manifest Send\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e610] [cursor=pointer]:
                            - img "info-circle" [ref=f2e611]
                    - listitem [ref=f2e615]:
                      - generic "Sent" [ref=f2e617]
                      - generic [ref=f2e622]:
                        - generic [ref=f2e623]: 08-12-2026 14:45
                        - generic [ref=f2e624]:
                          - text: "\"Master Sea Cargo Manifest Send\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e625] [cursor=pointer]:
                            - img "info-circle" [ref=f2e626]
                    - listitem [ref=f2e630]:
                      - generic "Sent" [ref=f2e632]
                      - generic [ref=f2e637]:
                        - generic [ref=f2e638]: 08-12-2026 14:44
                        - generic [ref=f2e639]:
                          - text: CANMAN Document Sent.
                          - button "ดูรายละเอียดข้อความ" [ref=f2e640] [cursor=pointer]:
                            - img "info-circle" [ref=f2e641]
                    - listitem [ref=f2e645]:
                      - generic "Sent" [ref=f2e647]
                      - generic [ref=f2e652]:
                        - generic [ref=f2e653]: 08-12-2026 14:44
                        - generic [ref=f2e654]:
                          - text: CANMAN Document Sent.
                          - button "ดูรายละเอียดข้อความ" [ref=f2e655] [cursor=pointer]:
                            - img "info-circle" [ref=f2e656]
                    - listitem [ref=f2e660]:
                      - generic "Sent" [ref=f2e662]
                      - generic [ref=f2e667]:
                        - generic [ref=f2e668]: 08-12-2026 14:44
                        - generic [ref=f2e669]:
                          - text: CANMAN Document Sent.
                          - button "ดูรายละเอียดข้อความ" [ref=f2e670] [cursor=pointer]:
                            - img "info-circle" [ref=f2e671]
                    - listitem [ref=f2e675]:
                      - generic "Accept" [ref=f2e677]
                      - generic [ref=f2e682]:
                        - generic [ref=f2e683]: 08-12-2026 05:42
                        - generic [ref=f2e684]:
                          - text: "\"Master Sea Cargo Manifest Accept\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e685] [cursor=pointer]:
                            - img "info-circle" [ref=f2e686]
                    - listitem [ref=f2e690]:
                      - generic "Sent" [ref=f2e692]
                      - generic [ref=f2e697]:
                        - generic [ref=f2e698]: 08-12-2026 05:41
                        - generic [ref=f2e699]:
                          - text: Master Sea Cargo Manifest 10 B/L Document Sent.
                          - button "ดูรายละเอียดข้อความ" [ref=f2e700] [cursor=pointer]:
                            - img "info-circle" [ref=f2e701]
                    - listitem [ref=f2e705]:
                      - generic "Draft" [ref=f2e707]
                      - generic [ref=f2e711]:
                        - generic [ref=f2e712]: 08-12-2026 05:40
                        - generic [ref=f2e713]: Master Sea Cargo Manifest Created.
                - generic [ref=f2e714]:
                  - button "ตรวจสอบความถูกต้อง MMAN" [disabled] [ref=f2e715]
                  - status [ref=f2e716]:
                    - generic [ref=f2e717]:
                      - generic [ref=f2e718]: "ตรวจสอบล่าสุด:"
                      - generic [ref=f2e719]: "-"
                    - generic [ref=f2e720]:
                      - generic [ref=f2e721]: "ผลการตรวจสอบ:"
                      - generic [ref=f2e722]: "-"
```

# Test source

```ts
  26  |     await login(page);
  27  |     await createDraft(page, RCN_IN);
  28  |     await goStep(page, 'รายการ B/L');
  29  |     const no = uniqueBL('L');
  30  |     const [cont] = await addBLWith(page, { no, weight: '900' }, { clis: 1 });
  31  |     await saveMgt(page);
  32  |     await goStep(page, 'ตู้สินค้าใน B/L');
  33  |     const row = await containerRow(page, cont);              // the step lists every CLIS container of the RCN, paged
  34  |     await expect(row).toContainText(/\d - (General|Dangerous|ของสด)/);     // Cargo Type
  35  |     await expect(row).toContainText(/IMO/);                                // IMO / UN column
  36  |     await expect(row).toContainText(no);
  37  |     await expect(row).toContainText('พบใน CLIS');
  38  |   });
  39  | 
  40  |   // @tc_id 69E-MMAN-026 @req_code FR-MM-05
  41  |   test('69E-MMAN-026: ทดสอบการแก้ไขตู้สินค้าที่เพิ่มเองใน B/L', async ({ page }) => {
  42  |     await login(page);
  43  |     await createDraft(page, RCN_IN);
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
> 126 |       await expect(cards.filter({ has: page.locator('strong', { hasText: t }) }), `ต้องมีรายการตรวจสอบ ${t}`).toHaveCount(1);
      |                                                                                                               ^ Error: ต้องมีรายการตรวจสอบ /CLIS/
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
  144 |     await expect(page.getByRole('button', { name: /ใบขนฯ?ถ่ายลำ/ })).toBeVisible();
  145 |   });
  146 | });
  147 | 
```