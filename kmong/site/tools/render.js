// 페이지를 휴대폰·PC 화면으로 캡처하는 도구.
// 글꼴 CDN 요청을 tools/.fonts 의 파일로 대신 채우고(먼저 setup-fonts.sh), 시계를 고정해 "영업 중" 표시가 늘 같게 나온다.
//
//   node tools/render.js shots out/motungi-coffee/index.html shots/motungi-coffee
//     → hero.png(첫 화면) menu.png info.png full.jpg(전체) desktop.png
//   node tools/render.js png 어떤.html 결과.png 652 488      (구성 이미지: 가로 세로 1배 크기, 2배로 저장. 세로에 full 주면 길게)
//   node tools/render.js pdf 포스터.html 포스터.pdf            (A4 인쇄용)
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');

const FONTS = path.join(__dirname, '.fonts');
const FIXED_TIME = new Date('2026-12-08T15:10:00+09:00'); // 화요일 오후 3시 10분

function fontCss() {
  const pre = fs.readFileSync(path.join(FONTS, 'pretendard/package/dist/web/static/pretendard.css'), 'utf8')
    .replace(/url\(\.\//g, 'url(https://fonts.local/pretendard/package/dist/web/static/');
  const gowun = ['400', '700'].map(w => fs.readFileSync(path.join(FONTS, `gowun/package/${w}.css`), 'utf8')).join('\n')
    .replace(/url\(\.\//g, 'url(https://fonts.local/gowun/package/');
  return { pre, gowun };
}

async function open() {
  if (!fs.existsSync(FONTS)) throw new Error('글꼴이 없어요: 먼저 bash tools/setup-fonts.sh');
  const css = fontCss();
  const browser = await chromium.launch();
  const ctx = async (opts) => {
    const c = await browser.newContext(opts);
    await c.route('**/*', (route) => {
      const u = route.request().url();
      if (u.startsWith('file:') || u.startsWith('data:')) return route.continue();
      if (u.includes('cdn.jsdelivr.net') && u.includes('pretendard')) return route.fulfill({ contentType: 'text/css', body: css.pre });
      if (u.includes('fonts.googleapis.com')) return route.fulfill({ contentType: 'text/css', body: css.gowun });
      if (u.startsWith('https://fonts.local/')) {
        const f = path.join(FONTS, decodeURIComponent(u.slice('https://fonts.local/'.length)));
        if (fs.existsSync(f)) return route.fulfill({ path: f, contentType: f.endsWith('.woff2') ? 'font/woff2' : 'font/woff' });
      }
      return route.abort();
    });
    return c;
  };
  return { browser, ctx };
}

async function load(page, file) {
  await page.clock.setFixedTime(FIXED_TIME);
  await page.goto('file://' + path.resolve(file));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(150);
}

async function shots(file, outDir) {
  fs.mkdirSync(outDir, { recursive: true });
  const { browser, ctx } = await open();
  const phone = await ctx({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  const p = await phone.newPage();
  await load(p, file);
  await p.screenshot({ path: path.join(outDir, 'hero.png') });
  for (const id of ['menu', 'info']) {
    await p.evaluate((sel) => { const el = document.getElementById(sel); if (el) window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 62, behavior: 'instant' }); }, id);
    await p.waitForTimeout(300);
    await p.screenshot({ path: path.join(outDir, `${id}.png`) });
  }
  // 전체 캡처에서는 아래 고정 버튼이 첫 화면 위에 겹쳐 찍히므로 숨긴다
  await p.evaluate(() => { window.scrollTo({ top: 0, behavior: 'instant' }); document.querySelector('.bar').style.display = 'none'; });
  await p.waitForTimeout(200);
  await p.screenshot({ path: path.join(outDir, 'full.jpg'), fullPage: true, type: 'jpeg', quality: 88 });
  const desk = await ctx({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  const d = await desk.newPage();
  await load(d, file);
  await d.screenshot({ path: path.join(outDir, 'desktop.png') });
  await browser.close();
  console.log('shots →', outDir);
}

// h 를 full 로 주면 내용 길이만큼 길게 찍는다 (상세 이미지용)
async function png(file, out, w, h, scale = 2) {
  const { browser, ctx } = await open();
  const full = h === 'full';
  const c = await ctx({ viewport: { width: +w, height: full ? 200 : +h }, deviceScaleFactor: +scale });
  const p = await c.newPage();
  await load(p, file);
  const jpg = out.endsWith('.jpg');
  await p.screenshot({ path: out, fullPage: full, type: jpg ? 'jpeg' : 'png', ...(jpg ? { quality: 90 } : {}) });
  await browser.close();
  console.log('png →', out);
}

// 인쇄용 A4 PDF (QR 포스터 등)
async function pdf(file, out) {
  const { browser, ctx } = await open();
  const p = await (await ctx({})).newPage();
  await load(p, file);
  await p.pdf({ path: out, format: 'A4', printBackground: true, margin: { top: 0, right: 0, bottom: 0, left: 0 } });
  await browser.close();
  console.log('pdf →', out);
}

const [cmd, ...a] = process.argv.slice(2);
(cmd === 'shots' ? shots(a[0], a[1]) : cmd === 'png' ? png(...a) : cmd === 'pdf' ? pdf(...a) : Promise.reject(new Error('shots | png | pdf')))
  .catch((e) => { console.error(e.message); process.exit(1); });
