import { test, expect } from '@playwright/test';

const origin = process.env.SLEEVE_TEST_ORIGIN;
if (!origin) throw new Error('SLEEVE_TEST_ORIGIN must point to the local fixture site.');

test('mobile menu, dark preference and language switching', async ({ browser }) => {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 }, colorScheme: 'light' });
  await page.goto(origin);
  const menu = page.locator('[data-menu-toggle]');
  const mobile = page.locator('#mobile-menu');
  await expect(menu).toBeVisible();
  await expect(mobile).toBeHidden();
  await menu.click();
  await expect(menu).toHaveAttribute('aria-expanded', 'true');
  await expect(mobile.getByRole('link', { name: 'Posts' })).toBeVisible();
  await mobile.getByRole('link', { name: 'Posts' }).focus();
  await page.keyboard.press('Escape');
  await expect(mobile).toBeHidden();
  await expect(menu).toBeFocused();
  const theme = page.locator('[data-theme-toggle]');
  await expect(theme).toHaveAttribute('aria-pressed', 'false');
  await theme.click();
  await expect(theme).toHaveAttribute('aria-pressed', 'true');
  await page.reload();
  await expect(theme).toHaveAttribute('aria-pressed', 'true');
  await expect(page.locator('html')).toHaveClass(/\bdark\b/);
  const language = page.locator('[data-language-switch][hreflang="hr"]');
  await language.click();
  await expect(page).toHaveURL(new URL('/hr/', origin).href);
  await expect(page.locator('h1')).toHaveText('Pozdrav!');
  await expect(page.locator('[data-theme-toggle]')).toHaveAttribute('aria-pressed', 'true');
  await expect(page.locator('[data-language-switch][hreflang="en"]')).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('lang', 'hr');
  await page.close();
});

test('responsive navigation, cross-page search and pagination', async ({ browser }) => {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  await page.goto(origin);
  await expect(page.locator('[data-menu-toggle]')).toBeHidden();
  await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Posts' }).click();
  await expect(page).toHaveURL(new URL('/posts/', origin).href);
  const search = page.getByRole('searchbox', { name: 'Search posts' });
  await expect(search).toBeVisible();
  await expect(page.locator('[data-search-paged]')).toBeVisible();
  await expect(page.locator('[data-search-paged]').getByText('Čarobni đurđevak')).toHaveCount(0);
  await search.fill('CAROBNI DURDEVAK');
  await expect(page.locator('[data-search-results] > li:visible')).toHaveCount(1);
  await expect(page.locator('[data-search-results] > li:visible')).toContainText('Čarobni đurđevak');
  await expect(page.locator('[data-search-paged]')).toBeHidden();
  await search.fill('no-such-post');
  await expect(page.getByRole('status')).toHaveText('No posts match your search.');
  await page.locator('[data-search-clear]').click();
  await expect(search).toBeFocused();
  await expect(search).toHaveValue('');
  await expect(page.locator('[data-search-paged]')).toBeVisible();
  await page.locator('nav[aria-label="Pagination"] a[rel="next"]').click();
  await expect(page).toHaveURL(new URL('/posts/page/2/', origin).href);
  await expect(page.locator('nav[aria-label="Pagination"] [aria-current="page"]')).toHaveText('2');
  await expect(page.locator('[data-search-paged]').getByText('Čarobni đurđevak')).toBeVisible();
  await expect(page.locator('nav[aria-label="Pagination"] a[rel="prev"]')).toBeVisible();
  await page.close();
});

test('external Markdown icons have no trailing inline whitespace', async ({ page }) => {
  await page.goto(new URL('/about/', origin).href);
  const link = page.locator('a[href="https://example.net/"]');
  await expect(link).toHaveAttribute('target', '_blank');
  await expect(link).toHaveAttribute('rel', 'noopener noreferrer');
  await expect(link.locator('svg')).toHaveAttribute('aria-hidden', 'true');
  expect(await link.evaluate(element => element.lastChild.localName)).toBe('svg');
});
