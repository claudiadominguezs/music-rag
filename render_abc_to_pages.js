const fs = require("fs");
const path = require("path");
const puppeteer = require("puppeteer");

const inputFile = process.argv[2];
const outputRoot = process.argv[3];
const baseName = process.argv[4];

if (!inputFile || !outputRoot || !baseName) {
  throw new Error("Usage: node render_abc_to_pages.js input.abc output_root base_name");
}

const projectRoot = process.cwd();
const abcjsPath = path.join(projectRoot, "node_modules", "abcjs", "dist", "abcjs-basic-min.js");

if (!fs.existsSync(inputFile)) {
  throw new Error(`Input ABC file not found: ${inputFile}`);
}

if (!fs.existsSync(abcjsPath)) {
  throw new Error(`abcjs bundle not found: ${abcjsPath}`);
}

const rawAbc = fs.readFileSync(inputFile, "utf8");
const abc = prepareAbcForRendering(keepOnlyFirstTitle(rawAbc));
const abcjsBundle = fs.readFileSync(abcjsPath, "utf8");

const A4_WIDTH = 794;
const A4_HEIGHT = 1123;
const MARGIN_LEFT = 42;
const MARGIN_RIGHT = 42;
const MARGIN_TOP = 36;
const MARGIN_BOTTOM = 42;
const SYSTEM_GAP = 10;
const SYSTEM_TOP_GAP = 14;
const CONTENT_WIDTH = A4_WIDTH - MARGIN_LEFT - MARGIN_RIGHT;

const layoutCandidates = [
  { scale: 1.0, preferredMeasuresPerLine: 3, minSpacing: 1.9, maxSpacing: 2.8 },
  { scale: 0.98, preferredMeasuresPerLine: 3, minSpacing: 1.8, maxSpacing: 2.65 },
  { scale: 0.96, preferredMeasuresPerLine: 4, minSpacing: 1.75, maxSpacing: 2.55 },
  { scale: 0.94, preferredMeasuresPerLine: 4, minSpacing: 1.65, maxSpacing: 2.45 },
];

async function main() {
  const outputDirs = buildOutputDirs(outputRoot, baseName);
  fs.rmSync(outputDirs.scorePagesDir, { recursive: true, force: true });
  for (const dir of Object.values(outputDirs)) {
    fs.mkdirSync(dir, { recursive: true });
  }

  const browser = await puppeteer.launch({
    headless: "new",
    args: ["--no-sandbox"],
  });

  try {
    const page = await browser.newPage();
    page.on("console", (msg) => console.log("[browser]", msg.text()));
    page.on("pageerror", (err) => console.error("[pageerror]", err.message));

    await page.setViewport({
      width: A4_WIDTH,
      height: A4_HEIGHT,
      deviceScaleFactor: 1,
    });

    await page.setContent(buildHtml({ abc, abcjsBundle }), { waitUntil: "load" });
    await page.waitForFunction("window.__RENDER_DONE__ === true", { timeout: 60000 });

    const renderInfo = await page.evaluate(() => window.__RENDER_INFO__);
    if (!renderInfo || renderInfo.error) {
      throw new Error(renderInfo?.error || "Unknown render error");
    }

    const pageHandles = await page.$$(".a4-page");
    if (!pageHandles.length) {
      throw new Error("No A4 pages were generated");
    }

    const pagePngPaths = [];
    for (let index = 0; index < pageHandles.length; index += 1) {
      const pagePath = path.join(
        outputDirs.scorePagesDir,
        `page_${String(index + 1).padStart(3, "0")}.png`,
      );
      await pageHandles[index].screenshot({ path: pagePath });
      pagePngPaths.push(pagePath);
    }

    const previewPath = path.join(outputDirs.previewDir, `${baseName}.png`);
    fs.copyFileSync(pagePngPaths[0], previewPath);

    const pdfPath = path.join(outputDirs.pdfDir, `${baseName}.pdf`);
    await page.emulateMediaType("screen");
    await page.pdf({
      path: pdfPath,
      printBackground: true,
      width: `${A4_WIDTH}px`,
      height: `${A4_HEIGHT}px`,
      margin: { top: "0px", right: "0px", bottom: "0px", left: "0px" },
      preferCSSPageSize: true,
    });

    const manifest = {
      score_id: baseName,
      input_abc_path: path.resolve(inputFile),
      page_count: pagePngPaths.length,
      preview_png_path: previewPath,
      pdf_path: pdfPath,
      page_png_paths: pagePngPaths,
      render_engine: "abcjs-one-svg-per-line-paged-png-pdf",
      layout: renderInfo.layout,
      warnings: renderInfo.warnings || [],
    };

    const manifestPath = path.join(outputDirs.manifestDir, `${baseName}.json`);
    fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2), "utf8");

    console.log(`Rendered pages: ${pagePngPaths.length}`);
    console.log(`Preview PNG: ${previewPath}`);
    console.log(`PDF: ${pdfPath}`);
    console.log(`Manifest: ${manifestPath}`);
  } finally {
    await browser.close();
  }
}

function buildOutputDirs(root, name) {
  const resolvedRoot = path.resolve(root);
  return {
    root: resolvedRoot,
    pagesDir: path.join(resolvedRoot, "pages"),
    scorePagesDir: path.join(resolvedRoot, "pages", name),
    previewDir: path.join(resolvedRoot, "preview"),
    pdfDir: path.join(resolvedRoot, "pdf"),
    manifestDir: path.join(resolvedRoot, "manifests"),
  };
}

function buildHtml({ abc, abcjsBundle }) {
  return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <script>${abcjsBundle}</script>
  <style>
    @page {
      size: ${A4_WIDTH}px ${A4_HEIGHT}px;
      margin: 0;
    }

    html, body {
      margin: 0;
      padding: 0;
      width: ${A4_WIDTH}px;
      background: #ffffff;
    }

    #source {
      visibility: hidden;
      position: absolute;
      left: 0;
      top: 0;
      width: ${CONTENT_WIDTH}px;
    }

    #pages {
      width: ${A4_WIDTH}px;
      background: #ffffff;
    }

    .a4-page {
      width: ${A4_WIDTH}px;
      height: ${A4_HEIGHT}px;
      box-sizing: border-box;
      padding: ${MARGIN_TOP}px ${MARGIN_RIGHT}px ${MARGIN_BOTTOM}px ${MARGIN_LEFT}px;
      background: #ffffff;
      overflow: hidden;
      break-after: page;
      page-break-after: always;
    }

    .a4-page:last-child {
      break-after: auto;
      page-break-after: auto;
    }

    .page-inner {
      width: ${CONTENT_WIDTH}px;
      background: #ffffff;
    }

    .system-svg {
      display: block;
      width: ${CONTENT_WIDTH}px;
      max-width: none;
      height: auto;
      margin: ${SYSTEM_TOP_GAP}px 0 ${SYSTEM_GAP}px 0;
      overflow: visible;
      background: #ffffff;
      font-family: Arial, sans-serif;
    }
  </style>
</head>
<body>
  <div id="source"></div>
  <div id="pages"></div>
  <script>
    (() => {
      try {
        const abc = ${JSON.stringify(abc)};
        const candidates = ${JSON.stringify(layoutCandidates)};
        const contentWidth = ${CONTENT_WIDTH};
        const availableHeight = ${A4_HEIGHT - MARGIN_TOP - MARGIN_BOTTOM};

        function renderSource(layout) {
          const source = document.getElementById("source");
          source.innerHTML = "";

          ABCJS.renderAbc("source", abc, {
            staffwidth: Math.floor(contentWidth / layout.scale),
            scale: layout.scale,
            print: true,
            add_classes: true,
            oneSvgPerLine: true,
            paddingtop: 0,
            paddingbottom: 8,
            paddingleft: 0,
            paddingright: 0,
            wrap: {
              minSpacing: layout.minSpacing,
              maxSpacing: layout.maxSpacing,
              preferredMeasuresPerLine: layout.preferredMeasuresPerLine,
              lastLineLimit: 3,
            },
          });

          const svgs = Array.from(source.querySelectorAll("svg"));
          if (!svgs.length) throw new Error("abcjs did not generate SVG systems");

          svgs.forEach((svg) => {
            removeVoiceLabels(svg);
            svg.classList.add("system-svg");
          });

          return svgs;
        }

        function getSvgIntrinsicSize(svg) {
          const viewBox = svg.getAttribute("viewBox");
          if (viewBox) {
            const parts = viewBox.trim().split(/\\s+/).map(Number);
            if (parts.length === 4) return { width: parts[2], height: parts[3] };
          }

          const widthAttr = Number.parseFloat(svg.getAttribute("width") || "");
          const heightAttr = Number.parseFloat(svg.getAttribute("height") || "");
          if (Number.isFinite(widthAttr) && Number.isFinite(heightAttr)) {
            return { width: widthAttr, height: heightAttr };
          }

          const box = svg.getBBox();
          return { width: box.width, height: box.height };
        }

        function displayHeight(svg) {
          const size = getSvgIntrinsicSize(svg);
          if (!size.width || !size.height) return 1;
          return (size.height * contentWidth) / size.width + ${SYSTEM_TOP_GAP} + ${SYSTEM_GAP};
        }

        function paginateSystems(svgs) {
          const pages = [];
          let current = [];
          let used = 0;

          for (const svg of svgs) {
            const height = displayHeight(svg);
            if (current.length && used + height > availableHeight) {
              pages.push(current);
              current = [];
              used = 0;
            }

            current.push(svg);
            used += height;
          }

          if (current.length) pages.push(current);
          return pages;
        }

        function evaluateLayout(layout) {
          const svgs = renderSource(layout);
          const pages = paginateSystems(svgs);
          const pageFill = pages.map((systems) => systems.reduce((sum, svg) => sum + displayHeight(svg), 0) / availableHeight);
          const lastFill = pageFill.length ? pageFill[pageFill.length - 1] : 0;

          let score = 0;
          score += pages.length * 1000;
          score += Math.max(0, 1.0 - layout.scale) * 900;
          score += Math.max(0, layout.scale - 1.0) * 120;
          score += Math.max(0, layout.preferredMeasuresPerLine - 3) * 120;
          if (pages.length > 1 && lastFill < 0.18) score += 160;

          return { layout, svgs, pages, score, lastFill };
        }

        function chooseBestLayout() {
          const evaluated = candidates.map(evaluateLayout);
          evaluated.sort((a, b) => a.score - b.score);

          const best = evaluated[0];
          const freshSvgs = renderSource(best.layout);
          const freshPages = paginateSystems(freshSvgs);

          return {
            layout: best.layout,
            svgs: freshSvgs,
            pages: freshPages,
            lastFill: best.lastFill,
          };
        }

        function renderPages(pages) {
          const container = document.getElementById("pages");
          container.innerHTML = "";

          pages.forEach((systems) => {
            const page = document.createElement("div");
            page.className = "a4-page";

            const inner = document.createElement("div");
            inner.className = "page-inner";

            systems.forEach((system) => {
              const clone = system.cloneNode(true);
              clone.classList.add("system-svg");
              inner.appendChild(clone);
            });

            page.appendChild(inner);
            container.appendChild(page);
          });
        }

        function removeVoiceLabels(svg) {
          const texts = Array.from(svg.querySelectorAll("text"));
          for (const text of texts) {
            const value = text.textContent ? text.textContent.trim() : "";
            if (value === "Voice") text.remove();
          }
        }

        const best = chooseBestLayout();
        renderPages(best.pages);

        window.__RENDER_INFO__ = {
          layout: {
            scale: best.layout.scale,
            preferredMeasuresPerLine: best.layout.preferredMeasuresPerLine,
            minSpacing: best.layout.minSpacing,
            maxSpacing: best.layout.maxSpacing,
            page_count: best.pages.length,
            last_fill: best.lastFill,
          },
          warnings: [],
        };
        window.__RENDER_DONE__ = true;
      } catch (error) {
        window.__RENDER_INFO__ = { error: error.stack || String(error) };
        window.__RENDER_DONE__ = true;
      }
    })();
  </script>
</body>
</html>`;
}

function keepOnlyFirstTitle(abc) {
  const lines = abc.split(/\r?\n/);
  let titleSeen = false;

  return lines.filter((line) => {
    if (!line.startsWith("T:")) return true;
    if (titleSeen) return false;
    titleSeen = true;
    return true;
  }).join("\n");
}

function prepareAbcForRendering(abc) {
  return abc
    .replace(/^(V:[^\n]*?)\s+(name|nm|sname|snm)="[^"]*"/gim, "$1")
    .replace(/^V:Voice\s*$/gim, "V:1");
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
