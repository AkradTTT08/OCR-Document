# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\container_list_042_051.spec.ts >> Container List — ยกเลิก, Timeline และ XML >> 69E-CLIS-042: ทดสอบการยกเลิกข้อมูลแบบรายตู้ (Item Cancel)
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\container_list_042_051.spec.ts:39:3

# Error details

```
Test timeout of 180000ms exceeded.
```

```
Error: locator.click: Test timeout of 180000ms exceeded.
Call log:
  - waiting for locator('.ant-modal-content:visible').filter({ hasText: 'สามารถ Cancel ได้' }).last().getByText('Cancel By Container', { exact: true }).first()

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
            - generic [ref=f2e110]: Container List (Inbound) / Edit Container List (Inbound)
          - generic [ref=f2e111]:
            - generic [ref=f2e112]:
              - button "ย้อนกลับ" [ref=f2e113] [cursor=pointer]:
                - img "arrow-left" [ref=f2e116]
              - heading "Edit Container List (Inbound)" [level=1] [ref=f2e119]
            - generic [ref=f2e120]:
              - button "พิมพ์" [ref=f2e121] [cursor=pointer]:
                - img "printer" [ref=f2e123]
              - button "Container List" [ref=f2e126] [cursor=pointer]
              - button [ref=f2e128] [cursor=pointer]:
                - img "reload" [ref=f2e130]
              - button "Export Excel" [ref=f2e133] [cursor=pointer]:
                - img "file-excel" [ref=f2e135]
              - button "XML" [ref=f2e139] [cursor=pointer]:
                - img "file-text" [ref=f2e141]
              - button "ยกเลิก" [ref=f2e145] [cursor=pointer]
              - button "บันทึก" [ref=f2e147] [cursor=pointer]
              - button "ส่งข้อมูล" [disabled] [ref=f2e149]
          - generic [ref=f2e150]:
            - generic [ref=f2e151]:
              - generic [ref=f2e153]:
                - generic [ref=f2e154]:
                  - heading "รายการตู้สินค้า" [level=2] [ref=f2e155]
                  - generic [ref=f2e159]:
                    - button "plus เพิ่มตู้" [ref=f2e161] [cursor=pointer]:
                      - img "plus" [ref=f2e164]
                      - generic [ref=f2e168]: เพิ่มตู้
                    - button "filter Filter 14" [ref=f2e170] [cursor=pointer]:
                      - img "filter" [ref=f2e173]
                      - generic [ref=f2e176]: Filter
                      - generic [ref=f2e177]: "14"
                - generic [ref=f2e179]:
                  - button "close-circle ส่ง Cancel" [ref=f2e181] [cursor=pointer]:
                    - img "close-circle" [ref=f2e184]
                    - generic [ref=f2e187]: ส่ง Cancel
                  - button "download Import Excel" [ref=f2e189] [cursor=pointer]:
                    - img "download" [ref=f2e192]
                    - generic [ref=f2e195]: Import Excel
                  - button "delete Batch Delete" [ref=f2e197] [cursor=pointer]:
                    - img "delete" [ref=f2e200]
                    - generic [ref=f2e203]: Batch Delete
                  - button "reload Batch Update" [ref=f2e205] [cursor=pointer]:
                    - img "reload" [ref=f2e208]
                    - generic [ref=f2e211]: Batch Update
                  - generic [ref=f2e215] [cursor=pointer]:
                    - combobox [ref=f2e217]
                    - generic "ผลนำเข้าทั้งหมด" [ref=f2e218]
                  - button "file Show B/L" [ref=f2e221] [cursor=pointer]:
                    - img "file" [ref=f2e224]
                    - generic [ref=f2e227]: Show B/L
                  - button "Cancel List" [ref=f2e229] [cursor=pointer]
                - generic [ref=f2e232]:
                  - generic [ref=f2e237]:
                    - table [ref=f2e239]:
                      - rowgroup [ref=f2e256]:
                        - row [ref=f2e257]:
                          - columnheader "เลือกตู้สถานะ Draft ทั้งหมด" [ref=f2e258]:
                            - checkbox "เลือกตู้สถานะ Draft ทั้งหมด" [ref=f2e261] [cursor=pointer]
                          - button "Item No." [ref=f2e263]:
                            - generic [ref=f2e264]:
                              - generic [ref=f2e265]: Item No.
                              - button [ref=f2e276] [cursor=pointer]:
                                - img "search" [ref=f2e277]
                          - button "Container No." [ref=f2e280]:
                            - generic [ref=f2e281]:
                              - generic [ref=f2e282]: Container No.
                              - button [ref=f2e293] [cursor=pointer]:
                                - img "search" [ref=f2e294]
                          - button "Container Type" [ref=f2e297]:
                            - generic [ref=f2e298]:
                              - generic [ref=f2e299]: Container Type
                              - button [ref=f2e310] [cursor=pointer]:
                                - img "search" [ref=f2e311]
                          - button "Container Size" [ref=f2e314]:
                            - generic [ref=f2e315]:
                              - generic [ref=f2e316]: Container Size
                              - button [ref=f2e327] [cursor=pointer]:
                                - img "search" [ref=f2e328]
                          - button "Container Status Code" [ref=f2e331]:
                            - generic [ref=f2e332]:
                              - generic [ref=f2e333]: Container Status Code
                              - button [ref=f2e344] [cursor=pointer]:
                                - img "search" [ref=f2e345]
                          - button "Container Action" [ref=f2e348]:
                            - generic [ref=f2e349]:
                              - generic [ref=f2e350]: Container Action
                              - button [ref=f2e361] [cursor=pointer]:
                                - img "search" [ref=f2e362]
                          - button "Discharge / Shed" [ref=f2e365]:
                            - generic [ref=f2e366]:
                              - generic [ref=f2e367]: Discharge / Shed
                              - button [ref=f2e378] [cursor=pointer]:
                                - img "search" [ref=f2e379]
                          - button "Place of Origin" [ref=f2e382]:
                            - generic [ref=f2e383]:
                              - generic [ref=f2e384]: Place of Origin
                              - button [ref=f2e395] [cursor=pointer]:
                                - img "search" [ref=f2e396]
                          - button "Total Gross Weight" [ref=f2e399]:
                            - generic [ref=f2e400]:
                              - generic [ref=f2e401]: Total Gross Weight
                              - button [ref=f2e412] [cursor=pointer]:
                                - img "search" [ref=f2e413]
                          - button "Total Gross Weight Unit" [ref=f2e416]:
                            - generic [ref=f2e417]:
                              - generic [ref=f2e418]: Total Gross Weight Unit
                              - button [ref=f2e429] [cursor=pointer]:
                                - img "search" [ref=f2e430]
                          - button "TCD" [ref=f2e433]:
                            - generic [ref=f2e434]:
                              - generic [ref=f2e435]: TCD
                              - button [ref=f2e446] [cursor=pointer]:
                                - img "filter" [ref=f2e447]
                          - button "PORT" [ref=f2e450]:
                            - generic [ref=f2e451]:
                              - generic [ref=f2e452]: PORT
                              - button [ref=f2e463] [cursor=pointer]:
                                - img "filter" [ref=f2e464]
                          - button "ผลการนำเข้า" [ref=f2e467]
                          - button "Action" [ref=f2e468]
                    - table [ref=f2e470]:
                      - rowgroup [ref=f2e487]:
                        - row [aria-hidden] [ref=f2e488]:
                          - cell [ref=f2e489]
                          - cell [ref=f2e490]
                          - cell [ref=f2e491]
                          - cell [ref=f2e492]
                          - cell [ref=f2e493]
                          - cell [ref=f2e494]
                          - cell [ref=f2e495]
                          - cell [ref=f2e496]
                          - cell [ref=f2e497]
                          - cell [ref=f2e498]
                          - cell [ref=f2e499]
                          - cell [ref=f2e500]
                          - cell [ref=f2e501]
                          - cell [ref=f2e502]
                          - cell [ref=f2e503]
                        - row [ref=f2e504]:
                          - cell [ref=f2e505]
                          - cell "1" [ref=f2e506]
                          - cell [ref=f2e507]:
                            - strong [ref=f2e508]: MIEU4768290
                          - cell "-" [ref=f2e509]
                          - cell "45G1" [ref=f2e510]
                          - cell "8 – FCL" [ref=f2e511]
                          - cell "-" [ref=f2e512]
                          - cell "THBKK / 0119" [ref=f2e513]
                          - cell "HKHKG" [ref=f2e514]
                          - cell "5,000.000" [ref=f2e515]
                          - cell "KGM" [ref=f2e516]
                          - cell [ref=f2e517]:
                            - button "Accept" [ref=f2e518]
                          - cell [ref=f2e519]:
                            - button "Accept" [ref=f2e520]
                          - cell "สมบูรณ์" [ref=f2e521]
                          - cell [ref=f2e522]:
                            - button "Action MIEU4768290" [ref=f2e523] [cursor=pointer]:
                              - img "more" [ref=f2e525]
                        - row [ref=f2e528]:
                          - cell [ref=f2e529]
                          - cell "2" [ref=f2e530]
                          - cell [ref=f2e531]:
                            - strong [ref=f2e532]: MIEU4768291
                          - cell "-" [ref=f2e533]
                          - cell "45G1" [ref=f2e534]
                          - cell "8 – FCL" [ref=f2e535]
                          - cell "-" [ref=f2e536]
                          - cell "THBKK / 0119" [ref=f2e537]
                          - cell "HKHKG" [ref=f2e538]
                          - cell "5,000.000" [ref=f2e539]
                          - cell "KGM" [ref=f2e540]
                          - cell [ref=f2e541]:
                            - button "Accept" [ref=f2e542]
                          - cell [ref=f2e543]:
                            - button "Accept" [ref=f2e544]
                          - cell "สมบูรณ์" [ref=f2e545]
                          - cell [ref=f2e546]:
                            - button "Action MIEU4768291" [ref=f2e547] [cursor=pointer]:
                              - img "more" [ref=f2e549]
                        - row [ref=f2e552]:
                          - cell [ref=f2e553]
                          - cell "3" [ref=f2e554]
                          - cell [ref=f2e555]:
                            - strong [ref=f2e556]: MIEU4768292
                          - cell "-" [ref=f2e557]
                          - cell "45G1" [ref=f2e558]
                          - cell "8 – FCL" [ref=f2e559]
                          - cell "-" [ref=f2e560]
                          - cell "THBKK / 0119" [ref=f2e561]
                          - cell "HKHKG" [ref=f2e562]
                          - cell "5,000.000" [ref=f2e563]
                          - cell "KGM" [ref=f2e564]
                          - cell [ref=f2e565]:
                            - button "Accept" [ref=f2e566]
                          - cell [ref=f2e567]:
                            - button "Accept" [ref=f2e568]
                          - cell "สมบูรณ์" [ref=f2e569]
                          - cell [ref=f2e570]:
                            - button "Action MIEU4768292" [ref=f2e571] [cursor=pointer]:
                              - img "more" [ref=f2e573]
                        - row [ref=f2e576]:
                          - cell [ref=f2e577]
                          - cell "4" [ref=f2e578]
                          - cell [ref=f2e579]:
                            - strong [ref=f2e580]: MIEU4768293
                          - cell "-" [ref=f2e581]
                          - cell "22G1" [ref=f2e582]
                          - cell "8 – FCL" [ref=f2e583]
                          - cell "-" [ref=f2e584]
                          - cell "THBKK / 0331" [ref=f2e585]
                          - cell "HKHKG" [ref=f2e586]
                          - cell "5,000.000" [ref=f2e587]
                          - cell "KGM" [ref=f2e588]
                          - cell [ref=f2e589]:
                            - button "Accept" [ref=f2e590]
                          - cell [ref=f2e591]:
                            - button "Accept" [ref=f2e592]
                          - cell "สมบูรณ์" [ref=f2e593]
                          - cell [ref=f2e594]:
                            - button "Action MIEU4768293" [ref=f2e595] [cursor=pointer]:
                              - img "more" [ref=f2e597]
                        - row [ref=f2e600]:
                          - cell [ref=f2e601]
                          - cell "5" [ref=f2e602]
                          - cell [ref=f2e603]:
                            - strong [ref=f2e604]: MIEU4768294
                          - cell "-" [ref=f2e605]
                          - cell "22G1" [ref=f2e606]
                          - cell "8 – FCL" [ref=f2e607]
                          - cell "-" [ref=f2e608]
                          - cell "THBKK / 0331" [ref=f2e609]
                          - cell "HKHKG" [ref=f2e610]
                          - cell "5,000.000" [ref=f2e611]
                          - cell "KGM" [ref=f2e612]
                          - cell [ref=f2e613]:
                            - button "Accept" [ref=f2e614]
                          - cell [ref=f2e615]:
                            - button "Accept" [ref=f2e616]
                          - cell "สมบูรณ์" [ref=f2e617]
                          - cell [ref=f2e618]:
                            - button "Action MIEU4768294" [ref=f2e619] [cursor=pointer]:
                              - img "more" [ref=f2e621]
                        - row [ref=f2e624]:
                          - cell [ref=f2e625]
                          - cell "6" [ref=f2e626]
                          - cell [ref=f2e627]:
                            - strong [ref=f2e628]: SUDU8828020
                          - cell "-" [ref=f2e629]
                          - cell "22G1" [ref=f2e630]
                          - cell "8 – FCL" [ref=f2e631]
                          - cell "-" [ref=f2e632]
                          - cell "THBKK / 0119" [ref=f2e633]
                          - cell "HKHKG" [ref=f2e634]
                          - cell "5,000.000" [ref=f2e635]
                          - cell "KGM" [ref=f2e636]
                          - cell [ref=f2e637]:
                            - button "Accept" [ref=f2e638]
                          - cell [ref=f2e639]:
                            - button "Accept" [ref=f2e640]
                          - cell "สมบูรณ์" [ref=f2e641]
                          - cell [ref=f2e642]:
                            - button "Action SUDU8828020" [ref=f2e643] [cursor=pointer]:
                              - img "more" [ref=f2e645]
                        - row [ref=f2e648]:
                          - cell [ref=f2e649]
                          - cell "7" [ref=f2e650]
                          - cell [ref=f2e651]:
                            - strong [ref=f2e652]: SUDU8828021
                          - cell "-" [ref=f2e653]
                          - cell "22G1" [ref=f2e654]
                          - cell "8 – FCL" [ref=f2e655]
                          - cell "-" [ref=f2e656]
                          - cell "THBKK / 0119" [ref=f2e657]
                          - cell "HKHKG" [ref=f2e658]
                          - cell "5,000.000" [ref=f2e659]
                          - cell "KGM" [ref=f2e660]
                          - cell [ref=f2e661]:
                            - button "Accept" [ref=f2e662]
                          - cell [ref=f2e663]:
                            - button "Accept" [ref=f2e664]
                          - cell "สมบูรณ์" [ref=f2e665]
                          - cell [ref=f2e666]:
                            - button "Action SUDU8828021" [ref=f2e667] [cursor=pointer]:
                              - img "more" [ref=f2e669]
                        - row [ref=f2e672]:
                          - cell [ref=f2e673]
                          - cell "8" [ref=f2e674]
                          - cell [ref=f2e675]:
                            - strong [ref=f2e676]: SUDU8828022
                          - cell "-" [ref=f2e677]
                          - cell "22G1" [ref=f2e678]
                          - cell "8 – FCL" [ref=f2e679]
                          - cell "-" [ref=f2e680]
                          - cell "THBKK / 0331" [ref=f2e681]
                          - cell "HKHKG" [ref=f2e682]
                          - cell "5,000.000" [ref=f2e683]
                          - cell "KGM" [ref=f2e684]
                          - cell [ref=f2e685]:
                            - button "Accept" [ref=f2e686]
                          - cell [ref=f2e687]:
                            - button "Accept" [ref=f2e688]
                          - cell "สมบูรณ์" [ref=f2e689]
                          - cell [ref=f2e690]:
                            - button "Action SUDU8828022" [ref=f2e691] [cursor=pointer]:
                              - img "more" [ref=f2e693]
                        - row [ref=f2e696]:
                          - cell [ref=f2e697]
                          - cell "9" [ref=f2e698]
                          - cell [ref=f2e699]:
                            - strong [ref=f2e700]: SUDU8828023
                          - cell "-" [ref=f2e701]
                          - cell "22G1" [ref=f2e702]
                          - cell "8 – FCL" [ref=f2e703]
                          - cell "-" [ref=f2e704]
                          - cell "THBKK / 0331" [ref=f2e705]
                          - cell "HKHKG" [ref=f2e706]
                          - cell "5,000.000" [ref=f2e707]
                          - cell "KGM" [ref=f2e708]
                          - cell [ref=f2e709]:
                            - button "Accept" [ref=f2e710]
                          - cell [ref=f2e711]:
                            - button "Accept" [ref=f2e712]
                          - cell "สมบูรณ์" [ref=f2e713]
                          - cell [ref=f2e714]:
                            - button "Action SUDU8828023" [ref=f2e715] [cursor=pointer]:
                              - img "more" [ref=f2e717]
                        - row [ref=f2e720]:
                          - cell [ref=f2e721]
                          - cell "10" [ref=f2e722]
                          - cell [ref=f2e723]:
                            - strong [ref=f2e724]: SUDU8828024
                          - cell "-" [ref=f2e725]
                          - cell "22G1" [ref=f2e726]
                          - cell "8 – FCL" [ref=f2e727]
                          - cell "-" [ref=f2e728]
                          - cell "THBKK / 0331" [ref=f2e729]
                          - cell "HKHKG" [ref=f2e730]
                          - cell "5,000.000" [ref=f2e731]
                          - cell "KGM" [ref=f2e732]
                          - cell [ref=f2e733]:
                            - button "Accept" [ref=f2e734]
                          - cell [ref=f2e735]:
                            - button "Accept" [ref=f2e736]
                          - cell "สมบูรณ์" [ref=f2e737]
                          - cell [ref=f2e738]:
                            - button "Action SUDU8828024" [ref=f2e739] [cursor=pointer]:
                              - img "more" [ref=f2e741]
                  - status [ref=f2e746]
                - list [ref=f2e749]:
                  - listitem [ref=f2e750]: Total 10 items
                  - listitem "ย้อนกลับ" [ref=f2e751]:
                    - button [disabled] [ref=f2e752]:
                      - img "left" [ref=f2e753]
                  - listitem "1" [ref=f2e756] [cursor=pointer]
                  - listitem "ถัดไป" [ref=f2e758]:
                    - button [disabled] [ref=f2e759]:
                      - img "right" [ref=f2e760]
                  - listitem [ref=f2e763]:
                    - generic "Page Size" [ref=f2e764] [cursor=pointer]:
                      - generic [ref=f2e766]:
                        - combobox "Page Size" [ref=f2e768]
                        - generic "10 / page" [ref=f2e769]
                - generic [ref=f2e771]:
                  - text: รวม 10 ตู้ · - 10 · น้ำหนักรวม
                  - strong [ref=f2e772]: 50,000.000 KGM
              - group "ลำดับการทำ CLIS" [ref=f2e773]:
                - button "ย้อนกลับ" [ref=f2e775] [cursor=pointer]:
                  - img "arrow-left" [ref=f2e776]
                - button "ถัดไป" [ref=f2e781] [cursor=pointer]:
                  - img "arrow-right" [ref=f2e784]
            - complementary [ref=f2e788]:
              - generic [ref=f2e790]:
                - heading "ข้อมูลคงที่" [level=2] [ref=f2e791]
                - generic [ref=f2e792]:
                  - generic [ref=f2e793]: "Reference No.:"
                  - strong [ref=f2e794]: HDVJ000000036
                - generic [ref=f2e795]:
                  - generic [ref=f2e796]: "Receive Control No.:"
                  - strong [ref=f2e797]: "23691203100000016"
                - heading "ลำดับการทำ CLIS" [level=2] [ref=f2e798]
                - navigation "ลำดับการทำ CLIS" [ref=f2e799]:
                  - button "ข้อมูลเรือ / ผู้ส่งข้อมูล" [ref=f2e800] [cursor=pointer]
                  - button "รายการตู้สินค้า" [ref=f2e801] [cursor=pointer]
                  - button "สรุป" [ref=f2e802] [cursor=pointer]
                - generic [ref=f2e803]:
                  - generic [ref=f2e804]: "สถานะปัจจุบัน:"
                  - strong [ref=f2e805]: Accept
                - region "สถานะ CLIS" [ref=f2e806]:
                  - list [ref=f2e808]:
                    - listitem [ref=f2e809]:
                      - generic "Accept" [ref=f2e811]
                      - generic [ref=f2e816]:
                        - generic [ref=f2e817]: 08-12-2026 05:30
                        - generic [ref=f2e818]:
                          - text: Container List Accept
                          - button "ดูรายละเอียดข้อความ" [ref=f2e819] [cursor=pointer]:
                            - img "info-circle" [ref=f2e820]
                    - listitem [ref=f2e824]:
                      - generic "Sent" [ref=f2e826]
                      - generic [ref=f2e831]:
                        - generic [ref=f2e832]: 08-12-2026 05:30
                        - generic [ref=f2e833]:
                          - text: Container List 10 Container Document Sent.
                          - button "ดูรายละเอียดข้อความ" [ref=f2e834] [cursor=pointer]:
                            - img "info-circle" [ref=f2e835]
                    - listitem [ref=f2e839]:
                      - generic "Draft" [ref=f2e841]
                      - generic [ref=f2e845]:
                        - generic [ref=f2e846]: 08-12-2026 05:29
                        - generic [ref=f2e847]: Container List Created.
                - generic [ref=f2e848]:
                  - button "ตรวจสอบความถูกต้อง CLIS" [ref=f2e849] [cursor=pointer]
                  - status [ref=f2e851]:
                    - generic [ref=f2e852]:
                      - generic [ref=f2e853]: "ตรวจสอบล่าสุด:"
                      - generic [ref=f2e854]: 08/12/2026 17:08 น.
                    - generic [ref=f2e855]:
                      - generic [ref=f2e856]: "ผลการตรวจสอบ:"
                      - generic [ref=f2e857]: ผ่าน
  - generic [ref=f2e858]:
    - dialog "ส่ง Cancel":
      - generic [ref=f2e859]:
        - button "Close" [ref=f2e860] [cursor=pointer]:
          - generic "Close" [ref=f2e861]:
            - img "close" [ref=f2e862]
        - strong [ref=f2e868]: ส่ง Cancel
        - generic [ref=f2e870]:
          - generic [ref=f2e871]:
            - generic [ref=f2e872] [cursor=pointer]:
              - radio "All สามารถ Cancel ได้ 10 / 10" [checked] [ref=f2e874]
              - generic [ref=f2e877]:
                - text: All
                - generic [ref=f2e878]: สามารถ Cancel ได้ 10 / 10
            - generic [ref=f2e879] [cursor=pointer]:
              - radio "Cancel By Container เลือกแล้ว 0 / 10" [ref=f2e881]
              - generic [ref=f2e884]:
                - text: Cancel By Container
                - generic [ref=f2e885]: เลือกแล้ว 0 / 10
            - generic [ref=f2e886] [cursor=pointer]:
              - radio "Cancel By Operator เลือกแล้ว 0 / 0" [ref=f2e888]
              - generic [ref=f2e891]:
                - text: Cancel By Operator
                - generic [ref=f2e892]: เลือกแล้ว 0 / 0
          - generic [ref=f2e893]: สามารถ Cancel ได้ 10 / 10
          - button "filter Filter 13" [ref=f2e895] [cursor=pointer]:
            - img "filter" [ref=f2e898]
            - generic [ref=f2e901]: Filter
            - generic [ref=f2e902]: "13"
          - generic [ref=f2e904]:
            - generic [ref=f2e909]:
              - table [ref=f2e911]:
                - rowgroup [ref=f2e926]:
                  - row [ref=f2e927]:
                    - button "Item No." [ref=f2e928]:
                      - generic [ref=f2e929]:
                        - generic [ref=f2e930]: Item No.
                        - button [ref=f2e941] [cursor=pointer]:
                          - img "search" [ref=f2e942]
                    - button "Container No." [ref=f2e945]:
                      - generic [ref=f2e946]:
                        - generic [ref=f2e947]: Container No.
                        - button [ref=f2e958] [cursor=pointer]:
                          - img "search" [ref=f2e959]
                    - button "Container Type" [ref=f2e962]:
                      - generic [ref=f2e963]:
                        - generic [ref=f2e964]: Container Type
                        - button [ref=f2e975] [cursor=pointer]:
                          - img "search" [ref=f2e976]
                    - button "Container Size" [ref=f2e979]:
                      - generic [ref=f2e980]:
                        - generic [ref=f2e981]: Container Size
                        - button [ref=f2e992] [cursor=pointer]:
                          - img "search" [ref=f2e993]
                    - button "Container Status Code" [ref=f2e996]:
                      - generic [ref=f2e997]:
                        - generic [ref=f2e998]: Container Status Code
                        - button [ref=f2e1009] [cursor=pointer]:
                          - img "search" [ref=f2e1010]
                    - button "Container Action" [ref=f2e1013]:
                      - generic [ref=f2e1014]:
                        - generic [ref=f2e1015]: Container Action
                        - button [ref=f2e1026] [cursor=pointer]:
                          - img "search" [ref=f2e1027]
                    - button "Discharge / Shed" [ref=f2e1030]:
                      - generic [ref=f2e1031]:
                        - generic [ref=f2e1032]: Discharge / Shed
                        - button [ref=f2e1043] [cursor=pointer]:
                          - img "search" [ref=f2e1044]
                    - button "Place of Origin" [ref=f2e1047]:
                      - generic [ref=f2e1048]:
                        - generic [ref=f2e1049]: Place of Origin
                        - button [ref=f2e1060] [cursor=pointer]:
                          - img "search" [ref=f2e1061]
                    - button "Total Gross Weight" [ref=f2e1064]:
                      - generic [ref=f2e1065]:
                        - generic [ref=f2e1066]: Total Gross Weight
                        - button [ref=f2e1077] [cursor=pointer]:
                          - img "search" [ref=f2e1078]
                    - button "Total Gross Weight Unit" [ref=f2e1081]:
                      - generic [ref=f2e1082]:
                        - generic [ref=f2e1083]: Total Gross Weight Unit
                        - button [ref=f2e1094] [cursor=pointer]:
                          - img "search" [ref=f2e1095]
                    - button "TCD" [ref=f2e1098]:
                      - generic [ref=f2e1099]:
                        - generic [ref=f2e1100]: TCD
                        - button [ref=f2e1111] [cursor=pointer]:
                          - img "filter" [ref=f2e1112]
                    - button "PORT" [ref=f2e1115]:
                      - generic [ref=f2e1116]:
                        - generic [ref=f2e1117]: PORT
                        - button [ref=f2e1128] [cursor=pointer]:
                          - img "filter" [ref=f2e1129]
                    - button "ผลการนำเข้า" [ref=f2e1132]
              - table [ref=f2e1134]:
                - rowgroup [ref=f2e1149]:
                  - row [aria-hidden] [ref=f2e1150]:
                    - cell [ref=f2e1151]
                    - cell [ref=f2e1152]
                    - cell [ref=f2e1153]
                    - cell [ref=f2e1154]
                    - cell [ref=f2e1155]
                    - cell [ref=f2e1156]
                    - cell [ref=f2e1157]
                    - cell [ref=f2e1158]
                    - cell [ref=f2e1159]
                    - cell [ref=f2e1160]
                    - cell [ref=f2e1161]
                    - cell [ref=f2e1162]
                    - cell [ref=f2e1163]
                  - row [ref=f2e1164]:
                    - cell "1" [ref=f2e1165]
                    - cell [ref=f2e1166]:
                      - strong [ref=f2e1167]: MIEU4768290
                    - cell "-" [ref=f2e1168]
                    - cell "45G1" [ref=f2e1169]
                    - cell "8 – FCL" [ref=f2e1170]
                    - cell "-" [ref=f2e1171]
                    - cell "THBKK / 0119" [ref=f2e1172]
                    - cell "HKHKG" [ref=f2e1173]
                    - cell "5,000.000" [ref=f2e1174]
                    - cell "KGM" [ref=f2e1175]
                    - cell [ref=f2e1176]:
                      - button "Accept" [ref=f2e1177]
                    - cell [ref=f2e1178]:
                      - button "Accept" [ref=f2e1179]
                    - cell "สมบูรณ์" [ref=f2e1180]
                  - row [ref=f2e1181]:
                    - cell "2" [ref=f2e1182]
                    - cell [ref=f2e1183]:
                      - strong [ref=f2e1184]: MIEU4768291
                    - cell "-" [ref=f2e1185]
                    - cell "45G1" [ref=f2e1186]
                    - cell "8 – FCL" [ref=f2e1187]
                    - cell "-" [ref=f2e1188]
                    - cell "THBKK / 0119" [ref=f2e1189]
                    - cell "HKHKG" [ref=f2e1190]
                    - cell "5,000.000" [ref=f2e1191]
                    - cell "KGM" [ref=f2e1192]
                    - cell [ref=f2e1193]:
                      - button "Accept" [ref=f2e1194]
                    - cell [ref=f2e1195]:
                      - button "Accept" [ref=f2e1196]
                    - cell "สมบูรณ์" [ref=f2e1197]
                  - row [ref=f2e1198]:
                    - cell "3" [ref=f2e1199]
                    - cell [ref=f2e1200]:
                      - strong [ref=f2e1201]: MIEU4768292
                    - cell "-" [ref=f2e1202]
                    - cell "45G1" [ref=f2e1203]
                    - cell "8 – FCL" [ref=f2e1204]
                    - cell "-" [ref=f2e1205]
                    - cell "THBKK / 0119" [ref=f2e1206]
                    - cell "HKHKG" [ref=f2e1207]
                    - cell "5,000.000" [ref=f2e1208]
                    - cell "KGM" [ref=f2e1209]
                    - cell [ref=f2e1210]:
                      - button "Accept" [ref=f2e1211]
                    - cell [ref=f2e1212]:
                      - button "Accept" [ref=f2e1213]
                    - cell "สมบูรณ์" [ref=f2e1214]
                  - row [ref=f2e1215]:
                    - cell "4" [ref=f2e1216]
                    - cell [ref=f2e1217]:
                      - strong [ref=f2e1218]: MIEU4768293
                    - cell "-" [ref=f2e1219]
                    - cell "22G1" [ref=f2e1220]
                    - cell "8 – FCL" [ref=f2e1221]
                    - cell "-" [ref=f2e1222]
                    - cell "THBKK / 0331" [ref=f2e1223]
                    - cell "HKHKG" [ref=f2e1224]
                    - cell "5,000.000" [ref=f2e1225]
                    - cell "KGM" [ref=f2e1226]
                    - cell [ref=f2e1227]:
                      - button "Accept" [ref=f2e1228]
                    - cell [ref=f2e1229]:
                      - button "Accept" [ref=f2e1230]
                    - cell "สมบูรณ์" [ref=f2e1231]
                  - row [ref=f2e1232]:
                    - cell "5" [ref=f2e1233]
                    - cell [ref=f2e1234]:
                      - strong [ref=f2e1235]: MIEU4768294
                    - cell "-" [ref=f2e1236]
                    - cell "22G1" [ref=f2e1237]
                    - cell "8 – FCL" [ref=f2e1238]
                    - cell "-" [ref=f2e1239]
                    - cell "THBKK / 0331" [ref=f2e1240]
                    - cell "HKHKG" [ref=f2e1241]
                    - cell "5,000.000" [ref=f2e1242]
                    - cell "KGM" [ref=f2e1243]
                    - cell [ref=f2e1244]:
                      - button "Accept" [ref=f2e1245]
                    - cell [ref=f2e1246]:
                      - button "Accept" [ref=f2e1247]
                    - cell "สมบูรณ์" [ref=f2e1248]
                  - row [ref=f2e1249]:
                    - cell "6" [ref=f2e1250]
                    - cell [ref=f2e1251]:
                      - strong [ref=f2e1252]: SUDU8828020
                    - cell "-" [ref=f2e1253]
                    - cell "22G1" [ref=f2e1254]
                    - cell "8 – FCL" [ref=f2e1255]
                    - cell "-" [ref=f2e1256]
                    - cell "THBKK / 0119" [ref=f2e1257]
                    - cell "HKHKG" [ref=f2e1258]
                    - cell "5,000.000" [ref=f2e1259]
                    - cell "KGM" [ref=f2e1260]
                    - cell [ref=f2e1261]:
                      - button "Accept" [ref=f2e1262]
                    - cell [ref=f2e1263]:
                      - button "Accept" [ref=f2e1264]
                    - cell "สมบูรณ์" [ref=f2e1265]
                  - row [ref=f2e1266]:
                    - cell "7" [ref=f2e1267]
                    - cell [ref=f2e1268]:
                      - strong [ref=f2e1269]: SUDU8828021
                    - cell "-" [ref=f2e1270]
                    - cell "22G1" [ref=f2e1271]
                    - cell "8 – FCL" [ref=f2e1272]
                    - cell "-" [ref=f2e1273]
                    - cell "THBKK / 0119" [ref=f2e1274]
                    - cell "HKHKG" [ref=f2e1275]
                    - cell "5,000.000" [ref=f2e1276]
                    - cell "KGM" [ref=f2e1277]
                    - cell [ref=f2e1278]:
                      - button "Accept" [ref=f2e1279]
                    - cell [ref=f2e1280]:
                      - button "Accept" [ref=f2e1281]
                    - cell "สมบูรณ์" [ref=f2e1282]
                  - row [ref=f2e1283]:
                    - cell "8" [ref=f2e1284]
                    - cell [ref=f2e1285]:
                      - strong [ref=f2e1286]: SUDU8828022
                    - cell "-" [ref=f2e1287]
                    - cell "22G1" [ref=f2e1288]
                    - cell "8 – FCL" [ref=f2e1289]
                    - cell "-" [ref=f2e1290]
                    - cell "THBKK / 0331" [ref=f2e1291]
                    - cell "HKHKG" [ref=f2e1292]
                    - cell "5,000.000" [ref=f2e1293]
                    - cell "KGM" [ref=f2e1294]
                    - cell [ref=f2e1295]:
                      - button "Accept" [ref=f2e1296]
                    - cell [ref=f2e1297]:
                      - button "Accept" [ref=f2e1298]
                    - cell "สมบูรณ์" [ref=f2e1299]
                  - row [ref=f2e1300]:
                    - cell "9" [ref=f2e1301]
                    - cell [ref=f2e1302]:
                      - strong [ref=f2e1303]: SUDU8828023
                    - cell "-" [ref=f2e1304]
                    - cell "22G1" [ref=f2e1305]
                    - cell "8 – FCL" [ref=f2e1306]
                    - cell "-" [ref=f2e1307]
                    - cell "THBKK / 0331" [ref=f2e1308]
                    - cell "HKHKG" [ref=f2e1309]
                    - cell "5,000.000" [ref=f2e1310]
                    - cell "KGM" [ref=f2e1311]
                    - cell [ref=f2e1312]:
                      - button "Accept" [ref=f2e1313]
                    - cell [ref=f2e1314]:
                      - button "Accept" [ref=f2e1315]
                    - cell "สมบูรณ์" [ref=f2e1316]
                  - row [ref=f2e1317]:
                    - cell "10" [ref=f2e1318]
                    - cell [ref=f2e1319]:
                      - strong [ref=f2e1320]: SUDU8828024
                    - cell "-" [ref=f2e1321]
                    - cell "22G1" [ref=f2e1322]
                    - cell "8 – FCL" [ref=f2e1323]
                    - cell "-" [ref=f2e1324]
                    - cell "THBKK / 0331" [ref=f2e1325]
                    - cell "HKHKG" [ref=f2e1326]
                    - cell "5,000.000" [ref=f2e1327]
                    - cell "KGM" [ref=f2e1328]
                    - cell [ref=f2e1329]:
                      - button "Accept" [ref=f2e1330]
                    - cell [ref=f2e1331]:
                      - button "Accept" [ref=f2e1332]
                    - cell "สมบูรณ์" [ref=f2e1333]
            - status [ref=f2e1336]
          - list [ref=f2e1339]:
            - listitem [ref=f2e1340]: Total 10 items
            - listitem "Previous Page" [ref=f2e1341]:
              - button [disabled] [ref=f2e1342]:
                - img "left" [ref=f2e1343]
            - listitem "1" [ref=f2e1346] [cursor=pointer]
            - listitem "Next Page" [ref=f2e1348]:
              - button [disabled] [ref=f2e1349]:
                - img "right" [ref=f2e1350]
            - listitem [ref=f2e1353]:
              - generic "Page Size" [ref=f2e1354] [cursor=pointer]:
                - generic [ref=f2e1356]:
                  - combobox "Page Size" [ref=f2e1358]
                  - generic "10 / page" [ref=f2e1359]
        - generic [ref=f2e1361]:
          - button "ยกเลิก" [ref=f2e1363] [cursor=pointer]
          - button "ส่ง Cancel" [ref=f2e1366] [cursor=pointer]
```

# Test source

```ts
  1   | import { test, expect, Page } from '@playwright/test';
  2   | import {
  3   |   settle, goStep, openClis, clickChip, rows, rowItem, blockWrites, openTimeline, chipCount, readyClis, clisRow, download,
  4   |   rowMenuItems, closeMenu,
  5   | } from './clis_helpers';
  6   | 
  7   | // Container List (CLIS) — Cancel (FR-CL-08), Timeline (FR-CL-09), XML from the list (FR-CL-10)
  8   | // Cancel is only ever opened on other testers' Accept documents with every write blocked; nothing is confirmed.
  9   | 
  10  | async function cancelDialogOnAccept(page: Page) {
  11  |   await openClis(page);
  12  |   const tried = await blockWrites(page);
  13  |   await clickChip(page, 'Accept');
  14  |   await rowItem(page, rows(page).first(), 'Edit');
  15  |   await goStep(page, 'รายการตู้สินค้า');
  16  |   await page.getByRole('button', { name: /ส่ง Cancel$/ }).first().click();
  17  |   await settle(page, 1500);
  18  |   const dlg = page.locator('.ant-modal-content:visible').filter({ hasText: 'สามารถ Cancel ได้' }).last();
  19  |   await expect(dlg, 'ต้องเปิดหน้าต่าง ส่ง Cancel').toBeVisible();
  20  |   return { dlg, tried };
  21  | }
  22  | 
  23  | /** Field for the cancel reason in the ส่ง Cancel window (or the confirmation after it). */
  24  | async function reasonField(page: Page, dlg: ReturnType<Page['locator']>) {
  25  |   const inDialog = dlg.locator('textarea, input[type=text]').filter({ hasNot: page.locator('[id^=rc_select]') });
  26  |   const labelled = page.getByLabel(/เหตุผล|Reason/i);
  27  |   return (await labelled.count()) ? labelled.first() : (await inDialog.count()) ? inDialog.first() : null;
  28  | }
  29  | 
  30  | /** Dates of a Timeline modal, in the order shown. */
  31  | function timelineDates(text: string) {
  32  |   return [...text.matchAll(/(\d{2})-(\d{2})-(\d{4}) (\d{2}):(\d{2})/g)].map(m => new Date(+m[3], +m[2] - 1, +m[1], +m[4], +m[5]).getTime());
  33  | }
  34  | 
  35  | test.describe('Container List — ยกเลิก, Timeline และ XML', () => {
  36  |   test.beforeEach(() => test.setTimeout(180_000));
  37  | 
  38  |   // @tc_id 69E-CLIS-042 @req_code FR-CL-08
  39  |   test('69E-CLIS-042: ทดสอบการยกเลิกข้อมูลแบบรายตู้ (Item Cancel)', async ({ page }) => {
  40  |     const { dlg } = await cancelDialogOnAccept(page);
> 41  |     await dlg.getByText('Cancel By Container', { exact: true }).first().click();
      |                                                                         ^ Error: locator.click: Test timeout of 180000ms exceeded.
  42  |     await settle(page, 600);
  43  |     await dlg.locator('.ant-table-tbody .ant-checkbox-input').first().check({ force: true });
  44  |     await expect(dlg, 'เลือกตู้แล้วต้องนับ "เลือกแล้ว 1"').toContainText(/Cancel By Container เลือกแล้ว 1 \/ \d+/);
  45  |     const t = (await dlg.innerText()).replace(/\s+/g, ' ');
  46  |     test.info().annotations.push({ type: 'evidence', description: (t.match(/Cancel By Container เลือกแล้ว \d+ \/ \d+/) || [''])[0] });
  47  |     test.skip(true, 'BLOCKED: เลือกยกเลิกรายตู้ได้ (ผ่าน) แต่ส่งจริงไม่ได้ — เอกสาร Accept เป็นของผู้ทดสอบคนอื่น และเอกสารของเราส่ง Ezybus ไม่ได้คำตอบ');
  48  |   });
  49  | 
  50  |   // @tc_id 69E-CLIS-043 @req_code FR-CL-08
  51  |   test('69E-CLIS-043: ทดสอบการตรวจสอบความถูกต้องเมื่อไม่ระบุเหตุผลการยกเลิก', async ({ page }) => {
  52  |     const { dlg } = await cancelDialogOnAccept(page);
  53  |     await dlg.getByText('Cancel All', { exact: true }).first().click();
  54  |     const field = await reasonField(page, dlg);
  55  |     let next = '';
  56  |     if (!field) {
  57  |       await dlg.getByRole('button', { name: /ส่ง Cancel$/ }).last().click();
  58  |       const ask = page.locator('.alert-overlay:visible, .ant-modal-content:visible').filter({ hasText: 'ใช่หรือไม่' }).last();
  59  |       await expect(ask).toBeVisible();
  60  |       next = (await ask.innerText()).replace(/\s+/g, ' ');
  61  |       await ask.getByRole('button', { name: 'Cancel', exact: true }).click();        // answer "no"
  62  |     }
  63  |     test.info().annotations.push({ type: 'evidence', description: field ? 'มีช่องเหตุผล' : `หน้าต่าง ส่ง Cancel ไม่มีช่องเหตุผล — กด ส่ง Cancel แล้วถามยืนยันทันที: "${next}"` });
  64  |     expect(field, "ต้องมีช่องเหตุผลการยกเลิก และแจ้ง 'กรุณาระบุเหตุผลการยกเลิก' เมื่อว่าง").not.toBeNull();
  65  |   });
  66  | 
  67  |   // @tc_id 69E-CLIS-044 @req_code FR-CL-08
  68  |   test('69E-CLIS-044: ตรวจสอบการยกเลิกรายการที่สถานะปัจจุบันไม่อนุญาตให้ยกเลิก (เช่น สถานะ Cancelled แล้ว)', async ({ page }) => {
  69  |     await openClis(page);
  70  |     const n = await chipCount(page, 'Cancel');
  71  |     test.skip(n === 0, 'BLOCKED: ไม่มีเอกสารสถานะ Cancel ในระบบทดสอบ (Cancel: 0) และยกเลิกเอกสาร Accept ของผู้อื่นไม่ได้');
  72  |     await clickChip(page, 'Cancel');
  73  |     const items = await rowMenuItems(page, rows(page).first());
  74  |     await closeMenu(page);
  75  |     expect(items.join(','), 'เอกสาร Cancel ต้องไม่มีคำสั่งยกเลิกหรือส่งข้อมูล').not.toMatch(/Cancel|ยกเลิก|ส่งข้อมูล/);
  76  |   });
  77  | 
  78  |   // @tc_id 69E-CLIS-045 @req_code FR-CL-08
  79  |   test('69E-CLIS-045: ตรวจสอบการยกเลิกโดยระบุเหตุผลที่มีอักขระพิเศษหรือเกินจำนวนตัวอักษรที่กำหนด', async ({ page }) => {
  80  |     const { dlg } = await cancelDialogOnAccept(page);
  81  |     await dlg.getByText('Cancel All', { exact: true }).first().click();
  82  |     const field = await reasonField(page, dlg);
  83  |     test.info().annotations.push({ type: 'evidence', description: field ? 'มีช่องเหตุผล' : 'หน้าต่าง ส่ง Cancel ไม่มีช่องให้ระบุเหตุผล จึงตรวจอักขระพิเศษ/ความยาวไม่ได้' });
  84  |     expect(field, 'ต้องมีช่องเหตุผลการยกเลิกที่ตรวจอักขระพิเศษและความยาว').not.toBeNull();
  85  |     await field!.fill('@#$%^&*()_' + 'A'.repeat(260));
  86  |     expect((await field!.inputValue()).length, 'เหตุผลต้องไม่เกิน 255 ตัว').toBeLessThanOrEqual(255);
  87  |   });
  88  | 
  89  |   // @tc_id 69E-CLIS-046 @req_code FR-CL-09
  90  |   test('69E-CLIS-046: ทดสอบการแสดงผล Modal Timeline สำหรับสถานะต่างๆ', async ({ page }) => {
  91  |     const seen: string[] = [];
  92  |     for (const chip of ['Accept', 'Partial Accept', 'Error', 'Draft']) {
  93  |       await openClis(page);
  94  |       if (!(await clickChip(page, chip))) continue;
  95  |       const m = await openTimeline(page, rows(page).first());
  96  |       const t = (await m.innerText()).replace(/\s+/g, ' ');
  97  |       const d = timelineDates(t);
  98  |       expect(d.length, `Timeline ของ ${chip} ต้องมีรายการ`).toBeGreaterThan(0);
  99  |       expect(d, `Timeline ของ ${chip} ต้องเรียงล่าสุดไว้บนสุด`).toEqual([...d].sort((a, b) => b - a));
  100 |       const first = (t.match(/Timeline สถานะ TCD (\S+(?: Accept)?)/) || ['', ''])[1];
  101 |       expect(first, `สถานะบนสุดต้องเป็น ${chip}`).toBe(chip);
  102 |       seen.push(`${chip}: ${t.replace(/^.*Timeline สถานะ TCD /, '').slice(0, 120)}`);
  103 |       await page.keyboard.press('Escape');
  104 |     }
  105 |     test.info().annotations.push({ type: 'evidence', description: seen.join(' · ') });
  106 |     expect(seen.length).toBeGreaterThanOrEqual(3);
  107 |   });
  108 | 
  109 |   // @tc_id 69E-CLIS-047 @req_code FR-CL-09
  110 |   test('69E-CLIS-047: ทดสอบการแสดงผล Modal Timeline จากหน้า MGT', async ({ page }) => {
  111 |     await openClis(page);
  112 |     await clickChip(page, 'Accept');
  113 |     await rowItem(page, rows(page).first(), 'Edit');
  114 |     const panel = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
  115 |     const part = (panel.match(/สถานะปัจจุบัน:.*?ตรวจสอบความถูกต้อง CLIS/) || [''])[0];
  116 |     test.info().annotations.push({ type: 'evidence', description: part });
  117 |     expect(part, 'หน้า MGT ต้องแสดง Timeline สถานะ').toMatch(/สถานะปัจจุบัน: Accept/);
  118 |     const d = timelineDates(part);
  119 |     expect(d.length).toBeGreaterThanOrEqual(2);
  120 |     expect(d, 'Timeline ในหน้า MGT ต้องเรียงล่าสุดไว้บนสุด').toEqual([...d].sort((a, b) => b - a));
  121 |   });
  122 | 
  123 |   // @tc_id 69E-CLIS-048 @req_code FR-CL-09
  124 |   test('69E-CLIS-048: ทดสอบ Negative Case ของ Modal Timeline (ข้อมูลผิดรูปแบบ/เกินขอบเขต)', async ({ page }) => {
  125 |     await openClis(page);
  126 |     await clickChip(page, 'Accept');
  127 |     const m = await openTimeline(page, rows(page).first());
  128 |     const inputs = await m.locator('input:visible, textarea:visible').count();
  129 |     test.info().annotations.push({ type: 'evidence', description: `Modal Timeline มีช่องกรอก ${inputs} ช่อง (แสดงผลอย่างเดียว) จึงกรอก '!!!@@@###' ไม่ได้` });
  130 |     if (inputs) {
  131 |       await m.locator('input:visible, textarea:visible').first().fill('!!!@@@###');
  132 |       await page.keyboard.press('Enter');
  133 |       await settle(page, 800);
  134 |       await expect(m, "ต้องแจ้ง 'Invalid format' หรือ 'Data not found'").toContainText(/Invalid|not found|ไม่พบ|ไม่ถูกต้อง/i);
  135 |     }
  136 |   });
  137 | 
  138 |   // @tc_id 69E-CLIS-051 @req_code FR-CL-10
  139 |   test('69E-CLIS-051: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้าตารางข้อมูล', async ({ page }) => {
  140 |     const { ref } = await readyClis(page, 1);
  141 |     await openClis(page);
```