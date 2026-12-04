const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ deviceScaleFactor: 1 });
  const dir = process.argv[2];
  const shot = async (size, bg, file, w, out) => {
    await p.setViewportSize({ width: size, height: size });
    await p.setContent(`<html><body style="margin:0;width:${size}px;height:${size}px;display:flex;align-items:center;justify-content:center;background:${bg}"><img src="file://${dir}/${file}" style="width:${w}px;height:auto"></body></html>`);
    await p.waitForTimeout(300);
    await p.screenshot({ path: `${dir}/${out}`, omitBackground: bg === 'transparent' });
  };
  await shot(32, 'transparent', 'logo-black.svg', 31, 'favicon-32.png');
  await shot(180, '#1f3a5f', 'logo-white.svg', 128, 'apple-touch-icon.png');
  await b.close();
})();
