import { test, expect, Page, Download } from '@playwright/test';
import { login, td } from './spectra_auth';
import {
  openList, rowAction, rowDownload, readDownload, goStep, createDraft, importFile, saveMgt, findRow, btn,
  alertBox, settle, blNos, readyDraft, sendData, sendByRef,
} from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

const RCN_IN = '23691203100000015';
const file = (name: string) => `${__dirname}/test-files/${name}`;
const NS = 'http://ebxml.customs.go.th/XMLSchema/CustomsMasterSeaCargoManifest_9_00';

/** Parse the XML in the browser: root name, namespace, and the text of some tags. */
async function parseXml(page: Page, xml: string) {
  return page.evaluate(src => {
    const doc = new DOMParser().parseFromString(src, 'application/xml');
    const err = doc.getElementsByTagName('parsererror')[0]?.textContent || '';
    const r = doc.documentElement;
    const text = (tag: string) => [...doc.getElementsByTagName(tag)].map(e => (e.textContent || '').trim());
    return {
      err, root: r.localName, ns: r.namespaceURI,
      ref: text('ReferenceNumber')[0], rcn: text('ReceivedControlNumber')[0], callsign: text('Callsign')[0],
      voyage: text('VoyageNumber')[0], berth: text('BerthDate')[0],
      bl: text('MasterBL'), weights: text('Weight'), shipments: doc.getElementsByTagName('GoodsShipment').length,
    };
  }, xml);
}

async function xmlOfTopButton(page: Page): Promise<Download> {
  const dl = page.waitForEvent('download', { timeout: 30000 });
  await btn(page, 'XML').first().click();
  return dl;
}

test.describe('Master Sea Cargo Manifest', () => {
  // @tc_id 69E-MMAN-049 @req_code FR-MM-10
  test('69E-MMAN-049: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้าตาราง Master Sea Cargo Manifest', async ({ page }) => {
    const ref = td('69E-MMAN-049', 'Ref No');
    await openList(page, 'inbound');
    const dl = await rowDownload(page, await findRow(page, ref, td('69E-MMAN-049', 'Voyage')), 'XML (MMAN)');
    expect(dl.suggestedFilename()).toBe(`xml_mman_${ref}.xml`);
    const x = await parseXml(page, (await readDownload(dl)).toString('utf-8'));
    expect(x.err).toBe('');
    expect(x.root).toBe('CustomsMasterSeaCargoManifest');
    expect(x.ns).toBe(NS);
    expect(x.ref).toBe(ref);
  });

  // @tc_id 69E-MMAN-050 @req_code FR-MM-10
  test('69E-MMAN-050: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้า MGT ของ Master Sea Cargo Manifest', async ({ page }) => {
    await login(page);
    const { ref } = await createDraft(page, RCN_IN);
    await goStep(page, 'รายการ B/L');
    await importFile(page, file('TIFFA-MMAN-Import-Template.xlsx'));
    await saveMgt(page);
    const saved = (await blNos(page)).sort();
    expect(saved.length, 'ต้องมี B/L ที่นำเข้าแล้วบันทึก').toBe(2);
    const dl = await xmlOfTopButton(page);
    expect(dl.suggestedFilename()).toBe(`xml_mman_${ref}.xml`);
    const x = await parseXml(page, (await readDownload(dl)).toString('utf-8'));
    expect(x.err).toBe('');
    expect(x.root).toBe('CustomsMasterSeaCargoManifest');
    expect(x.ref).toBe(ref);
    expect(x.rcn).toBe(RCN_IN);
    expect(x.bl.sort()).toEqual(saved);
  });

  // @tc_id 69E-MMAN-051 @req_code FR-MM-10
  test('69E-MMAN-051: ทดสอบความถูกต้องของโครงสร้างไฟล์ XML ตามมาตรฐาน FF', async ({ page }) => {
    const ref = td('69E-MMAN-051', 'Ref No');
    await openList(page, 'inbound');
    const row = await findRow(page, ref, td('69E-MMAN-051', 'Voyage'));
    const x = await parseXml(page, (await readDownload(await rowDownload(page, row, 'XML (MMAN)'))).toString('utf-8'));
    expect(x.err, 'XML ต้อง well-formed').toBe('');
    expect(x.root).toBe('CustomsMasterSeaCargoManifest');
    expect(x.ns).toBe(NS);
    expect(x.rcn).toMatch(/^\d{17}$/);
    expect(x.berth).toMatch(/^\d{8}$/);                         // CCYYMMDD
    expect(x.shipments).toBeGreaterThan(0);
    for (const w of x.weights) expect(w).toMatch(/^\d+(\.\d+)?$/);
    // the header values must be the ones shown on the record
    await rowAction(page, row, 'View');
    await expect(page.locator('#mscm-inbound-voyage-number')).toHaveValue(x.voyage);
    await expect(page.locator('#mscm-inbound-callsign'), 'XML <Callsign> ต้องตรงกับ Callsign ของเรือ').toHaveValue(x.callsign);
  });

  // @tc_id 69E-MMAN-052 @req_code FR-MM-10
  test('69E-MMAN-052: ทดสอบการดาวน์โหลดไฟล์ XML ในกรณีที่ไม่มีข้อมูล', async ({ page }) => {
    await login(page);
    await createDraft(page, RCN_IN);                           // a draft with no B/L at all
    let downloaded = false;
    page.on('download', () => { downloaded = true; });
    await btn(page, 'XML').first().click();
    await expect(page.locator('.ant-message, .ant-notification, .alert-overlay:visible')
      .filter({ hasText: /ไม่พบข้อมูล|ไม่มีข้อมูล|B\/L/ }).first()).toBeVisible({ timeout: 10000 });
    await settle(page, 2000);
    expect(downloaded, 'ต้องไม่สร้างไฟล์ XML เมื่อไม่มีข้อมูล').toBe(false);
  });

  // @tc_id 69E-MMAN-053 @req_code FR-MM-10
  test('69E-MMAN-053: ทดสอบการดาวน์โหลด XML ในสถานะ Draft เพื่อตรวจสอบการแจ้งเตือน', async ({ page }) => {
    await login(page);
    const { ref } = await createDraft(page, RCN_IN);
    await goStep(page, 'รายการ B/L');
    await importFile(page, file('TIFFA-MMAN-Import-Template.xlsx'));
    await saveMgt(page);
    let downloaded = false;
    page.on('download', () => { downloaded = true; });
    await btn(page, 'XML').first().click();
    await expect(page.locator('.ant-message, .ant-notification, .alert-overlay:visible')
      .filter({ hasText: /Draft/ }).first(), `XML ของ ${ref} (Draft) ต้องแจ้งเตือนว่ายังเป็น Draft`).toBeVisible({ timeout: 10000 });
    expect(downloaded).toBe(false);
  });
  // @tc_id 69E-MMAN-054 @req_code FR-MM-11
  test('69E-MMAN-054: ทดสอบการตรวจสอบความถูกต้องของข้อมูล (Validation) ตาม Mandatory Field', async ({ page }) => {
    test.setTimeout(150_000);
    await login(page);
    // our own MMAN whose only B/L has no Shipper Name (a mandatory field)
    await readyDraft(page, RCN_IN, 'MMAN-Import-Incomplete.xlsx');
    await goStep(page, 'รายการ B/L');
    await expect(page.locator('tbody tr.ant-table-row').first(), 'B/L ที่ขาด Shipper Name ต้องถูกติดธงไม่สมบูรณ์').toContainText('ไม่สมบูรณ์');
    await btn(page, 'ตรวจสอบความถูกต้อง MMAN').first().click();
    await settle(page, 3000);
    const body = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
    expect(body, 'ต้องแสดงวันที่เวลาที่ตรวจ (BR-19)').toMatch(/ตรวจสอบล่าสุด:\s*\d{2}\/\d{2}\/\d{4} \d{2}:\d{2}/);
    const failed = Number((body.match(/ตรวจสอบข้อมูลไม่ผ่าน \((\d+)\)/) || [])[1] ?? -1);
    expect(failed, `ต้องแสดงจำนวนที่ไม่ผ่าน > 0 เมื่อขาด Shipper Name — หน้าจอแสดง: "${(body.match(/ผลการตรวจสอบ.{0,80}/) || [''])[0]}"`).toBeGreaterThan(0);
  });

  // @tc_id 69E-MMAN-055 @req_code FR-MM-11
  test('69E-MMAN-055: ทดสอบการส่งข้อมูล XML ขนาดใหญ่ (Payload Size) ไปยัง Ezybus', async ({ page }) => {
    test.setTimeout(180_000);
    await login(page);
    const ref = await readyDraft(page, RCN_IN);
    // a > 5 MB MMAN cannot be keyed in through the UI: let the server answer as Ezybus would for one
    await page.route('**/e_custom/submit', route => route.fulfill({ status: 413, contentType: 'application/json',
      body: JSON.stringify({ status_code: 413, message: 'Payload size exceeds limit' }) }));
    const r = await sendByRef(page, ref, 30_000);
    expect(r.attempts).toBe(1);
    expect(r.ok).toBe(false);
    await expect(page.locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-modal-content:visible')
      .filter({ hasText: /ไม่สำเร็จ|Payload|ขนาด|exceed/i }).first(), 'ต้องแจ้งเตือนเมื่อขนาดเกิน (ระบบตอบ HTTP 413)').toBeVisible();
    await expect(page.locator('tbody tr.ant-table-row').first(), 'หน้าต้องไม่ค้าง').toBeVisible();
  });

  // @tc_id 69E-MMAN-056 @req_code FR-MM-11
  test('69E-MMAN-056: ทดสอบการจัดการกรณีการเชื่อมต่อ Ezybus ขัดข้อง (Timeout/Retry)', async ({ page }) => {
    test.setTimeout(180_000);
    await login(page);
    const ref = await readyDraft(page, RCN_IN);
    await page.route('**/e_custom/submit', route => route.fulfill({ status: 200, contentType: 'application/json',
      body: JSON.stringify({ status_code: 200, message: 'success', data: { success: false, message: 'Process completed: 0 succeeded, 1 failed for type: submit',
        data: { results: [{ id: 'x', success: false, error: 'Failed to send data: timeout of 30000ms exceeded' }], summary: { total: 1, success: 0, failed: 1 } } } }) }));
    const r = await sendByRef(page, ref, 30_000);
    await expect(page.locator('.ant-message, .ant-notification, .alert-overlay:visible, .ant-modal-content:visible')
      .filter({ hasText: /ไม่สำเร็จ|timeout|เชื่อมต่อ/i }).first(), 'ต้องแจ้งความผิดพลาดในการเชื่อมต่อ').toBeVisible();
    const retry = page.getByRole('button', { name: /ลองใหม่|ส่งอีกครั้ง|Retry/i });
    expect(r.attempts > 1 || (await retry.count()) > 0,
      `ต้องมีกลไก Retry — ระบบเรียก e_custom/submit ${r.attempts} ครั้ง และไม่มีปุ่มลองใหม่`).toBe(true);
  });
});
