import { test, expect } from '@playwright/test';
import { login, openApp, BASE_URL } from './spectra_auth';

test.describe('End-to-End Business Flow', () => {
  test.beforeEach(async ({ page }) => {
    await login(page);
  });

  // @tc_id 69E-E2E-001 @req_code FR-VS-07, FR-VS-08, FR-VS-09, FR-VS-12
  test('69E-E2E-001: [E2E] ทดสอบการสร้างและส่งข้อมูล Vessel Schedule จนถึงสถานะ Accept', async ({ page }) => {
    test.fixme(true, 'ต้องรอการตอบกลับจากหน่วยงานภายนอก (TCD, MD, Port) เพื่อเปลี่ยนสถานะเป็น Accept');
    await page.getByText('E-manifest').click();
    await page.getByText('Sea Manifest').click();
    await page.getByText('Inbound').click();
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('Vessel Name').fill('TIFFA-001');
    await page.getByLabel('Voyage No.').fill('V001');
    await page.getByLabel('ETA').fill('2026-12-01 10:00');
    await page.getByLabel('Port').fill('THBKK');
    await page.getByLabel('Berth').fill('B01');
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'Validate' }).click();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Accept')).toBeVisible();
  });

  // @tc_id 69E-E2E-002 @req_code FR-VS-05, FR-VS-07, FR-VS-12, FR-VS-10
  test('69E-E2E-002: [E2E] ทดสอบการแก้ไขข้อมูลเรือที่สถานะ Draft และส่งข้อมูลใหม่', async ({ page }) => {
    await page.getByText('E-manifest').click();
    await page.getByText('Sea Manifest').click();
    await page.getByText('Inbound').click();
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
    await page.getByText('Draft').first().click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await page.getByLabel('Voyage No.').fill('V002');
    await page.getByLabel('ETA').fill('2026-12-05 14:00');
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Timeline')).toBeVisible();
  });

  // @tc_id 69E-E2E-003 @req_code FR-VS-09
  test('69E-E2E-003: [E2E] ทดสอบการตรวจสอบความถูกต้อง (Validation) และการแจ้งเตือน Error', async ({ page }) => {
    await page.getByText('E-manifest').click();
    await page.getByText('Sea Manifest').click();
    await page.getByText('Inbound').click();
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByRole('button', { name: 'Validate' }).click();
    await expect(page.getByText('Required field')).toBeVisible();
    await page.getByLabel('Vessel Name').fill('TIFFA-001');
    await page.getByLabel('Port').fill('THBKK');
    await page.getByRole('button', { name: 'Validate' }).click();
  });

  // @tc_id 69E-E2E-004 @req_code FR-VS-03
  test('69E-E2E-004: [E2E] ทดสอบการกรองข้อมูลเรือที่ต้องปิดลำเรือ (≤ 12 ชม.)', async ({ page }) => {
    await page.getByText('E-manifest').click();
    await page.getByText('Sea Manifest').click();
    await page.getByText('Inbound').click();
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
    await page.getByRole('button', { name: 'ต้องปิดลำเรือ (≤12 ชม.)' }).click();
    await expect(page.getByRole('table')).toBeVisible();
  });

  // @tc_id 69E-E2E-005 @req_code FR-VS-14
  test('69E-E2E-005: [E2E] ทดสอบการยกเลิกเอกสาร (CANMAN) สำหรับเรือที่สถานะ Original Accept', async ({ page }) => {
    test.fixme(true, 'ต้องรอการตอบกลับจาก Ezybus เพื่อเปลี่ยนสถานะเป็น Cancel');
    await page.getByText('E-manifest').click();
    await page.getByText('Sea Manifest').click();
    await page.getByText('Inbound').click();
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
    await page.getByText('Original Accept').first().click();
    await page.getByRole('button', { name: 'Cancel' }).click();
    await page.getByLabel('Reason').fill('Change of Schedule');
    await page.getByRole('button', { name: 'Confirm' }).click();
    await expect(page.getByText('Cancel')).toBeVisible();
  });

  // @tc_id 69E-E2E-006 @req_code FR-VS-05, FR-VS-10
  test('69E-E2E-006: [E2E] ทดสอบ Flow การแก้ไขข้อมูลหลังจากได้รับสถานะ Reject', async ({ page }) => {
    await page.getByText('E-manifest').click();
    await page.getByText('Sea Manifest').click();
    await page.getByText('Inbound').click();
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
    await page.getByText('Reject').first().click();
    await page.getByRole('button', { name: 'View' }).click();
    await page.getByRole('button', { name: 'Edit' }).click();
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Sent')).toBeVisible();
  });

  // @tc_id 69E-E2E-007 @req_code FR-VS-01, FR-VS-07, FR-VS-08, FR-VS-09, FR-VS-12
  test('69E-E2E-007: [E2E] สร้างและส่งข้อมูล VSED จนถึงสถานะ Accept', async ({ page }) => {
    test.fixme(true, 'ต้องรอการตอบกลับจากหน่วยงานภายนอกเพื่อเปลี่ยนสถานะเป็น Accept');
    await page.getByText('E-manifest').click();
    await page.getByText('Sea Manifest').click();
    await page.getByText('Inbound').click();
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('Vessel Name').fill('MV-TEST-001');
    await page.getByLabel('Voyage No.').fill('V001');
    await page.getByLabel('ETA').fill('2026-12-01 10:00');
    await page.getByLabel('Port').fill('THBKK');
    await page.getByLabel('Berth').fill('B1');
    await page.getByRole('button', { name: 'Save' }).click();
    await page.getByRole('button', { name: 'Validate' }).click();
    await page.getByRole('button', { name: 'Send' }).click();
    await expect(page.getByText('Accept')).toBeVisible();
  });

  // @tc_id 69E-E2E-008 @req_code FR-VS-09
  test('69E-E2E-008: [E2E] ตรวจสอบความถูกต้อง (Validation) และแก้ไขข้อมูล', async ({ page }) => {
    await page.getByText('E-manifest').click();
    await page.getByText('Sea Manifest').click();
    await page.getByText('Inbound').click();
    await page.getByRole('link', { name: 'Vessel Schedule' }).click();
    await page.getByRole('button', { name: 'Add' }).click();
    await page.getByLabel('Voyage No.').fill('V002');
    await page.getByLabel('ETA').fill('2026-12-05 10:00');
    await page.getByRole('button', { name: 'Validate' }).click();
    await expect(page.getByText('Error')).toBeVisible();
    await page.getByLabel('Vessel Name').fill('MV-TEST-001');
    await page.getByRole('button', { name: 'Validate' }).click();
  });
});
