const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const b = await chromium.launch();
  const dir = __dirname;
  const shot = async (file, w, h, out, transparent) => {
    const p = await b.newPage({ viewport: { width: w, height: h } });
    await p.goto('file://' + path.join(dir, file));
    await p.waitForTimeout(300);
    await p.screenshot({ path: path.join(dir, out), omitBackground: !!transparent });
    await p.close();
  };
  await shot('logo.svg', 800, 800, 'logo.png');
  await shot('banner.html', 2560, 1440, 'banner.png');
  await shot('watermark.svg', 800, 800, 'watermark.png', true);
  await b.close();
})();
