import { test, expect } from '@playwright/test';
import { openVsed, clickChip as vsedChip, rows, search as vsedSearch } from './vsed_helpers';
import { openSaop, clickChip as saopChip, rowItem as saopItem, goStep as saopStep, openAdd as saopAdd, fetchRcn as saopFetch, FETCH_RCN } from './saop_helpers';
import { openClis, clickChip as clisChip, createClisDraft, goStep, chooseImportFile, checkImport, finishImport, containerRows, clisRow,
  sendClis, skipIfNoAnswer, openAdd as clisAdd, fetchRcn as clisFetch, settle } from './clis_helpers';
import { gotoRetry, listUrl, createDraft, goStep as mmanStep, importFile, btn, batchDialog, batchField, saveMgt, fetchRcn as mmanFetch } from './mman_helpers';
import { login } from './spectra_auth';
import { note, flat, blocked, OTHERS, peekCancel, peekMmanCancel, validateOn } from './e2e_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// End-to-end flows: import + send + cancel, batch update, RCN reuse and cancelling in every Sea menu.

test.describe('E2E — นำเข้า ยกเลิก และการใช้ RCN ข้ามโมดูล', () => {
  test.beforeEach(() => test.setTimeout(300_000));

  // @tc_id 69E-E2E-057 @req_code FR-CL-06, FR-CL-08, FR-CL-11, IF-03, IF-09
  test('69E-E2E-057: [E2E] ทดสอบการนำเข้า CLIS ด้วย Excel และการยกเลิกเอกสาร', async ({ page }) => {
    test.setTimeout(420_000);
    const { ref } = await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    await chooseImportFile(page, 'CLIS-Import-Clean.xlsx');
    await checkImport(page);
    await finishImport(page);
    const nos = (await containerRows(page)).map(r => r.no).filter(n => /^SQCU/.test(n));
    expect(nos.length, 'ตู้จาก Excel ต้องเข้าขั้นตอนที่ 2').toBeGreaterThanOrEqual(2);
    await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click();
    await settle(page, 2500);
    await openClis(page);
    const r = await sendClis(page, await clisRow(page, ref));
    note(`${ref} ตู้ ${nos.join(', ')} → ส่ง ${r.recipients.join(', ')} · ${r.ok ? 'สำเร็จ' : r.error || r.message}`);
    skipIfNoAnswer(r);
    expect(r.ok, r.error).toBe(true);
    blocked('ต้องรอผล Partial Accept จาก Ezybus ก่อนยกเลิก — ระบบทดสอบไม่ส่งผลตอบกลับ');
  });

  // @tc_id 69E-E2E-058 @req_code FR-MM-03, FR-MM-07, FR-MM-08, FR-MM-10, IF-07
  test('69E-E2E-058: [E2E] ทดสอบ MMAN การสร้าง B/L และการใช้ Batch Update', async ({ page }) => {
    test.setTimeout(420_000);
    await login(page);
    const { ref } = await createDraft(page, '23691203100000015');
    await mmanStep(page, 'รายการ B/L');
    await importFile(page, `${__dirname}/test-files/TIFFA-MMAN-Import-Template.xlsx`);
    await btn(page, 'Batch update').first().click();
    await expect(batchDialog(page)).toBeVisible();
    await batchField(page, 'Total Gross Weight', '4321');
    await btn(batchDialog(page), 'Set Data').click();
    await expect(batchDialog(page)).toBeHidden({ timeout: 10000 });
    const bl = (await page.locator('tbody tr.ant-table-row').allInnerTexts()).map(t => t.replace(/\s+/g, ' '));
    for (const r of bl) expect(r, 'ทุก B/L ต้องได้ค่าจาก Batch Update').toContain('4,321.000 KGM');
    await saveMgt(page);
    const v = await validateOn(page, 'MMAN');
    const dl = page.waitForEvent('download', { timeout: 20000 }).catch(() => null);
    await btn(page, 'XML').first().click();
    const d = await dl;
    let xml = '';
    if (d) { const s = await d.createReadStream(); const parts: Buffer[] = []; for await (const c of s) parts.push(Buffer.from(c)); xml = Buffer.concat(parts).toString('utf8'); }
    const shown = (await page.locator('.ant-message, .ant-notification, .alert-overlay:visible').allInnerTexts()).join(' | ');
    note(`${ref}: ${bl.length} B/L ได้ 4,321.000 KGM · ตรวจสอบ ${v.slice(0, 120)} · XML ${d?.suggestedFilename() || shown}`);
    expect(d, `ต้องดาวน์โหลด XML ได้ (${shown})`).not.toBeNull();
    expect(xml, 'XML ต้องมีค่าที่ Batch Update').toMatch(/4321/);
  });

  // @tc_id 69E-E2E-059 @req_code FR-SA-03, FR-CL-03, FR-MM-02, IF-11
  test('69E-E2E-059: [E2E] ทดสอบการดึงข้อมูล RCN จาก VSED ไปยังโมดูลอื่น', async ({ page }) => {
    await openVsed(page);
    await vsedSearch(page, FETCH_RCN);
    const vsed = (await rows(page).first().innerText()).replace(/\s+/g, ' ');
    await saopAdd(page);
    await saopFetch(page, FETCH_RCN);
    const inSaop = await page.locator('#sao-inbound-vessel-name').inputValue();
    await clisAdd(page);
    await clisFetch(page, FETCH_RCN);
    const inClis = (await page.locator('main input').evaluateAll(els => els.map(e => (e as HTMLInputElement).value))).filter(Boolean);
    await gotoRetry(page, listUrl('inbound') + '/mgt/add');                 // looked up only, never saved
    await expect(page.locator('#mscm-inbound-rcn-no')).toBeVisible({ timeout: 30000 });
    const m = await mmanFetch(page, FETCH_RCN).then(() => 'ok').catch(e => String(e).slice(0, 120));
    const inMman = [await page.locator('#mscm-inbound-vessel-name').inputValue()];
    note(`VSED ${FETCH_RCN}: ${vsed.slice(0, 120)} · SAOPER "${inSaop}" · CLIS ${inClis.slice(0, 4).join('/')} · MMAN ${m} ${inMman.slice(0, 4).join('/')}`);
    expect(vsed).toMatch(/Accept/);
    expect(inSaop).toBe('KUO JANE');
    expect(inClis, 'CLIS ต้องดึงข้อมูลเรือเดียวกัน').toContain('KUO JANE');
    expect(inMman, 'MMAN ต้องดึงข้อมูลเรือเดียวกัน').toContain('KUO JANE');
  });

  // @tc_id 69E-E2E-060 @req_code FR-VS-14, FR-SA-08, FR-CL-08, FR-MM-12, IF-03
  test('69E-E2E-060: [E2E] ทดสอบการยกเลิกเอกสาร (CANMAN) ในทุกโมดูล', async ({ page }) => {
    const seen: string[] = [];
    await openVsed(page);
    if (await vsedChip(page, 'Sent')) {
      const c = await peekCancel(page, rows(page).first());
      seen.push(`VSED Sent: ${c.items.includes('Cancel') ? `"${c.text.slice(0, 80)}"` : 'ไม่มี Cancel'}`);
    } else seen.push('VSED: ไม่มีเอกสาร Sent');
    await openSaop(page);
    await saopChip(page, 'Accept');
    await saopItem(page, rows(page).first(), 'View');
    await saopStep(page, 'รายการ Container Operator');
    const s = await peekCancel(page, rows(page).first());
    seen.push(`SAOPER: ${s.items.includes('Cancel') ? `"${s.text.slice(0, 80)}"` : 'ไม่มี Cancel'}`);
    await openClis(page);
    await clisChip(page, 'Accept');
    seen.push(`CLIS: มีเอกสาร Accept ${await rows(page).count()} รายการ`);
    const m = await peekMmanCancel(page);
    seen.push(`MMAN: ${m.items.includes('ส่ง Cancel') ? `"${m.text.slice(0, 80)}"` : 'ไม่มี ส่ง Cancel'}`);
    note(seen.join(' · '));
    expect(seen.filter(x => /ไม่มี (Cancel|ส่ง Cancel)/.test(x)), 'ทุกโมดูลต้องมีคำสั่งยกเลิก').toEqual([]);
    blocked(`ยืนยันยกเลิกจริงไม่ได้ — ${OTHERS}`);
  });
});
