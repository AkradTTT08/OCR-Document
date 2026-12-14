import { test, expect, request as pwRequest } from '@playwright/test';
import { createVsedDraft, openOwnDraft, downloadXml, openVsed, colTexts, saveVsed, settle, gotoRetry } from './vsed_helpers';
import { createClisDraft, goStep, addContainer, containerRows } from './clis_helpers';
import { openList as openMman } from './mman_helpers';
import { note, blocked } from './e2e_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Non-functional requirements — data formats (NFR-02) and access control (NFR-03), on the real Sea screens.

/** All date / time values of an XML file (tags whose name says Date or Time). */
function xmlDates(xml: string) {
  return [...xml.matchAll(/<([A-Za-z_:]*(?:Date|Time|date|time)[A-Za-z_]*)>([^<]+)<\/\1>/g)].map(m => ({ tag: m[1], value: m[2].trim() }));
}

/** A request the MMAN list makes, replayed from a context that has no sign-in. */
async function mmanApiWithoutSignIn(page: import('@playwright/test').Page) {
  const reqP = page.waitForRequest(r => /\/api\/v1\/manifest\/sea-manifest\//i.test(r.url()) && ['fetch', 'xhr'].includes(r.resourceType()), { timeout: 30000 });
  await openMman(page, 'inbound');
  const req = await reqP;
  const anon = await pwRequest.newContext();
  const r = req.method() === 'GET'
    ? await anon.get(req.url(), { failOnStatusCode: false })
    : await anon.post(req.url(), { data: req.postData() || '{}', headers: { 'content-type': 'application/json' }, failOnStatusCode: false });
  const out = { url: req.url().split('?')[0].replace(/^https?:\/\/[^/]+/, ''), status: r.status(), body: (await r.text()).slice(0, 200) };
  await anon.dispose();
  return out;
}

test.describe('NFR — รูปแบบข้อมูล และสิทธิ์การเข้าถึง', () => {
  test.beforeEach(() => test.setTimeout(240_000));

  // @tc_id 69E-NFR-004 @req_code NFR-02, FR-VS-09, FR-SA-06
  test('69E-NFR-004: ตรวจสอบรูปแบบวันที่และเวลาในไฟล์ XML', async ({ page }) => {
    const { ref } = await createVsedDraft(page);
    const { name, xml } = await downloadXml(page, await openOwnDraft(page, ref, ''));
    const dates = xmlDates(xml);
    const bad = dates.filter(d => !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/.test(d.value));
    note(`${name}: ${dates.map(d => `${d.tag}=${d.value}`).join(', ')}`);
    expect(dates.length, 'XML ต้องมีวันที่/เวลา').toBeGreaterThan(0);
    expect(bad.map(d => `${d.tag}=${d.value}`), 'วันที่/เวลาทุกช่องต้องเป็น YYYY-MM-DDTHH:MM:SS').toEqual([]);
  });

  // @tc_id 69E-NFR-005 @req_code NFR-02, FR-VS-09
  test('69E-NFR-005: ตรวจสอบการแสดงผลชื่อ Port แทนรหัสภายใน', async ({ page }) => {
    await openVsed(page);
    const pods = (await colTexts(page, 'POD')).filter(Boolean);
    const codeOnly = pods.filter(p => /^[A-Z]{5}$/.test(p.trim()));
    note(`POD ${pods.length} แถว: ${[...new Set(pods)].slice(0, 6).join(' | ')}`);
    expect(pods.length).toBeGreaterThan(0);
    expect(codeOnly, 'ต้องแสดงชื่อท่าเรือ ไม่ใช่รหัสอย่างเดียว').toEqual([]);
  });

  // @tc_id 69E-NFR-006 @req_code NFR-02
  test('69E-NFR-006: ตรวจสอบรูปแบบการแสดงผลตัวเลขจำนวนเงินหรือปริมาณในหน้าจอให้เป็นไปตามรูปแบบ ก..11,3', async ({ page }) => {
    const { ref, url } = await createVsedDraft(page, { weight: '123456.789' });
    await gotoRetry(page, url);
    await settle(page, 2000);
    const shown = await page.locator('#input_numberformat_vsed_inbound_total_gross_weight').inputValue();
    const row = await openOwnDraft(page, ref, '');
    const cell = (await row.innerText()).replace(/\s+/g, ' ');
    note(`${ref}: Total Gross Weight 123456.789 → หน้าแก้ไข "${shown}" · แถวในตาราง "${(cell.match(/[\d,]+\.\d+\s*\w*/g) || []).join(' | ')}"`);
    expect(shown, 'ต้องแสดง 123,456.789').toBe('123,456.789');
    expect(cell, 'ตารางต้องแสดง 123,456.789').toContain('123,456.789');
  });

  // @tc_id 69E-NFR-007 @req_code NFR-02, FR-VS-09
  test('69E-NFR-007: ตรวจสอบการแสดงผลตัวเลขจำนวนเงินหรือปริมาณให้เป็นไปตามรูปแบบ ก..11,3', async ({ page }) => {
    const d = await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    const no = await addContainer(page, { gw: '12345678.123' });
    await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click();
    await settle(page, 2500);
    const ref = d.ref, nos = [no];
    const row = (await containerRows(page)).find(r => r.no === nos[0]);
    note(`${ref} ตู้ ${nos[0]} น้ำหนัก 12345678.123 → "${row?.text.slice(0, 200)}"`);
    expect(row?.text, 'ต้องแสดง 12,345,678.123').toContain('12,345,678.123');
  });

  // @tc_id 69E-NFR-008 @req_code NFR-03, FR-MM-14
  test('69E-NFR-008: ตรวจสอบการจำกัดสิทธิ์การเข้าถึงหน้าจอผ่าน URL', async () => {
    blocked('ระบบทดสอบมีบัญชีเดียวและมีสิทธิ์เมนู MMAN — ไม่มีบัญชีที่ไม่มีสิทธิ์ให้ลองเปิด URL ตรง');
  });

  // @tc_id 69E-NFR-009 @req_code NFR-03, FR-VS-15
  test("69E-NFR-009: ตรวจสอบการซ่อนปุ่มตามสิทธิ์การใช้งาน", async () => {
    blocked("ระบบทดสอบไม่มีบัญชีสิทธิ์ 'View Only'");
  });

  // @tc_id 69E-NFR-010 @req_code NFR-03
  test('69E-NFR-010: ตรวจสอบระบบป้องกันการเรียกใช้งาน API โดยตรง (Direct API Call) สำหรับผู้ใช้ที่ไม่มีสิทธิ์', async ({ page }) => {
    const r = await mmanApiWithoutSignIn(page);
    note(`เรียก ${r.url} ตรงโดยไม่มีการยืนยันตัวตน → ${r.status} ${r.body}`);
    expect([401, 403], 'ต้องตอบ 401/403').toContain(r.status);
    blocked('ส่วนที่ไม่มีการยืนยันตัวตนผ่าน (401/403) — ส่วนผู้ใช้ที่ล็อกอินแต่ไม่มีสิทธิ์ MMAN ทดสอบไม่ได้เพราะไม่มีบัญชีแบบนั้น');
  });

  // @tc_id 69E-NFR-011 @req_code NFR-03, FR-MM-14
  test('69E-NFR-011: ตรวจสอบระบบป้องกันการเรียกใช้งาน API โดยตรงสำหรับผู้ใช้ที่ไม่มีสิทธิ์', async ({ page }) => {
    const r = await mmanApiWithoutSignIn(page);
    note(`เรียก ${r.url} ตรงโดยไม่มีการยืนยันตัวตน → ${r.status} ${r.body}`);
    expect([401, 403], 'ต้องตอบ 401/403').toContain(r.status);
    expect(r.body, 'ต้องไม่ส่งข้อมูล Manifest กลับมา').not.toMatch(/vessel|voyage|bl_no|HECE/i);
    blocked('ส่วนที่ไม่มีการยืนยันตัวตนผ่าน — ส่วนผู้ใช้ที่ไม่มีสิทธิ์ MMAN ทดสอบไม่ได้เพราะไม่มีบัญชีแบบนั้น');
  });
});
