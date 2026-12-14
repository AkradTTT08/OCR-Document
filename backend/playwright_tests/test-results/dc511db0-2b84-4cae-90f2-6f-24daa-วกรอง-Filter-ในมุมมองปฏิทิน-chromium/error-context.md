# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_036_043.spec.ts >> Vessel Schedule — ปุ่มจัดการ ปฏิทิน และการเพิ่มข้อมูลเรือ >> 69E-VSED-041: ตรวจสอบการทำงานของตัวกรอง (Filter) ในมุมมองปฏิทิน
- Location: dc511db0-2b84-4cae-90f2-6f3ffebc9403\vessel_schedule_036_043.spec.ts:138:3

# Error details

```
Error: ตัวกรอง Port of Discharge ไม่มี "THLCH" — มีตัวเลือก 200 รายการ และไม่มีท่าเรือไทยเลย, พิมพ์รหัสค้นหาไม่ได้

expect(locator).toBeVisible() failed

Locator: locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden)').last().locator('.ant-select-item-option[title^="THLCH "], .ant-select-item-option[title="THLCH"]').first()
Expected: visible
Timeout: 5000ms
Error: element(s) not found

Call log:
  - ตัวกรอง Port of Discharge ไม่มี "THLCH" — มีตัวเลือก 200 รายการ และไม่มีท่าเรือไทยเลย, พิมพ์รหัสค้นหาไม่ได้ locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden)').last().locator('.ant-select-item-option[title^="THLCH "], .ant-select-item-option[title="THLCH"]').first() with timeout 5000ms
  - waiting for locator('.ant-select-dropdown:not(.ant-select-dropdown-hidden)').last().locator('.ant-select-item-option[title^="THLCH "], .ant-select-item-option[title="THLCH"]').first()

```

```yaml
- alert
- complementary:
  - img "logo"
  - text: EzySuite
  - button "menu-fold":
    - img "menu-fold"
  - text: MENU
  - menu:
    - menuitem "home Home":
      - img "home"
      - text: Home
    - menuitem "System Control System Control":
      - img "System Control"
      - text: System Control
    - menuitem "CIS CIS":
      - img "CIS"
      - text: CIS
    - menuitem "Master Reference File Master Reference File":
      - img "Master Reference File"
      - text: Master Reference File
    - menuitem "Declaration Declaration":
      - img "Declaration"
      - text: Declaration
    - menuitem "Smart Tools Smart Tools":
      - img "Smart Tools"
      - text: Smart Tools
    - menuitem "Open API Open API":
      - img "Open API"
      - text: Open API
    - menuitem "Manifest Manifest" [expanded]:
      - img "Manifest"
      - text: Manifest
    - menu:
      - menuitem "• Air Manifest"
      - menuitem "• Sea Manifest" [expanded]
      - menu:
        - menuitem "o Inbound (VSED)" [expanded]
        - menu:
          - menuitem "▪ Vessel Schedule (Inbound)"
          - menuitem "▪ Ship Agent Operator (Inbound)"
          - menuitem "▪ Container List (Inbound)"
          - menuitem "▪ Master Sea Cargo Manifest (Inbound)"
        - menuitem "o Outbound (VSED)"
        - menuitem "o Sending Port"
      - menuitem "• Car Manifest"
  - text: Copyright © 2025 EzySuite by TIFFA EDI Services Co., Ltd. All rights reserved. Version (Click)
- banner:
  - combobox
  - text: HECE - Customs Broker - AT
  - strong: Akrad TF
  - img "logo"
- main:
  - navigation:
    - list:
      - listitem: Manifest
      - listitem: Sea Manifest
      - listitem: Inbound (VSED)
      - listitem: Vessel Schedule (Inbound)
  - heading "Vessel Schedule (Inbound)" [level=1]
  - button "plus Add Vessel Schedule":
    - img "plus"
    - text: Add Vessel Schedule
  - img "search"
  - textbox "ค้นหาด้วย Vessel Name / Callsign / Voyage No."
  - button "Search"
  - button "Clear"
  - button "field-time ต้องปิดลำเรือ (≤ 12 ชม.)":
    - img "field-time"
    - text: ต้องปิดลำเรือ (≤ 12 ชม.)
  - button "table ตาราง":
    - img "table"
    - text: ตาราง
  - button "calendar ปฏิทิน":
    - img "calendar"
    - text: ปฏิทิน
  - button "เดือนก่อนหน้า":
    - img "left"
  - strong: ธันวาคม 2569
  - button "เดือนถัดไป":
    - img "right"
  - button "วันนี้"
  - text: เรือในเดือนนี้ 102 ลำ
  - combobox "Port of Discharge" [expanded]:
    - listbox:
      - option "AUPBT - Port Botany": 0045da10-0e28-44c0-9b0f-aa4e3b060591
      - option "FRJOS - JONS": 004621b9-86a8-4161-9490-55f29d5b91ad
      - option "USEBO - NEBO, MCDOWELL": 0046b607-1bbb-486b-891e-c9f1960dd3d9
  - text: Port of Discharge
  - combobox "Message Function"
  - text: Message Function
  - combobox "TCD Status"
  - text: TCD Status
  - button "ล้างค่า"
  - text: อา จ อ พ พฤ ศ ส 29 30 1 3 ลำ
  - button "OOCL AMERICA · Voyage OA013M, 01:00": OOCL AMERICA · Voyage OA013M 01:00
  - button "ZR ZHEJIANG · Voyage S001, 01:00": ZR ZHEJIANG · Voyage S001 01:00
  - button "RTCSHIP · Voyage 11231231242142141, 04:00": RTCSHIP · Voyage 11231231242142141 04:00
  - text: 2 3 ลำ
  - button "OOCL AMERICA · Voyage OA013M, 01:00": OOCL AMERICA · Voyage OA013M 01:00
  - button "RTCSHIP · Voyage 11231231242142141, 03:00": RTCSHIP · Voyage 11231231242142141 03:00
  - button "CELSIUS ESSEN · Voyage 017N, 05:00": CELSIUS ESSEN · Voyage 017N 05:00
  - text: 3 3 ลำ
  - button "OOCL AMERICA · Voyage OA014M, 01:00": OOCL AMERICA · Voyage OA014M 01:00
  - button "RTCSHIP · Voyage 11231231242142141, 05:00": RTCSHIP · Voyage 11231231242142141 05:00
  - button "KUO FU · Voyage N191, 22:00": KUO FU · Voyage N191 22:00
  - text: 4 5 ลำ
  - button "KUO FU · Voyage N191, 02:00": KUO FU · Voyage N191 02:00
  - button "RTCSHIP · Voyage 11231231242142141, 04:00": RTCSHIP · Voyage 11231231242142141 04:00
  - button "RTCSHIP · Voyage 102N, 05:00": RTCSHIP · Voyage 102N 05:00
  - button "+ อีก 2 ลำ"
  - text: 5 1 ลำ
  - button "RTCSHIP · Voyage 11231231242142141, 03:00": RTCSHIP · Voyage 11231231242142141 03:00
  - text: 6 1 ลำ
  - button "RTCSHIP · Voyage 11231231242142141, 01:00": RTCSHIP · Voyage 11231231242142141 01:00
  - text: 7 3 ลำ
  - button "OOCL AMERICA · Voyage OA014M, 01:00": OOCL AMERICA · Voyage OA014M 01:00
  - button "KUO JANE · Voyage KJ003M, 01:30": KUO JANE · Voyage KJ003M 01:30
  - button "KUO MING · Voyage KM003M, 01:30": KUO MING · Voyage KM003M 01:30
  - text: 8 2 ลำ
  - button "KUO JANE · Voyage KC002M, 01:00": KUO JANE · Voyage KC002M 01:00
  - button "KUO MING · Voyage KM002M, 01:00": KUO MING · Voyage KM002M 01:00
  - text: 9 1 ลำ
  - button "KUO JANE · Voyage KJ004M, 02:00": KUO JANE · Voyage KJ004M 02:00
  - text: 10 2 ลำ
  - button "KUO JANE · Voyage KJ005M, 02:00": KUO JANE · Voyage KJ005M 02:00
  - button "KUO MING · Voyage KM003M, 03:00": KUO MING · Voyage KM003M 03:00
  - text: 11 12 13 3 ลำ
  - button "KUO JANE · Voyage KJ005M, 01:00": KUO JANE · Voyage KJ005M 01:00
  - button "KUO MING · Voyage KM005M, 02:00": KUO MING · Voyage KM005M 02:00
  - button "KUO HUNG · Voyage S001, 17:00": KUO HUNG · Voyage S001 17:00
  - text: 14 2 ลำ
  - button "OOCL AMERICA · Voyage OA014M, 01:00": OOCL AMERICA · Voyage OA014M 01:00
  - button "KUO MING · Voyage KM005M, 04:00": KUO MING · Voyage KM005M 04:00
  - text: 15 · วันนี้ 2 ลำ
  - button "KUO JANE · Voyage KJ005M, 01:00": KUO JANE · Voyage KJ005M 01:00
  - button "KUO MING · Voyage KM005M, 02:00": KUO MING · Voyage KM005M 02:00
  - text: 16 1 ลำ
  - button "KUO MING · Voyage KM005M, 02:00": KUO MING · Voyage KM005M 02:00
  - text: 17 2 ลำ
  - button "KUO MING · Voyage KM005M, 17:00": KUO MING · Voyage KM005M 17:00
  - button "KUO JANE · Voyage KJ005M, 17:00": KUO JANE · Voyage KJ005M 17:00
  - text: 18 2 ลำ
  - button "KUO MING · Voyage KM005M, 17:00": KUO MING · Voyage KM005M 17:00
  - button "KUO JANE · Voyage KJ005M, 17:00": KUO JANE · Voyage KJ005M 17:00
  - text: 19 44 ลำ
  - button "SPECTRA QA VESSEL · Voyage SQA001N, 10:00": SPECTRA QA VESSEL · Voyage SQA001N 10:00
  - button "SPECTRA QA Q1A02 · Voyage QQ1A02N, 10:00": SPECTRA QA Q1A02 · Voyage QQ1A02N 10:00
  - button "SPECTRA QA Q1A15 · Voyage QQ1A15N, 10:00": SPECTRA QA Q1A15 · Voyage QQ1A15N 10:00
  - button "+ อีก 41 ลำ"
  - text: 20 21 ลำ
  - button "RTCSHIP · Voyage KJ006M, 01:00": RTCSHIP · Voyage KJ006M 01:00
  - button "TIFFA_TEST_01 · Voyage TIFFA_TEST_01, 10:00": TIFFA_TEST_01 · Voyage TIFFA_TEST_01 10:00
  - button "SPECTRA QA Q1PIY · Voyage QQ1PIYN, 10:00": SPECTRA QA Q1PIY · Voyage QQ1PIYN 10:00
  - button "+ อีก 18 ลำ"
  - text: 21 1 ลำ
  - button "SPECTRA QA Q1PKG · Voyage EQ1PKGN, 10:00": SPECTRA QA Q1PKG · Voyage EQ1PKGN 10:00
  - text: 22 23 24 25 26 27 28 29 30 31 1 2 3 4 5 6 7 8 9 Draft Pre Arrival + Accept Original + Accept Send Error คลิกที่ชื่อเรือเพื่อเปิดเอกสาร VSED
- text: ITBZG - BARZAGO USNEC - Neche ITFSL - FIESOLE PGSXH - Sehulea FRCBB - Charbonnieres-les-Bains CNJAS - JIASHAN CASAK - Saskatoon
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
> 61  |     (thai.length ? ` (ท่าเรือไทย: ${thai.join(', ')})` : ' และไม่มีท่าเรือไทยเลย') + (typed ? '' : ', พิมพ์รหัสค้นหาไม่ได้')).toBeVisible({ timeout: 5000 });
      |                                                                                                                               ^ Error: ตัวกรอง Port of Discharge ไม่มี "THLCH" — มีตัวเลือก 200 รายการ และไม่มีท่าเรือไทยเลย, พิมพ์รหัสค้นหาไม่ได้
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
```