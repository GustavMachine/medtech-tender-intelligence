import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { readFile } from "node:fs/promises";
import { resolve, join } from "node:path";
import { pathToFileURL } from "node:url";

const modules = process.env.MEDTECH_NODE_MODULES;
const { chromium } = modules
  ? createRequire(join(modules, "_medtech.cjs"))("playwright")
  : await import("playwright");
const url = process.argv[2] ?? pathToFileURL(resolve("docs/index.html")).href;
const browser = await chromium.launch({
  headless:true,
  executablePath: process.env.MEDTECH_CHROME,
  args:["--disable-gpu", "--no-sandbox"]
});
const page = await browser.newPage({viewport:{width:1440,height:950},acceptDownloads:true});
const errors = [];
page.on("pageerror", (error) => errors.push(error.message));
try {
  await page.goto(url);
  await page.locator("#matrix tr").first().waitFor();
  assert.match(await page.locator("h1").innerText(), /Evaluación técnica/);
  assert.match(await page.locator("#count").innerText(), /68 evaluaciones/);
  await page.locator("#next").click();
  assert.match(await page.locator("#count").innerText(), /13–24/);
  await page.locator("#model").selectOption("v7");
  await page.locator("#status").selectOption("pass");
  assert.equal(await page.locator("#matrix tr").count(), 2);
  await page.locator("#matrix summary").first().click();
  assert.match(await page.locator("#matrix details[open] a").first().getAttribute("href"), /#page=1$/);
  const [download] = await Promise.all([page.waitForEvent("download"), page.locator("#csv").click()]);
  const csv = await readFile(await download.path(), "utf8");
  assert.match(csv, /A02a/);
  assert.match(csv, /A02b/);
  assert.equal(csv.split("\r\n").length, 3);
  await page.locator("#status").selectOption("");
  await page.locator("#case").selectOption("ietsi");
  assert.match(await page.locator("#count").innerText(), /13 evaluaciones/);
  await page.locator("#category").selectOption("Ultrasonido");
  assert.equal(await page.locator("#purchases tr").count(), 3);
  assert.match(await page.locator("#results").innerText(), /TCO pendiente/);
  for (const key of ["equipment","installation","training","maintenance","supplies","operations"]) {
    await page.locator("#a-"+key).fill("0");
  }
  await page.locator("#a-equipment").fill("100");
  await page.locator("#a-maintenance").fill("10");
  await page.locator("#budget").fill("200");
  const discounted = 100 + Array.from({length:5}, (_,i) => 10/(1.08**(i+1))).reduce((a,b) => a+b);
  for (const amount of [discounted, 200-discounted]) {
    const localized = new Intl.NumberFormat("es-PE",{style:"currency",currency:"PEN"}).format(amount);
    assert.ok((await page.locator("#results").innerText()).includes(localized));
  }
  const files = await page.locator(".downloads a").evaluateAll((links) => links.map((link) => link.href));
  if (url.startsWith("http")) {
    for (const file of files) assert.ok((await page.request.get(file)).ok(), file);
  }
  if (process.env.MEDTECH_SCREENSHOT) {
    await page.goto(url);
    await page.screenshot({path: process.env.MEDTECH_SCREENSHOT});
  }
  await page.setViewportSize({width:390,height:844});
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  assert.deepEqual(errors, []);
  process.stdout.write("Browser acceptance passed: matrix, filters, evidence, CSV, TCO, downloads and responsive width.\n");
} finally {
  await browser.close();
}
