import { test, expect } from '@playwright/test';
import { login, td } from './spectra_auth';
import {
  openList, rows, rowOf, rowAction, goStep, createDraft, alertBox, blCards, addBL, addBLWith, uniqueBL,
  saveMgt, batchDeleteBL, isoContainer, listRowOfRef, listUrl, RCN_OUT, OUT_BL, findRow,
  expectClisContainerLocked,
} from './mman_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

const RCN_IN = '23691203100000015';
const blCountInList = async (row: any, ref: string) => Number(((await row.innerText()).match(new RegExp(ref + '\\s+(\\d+)')) || [])[1]);

test.describe('Master Sea Cargo Manifest', () => {
  // @tc_id 69E-MMAN-017 @req_code FR-MM-03
  test('69E-MMAN-017: ตรวจสอบการคำนวณยอดรวมเมื่อเพิ่มรายการ B/L ใหม่', async ({ page }) => {
    await login(page);
    await createDraft(page, RCN_IN);
    await goStep(page, 'รายการ B/L');
    await addBL(page, { no: uniqueBL('A'), weight: '1000', pkg: '10' });
    await saveMgt(page);
    const before = await blCards(page);
    expect(before.totalBL).toBe(1);
    await addBL(page, { no: uniqueBL('N'), weight: '500', pkg: '5' });
    await saveMgt(page);
    const after = await blCards(page);
    expect(after.totalBL).toBe(before.totalBL + 1);
    expect(after.grossWeight).toBeCloseTo(before.grossWeight + 500, 3);
    expect(after.totalPackage).toBeCloseTo(before.totalPackage + 5, 3);
    expect(await rows(page).count()).toBe(after.totalBL);
  });

  // @tc_id 69E-MMAN-018 @req_code FR-MM-04
  test('69E-MMAN-018: ทดสอบการเพิ่ม B/L ใหม่โดยไม่กรอกข้อมูลแท็บค่าระวาง', async ({ page }) => {
    await login(page);
    await createDraft(page, RCN_IN);
    await goStep(page, 'รายการ B/L');
    const no = uniqueBL('F');
    await addBLWith(page, { no, weight: td('69E-MMAN-018', 'Weight') }, { manual: [isoContainer()] });
    await expect(alertBox(page)).toHaveCount(0);
    await saveMgt(page);
    await expect(rowOf(page, no)).toBeVisible();
    await expect(rowOf(page, no)).toContainText('สมบูรณ์');
  });

  // @tc_id 69E-MMAN-019 @req_code FR-MM-04
  test('69E-MMAN-019: ทดสอบการลบ B/L ที่มีตู้สินค้าผูกอยู่', async ({ page }) => {
    await login(page);
    await createDraft(page, RCN_IN);
    await goStep(page, 'รายการ B/L');
    const no = uniqueBL('K');
    await addBLWith(page, { no, weight: '800' }, { clis: 1 });
    await saveMgt(page);
    await expect(rowOf(page, no)).toContainText(/1 ตู้/);
    await batchDeleteBL(page, [no]);
    const left = await rowOf(page, no).count();
    const said = (await page.locator('.alert-overlay:visible, .ant-message-notice, .ant-notification-notice').allInnerTexts()).join(' | ');
    test.info().annotations.push({ type: 'evidence', description: `หลัง Batch Delete: B/L ${left ? 'ยังอยู่' : 'ถูกลบไปแล้ว ทั้งที่มีตู้ผูกอยู่'} · ข้อความ: ${said || '-'}` });
    // the B/L with a container must stay, with a warning about the linked container
    await expect(page.locator('.alert-overlay:visible, .ant-message-notice, .ant-notification-notice').first()).toContainText(/ตู้|container/i, { timeout: 15000 });
    await expect(rowOf(page, no)).toBeVisible();
  });

  // @tc_id 69E-MMAN-020 @req_code FR-MM-04
  test('69E-MMAN-020: ทดสอบการเพิ่ม B/L ในโหมดขาเข้า (Inbound)', async ({ page }) => {
    await login(page);
    const { ref } = await createDraft(page, RCN_IN, 'inbound');
    await goStep(page, 'รายการ B/L');
    const no = uniqueBL('I');
    await addBLWith(page, { no, weight: td('69E-MMAN-020', 'Weight'), consignee: 'SPECTRA QA INBOUND CO., LTD.' });
    await saveMgt(page);
    await expect(rowOf(page, no)).toContainText('SPECTRA QA INBOUND CO., LTD.');
    const row = await listRowOfRef(page, ref, 'inbound');
    await expect(row).toBeVisible();
    expect(await blCountInList(row, ref)).toBe(1);
  });

  // @tc_id 69E-MMAN-021 @req_code FR-MM-04
  test('69E-MMAN-021: ทดสอบการเพิ่ม B/L ในโหมดขาออก (Outbound)', async ({ page }) => {
    await login(page);
    const { ref } = await createDraft(page, RCN_OUT, 'outbound');
    await goStep(page, 'รายการ B/L');
    const no = uniqueBL('O');
    await addBLWith(page, { no, weight: td('69E-MMAN-021', 'Weight'), ...OUT_BL, consignee: 'SPECTRA QA OUTBOUND CO., LTD.' });
    await saveMgt(page);
    await expect(rowOf(page, no)).toBeVisible();
    const row = await listRowOfRef(page, ref, 'outbound');
    await expect(row).toBeVisible();
    expect(await blCountInList(row, ref)).toBe(1);
  });

  // @tc_id 69E-MMAN-022 @req_code FR-MM-04
  test('69E-MMAN-022: ทดสอบการบันทึก B/L โดยเว้นว่างข้อมูลในแท็บค่าระวาง', async ({ page }) => {
    await login(page);
    await createDraft(page, RCN_IN);
    await goStep(page, 'รายการ B/L');
    const no = uniqueBL('R');
    const cont = isoContainer();
    await addBLWith(page, { no, weight: td('69E-MMAN-022', 'น้ำหนัก') }, { manual: [cont] });
    await expect(alertBox(page)).toHaveCount(0);
    await saveMgt(page);
    await expect(rowOf(page, no)).toContainText('1 ตู้');
    await expect(rowOf(page, no)).toContainText('สมบูรณ์');
  });

  // @tc_id 69E-MMAN-023 @req_code FR-MM-05
  test('69E-MMAN-023: ทดสอบการพยายามแก้ไขตู้สินค้าที่ดึงมาจาก CLIS', async ({ page }) => {
    test.setTimeout(150_000);
    await openList(page);
    await rowAction(page, await findRow(page, td('69E-MMAN-023', 'RCN')), 'Edit');
    await goStep(page, 'ตู้สินค้าใน B/L');
    const clisRow = rows(page).filter({ hasText: 'พบใน CLIS' }).filter({ hasNotText: 'ไม่พบใน CLIS' }).first();
    await expect(clisRow).toBeVisible();
    // BR-16: data that came from CLIS cannot be changed
    test.info().annotations.push({ type: 'evidence', description: await expectClisContainerLocked(page, clisRow) });
  });

  // @tc_id 69E-MMAN-024 @req_code FR-MM-05
  test('69E-MMAN-024: ทดสอบการลบตู้สินค้าที่ดึงมาจาก CLIS ออกจาก B/L ในสถานะ Partial Accept', async ({ page }) => {
    test.skip(true, 'ต้องมี MMAN สถานะ Partial Accept ที่เป็นของชุดทดสอบเอง (ตอนนี้มีแต่ของผู้ทดสอบคนอื่น) และต้องรอผลตอบกลับจากกรมศุลฯ — ยังสร้างข้อมูลตั้งต้นแบบอัตโนมัติไม่ได้');
  });
});
