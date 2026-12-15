# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_033_040.spec.ts >> Master Sea Cargo Manifest >> 69E-MMAN-039: ทดสอบการ Batch Update รายการที่มีสถานะผสมกัน
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\master_sea_cargo_manifest_033_040.spec.ts:104:3

# Error details

```
Error: B/L ที่ Accept แล้วต้องไม่ถูกแก้

expect(received).toBe(expected) // Object.is equality

Expected: "500.000 KGM"
Received: "1,234.000 KGM"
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
            - generic [ref=f2e110]: Master Sea Cargo Manifest (Inbound) / Edit Master Sea Cargo Manifest (Inbound)
          - generic [ref=f2e111]:
            - generic [ref=f2e112]:
              - button "ย้อนกลับ" [ref=f2e113] [cursor=pointer]:
                - img "arrow-left" [ref=f2e114]
              - heading "Edit Master Sea Cargo Manifest (Inbound)" [level=1] [ref=f2e117]
            - generic [ref=f2e118]:
              - button "Cargo Manifest" [ref=f2e119] [cursor=pointer]
              - button "Refresh" [ref=f2e121] [cursor=pointer]:
                - img "reload" [ref=f2e123]
              - button "XML" [ref=f2e127] [cursor=pointer]:
                - img "file-text" [ref=f2e129]
              - button "ยกเลิก" [ref=f2e133] [cursor=pointer]
              - button "บันทึก" [ref=f2e135] [cursor=pointer]
              - button "ส่งข้อมูล" [ref=f2e137] [cursor=pointer]
          - generic [ref=f2e139]:
            - generic [ref=f2e140]:
              - generic [ref=f2e143]:
                - generic [ref=f2e144]:
                  - generic [ref=f2e145]:
                    - generic [ref=f2e150]: รายการ Bill of Lading
                    - generic [ref=f2e151]: รูปแบบเดียวกับแบบฟอร์ม Cargo Manifest
                  - generic [ref=f2e152]:
                    - button "close-circle ส่ง Cancel" [ref=f2e153] [cursor=pointer]:
                      - img "close-circle" [ref=f2e156]
                      - generic [ref=f2e159]: ส่ง Cancel
                    - button "Cancel List" [ref=f2e160] [cursor=pointer]
                    - button "download Import Excel / CSV / EDI / XML" [ref=f2e162] [cursor=pointer]:
                      - img "download" [ref=f2e165]
                      - generic [ref=f2e168]: Import Excel / CSV / EDI / XML
                    - button "reload Batch update" [active] [ref=f2e169] [cursor=pointer]:
                      - img "reload" [ref=f2e172]
                      - generic [ref=f2e175]: Batch update
                    - button "delete Batch Delete" [ref=f2e176] [cursor=pointer]:
                      - img "delete" [ref=f2e179]
                      - generic [ref=f2e182]: Batch Delete
                    - button "printer พิมพ์ Cargo Manifest" [ref=f2e183] [cursor=pointer]:
                      - img "printer" [ref=f2e186]
                      - generic [ref=f2e189]: พิมพ์ Cargo Manifest
                    - button "plus เพิ่ม B/L" [ref=f2e190] [cursor=pointer]:
                      - img "plus" [ref=f2e193]
                      - generic [ref=f2e197]: เพิ่ม B/L
                - generic [ref=f2e198]:
                  - generic [ref=f2e199]: STATUS RTC
                  - generic [ref=f2e200] [cursor=pointer]:
                    - generic [ref=f2e202]: Draft
                    - generic [ref=f2e203]: "5"
                  - generic [ref=f2e204] [cursor=pointer]:
                    - generic [ref=f2e206]: Sent
                    - generic [ref=f2e207]: "0"
                  - generic [ref=f2e208] [cursor=pointer]:
                    - generic [ref=f2e210]: Accept
                    - generic [ref=f2e211]: "5"
                  - generic [ref=f2e212] [cursor=pointer]:
                    - generic [ref=f2e214]: Error
                    - generic [ref=f2e215]: "0"
                  - generic [ref=f2e216] [cursor=pointer]:
                    - generic [ref=f2e218]: Partial Accept
                    - generic [ref=f2e219]: "0"
                  - generic [ref=f2e220] [cursor=pointer]:
                    - generic [ref=f2e222]: Cancel
                    - generic [ref=f2e223]: "0"
                - generic [ref=f2e224]:
                  - generic [ref=f2e225]:
                    - generic [ref=f2e226]: Total B/L
                    - generic [ref=f2e227]: "10"
                  - generic [ref=f2e228]:
                    - generic [ref=f2e229]: Total Container
                    - generic [ref=f2e230]: 5 ตู้
                  - generic [ref=f2e231]:
                    - generic [ref=f2e232]: Total Package
                    - generic [ref=f2e233]: 50.000 PK
                  - generic [ref=f2e235]:
                    - generic [ref=f2e236]: Gross Weight
                    - generic [ref=f2e237]: 5,000.000 KGM
                  - generic [ref=f2e239]:
                    - generic [ref=f2e240]: Measurement
                    - generic [ref=f2e241]: 105.000 MTQ
                - generic [ref=f2e243]:
                  - generic [ref=f2e244]:
                    - generic [ref=f2e245]: ความละเอียด
                    - generic [ref=f2e246]:
                      - generic [ref=f2e247] [cursor=pointer]: กระชับ
                      - generic [ref=f2e249] [cursor=pointer]: เต็ม
                  - generic [ref=f2e251]: 10 B/L · 5 ตู้ · กางอยู่ 0
                - generic [ref=f2e252]:
                  - generic [ref=f2e253]:
                    - generic [ref=f2e254]: Ship Agent
                    - generic [ref=f2e255]: "0105542003108"
                  - generic [ref=f2e256]:
                    - generic [ref=f2e257]: Vessel Name / Callsign
                    - generic [ref=f2e258]: KUO MING · KUO MING
                  - generic [ref=f2e259]:
                    - generic [ref=f2e260]: Voyage
                    - generic [ref=f2e261]: KM005M
                  - generic [ref=f2e262]:
                    - generic [ref=f2e263]: ETA/ATA
                    - generic [ref=f2e264]:
                      - generic [ref=f2e265]: ETA
                      - text: 2026-12-20 17:00
                  - generic [ref=f2e266]:
                    - generic [ref=f2e267]: Port of Discharge
                    - generic [ref=f2e268]: THBKK
                - generic [ref=f2e269]:
                  - generic [ref=f2e274]:
                    - table [ref=f2e276]:
                      - rowgroup [ref=f2e290]:
                        - row [ref=f2e291]:
                          - columnheader [ref=f2e292]
                          - columnheader [ref=f2e293]:
                            - checkbox [ref=f2e296] [cursor=pointer]
                          - columnheader "B/L No." [ref=f2e298] [cursor=pointer]:
                            - generic [ref=f2e299]:
                              - generic [ref=f2e300]: B/L No.
                              - button [ref=f2e311]:
                                - img "search" [ref=f2e312]
                          - columnheader "ผลลัพธ์" [ref=f2e315]
                          - columnheader "Shipper / Consignee search" [ref=f2e316]:
                            - generic [ref=f2e317]:
                              - generic [ref=f2e318]: Shipper / Consignee
                              - button [ref=f2e319] [cursor=pointer]:
                                - img "search" [ref=f2e320]
                          - columnheader "Description of Goods search" [ref=f2e323]:
                            - generic [ref=f2e324]:
                              - generic [ref=f2e325]: Description of Goods
                              - button [ref=f2e326] [cursor=pointer]:
                                - img "search" [ref=f2e327]
                          - columnheader "Package" [ref=f2e330]
                          - columnheader "Gross Weight" [ref=f2e331]
                          - columnheader "Measurement" [ref=f2e332]
                          - columnheader "Shed search" [ref=f2e333]:
                            - generic [ref=f2e334]:
                              - generic [ref=f2e335]: Shed
                              - button [ref=f2e336] [cursor=pointer]:
                                - img "search" [ref=f2e337]
                          - columnheader "Movement filter" [ref=f2e340]:
                            - generic [ref=f2e341]:
                              - generic [ref=f2e342]: Movement
                              - button [ref=f2e343] [cursor=pointer]:
                                - img "filter" [ref=f2e344]
                          - columnheader "Action" [ref=f2e347]
                    - table [ref=f2e349]:
                      - rowgroup [ref=f2e363]:
                        - row [aria-hidden] [ref=f2e364]:
                          - cell [ref=f2e365]
                          - cell [ref=f2e366]
                          - cell [ref=f2e367]
                          - cell [ref=f2e368]
                          - cell [ref=f2e369]
                          - cell [ref=f2e370]
                          - cell [ref=f2e371]
                          - cell [ref=f2e372]
                          - cell [ref=f2e373]
                          - cell [ref=f2e374]
                          - cell [ref=f2e375]
                          - cell [ref=f2e376]
                        - row [ref=f2e377]:
                          - cell [ref=f2e378]:
                            - button "แสดงรายการตู้" [ref=f2e379] [cursor=pointer]:
                              - img "right" [ref=f2e380]
                          - cell [ref=f2e383]
                          - cell "274564371 Accept 1 ตู้" [ref=f2e384]:
                            - generic [ref=f2e385]:
                              - generic [ref=f2e386]: "274564371"
                              - generic [ref=f2e387]:
                                - button "Accept" [ref=f2e388] [cursor=pointer]
                                - generic [ref=f2e391]: 1 ตู้
                          - cell "สมบูรณ์" [ref=f2e392]
                          - cell "S GUANGZHOU SUNRISE TRADING CO., LTD. CN C TIFFA EDI SERVICES CO., LTD. TH" [ref=f2e394]:
                            - generic [ref=f2e395]:
                              - generic [ref=f2e396]: S GUANGZHOU SUNRISE TRADING CO., LTD. CN
                              - generic [ref=f2e397]: C TIFFA EDI SERVICES CO., LTD. TH
                          - cell "ELECTRONIC COMPONENTS AND SPARE PARTS" [ref=f2e398]
                          - cell "5.000 PK" [ref=f2e400]
                          - cell "1,234.000 KGM" [ref=f2e401]
                          - cell "10.500 MTQ" [ref=f2e402]
                          - cell "0331" [ref=f2e403]
                          - cell "O - Other" [ref=f2e404]
                          - cell [ref=f2e406]:
                            - button "Action" [ref=f2e407] [cursor=pointer]:
                              - img "more" [ref=f2e410]
                        - row [ref=f2e413]:
                          - cell [ref=f2e414]:
                            - button "แสดงรายการตู้" [ref=f2e415] [cursor=pointer]:
                              - img "right" [ref=f2e416]
                          - cell [ref=f2e419]
                          - cell "274564372 Accept 1 ตู้" [ref=f2e420]:
                            - generic [ref=f2e421]:
                              - generic [ref=f2e422]: "274564372"
                              - generic [ref=f2e423]:
                                - button "Accept" [ref=f2e424] [cursor=pointer]
                                - generic [ref=f2e427]: 1 ตู้
                          - cell "สมบูรณ์" [ref=f2e428]
                          - cell "S GUANGZHOU SUNRISE TRADING CO., LTD. CN C TIFFA EDI SERVICES CO., LTD. TH" [ref=f2e430]:
                            - generic [ref=f2e431]:
                              - generic [ref=f2e432]: S GUANGZHOU SUNRISE TRADING CO., LTD. CN
                              - generic [ref=f2e433]: C TIFFA EDI SERVICES CO., LTD. TH
                          - cell "ELECTRONIC COMPONENTS AND SPARE PARTS" [ref=f2e434]
                          - cell "5.000 PK" [ref=f2e436]
                          - cell "1,234.000 KGM" [ref=f2e437]
                          - cell "10.500 MTQ" [ref=f2e438]
                          - cell "0331" [ref=f2e439]
                          - cell "O - Other" [ref=f2e440]
                          - cell [ref=f2e442]:
                            - button "Action" [ref=f2e443] [cursor=pointer]:
                              - img "more" [ref=f2e446]
                        - row [ref=f2e449]:
                          - cell [ref=f2e450]:
                            - button "แสดงรายการตู้" [ref=f2e451] [cursor=pointer]:
                              - img "right" [ref=f2e452]
                          - cell [ref=f2e455]
                          - cell "274564373 Accept 1 ตู้" [ref=f2e456]:
                            - generic [ref=f2e457]:
                              - generic [ref=f2e458]: "274564373"
                              - generic [ref=f2e459]:
                                - button "Accept" [ref=f2e460] [cursor=pointer]
                                - generic [ref=f2e463]: 1 ตู้
                          - cell "สมบูรณ์" [ref=f2e464]
                          - cell "S GUANGZHOU SUNRISE TRADING CO., LTD. CN C TIFFA EDI SERVICES CO., LTD. TH" [ref=f2e466]:
                            - generic [ref=f2e467]:
                              - generic [ref=f2e468]: S GUANGZHOU SUNRISE TRADING CO., LTD. CN
                              - generic [ref=f2e469]: C TIFFA EDI SERVICES CO., LTD. TH
                          - cell "ELECTRONIC COMPONENTS AND SPARE PARTS" [ref=f2e470]
                          - cell "5.000 PK" [ref=f2e472]
                          - cell "1,234.000 KGM" [ref=f2e473]
                          - cell "10.500 MTQ" [ref=f2e474]
                          - cell "0331" [ref=f2e475]
                          - cell "O - Other" [ref=f2e476]
                          - cell [ref=f2e478]:
                            - button "Action" [ref=f2e479] [cursor=pointer]:
                              - img "more" [ref=f2e482]
                        - row [ref=f2e485]:
                          - cell [ref=f2e486]:
                            - button "แสดงรายการตู้" [ref=f2e487] [cursor=pointer]:
                              - img "right" [ref=f2e488]
                          - cell [ref=f2e491]
                          - cell "274564374 Accept 1 ตู้" [ref=f2e492]:
                            - generic [ref=f2e493]:
                              - generic [ref=f2e494]: "274564374"
                              - generic [ref=f2e495]:
                                - button "Accept" [ref=f2e496] [cursor=pointer]
                                - generic [ref=f2e499]: 1 ตู้
                          - cell "สมบูรณ์" [ref=f2e500]
                          - cell "S GUANGZHOU SUNRISE TRADING CO., LTD. CN C TIFFA EDI SERVICES CO., LTD. TH" [ref=f2e502]:
                            - generic [ref=f2e503]:
                              - generic [ref=f2e504]: S GUANGZHOU SUNRISE TRADING CO., LTD. CN
                              - generic [ref=f2e505]: C TIFFA EDI SERVICES CO., LTD. TH
                          - cell "ELECTRONIC COMPONENTS AND SPARE PARTS" [ref=f2e506]
                          - cell "5.000 PK" [ref=f2e508]
                          - cell "1,234.000 KGM" [ref=f2e509]
                          - cell "10.500 MTQ" [ref=f2e510]
                          - cell "0331" [ref=f2e511]
                          - cell "O - Other" [ref=f2e512]
                          - cell [ref=f2e514]:
                            - button "Action" [ref=f2e515] [cursor=pointer]:
                              - img "more" [ref=f2e518]
                        - row [ref=f2e521]:
                          - cell [ref=f2e522]:
                            - button "แสดงรายการตู้" [ref=f2e523] [cursor=pointer]:
                              - img "right" [ref=f2e524]
                          - cell [ref=f2e527]
                          - cell "274564375 Accept 1 ตู้" [ref=f2e528]:
                            - generic [ref=f2e529]:
                              - generic [ref=f2e530]: "274564375"
                              - generic [ref=f2e531]:
                                - button "Accept" [ref=f2e532] [cursor=pointer]
                                - generic [ref=f2e535]: 1 ตู้
                          - cell "สมบูรณ์" [ref=f2e536]
                          - cell "S GUANGZHOU SUNRISE TRADING CO., LTD. CN C TIFFA EDI SERVICES CO., LTD. TH" [ref=f2e538]:
                            - generic [ref=f2e539]:
                              - generic [ref=f2e540]: S GUANGZHOU SUNRISE TRADING CO., LTD. CN
                              - generic [ref=f2e541]: C TIFFA EDI SERVICES CO., LTD. TH
                          - cell "ELECTRONIC COMPONENTS AND SPARE PARTS" [ref=f2e542]
                          - cell "5.000 PK" [ref=f2e544]
                          - cell "1,234.000 KGM" [ref=f2e545]
                          - cell "10.500 MTQ" [ref=f2e546]
                          - cell "0331" [ref=f2e547]
                          - cell "O - Other" [ref=f2e548]
                          - cell [ref=f2e550]:
                            - button "Action" [ref=f2e551] [cursor=pointer]:
                              - img "more" [ref=f2e554]
                        - row [ref=f2e557]:
                          - cell [ref=f2e558]:
                            - button "แสดงรายการตู้" [ref=f2e559] [cursor=pointer]:
                              - img "right" [ref=f2e560]
                          - cell [ref=f2e563]:
                            - checkbox [ref=f2e566] [cursor=pointer]
                          - cell "274564376 Draft 1 ตู้" [ref=f2e568]:
                            - generic [ref=f2e569]:
                              - generic [ref=f2e570]: "274564376"
                              - generic [ref=f2e571]:
                                - button "Draft" [ref=f2e572] [cursor=pointer]
                                - generic [ref=f2e575]: 1 ตู้
                          - cell "สมบูรณ์" [ref=f2e576]
                          - cell "S GUANGZHOU SUNRISE TRADING CO., LTD. CN C TIFFA EDI SERVICES CO., LTD. TH" [ref=f2e578]:
                            - generic [ref=f2e579]:
                              - generic [ref=f2e580]: S GUANGZHOU SUNRISE TRADING CO., LTD. CN
                              - generic [ref=f2e581]: C TIFFA EDI SERVICES CO., LTD. TH
                          - cell "ELECTRONIC COMPONENTS AND SPARE PARTS" [ref=f2e582]
                          - cell "5.000 PK" [ref=f2e584]
                          - cell "1,234.000 KGM" [ref=f2e585]
                          - cell "10.500 MTQ" [ref=f2e586]
                          - cell "0119" [ref=f2e587]
                          - cell "O - Other" [ref=f2e588]
                          - cell [ref=f2e590]:
                            - button "Action" [ref=f2e591] [cursor=pointer]:
                              - img "more" [ref=f2e594]
                        - row [ref=f2e597]:
                          - cell [ref=f2e598]:
                            - button "แสดงรายการตู้" [ref=f2e599] [cursor=pointer]:
                              - img "right" [ref=f2e600]
                          - cell [ref=f2e603]:
                            - checkbox [ref=f2e606] [cursor=pointer]
                          - cell "274564377 Draft 1 ตู้" [ref=f2e608]:
                            - generic [ref=f2e609]:
                              - generic [ref=f2e610]: "274564377"
                              - generic [ref=f2e611]:
                                - button "Draft" [ref=f2e612] [cursor=pointer]
                                - generic [ref=f2e615]: 1 ตู้
                          - cell "สมบูรณ์" [ref=f2e616]
                          - cell "S GUANGZHOU SUNRISE TRADING CO., LTD. CN C TIFFA EDI SERVICES CO., LTD. TH" [ref=f2e618]:
                            - generic [ref=f2e619]:
                              - generic [ref=f2e620]: S GUANGZHOU SUNRISE TRADING CO., LTD. CN
                              - generic [ref=f2e621]: C TIFFA EDI SERVICES CO., LTD. TH
                          - cell "ELECTRONIC COMPONENTS AND SPARE PARTS" [ref=f2e622]
                          - cell "5.000 PK" [ref=f2e624]
                          - cell "1,234.000 KGM" [ref=f2e625]
                          - cell "10.500 MTQ" [ref=f2e626]
                          - cell "0119" [ref=f2e627]
                          - cell "O - Other" [ref=f2e628]
                          - cell [ref=f2e630]:
                            - button "Action" [ref=f2e631] [cursor=pointer]:
                              - img "more" [ref=f2e634]
                        - row [ref=f2e637]:
                          - cell [ref=f2e638]:
                            - button "แสดงรายการตู้" [ref=f2e639] [cursor=pointer]:
                              - img "right" [ref=f2e640]
                          - cell [ref=f2e643]:
                            - checkbox [ref=f2e646] [cursor=pointer]
                          - cell "274564378 Draft 1 ตู้" [ref=f2e648]:
                            - generic [ref=f2e649]:
                              - generic [ref=f2e650]: "274564378"
                              - generic [ref=f2e651]:
                                - button "Draft" [ref=f2e652] [cursor=pointer]
                                - generic [ref=f2e655]: 1 ตู้
                          - cell "สมบูรณ์" [ref=f2e656]
                          - cell "S GUANGZHOU SUNRISE TRADING CO., LTD. CN C TIFFA EDI SERVICES CO., LTD. TH" [ref=f2e658]:
                            - generic [ref=f2e659]:
                              - generic [ref=f2e660]: S GUANGZHOU SUNRISE TRADING CO., LTD. CN
                              - generic [ref=f2e661]: C TIFFA EDI SERVICES CO., LTD. TH
                          - cell "ELECTRONIC COMPONENTS AND SPARE PARTS" [ref=f2e662]
                          - cell "5.000 PK" [ref=f2e664]
                          - cell "1,234.000 KGM" [ref=f2e665]
                          - cell "10.500 MTQ" [ref=f2e666]
                          - cell "0119" [ref=f2e667]
                          - cell "O - Other" [ref=f2e668]
                          - cell [ref=f2e670]:
                            - button "Action" [ref=f2e671] [cursor=pointer]:
                              - img "more" [ref=f2e674]
                        - row [ref=f2e677]:
                          - cell [ref=f2e678]:
                            - button "แสดงรายการตู้" [ref=f2e679] [cursor=pointer]:
                              - img "right" [ref=f2e680]
                          - cell [ref=f2e683]:
                            - checkbox [ref=f2e686] [cursor=pointer]
                          - cell "274564379 Draft 1 ตู้" [ref=f2e688]:
                            - generic [ref=f2e689]:
                              - generic [ref=f2e690]: "274564379"
                              - generic [ref=f2e691]:
                                - button "Draft" [ref=f2e692] [cursor=pointer]
                                - generic [ref=f2e695]: 1 ตู้
                          - cell "สมบูรณ์" [ref=f2e696]
                          - cell "S GUANGZHOU SUNRISE TRADING CO., LTD. CN C TIFFA EDI SERVICES CO., LTD. TH" [ref=f2e698]:
                            - generic [ref=f2e699]:
                              - generic [ref=f2e700]: S GUANGZHOU SUNRISE TRADING CO., LTD. CN
                              - generic [ref=f2e701]: C TIFFA EDI SERVICES CO., LTD. TH
                          - cell "ELECTRONIC COMPONENTS AND SPARE PARTS" [ref=f2e702]
                          - cell "5.000 PK" [ref=f2e704]
                          - cell "1,234.000 KGM" [ref=f2e705]
                          - cell "10.500 MTQ" [ref=f2e706]
                          - cell "0331" [ref=f2e707]
                          - cell "O - Other" [ref=f2e708]
                          - cell [ref=f2e710]:
                            - button "Action" [ref=f2e711] [cursor=pointer]:
                              - img "more" [ref=f2e714]
                        - row [ref=f2e717]:
                          - cell [ref=f2e718]:
                            - button "แสดงรายการตู้" [ref=f2e719] [cursor=pointer]:
                              - img "right" [ref=f2e720]
                          - cell [ref=f2e723]:
                            - checkbox [ref=f2e726] [cursor=pointer]
                          - cell "274564380 Draft 1 ตู้" [ref=f2e728]:
                            - generic [ref=f2e729]:
                              - generic [ref=f2e730]: "274564380"
                              - generic [ref=f2e731]:
                                - button "Draft" [ref=f2e732] [cursor=pointer]
                                - generic [ref=f2e735]: 1 ตู้
                          - cell "สมบูรณ์" [ref=f2e736]
                          - cell "S GUANGZHOU SUNRISE TRADING CO., LTD. CN C TIFFA EDI SERVICES CO., LTD. TH" [ref=f2e738]:
                            - generic [ref=f2e739]:
                              - generic [ref=f2e740]: S GUANGZHOU SUNRISE TRADING CO., LTD. CN
                              - generic [ref=f2e741]: C TIFFA EDI SERVICES CO., LTD. TH
                          - cell "ELECTRONIC COMPONENTS AND SPARE PARTS" [ref=f2e742]
                          - cell "5.000 PK" [ref=f2e744]
                          - cell "1,234.000 KGM" [ref=f2e745]
                          - cell "10.500 MTQ" [ref=f2e746]
                          - cell "0331" [ref=f2e747]
                          - cell "O - Other" [ref=f2e748]
                          - cell [ref=f2e750]:
                            - button "Action" [ref=f2e751] [cursor=pointer]:
                              - img "more" [ref=f2e754]
                  - status [ref=f2e757]
                  - list [ref=f2e759]:
                    - listitem [ref=f2e760]: Total 10 items
                    - listitem "Previous Page" [ref=f2e761]:
                      - button [disabled] [ref=f2e762]:
                        - img "left" [ref=f2e763]
                    - listitem "1" [ref=f2e766] [cursor=pointer]
                    - listitem "Next Page" [ref=f2e768]:
                      - button [disabled] [ref=f2e769]:
                        - img "right" [ref=f2e770]
                    - listitem [ref=f2e773]:
                      - generic "Page Size" [ref=f2e774] [cursor=pointer]:
                        - generic [ref=f2e776]:
                          - combobox "Page Size" [ref=f2e778]
                          - generic "10 / page" [ref=f2e779]
              - group "ลำดับการทำ MMAN" [ref=f2e780]:
                - button "ย้อนกลับ" [ref=f2e782] [cursor=pointer]:
                  - img "arrow-left" [ref=f2e783]
                - button "ถัดไป" [ref=f2e788] [cursor=pointer]:
                  - img "arrow-right" [ref=f2e790]
            - complementary [ref=f2e793]:
              - generic [ref=f2e795]:
                - heading "ข้อมูลคงที่" [level=2] [ref=f2e796]
                - generic [ref=f2e797]:
                  - generic [ref=f2e798]: "Reference No.:"
                  - strong [ref=f2e799]: HDVJ000000015
                - generic [ref=f2e800]:
                  - generic [ref=f2e801]: "Receive Control No. (RCN):"
                  - strong [ref=f2e802]: "23691203100000017"
                - heading "ลำดับการทำ MMAN" [level=2] [ref=f2e803]
                - navigation "ลำดับการทำ MMAN" [ref=f2e804]:
                  - button "ข้อมูล Manifest" [ref=f2e805] [cursor=pointer]
                  - button "รายการ B/L" [ref=f2e806] [cursor=pointer]
                  - button "ตู้สินค้าใน B/L" [ref=f2e807] [cursor=pointer]
                  - button "สรุป / ตัดบัญชี" [ref=f2e808] [cursor=pointer]
                - generic [ref=f2e809]:
                  - generic [ref=f2e810]: "สถานะปัจจุบัน:"
                  - strong [ref=f2e811]: Partial Accept
                - region "สถานะ MMAN" [ref=f2e812]:
                  - list [ref=f2e814]:
                    - listitem [ref=f2e815]:
                      - generic "Partial Accept" [ref=f2e817]
                      - generic [ref=f2e822]:
                        - generic [ref=f2e823]: 08-12-2026 05:39
                        - generic [ref=f2e824]:
                          - text: "\"Master Sea Cargo Manifest Partial Accept\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e825] [cursor=pointer]:
                            - img "info-circle" [ref=f2e826]
                    - listitem [ref=f2e830]:
                      - generic "Sent" [ref=f2e832]
                      - generic [ref=f2e837]:
                        - generic [ref=f2e838]: 08-12-2026 05:35
                        - generic [ref=f2e839]:
                          - text: Master Sea Cargo Manifest 3 B/L Document Sent.
                          - button "ดูรายละเอียดข้อความ" [ref=f2e840] [cursor=pointer]:
                            - img "info-circle" [ref=f2e841]
                    - listitem [ref=f2e845]:
                      - generic "Draft" [ref=f2e847]
                      - generic [ref=f2e852]:
                        - generic [ref=f2e853]: 08-12-2026 05:35
                        - generic [ref=f2e854]: Master Sea Cargo Manifest Updated.
                    - listitem [ref=f2e855]:
                      - generic "Error" [ref=f2e857]
                      - generic [ref=f2e862]:
                        - generic [ref=f2e863]: 08-12-2026 05:33
                        - generic [ref=f2e864]:
                          - text: "\"Master Sea Cargo Manifest Error\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e865] [cursor=pointer]:
                            - img "info-circle" [ref=f2e866]
                    - listitem [ref=f2e870]:
                      - generic "Sent" [ref=f2e872]
                      - generic [ref=f2e877]:
                        - generic [ref=f2e878]: 08-12-2026 05:33
                        - generic [ref=f2e879]:
                          - text: "\"Master Sea Cargo Manifest Send\""
                          - button "ดูรายละเอียดข้อความ" [ref=f2e880] [cursor=pointer]:
                            - img "info-circle" [ref=f2e881]
                    - listitem [ref=f2e885]:
                      - generic "Sent" [ref=f2e887]
                      - generic [ref=f2e892]:
                        - generic [ref=f2e893]: 08-12-2026 05:32
                        - generic [ref=f2e894]:
                          - text: Master Sea Cargo Manifest 5 B/L Document Sent.
                          - button "ดูรายละเอียดข้อความ" [ref=f2e895] [cursor=pointer]:
                            - img "info-circle" [ref=f2e896]
                    - listitem [ref=f2e900]:
                      - generic "Draft" [ref=f2e902]
                      - generic [ref=f2e906]:
                        - generic [ref=f2e907]: 08-12-2026 05:30
                        - generic [ref=f2e908]: Master Sea Cargo Manifest Created.
                - generic [ref=f2e909]:
                  - button "ตรวจสอบความถูกต้อง MMAN" [ref=f2e910] [cursor=pointer]
                  - status [ref=f2e912]:
                    - generic [ref=f2e913]:
                      - generic [ref=f2e914]: "ตรวจสอบล่าสุด:"
                      - generic [ref=f2e915]: "-"
                    - generic [ref=f2e916]:
                      - generic [ref=f2e917]: "ผลการตรวจสอบ:"
                      - generic [ref=f2e918]: "-"
```

# Test source

```ts
  23  | test.describe('Master Sea Cargo Manifest', () => {
  24  |   // @tc_id 69E-MMAN-033 @req_code FR-MM-06
  25  |   test('69E-MMAN-033: ทดสอบการตรวจสอบเงื่อนไขกรอบเวลา 48 ชม. ในหน้าสรุป', async ({ page }) => {
  26  |     test.setTimeout(150_000);
  27  |     // 1) the summary of a manifest whose ETA ended long ago shows the 48-hour check as failed
  28  |     await openList(page, 'inbound');
  29  |     await rowAction(page, await findRow(page, td('69E-MMAN-033', 'RCN'), td('69E-MMAN-033', 'Voyage')), 'View');
  30  |     await goStep(page, 'สรุป / ตัดบัญชี');
  31  |     const card = page.locator('[class*=checkCard]').filter({ has: page.locator('strong', { hasText: /48 ชม\./ }) });
  32  |     await expect(card).toHaveClass(/failure/);
  33  |     // 2) and a new MMAN on a VSED past its 48 hours cannot be saved for sending
  34  |     await gotoRetry(page, listUrl('outbound') + '/mgt/add');
  35  |     await fetchRcn(page, td('69E-MMAN-033', 'RCN ขาออก'), 'outbound');
  36  |     await expect(page.getByText(/เกินกำหนด 48 ชั่วโมง/).first()).toBeVisible({ timeout: 15000 });
  37  |     // the page is covered by the warning: บันทึก cannot be pressed, the record stays unsaved
  38  |     await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click({ timeout: 5000 }).catch(() => {});
  39  |     await page.waitForTimeout(2000);
  40  |     await expect(page).toHaveURL(/\/mgt\/add/);
  41  |   });
  42  | 
  43  |   // @tc_id 69E-MMAN-034 @req_code FR-MM-07
  44  |   test('69E-MMAN-034: ทดสอบการนำเข้าข้อมูล B/L ขาเข้าด้วย Template ที่ถูกต้อง', async ({ page }) => {
  45  |     await draftOnBL(page);
  46  |     const r = await importFile(page, file(td('69E-MMAN-034', 'File')));
  47  |     expect(r.resultText).toContain('นำเข้า 2 B/L');
  48  |     expect(r.resultText).toContain('รอแก้ไข 0 B/L');
  49  |     await expect(rows(page)).toHaveCount(2);
  50  |     for (const row of await rows(page).all()) {
  51  |       await expect(row).toContainText('สมบูรณ์');
  52  |       await expect(row).not.toContainText('ไม่สมบูรณ์');
  53  |     }
  54  |   });
  55  | 
  56  |   // @tc_id 69E-MMAN-035 @req_code FR-MM-07
  57  |   test('69E-MMAN-035: ทดสอบการตรวจสอบเลขตู้ซ้ำภายใน B/L เดียวกันตามกฎ BR-06', async ({ page }) => {
  58  |     await draftOnBL(page);
  59  |     const r = await importFile(page, file(td('69E-MMAN-035', 'File')));
  60  |     expect(r.checkText).toMatch(/ตู้ซ้ำ(ภายใน|ใน)\s*(ใบ|B\/L)\s*เดียวกัน/);
  61  |     expect(r.resultText, 'ไฟล์ที่มีตู้ซ้ำต้องไม่ถูกนำเข้า').toBe('');
  62  |     await expect(rows(page)).toHaveCount(0);
  63  |   });
  64  | 
  65  |   // @tc_id 69E-MMAN-036 @req_code FR-MM-07
  66  |   test('69E-MMAN-036: ทดสอบการนำเข้าข้อมูล B/L ขาออกด้วย Template ที่ถูกต้อง', async ({ page }) => {
  67  |     await draftOnBL(page, 'outbound');
  68  |     const r = await importFile(page, file(td('69E-MMAN-036', 'File')));
  69  |     expect(r.resultText).toContain('นำเข้า 2 B/L');
  70  |     expect(r.resultText).toContain('รอแก้ไข 0 B/L');
  71  |     await expect(rows(page)).toHaveCount(2);
  72  |     for (const row of await rows(page).all()) {
  73  |       await expect(row).toContainText('สมบูรณ์');
  74  |       await expect(row).not.toContainText('ไม่สมบูรณ์');
  75  |     }
  76  |   });
  77  | 
  78  |   // @tc_id 69E-MMAN-037 @req_code FR-MM-07
  79  |   test('69E-MMAN-037: ทดสอบการแก้ไขรายการที่ไม่สมบูรณ์หลังจาก Import', async ({ page }) => {
  80  |     await draftOnBL(page);
  81  |     await importFile(page, file(td('69E-MMAN-037', 'File')), { flagBad: true });
  82  |     const row = rowOf(page, await blNoOf(rows(page).first()));
  83  |     await expect(row).toContainText('ไม่สมบูรณ์');
  84  |     await rowAction(page, row, 'แก้ไข B/L');
  85  |     await expect(modal(page)).toBeVisible();
  86  |     await modal(page).locator('#mscm-bl-shipper-name').fill(td('69E-MMAN-037', 'Shipper Name'));
  87  |     await modal(page).getByRole('button', { name: /บันทึก B\/L/ }).click();
  88  |     await expect(modal(page)).toBeHidden({ timeout: 15000 });
  89  |     await expect(row).toContainText('สมบูรณ์');
  90  |     await expect(row).not.toContainText('ไม่สมบูรณ์');
  91  |   });
  92  | 
  93  |   // @tc_id 69E-MMAN-038 @req_code FR-MM-07
  94  |   test('69E-MMAN-038: ทดสอบการลบรายการที่ไม่สมบูรณ์หลังจาก Import', async ({ page }) => {
  95  |     await draftOnBL(page);
  96  |     await importFile(page, file(td('69E-MMAN-038', 'File')), { flagBad: true });
  97  |     const bad = await blNoOf(rows(page).first());
  98  |     await expect(rowOf(page, bad)).toContainText('ไม่สมบูรณ์');
  99  |     await batchDeleteBL(page, [bad]);
  100 |     await expect(rowOf(page, bad)).toHaveCount(0);
  101 |   });
  102 | 
  103 |   // @tc_id 69E-MMAN-039 @req_code FR-MM-08
  104 |   test('69E-MMAN-039: ทดสอบการ Batch Update รายการที่มีสถานะผสมกัน', async ({ page }) => {
  105 |     // a Partial Accept MMAN (5 of 10 B/L accepted); nothing is saved: the page is left without บันทึก
  106 |     await openList(page, 'inbound');
  107 |     await rowAction(page, await findRow(page, td('69E-MMAN-039', 'RCN'), td('69E-MMAN-039', 'Voyage')), 'Edit');
  108 |     await goStep(page, 'รายการ B/L');
  109 |     const kgm = async (r: any) => ((await r.innerText()).match(/[\d,]+\.\d{3} KGM/) || [''])[0];
  110 |     const accepted = rows(page).filter({ has: page.getByRole('button', { name: /^Accept$/ }) }).first();
  111 |     const draft = rows(page).filter({ has: page.getByRole('button', { name: /^Draft$/ }) }).first();
  112 |     await expect(accepted).toBeVisible();
  113 |     await expect(draft).toBeVisible();
  114 |     const before = await kgm(accepted);
  115 |     const weight = td('69E-MMAN-039', 'Weight');
  116 |     await btn(page, 'Batch update').first().click();
  117 |     await expect(batchDialog(page)).toBeVisible();
  118 |     await batchField(page, 'Total Gross Weight', weight);
  119 |     await btn(batchDialog(page), 'Set Data').click();
  120 |     await expect(batchDialog(page)).toBeHidden({ timeout: 10000 });
  121 |     // Draft B/L take the new value, accepted B/L keep theirs
  122 |     await expect(draft).toContainText(`${Number(weight).toLocaleString('en-US')}.000 KGM`);
> 123 |     expect(await kgm(accepted), 'B/L ที่ Accept แล้วต้องไม่ถูกแก้').toBe(before);
      |                                                                     ^ Error: B/L ที่ Accept แล้วต้องไม่ถูกแก้
  124 |     // and the user is told why some B/L were left out
  125 |     await expect(page.locator('.ant-message, .ant-notification, .alert-overlay:visible').filter({ hasText: /Accept|ไม่สามารถแก้ไข/ }).first(),
  126 |       'ต้องแจ้งเตือนว่าแก้ไขรายการที่สถานะ Accept ไม่ได้').toBeVisible({ timeout: 5000 });
  127 |   });
  128 | 
  129 |   // @tc_id 69E-MMAN-040 @req_code FR-MM-08
  130 |   test('69E-MMAN-040: ทดสอบการ Batch Update ข้อมูล B/L ในขั้นตอนที่ 2 และ 3', async ({ page }) => {
  131 |     await draftOnBL(page, 'outbound');
  132 |     await importFile(page, file('TIFFA-MMAN-Export-Template.xlsx'));
  133 |     const pod = td('69E-MMAN-040', 'Port of Discharge');
  134 |     await btn(page, 'Batch update').first().click();
  135 |     await expect(batchDialog(page)).toContainText('2 รายการ');
  136 |     await batchField(page, 'Port of Discharge', pod);
  137 |     await btn(batchDialog(page), 'Set Data').click();
  138 |     await expect(batchDialog(page)).toBeHidden({ timeout: 10000 });
  139 |     for (const no of await blNos(page)) {
  140 |       await rowAction(page, rowOf(page, no), 'แก้ไข B/L');
  141 |       const m = modal(page);
  142 |       await expect(m.locator('.ant-select').filter({ has: page.locator('#mscm-bl-dischargePort') })).toContainText(pod);
  143 |       await btn(m, 'ยกเลิก').last().click();
  144 |       await expect(modal(page)).toBeHidden({ timeout: 10000 });
  145 |     }
  146 |   });
  147 | });
  148 | 
```