// Optional browser regression test. Run in a reviewed checkout with Playwright installed.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const { resolve } = require("node:path");
const { existsSync } = require("node:fs");
const { execFileSync } = require("node:child_process");

async function checkMainLink(page, selector) {
  const prefix = "https://github.com/esdrasrocha/rattleblocks/blob/main/";
  const url = await page.locator(selector).getAttribute("href");
  assert.ok(url.startsWith(prefix), url);
  assert.ok(existsSync(url.slice(prefix.length).split("#")[0]), url);
}

async function main() {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.goto(pathToFileURL(resolve("docs/index.html")).href);
    assert.equal(await page.locator("#more").evaluate(el => el.open), false);
    const shown = () => page.locator("#observation code").textContent();
    assert.equal(await shown(), "12.ABC.345/01DE-35");
    await page.locator("#docLetters button").nth(1).click();
    assert.equal(await shown(), "12.LBC.345/01DE-35");
    await page.locator("#docEndings button").nth(1).click();
    await page.locator("#docLetters button").first().click();
    assert.equal(await shown(), "12.ABC.345/01DE-36");
    assert.equal(await page.locator("#docLabel").innerText(), "INVALID");
    for (const [i, kind] of ["cpf", "cnpj", "cnpj", "cnpj"].entries()) {
      await page.locator("#docTypes button").nth(Math.min(i, 2)).click();
      assert.equal(await page.locator("#letterChoice").isVisible(), i >= 2);
      if (i === 3) {
        await page.locator("#docLetters button").nth(1).click();
        assert.equal(await page.locator("#observation code").textContent(), "12.LBC.345/01DE-35");
      }
      await checkMainLink(page, "#docCode");
      for (const [j, label] of ["VALID", "INVALID", "INVALID"].entries()) {
        await page.locator("#docEndings button").nth(j).click();
        const input = await page.locator("#observation code").textContent();
        assert.equal(await page.locator("#docLabel").innerText(), label);
        if (process.env.BRCHECK) {
          const actual = execFileSync(process.env.BRCHECK, [kind], {input: input + "\n", encoding: "utf8"});
          assert.equal(actual, label + "\n", input);
        }
      }
    }
    await page.setViewportSize({width: 375, height: 800});
    assert.equal(await page.evaluate(() => document.body.scrollWidth), 375);
    for (const id of ["join", "builder", "rules"]) {
      await page.locator("#more").evaluate(el => el.open = false);
      await page.goto(pathToFileURL(resolve("docs/index.html")).href + "#" + id);
      await page.locator("#" + id).waitFor({state:"visible"});
    }
    await page.setViewportSize({width: 1280, height: 900});
    const samples = [];
    for (const card of await page.locator(".card").all()) {
      await card.click();
      await checkMainLink(page, "#guide");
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
    console.log("12 document examples passed" + (process.env.BRCHECK ? " against brcheck." : " in the browser."));
    console.log("13 rule examples and 8 plan variants compile. Mobile width passed.");
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
