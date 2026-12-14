import { test, expect, Page } from '@playwright/test';
import { td } from './spectra_auth';
import {
  openVsed, rows, settle, search, colTexts, colIndex, filterColumn, filterEtaRange, ceDate, parseDmy, headerCell, totalItems,
  createVsedDraft, pickDate, saveVsed,
} from './vsed_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Vessel Schedule list — search, filters and sorting (FR-VS-02), ETA/ATA colours (FR-VS-03)

const day = (s: string) => { const d = parseDmy(s); if (!d) throw new Error(`อ่านวันที่ไม่ได้: ${s}`); d.setHours(0, 0, 0, 0); return d.getTime(); };

async function sortBy(page: Page, col: string, want: 'ascending' | 'descending') {
  const th = headerCell(page, col);
  for (let i = 0; i < 3 && (await th.getAttribute('aria-sort')) !== want; i++) {
    await th.locator('.ant-table-column-sorters').first().click();
    await settle(page, 1500);
  }
  await expect(th).toHaveAttribute('aria-sort', want);
}

/** Vessel names only (the cell shows the name on its first line, then "callsign · transport"). */
const names = async (page: Page) => {
  const i = await colIndex(page, 'Vessel Name/Callsign');
  return rows(page).evaluateAll((trs, i) => trs.map(tr => {
    const td = tr.querySelectorAll(':scope > td')[i as number];
    return ((td?.querySelector('div > div') || td)?.textContent || '').replace(/\s+/g, ' ').trim();
  }), i);
};

test.describe('Vessel Schedule — ค้นหา กรอง เรียงลำดับ', () => {
  // @tc_id 69E-VSED-009 @req_code FR-VS-02
  test('69E-VSED-009: ตรวจสอบการค้นหาขั้นสูงด้วยช่วงวันที่ ETA', async ({ page }) => {
    const [from, to] = [ceDate(td('69E-VSED-009', 'Start Date')), ceDate(td('69E-VSED-009', 'End Date'))];
    await openVsed(page);
    const dd = await filterEtaRange(page, from, to);
    await dd.getByRole('button', { name: 'Search' }).click();
    await settle(page, 2000);
    const etas = await colTexts(page, 'ETA/ATA');
    expect(etas.length, `ต้องมีเรือที่ ETA อยู่ระหว่าง ${from} - ${to}`).toBeGreaterThan(0);
    for (const e of etas) {
      expect(day(e), `ETA/ATA "${e}" ต้องอยู่ในช่วง ${from} - ${to}`).toBeGreaterThanOrEqual(day(from));
      expect(day(e), `ETA/ATA "${e}" ต้องอยู่ในช่วง ${from} - ${to}`).toBeLessThanOrEqual(day(to));
    }
  });

  // @tc_id 69E-VSED-010 @req_code FR-VS-02
  test('69E-VSED-010: ตรวจสอบการเรียงลำดับข้อมูลตามคอลัมน์', async ({ page }) => {
    await openVsed(page);
    await sortBy(page, 'Vessel Name/Callsign', 'ascending');
    const n = await names(page);
    expect(n, 'ชื่อเรือต้องเรียง A-Z').toEqual([...n].sort((a, b) => a.localeCompare(b, 'en', { sensitivity: 'base' })));
  });

  // @tc_id 69E-VSED-011 @req_code FR-VS-02
  test('69E-VSED-011: ตรวจสอบการค้นหาด้วยช่วงวันที่ผิดพลาด', async ({ page }) => {
    const [from, to] = [ceDate(td('69E-VSED-011', 'Start Date')), ceDate(td('69E-VSED-011', 'End Date'))];
    await openVsed(page);
    const dd = await filterEtaRange(page, from, to);
    // the range picker must not accept an end date before the start date
    const start = await dd.getByPlaceholder('Start date').inputValue();
    const end = await dd.getByPlaceholder('End date').inputValue();
    const swapped = start && end && day(start.replace(/-/g, '/')) > day(end.replace(/-/g, '/'));
    const warned = await page.locator('.ant-message, .ant-notification, .ant-form-item-explain-error').filter({ hasText: /Invalid date range|วันที่เริ่มต้น|ช่วงวันที่/i }).count();
    expect(!swapped || warned > 0, `ระบบรับช่วงวันที่กลับด้าน (${start} ถึง ${end}) โดยไม่แจ้งเตือน`).toBe(true);
  });

  // @tc_id 69E-VSED-012 @req_code FR-VS-02
  test('69E-VSED-012: ตรวจสอบการค้นหารวมครอบคลุมชื่อเรือ, Voyage, Port, Reference', async ({ page }) => {
    const text = td('69E-VSED-012', 'Search');
    await openVsed(page);
    await search(page, text);
    expect(await rows(page).count(), `ต้องพบเรือ "${text}"`).toBeGreaterThan(0);
    for (const t of await rows(page).allInnerTexts()) expect(t.toUpperCase()).toContain(text.toUpperCase());
    // a voyage number is found by the same box
    const voyage = (await colTexts(page, 'Voyage No.'))[0];
    await search(page, voyage);
    for (const t of await colTexts(page, 'Voyage No.')) expect(t).toContain(voyage);
  });

  // @tc_id 69E-VSED-013 @req_code FR-VS-02
  test('69E-VSED-013: ตรวจสอบการกรองข้อมูลตามเงื่อนไข Message Function, TCD, MD, Port และสถานะสินค้า', async ({ page }) => {
    await openVsed(page);
    await filterColumn(page, 'Message Function', ['9 - Original']);
    await filterColumn(page, 'Cargo', ['มีสินค้า']);
    const mf = await colTexts(page, 'Message Function');
    expect(mf.length, 'ต้องมีเรือ Original ที่มีสินค้า').toBeGreaterThan(0);
    for (const t of mf) expect(t).toContain('9 - Original');
    for (const t of await colTexts(page, 'Cargo')) expect(t, 'ทุกแถวต้องมีสินค้า (✓)').toContain('✓');
  });

  // @tc_id 69E-VSED-014 @req_code FR-VS-02
  test('69E-VSED-014: ตรวจสอบการเรียงลำดับข้อมูลตามคอลัมน์ต่างๆ', async ({ page }) => {
    await openVsed(page);
    await sortBy(page, 'Vessel Name/Callsign', 'ascending');
    const n = await names(page);
    expect(n).toEqual([...n].sort((a, b) => a.localeCompare(b, 'en', { sensitivity: 'base' })));
    await sortBy(page, 'ETA/ATA', 'descending');
    const t = (await colTexts(page, 'ETA/ATA')).map(s => parseDmy(s)?.getTime() ?? 0);
    expect(t, 'ETA/ATA ต้องเรียงจากล่าสุดไปเก่าสุด').toEqual([...t].sort((a, b) => b - a));
  });

  // @tc_id 69E-VSED-015 @req_code FR-VS-03
  test('69E-VSED-015: ตรวจสอบการแสดงสี ETA/ATA ตามสถานะ', async ({ page }) => {
    await openVsed(page);
    const tags = await rows(page).evaluateAll(trs => trs.map(tr => {
      const cell = tr.querySelectorAll(':scope > td')[4];
      const tag = cell?.querySelector('span') as HTMLElement | null;
      return { kind: (tag?.textContent || '').trim().slice(0, 3), color: tag ? getComputedStyle(tag).color : '', row: (tr.textContent || '').replace(/\s+/g, ' ') };
    }));
    const ata = tags.filter(t => t.kind === 'ATA'), eta = tags.filter(t => t.kind === 'ETA');
    expect(ata.length, 'ต้องมีเรือสถานะ Original Accept (ATA) ในหน้าแรก').toBeGreaterThan(0);
    expect(eta.length).toBeGreaterThan(0);
    for (const t of ata) {
      expect(t.row, 'ATA แสดงเฉพาะ Original Accept').toMatch(/9 - Original/);
      const [r, g, b] = (t.color.match(/\d+/g) || []).map(Number);
      expect(g > r && g > b, `ATA ต้องเป็นสีเขียว (ได้ ${t.color})`).toBe(true);
    }
    for (const t of eta) expect(t.color, 'ETA ต้องเป็นสีน้ำเงิน').toBe('rgb(37, 99, 235)');
  });

  // @tc_id 69E-VSED-017 @req_code FR-VS-03
  test('69E-VSED-017: ตรวจสอบการแจ้งเตือนเมื่อกรอกรูปแบบวันที่ผิด', async ({ page }) => {
    const bad = td('69E-VSED-017', 'ETA');
    const { url } = await createVsedDraft(page);
    const eta = page.locator('#date_vsed_inbound_expected_arrival_date');
    const before = await eta.inputValue();
    await eta.click();
    await eta.fill(bad);
    await page.keyboard.press('Tab');
    await saveVsed(page);
    // an impossible date is never kept: the field goes back to the old date or empty + a warning
    const after = await eta.inputValue();
    const warned = await page.locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-form-item-explain-error').filter({ hasText: /Invalid date|วันที่|Expected to Arrival Date/i }).count();
    expect(after === before || warned > 0, `รับวันที่ผิดรูปแบบ "${bad}" (ช่องแสดง "${after}") โดยไม่แจ้งเตือน`).toBe(true);
    expect(after).not.toContain(bad);
    expect(page.url()).toBe(url);
  });
});
