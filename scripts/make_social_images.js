// Render the social share image and PNG icons from the HTML sources in scripts/social/.
// Not part of the site build (the PNGs are committed). Needs Node with Playwright + Chromium:
//     node scripts/make_social_images.js
const path = require("path");
const { chromium } = require("playwright");

const SRC = path.join(__dirname, "social");
const STATIC = path.join(__dirname, "..", "static");

(async () => {
  const browser = await chromium.launch();
  let page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  await page.goto("file://" + path.join(SRC, "share-image.html"), { waitUntil: "networkidle" });
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(STATIC, "img", "share.jpg"), type: "jpeg", quality: 88 });
  await page.close();
  // Icons: full-bleed square (iOS and Android round the corners themselves).
  for (const [name, size] of [["apple-touch-icon.png", 180], ["favicon-32.png", 32], ["icon-192.png", 192], ["icon-512.png", 512]]) {
    page = await browser.newPage({ viewport: { width: 512, height: 512 }, deviceScaleFactor: size / 512 });
    await page.goto("file://" + path.join(SRC, "icon.html"));
    await page.screenshot({ path: path.join(STATIC, "assets", name) });
    await page.close();
  }
  await browser.close();
})();
