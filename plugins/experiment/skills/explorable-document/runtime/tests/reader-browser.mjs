/** Reader acceptance on the actual starters. Run pnpm test:reader [output-dir]. */
import assert from "node:assert/strict";
import { mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";
import { firstScreen, previewServer } from "../browser.mjs";
import { compile } from "../build.mjs";

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const output = path.resolve(process.argv[2] || "reader-evidence");
await mkdir(output, { recursive: true });
const work = await mkdtemp(path.join(os.tmpdir(), "reader-"));
const browser = await chromium.launch();
const page = await browser.newPage({ hasTouch: true, reducedMotion: "reduce" });
page.setDefaultTimeout(8000);
const errors = [],
  results = [];
page.on("pageerror", (e) => errors.push(e.message));
async function focused(locator) {
  assert(
    await locator.evaluate((el) => el === document.activeElement),
    `Lost focus at ${locator}`,
  );
}
async function shot(name) {
  // Include content just expanded in the auto-sizing document frame.
  const frame = page.frames().find((f) => f.parentFrame());
  await frame.waitForFunction(
    () => document.body.getBoundingClientRect().height <= innerHeight,
  );
  await page.screenshot({
    path: path.join(output, `${name}.png`),
    fullPage: true,
  });
}
async function fits(frame) {
  for (const documentFrame of [page.mainFrame(), frame])
    assert(
      await documentFrame.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth + 1,
      ),
      "Horizontal overflow",
    );
}
async function checkGeometry(frame) {
  await frame.evaluate(() => {
    document.body.insertAdjacentHTML(
      "beforeend",
      `<div id="far">Below the fold</div>`,
    );
    document
      .querySelector("article")
      .insertAdjacentHTML(
        "afterbegin",
        `<div style="height:1px;overflow:hidden"><div id="cut">Clipped</div></div><div id="invisible" style="opacity:0">Hidden</div>`,
      );
  });
  await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
  for (const selector of ["#missing", "input", "#far", "#cut", "#invisible"])
    await assert.rejects(firstScreen(page, frame, [selector]), /first_screen/);
  assert.equal(await page.evaluate(() => scrollY), 0);
}
async function simulator(frame, name, selectors) {
  const arrival = frame.getByRole("slider", {
    name: "Arrival rate",
    exact: true,
  });
  assert.equal(await arrival.getAttribute("aria-valuetext"), "4 jobs/min");
  assert((await arrival.boundingBox()).height >= 40);
  const bars = await frame
    .locator(".queue-comparison rect")
    .evaluateAll((nodes) =>
      nodes.map((el) => el.getBoundingClientRect().width),
    );
  assert(
    bars[0] > 0 &&
      Math.abs(bars[1] - bars[0] * 3) < 1 &&
      Math.abs(bars[2] - bars[0] * 7) < 1,
  );
  await arrival.focus();
  for (let n = 0; n < 4; n++) await page.keyboard.press("ArrowRight");
  await focused(arrival);
  assert.equal(
    await frame.locator("#scenario-summary").textContent(),
    "At capacity",
  );
  assert.match(
    await frame.locator(".ed-sim-meaning").textContent(),
    /Unstable/,
  );
  await firstScreen(page, frame, selectors);
  await shot(`${name}-capacity`);
  await frame.locator("#service").fill("1");
  assert.equal(
    await frame.locator("#service").getAttribute("aria-valuetext"),
    "1 job/min",
  );
  await arrival.fill("20");
  assert.equal(await frame.locator("#offered-load").textContent(), "2000%");
  assert.match(
    await frame.locator(".ed-sim-meaning").textContent(),
    /19 jobs\/min/,
  );
  await fits(frame);
  await frame.getByRole("button", { name: "Reset" }).tap();
  assert.equal(await arrival.inputValue(), "4");
  assert.equal(await frame.locator("#service").inputValue(), "8");
  await frame.locator(".assumptions > summary").click();
  await frame
    .locator(".ed-diagram-overlay > path")
    .nth(1)
    .waitFor({ state: "attached" });
  assert.equal(await frame.locator(".ed-diagram-diagnostic").count(), 0);
  await shot(`${name}-model`);
}
async function walkthrough(frame, name) {
  const picker = frame.getByRole("combobox", { name: "Jump to step" });
  if (page.viewportSize().width < 600) {
    await picker.focus();
    await picker.selectOption("2");
    await focused(picker);
  } else {
    const steps = frame.locator(".ed-step-list button");
    assert.equal(await steps.count(), 4);
    assert.equal(
      new Set(
        await steps.evaluateAll((nodes) =>
          nodes.map((el) => el.getBoundingClientRect().top),
        ),
      ).size,
      1,
    );
    await steps.nth(2).press("Space");
    assert.equal(await steps.nth(2).getAttribute("aria-current"), "step");
  }
  assert.equal(await frame.locator("#step-title").textContent(), "Explore");
  const next = frame.getByRole("button", { name: "Next" });
  const back = frame.getByRole("button", { name: "Back" });
  await next.press("Enter");
  assert(await next.isDisabled());
  await focused(frame.locator("#step h2"));
  assert.equal(await frame.locator("#step-title").textContent(), "Review");
  await shot(`${name}-last`);
  await back.press("Enter");
  await focused(back);
  await page.keyboard.press("Enter");
  await page.keyboard.press("Enter");
  assert(await back.isDisabled());
  await focused(frame.locator("#step h2"));
  assert.equal(await frame.locator("#step-title").textContent(), "Author");
}
async function dataset(frame, name) {
  const gamma = frame.getByRole("button", { name: "Select Gamma" });
  await gamma.press("Space");
  await frame.locator("#sort").press("Enter");
  await focused(frame.locator("#sort"));
  assert.equal(
    await frame.locator("[aria-sort]").getAttribute("aria-sort"),
    "descending",
  );
  assert.equal(
    await frame
      .locator("tr[data-selected=true] [aria-pressed=true]")
      .textContent(),
    "Selected",
  );
  assert.match(await frame.locator("#selection").textContent(), /Gamma.*34.6%/);
  await shot(`${name}-selected`);
  await frame.locator("#filter").fill("missing");
  assert.match(await frame.locator("#selection").textContent(), /No matching/);
  await frame.locator("#clear").press("Enter");
  await focused(frame.locator("#filter"));
  assert.equal(await frame.locator("tbody tr").count(), 3);
  assert.equal(await frame.locator("[aria-pressed=true]").count(), 0);
}

try {
  for (const [starter, exercise] of Object.entries({
    mdx: simulator,
    tsx: walkthrough,
    dataset,
  })) {
    const source = path.join(root, "templates", starter);
    const selectors = JSON.parse(
      await readFile(path.join(source, "checks.json"), "utf8"),
    ).first_screen;
    const rendered = path.join(work, starter);
    await compile(source, rendered);
    const server = await previewServer(rendered);
    const base = `http://127.0.0.1:${server.address().port}`;
    try {
      for (const [width, height] of [
        [320, 568],
        [390, 844],
        [768, 1024],
        [1280, 800],
      ]) {
        for (const theme of ["dark", "light"]) {
          const name = `${starter}-${width}-${theme}`;
          await page.setViewportSize({ width, height });
          await page.emulateMedia({ colorScheme: theme });
          await page.goto(base);
          await page
            .locator("#status")
            .filter({ hasText: "Ready ·" })
            .waitFor();
          const frame = page.frames().find((f) => f.parentFrame());
          await frame.locator(`html[data-theme=${theme}]`).waitFor();
          const toggle = page.locator("#details-toggle");
          assert(await page.locator("#details").isHidden());
          assert.match(await page.locator("#warning").textContent(), /not run/);
          await toggle.press("Enter");
          assert.equal(await toggle.getAttribute("aria-expanded"), "true");
          assert(await page.locator("#identity").isVisible());
          await toggle.press("Enter");
          const title = await page.locator("#title").boundingBox();
          assert(Math.abs(title.x + title.width / 2 - width / 2) < 1);
          await fits(frame);
          const boxes =
            width >= 390 || starter === "mdx"
              ? await firstScreen(page, frame, selectors)
              : [];
          await shot(name);
          await exercise(frame, name, selectors);
          await fits(frame);
          if (name === "mdx-390-dark") await checkGeometry(frame);
          results.push({ name, height, first_screen: boxes });
        }
      }
    } finally {
      await new Promise((resolve) => server.close(resolve));
    }
  }
  assert.deepEqual(errors, []);
  await writeFile(
    path.join(output, "reader.json"),
    JSON.stringify(results, null, 2),
  );
  console.log(`Passed ${results.length} starter, size and theme combinations.`);
} finally {
  await browser.close();
  await rm(work, { recursive: true, force: true });
}
