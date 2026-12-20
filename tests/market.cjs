// Optional browser regression test. Run in a reviewed checkout with Playwright installed.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const { resolve } = require("node:path");
const { execFileSync } = require("node:child_process");

async function main() {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.goto(pathToFileURL(resolve("docs/index.html")).href);
    const samples = [];
    for (const card of await page.locator(".card").all()) {
      await card.click();
      samples.push(await page.locator("#snippet").innerText());
      await page.click("#close");
    }
    assert.equal(samples.length, 13);
    const plans = new Set();
    for (let mask = 0; mask < 8; mask++) {
      for (const [i, id] of ["usecpf", "usecnpj", "usejoin"].entries()) {
        await page.locator("#" + id).setChecked(Boolean(mask & (1 << i)));
      }
      plans.add(await page.locator("#codeplan").textContent());
    }
    assert.equal(plans.size, 8);
    // Compile the generated examples without executing browser-supplied code.
    for (const sample of [...samples, ...plans]) {
      execFileSync("python3", ["-c", "import sys; compile(sys.stdin.read(), 'example', 'exec')"],
                   { input: sample });
    }
    await page.setViewportSize({width: 375, height: 800});
    assert.equal(await page.evaluate(() => document.body.scrollWidth), 375);
    assert.deepEqual(errors, []);
    console.log("13 rule examples and 8 plan variants compile. Mobile width passed.");
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
