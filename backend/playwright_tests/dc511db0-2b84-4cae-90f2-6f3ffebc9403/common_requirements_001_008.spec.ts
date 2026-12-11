import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('Common Requirements', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-COMM-001 @req_code FR-X-01
  test('69E-COMM-001: ตรวจสอบการเรียงลำดับและการสะกดคำเมนู Inbound/Outbound', async ({ page }) => {
    const menuItems = page.locator('.menu-item'); // Assuming a container for menu items
    const inbound = page.getByRole('menuitem', { name: 'Inbound' });
    const outbound = page.getByRole('menuitem', { name: 'Outbound' });
    
    await expect(inbound).toBeVisible();
    await expect(outbound).toBeVisible();
    
    // Verify order by checking bounding box positions
    const inboundBox = await inbound.boundingBox();
    const outboundBox = await outbound.boundingBox();
    expect(inboundBox!.y).toBeLessThan(outboundBox!.y);
    await expect(inbound).toHaveText('Inbound');
  });

  // @tc_id 69E-COMM-002 @req_code FR-X-01
  test('69E-COMM-002: ตรวจสอบจำนวนขั้นตอนในหน้า MGT ของแต่ละเอกสาร', async ({ page }) => {
    const docs = [
      { name: 'VS', steps: 2 },
      { name: 'SAOPER', steps: 3 },
      { name: 'CLIS', steps: 3 },
      { name: 'MMAN', steps: 4 }
    ];

    for (const doc of docs) {
      await page.getByRole('link', { name: doc.name }).click();
      await page.getByRole('button', { name: 'MGT' }).click();
      const timelineSteps = page.locator('.timeline-step');
      await expect(timelineSteps).toHaveCount(doc.steps);
    }
  });

  // @tc_id 69E-COMM-003 @req_code FR-X-01
  test('69E-COMM-003: ตรวจสอบการแจ้งเตือน Error เมื่อกรอกข้อมูลหน้า MGT ผิดพลาด', async ({ page }) => {
    await page.getByRole('link', { name: 'MGT' }).first().click();
    await page.getByRole('textbox').first().fill('invalid-data');
    await page.getByRole('button', { name: 'บันทึก' }).click();
    await expect(page.getByText('Error')).toBeVisible();
  });

  // @tc_id 69E-COMM-004 @req_code FR-X-01
  test('69E-COMM-004: ตรวจสอบการสะกดคำว่า Inbound ในเมนูหลัก', async ({ page }) => {
    await expect(page.getByRole('menuitem', { name: 'Inbound' })).toHaveText('Inbound');
  });

  // @tc_id 69E-COMM-005 @req_code FR-X-01
  test('69E-COMM-005: ตรวจสอบจำนวนขั้นตอนในหน้า MGT ของ SAOPER', async ({ page }) => {
    await page.getByRole('link', { name: 'SAOPER' }).click();
    await page.getByRole('row').first().click();
    await expect(page.locator('.timeline-step')).toHaveCount(3);
  });

  // @tc_id 69E-COMM-006 @req_code FR-X-01
  test('69E-COMM-006: ตรวจสอบจำนวนขั้นตอนในหน้า MGT ของ CLIS', async ({ page }) => {
    await page.getByRole('link', { name: 'CLIS' }).click();
    await page.getByRole('row').first().click();
    await expect(page.locator('.timeline-step')).toHaveCount(3);
  });

  // @tc_id 69E-COMM-007 @req_code FR-X-01
  test('69E-COMM-007: ตรวจสอบจำนวนขั้นตอนในหน้า MGT ของ MMAN', async ({ page }) => {
    await page.getByRole('link', { name: 'MMAN' }).click();
    await page.getByRole('row').first().click();
    await expect(page.locator('.timeline-step')).toHaveCount(4);
  });

  // @tc_id 69E-COMM-008 @req_code FR-X-01
  test('69E-COMM-008: ตรวจสอบการแสดงผล Timeline และปุ่มตรวจสอบความถูกต้องในหน้า MGT', async ({ page }) => {
    await page.getByRole('link', { name: 'MGT' }).first().click();
    await expect(page.locator('.timeline')).toBeVisible();
    await expect(page.getByRole('button', { name: 'ตรวจสอบความถูกต้อง' })).toBeVisible();
  });
});
