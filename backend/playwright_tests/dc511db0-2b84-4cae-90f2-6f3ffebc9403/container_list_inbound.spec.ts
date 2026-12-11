import { test, expect, Page } from '@playwright/test';

class ContainerListPage {
  readonly page: Page;
  constructor(page: Page) { this.page = page; }
  async navigate() { await this.page.goto('https://ezysuite-test.tiffaedi.com/container-list'); }
  async search(data: any) {
    if (data.rcn_no) await this.page.fill('input[name="rcn_no"]', data.rcn_no);
    if (data.search_date) await this.page.fill('input[name="arrival_date"]', data.search_date);
    await this.page.getByRole('button', { name: 'ค้นหา' }).click();
  }
}

test.describe('Container List Inbound Tests', () => {
  test('69E-CLIS-001: ตรวจสอบการแสดงผลคอลัมน์', async ({ page }) => {
    const clp = new ContainerListPage(page);
    await clp.navigate();
    const columns = ['Vessel Name', 'Voyage No.', 'RCN No.', 'Arrival Date'];
    for (const col of columns) {
      await expect(page.getByRole('columnheader', { name: col })).toBeVisible();
    }
  });

  test('69E-CLIS-004: ตรวจสอบการแจ้งเตือนรูปแบบวันที่ผิด', async ({ page }) => {
    const clp = new ContainerListPage(page);
    await clp.navigate();
    await clp.search({ search_date: '32/13/2023' });
    await expect(page.locator('.ant-message')).toContainText('Invalid Date Format');
  });

  test('69E-CLIS-009: ตรวจสอบ RCN No. เกิน 15 หลัก', async ({ page }) => {
    const clp = new ContainerListPage(page);
    await clp.navigate();
    await clp.search({ rcn_no: '1234567890123456' });
    await expect(page.locator('.ant-message')).toContainText('RCN No. exceeds maximum length of 15 characters');
  });
});