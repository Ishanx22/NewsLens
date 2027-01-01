const { chromium } = require("playwright-core");
(async () => {
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    const page = await browser.newPage({
      viewport: { width: 1360, height: 940 },
    });
    const errors = [];
    page.on("pageerror", (err) => errors.push(err));
    await page.goto(process.argv[2] || "http://127.0.0.1:8125");
    await page.waitForSelector("#run:enabled", { timeout: 10000 });
    async function shot(name) {
      if (!process.argv[2])
        await page.screenshot({
          path: "docs/" + name + ".png",
          fullPage: true,
        });
    }
    await shot("home");
    await page.click("#sample");
    await page.check("#compare");
    await shot("sample");
    await page.click("#run");
    await page.waitForSelector("blockquote");
    console.log(await page.innerText("#report"));
    await shot("analysis");
    await page.fill(
      "#input",
      "<img src=x onerror=alert(1)> The city council said on Monday that officials voted to publish a report after a public meeting with the new mayor and the government.",
    );
    await page.click("#run");
    await page.waitForSelector("blockquote");
    if (await page.locator("#report img").count())
      throw Error("unsafe rendering");
    await page.click("#sample");
    await page.click("#run");
    await page.waitForSelector("blockquote");
    await page.click('a[href="#performance"]');
    await page.click(".matrix button:nth-child(2)");
    console.log(await page.innerText("#cell"));
    await shot("performance");
    await page.click('a[href="#batch"]');
    await page.setInputFiles("#file", {
      name: "news.csv",
      mimeType: "text/csv",
      buffer: Buffer.from('text\n"test, test"'),
    });
    await page.click("#process");
    await page.waitForSelector("#output a");
    console.log(await page.innerText("#output"));
    await page.setViewportSize({ width: 390, height: 844 });
    await page.click("#theme");
    await page.click('nav a[href="#analyze"]');
    await page.waitForSelector("#analyze blockquote");
    await shot("mobile");
    for (const hash of ["analyze", "batch", "performance"]) {
      await page.click('nav a[href="#' + hash + '"]');
      await page.waitForSelector("#" + hash);
      if (
        await page.evaluate(
          () => document.documentElement.scrollWidth > innerWidth,
        )
      )
        throw Error("overflow " + hash);
    }
    if (errors.length) throw errors[0];
  } finally {
    await browser.close();
  }
})();
