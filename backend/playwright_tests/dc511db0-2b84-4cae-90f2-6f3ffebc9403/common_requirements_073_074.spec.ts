import { test, expect } from '@playwright/test';
import { readySaop, goStep, fillOperator, operatorPopup, messages, settle } from './saop_helpers';
import { createClisDraft, goStep as clisStep, importDialog, download, xlsxText } from './clis_helpers';
import { markKnownDefect } from './known_defects';

// a known defect of the system runs as test.fail() (see known_defects.ts)
test.beforeEach(async ({}, info) => markKnownDefect(info));

// Common requirements — review items OI-08 / OI-10 (FR-RM-12), on the real Sea screens

test.describe('Common Requirements — รายการทบทวน OI-08 / OI-10', () => {
  test.beforeEach(() => test.setTimeout(240_000));

  // @tc_id 69E-COMM-073 @req_code FR-RM-12, FR-SA-06
  test('69E-COMM-073: ตรวจสอบการบังคับกรอก Container Operator Name ใน SAOPER (OI-08)', async ({ page }) => {
    await readySaop(page, 1);
    await goStep(page, 'รายการ Container Operator');
    await fillOperator(page, {});
    await page.locator('#input_text_saoper-operatorName').fill('');
    await operatorPopup(page).getByRole('button', { name: /^(save )?บันทึก$/ }).click();
    await settle(page, 1200);
    const err = (await operatorPopup(page).locator('.ant-form-item-explain-error').allInnerTexts().catch(() => [])).join(' | ');
    const msg = `${err} ${(await messages(page).allInnerTexts()).join(' | ')}`.trim();
    const stillOpen = await operatorPopup(page).isVisible();
    test.info().annotations.push({ type: 'evidence', description: `ชื่อว่างแล้วกดบันทึก: ${stillOpen ? 'หน้าต่างยังเปิด' : 'บันทึกผ่าน'} · ข้อความ: ${msg || '-'}` });
    if (stillOpen) await page.keyboard.press('Escape');   // nothing is saved to the Draft
    expect(stillOpen, 'ต้องไม่อนุญาตให้ผ่านเมื่อไม่มีชื่อ Container Operator').toBe(true);
    expect(msg, "ต้องแจ้ง 'กรุณาระบุ Container Operator Name'").toMatch(/กรุณา|Operator Name|required/i);
  });

  // @tc_id 69E-COMM-074 @req_code FR-RM-12, FR-CL-04, FR-CL-06
  test('69E-COMM-074: ตรวจสอบ Template Import CLIS และค่า Default ของรหัสท่า (OI-10)', async ({ page }) => {
    await createClisDraft(page);
    await clisStep(page, 'รายการตู้สินค้า');
    await page.getByRole('button', { name: /Import Excel$/ }).click();
    const dlg = importDialog(page);
    await expect(dlg).toBeVisible();
    const tpl = dlg.getByRole('button', { name: /Template|แม่แบบ|ตัวอย่าง/ }).or(dlg.getByRole('link', { name: /Template|แม่แบบ|ตัวอย่าง/ }));
    expect(await tpl.count(), 'ต้องดาวน์โหลด Template สำหรับ Import CLIS ได้').toBeGreaterThan(0);
    const f = await download(page, () => tpl.first().click());
    const text = xlsxText(f.body);
    const port = (text.match(/\bTH[A-Z]{3}\s*[-—]\s*[^\s|]+/) || [''])[0];
    test.info().annotations.push({ type: 'evidence', description: `${f.name}: ค่าท่า "${port}"` });
    expect(port, "ช่อง Port ต้องแสดงค่า 'รหัส - ชื่อ'").toMatch(/^TH[A-Z]{3} - \S+/);
  });
});
