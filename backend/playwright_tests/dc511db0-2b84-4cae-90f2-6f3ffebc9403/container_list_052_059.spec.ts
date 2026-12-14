import { test, expect, Page } from '@playwright/test';
import {
  settle, goStep, openClis, rows, rowItem, readyClis, clisRow, download, createClisDraft, addContainer, dismissAlert,
  sendClis, skipIfNoAnswer, openTimeline, messages,
} from './clis_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Container List (CLIS) — XML (FR-CL-10) and sending to Ezybus (FR-CL-11), on our own Drafts

/** Tags must open and close in order (a well-formedness check without a parser). */
function wellFormed(xml: string): string {
  const stack: string[] = [];
  const body = xml.replace(/<\?[^>]*\?>/g, '').replace(/<!--[\s\S]*?-->/g, '');
  for (const m of body.matchAll(/<(\/?)([A-Za-z_][\w:.-]*)([^>]*?)(\/?)>/g)) {
    if (m[4]) continue;
    if (!m[1]) stack.push(m[2]);
    else if (stack.pop() !== m[2]) return `ปิดแท็ก </${m[2]}> ไม่ตรงลำดับ`;
  }
  if (stack.length) return `แท็กไม่ถูกปิด: ${stack.join(', ')}`;
  const text = body.replace(/<[^>]*>/g, '');
  if (/[<>]/.test(text) || /&(?!(amp|lt|gt|quot|apos|#\d+|#x[0-9a-f]+);)/i.test(text)) return 'มีอักขระพิเศษที่ไม่ได้ Escape';
  return '';
}

test.describe('Container List — XML และส่งข้อมูล', () => {
  test.beforeEach(() => test.setTimeout(180_000));

  // @tc_id 69E-CLIS-052 @req_code FR-CL-10
  test('69E-CLIS-052: ทดสอบการดาวน์โหลดไฟล์ XML จากหน้า MGT', async ({ page }) => {
    const { ref } = await readyClis(page, 1);
    const f = await download(page, () => page.getByRole('button', { name: 'XML', exact: true }).first().click());
    const xml = f.body.toString('utf-8');
    test.info().annotations.push({ type: 'evidence', description: `${f.name} (${xml.length} bytes)` });
    expect(f.name).toBe(`xml_clis_${ref}.xml`);
    expect(xml).toMatch(/<CustomsContainerList[\s>]/);
  });

  // @tc_id 69E-CLIS-053 @req_code FR-CL-10
  test('69E-CLIS-053: ทดสอบการดาวน์โหลด XML เมื่อไม่มีรายการที่เลือก (Negative Case)', async ({ page }) => {
    await openClis(page);
    const xmlBtn = page.getByRole('button', { name: /^XML/ });
    if (await xmlBtn.count()) {
      await xmlBtn.first().click();
      await settle(page, 1000);
      expect((await messages(page).allInnerTexts()).join(' '), "ต้องแจ้ง 'กรุณาเลือกรายการที่ต้องการ'").toMatch(/กรุณาเลือก/);
    } else {
      const items = await (await import('./clis_helpers')).rowMenuItems(page, rows(page).first());
      test.info().annotations.push({ type: 'evidence', description: `หน้าตารางไม่มีปุ่ม XML รวม — ดาวน์โหลด XML ได้จากเมนูของแต่ละแถวเท่านั้น (${items.join(', ')}) จึงไม่มีกรณีกดโดยไม่เลือกรายการ` });
      expect(items).toContain('XML (CLIS)');
    }
  });

  // @tc_id 69E-CLIS-054 @req_code FR-CL-10
  test('69E-CLIS-054: ตรวจสอบความถูกต้องของโครงสร้างไฟล์ XML ตามมาตรฐาน FF', async ({ page }) => {
    const { nos } = await readyClis(page, 2);
    const f = await download(page, () => page.getByRole('button', { name: 'XML', exact: true }).first().click());
    const xml = f.body.toString('utf-8');
    expect(wellFormed(xml), 'XML ต้องมีโครงสร้างถูกต้อง').toBe('');
    for (const tag of ['CustomsContainerList', 'DocumentControl', 'GoodsShipment']) expect(xml, `ต้องมีแท็ก ${tag}`).toContain(`<${tag}`);
    for (const n of nos) expect(xml, `ต้องมีตู้ ${n}`).toContain(n);
    test.info().annotations.push({ type: 'evidence', description: xml.replace(/\s+/g, ' ').slice(0, 500) });
  });

  // @tc_id 69E-CLIS-055 @req_code FR-CL-10
  test('69E-CLIS-055: ทดสอบการดาวน์โหลด XML ในกรณีที่ข้อมูลในรายการมีอักขระพิเศษ (Special Characters)', async ({ page }) => {
    await createClisDraft(page);
    await goStep(page, 'รายการตู้สินค้า');
    // a container number must be ISO 6346 (letters and digits only); the seal number takes free text
    await addContainer(page, { seal: 'XYZ<999>&A' });
    await page.getByRole('button', { name: 'บันทึก', exact: true }).first().click();
    await settle(page, 2500);
    await dismissAlert(page);
    const f = await download(page, () => page.getByRole('button', { name: 'XML', exact: true }).first().click());
    const xml = f.body.toString('utf-8');
    const seal = (xml.match(/<[^>]*Seal[^>]*>([^<]*)</i) || ['', ''])[1];
    test.info().annotations.push({ type: 'evidence', description: `Seal ใน XML: "${seal}"` });
    expect(wellFormed(xml), 'ไฟล์ XML ต้องไม่เสียหาย').toBe('');
    expect(xml, 'อักขระพิเศษต้องถูก Escape').toContain('XYZ&lt;999&gt;&amp;A');
  });

  // @tc_id 69E-CLIS-056 @req_code FR-CL-11
  test('69E-CLIS-056: ทดสอบการส่งข้อมูล CLIS เข้า Ezybus ตามกฎ BR-13', async ({ page }) => {
    test.setTimeout(400_000);
    const { ref } = await readyClis(page, 1);
    await openClis(page);
    const r = await sendClis(page, await clisRow(page, ref));
    test.info().annotations.push({ type: 'evidence', description: `ถามยืนยัน "${r.confirm}" · ส่งไป ${r.recipients.join(', ')} · ${r.error || r.message}` });
    expect(r.recipients, 'ต้องส่งไป CUSTOMS (TCD) และท่าเรือ').toContain('CUSTOMS');
    expect(r.recipients.length).toBeGreaterThanOrEqual(2);
    skipIfNoAnswer(r);
    expect(r.ok, r.error).toBe(true);
  });

  // @tc_id 69E-CLIS-057 @req_code FR-CL-11
  test('69E-CLIS-057: ทดสอบการเปลี่ยนสถานะ Mailbox เป็น HDVJ หลังส่งข้อมูล', async ({ page }) => {
    test.setTimeout(400_000);
    const { ref } = await readyClis(page, 1);
    await openClis(page);
    const before = (await (await clisRow(page, ref)).innerText()).replace(/\s+/g, ' ');
    const r = await sendClis(page, await clisRow(page, ref));
    await openClis(page);
    const mine = (await rows(page).allInnerTexts()).map(t => t.replace(/\s+/g, ' '));
    const now = mine.find(t => t.includes(before.split(' ').slice(1, 5).join(' ')) && !t.includes(ref) && /[A-Z]{4}\d{9}/.test(t));
    const mailbox = (now?.match(/\b([A-Z]{4})\d{9}\b/) || ['', ''])[1];
    test.info().annotations.push({ type: 'evidence', description: `ก่อนส่ง ${ref} → หลังส่ง ${now?.match(/\b[A-Z]{4}\d{9}\b/)?.[0] || '-'} · ${r.error || r.message}` });
    expect(mailbox, 'หลังส่งต้องได้เลข Reference ตาม Mailbox ของผู้ส่ง').toMatch(/^[A-Z]{4}$/);
    // HDVJ is the mailbox of the Ship Agent account in the SRS example; our test account's mailbox is HECE
    test.info().annotations.push({ type: 'note', description: `เลข Mailbox ตามบัญชีผู้ส่ง: ${mailbox} (บัญชีทดสอบเป็น HECE - Customs Broker; HDVJ เป็นของบัญชี Ship Agent อื่น)` });
    skipIfNoAnswer(r);   // "after a successful send": needs Ezybus to answer
  });

  // @tc_id 69E-CLIS-058 @req_code FR-CL-11
  test('69E-CLIS-058: ทดสอบการจัดการเมื่อการเชื่อมต่อ Ezybus ขัดข้อง', async ({ page }) => {
    test.setTimeout(300_000);
    const { ref } = await readyClis(page, 1);
    await openClis(page);
    await page.route('**/e_custom/submit', route => route.abort('connectionrefused'));   // Ezybus cannot be reached
    const r = await sendClis(page, await clisRow(page, ref), 20_000);
    await settle(page, 2000);
    const msg = (await messages(page).allInnerTexts()).join(' | ').replace(/\s+/g, ' ');
    await page.unroute('**/e_custom/submit');
    await openClis(page);
    const row = await clisRow(page, ref).catch(() => null);
    const tl = row ? (await (await openTimeline(page, row)).innerText()).replace(/\s+/g, ' ') : '(หาแถวไม่พบ)';
    test.info().annotations.push({ type: 'evidence', description: `เชื่อมต่อ Ezybus ไม่ได้: ข้อความ "${msg || r.message || '-'}" · Timeline: ${tl}` });
    expect(msg || r.message, 'ต้องแสดงข้อความ Error').toMatch(/ไม่สำเร็จ|Error|ผิดพลาด|ล้มเหลว/i);
    expect(tl, 'Timeline ต้องบันทึกสถานะ Error').toMatch(/Error/);
  });

  // @tc_id 69E-CLIS-059 @req_code FR-CL-11
  test('69E-CLIS-059: ตรวจสอบการอัปเดตสถานะการส่งข้อมูลใน Timeline', async ({ page }) => {
    test.setTimeout(400_000);
    const { ref } = await readyClis(page, 1);
    await openClis(page);
    const r = await sendClis(page, await clisRow(page, ref));
    skipIfNoAnswer(r);
    await openClis(page);
    const tl = (await (await openTimeline(page, rows(page).first())).innerText()).replace(/\s+/g, ' ');
    test.info().annotations.push({ type: 'evidence', description: tl });
    expect(tl).toMatch(/Timeline สถานะ TCD (Sent|Error|Partial Accept|Accept)/);
  });
});
