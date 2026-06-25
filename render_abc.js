const fs = require("fs");
const path = require("path");
const PDFDocument = require("pdfkit");
const SVGtoPDF = require("svg-to-pdfkit");
const { JSDOM } = require("jsdom");
const abcjs = require("abcjs");
const sharp = require("sharp");

async function main() {
  const inputPath = process.argv[2];
  const outputRoot = process.argv[3];
  const baseName = process.argv[4];

  if (!inputPath || !outputRoot || !baseName) {
    throw new Error(
      "Usage: node render_abc.js input.abc output/rendered_scores base_name"
    );
  }

  if (!fs.existsSync(inputPath)) {
    throw new Error(`Input ABC file not found: ${inputPath}`);
  }

  const pngDir = path.join(outputRoot, "png");
  const svgDir = path.join(outputRoot, "svg");
  const pdfDir = path.join(outputRoot, "pdf");

  fs.mkdirSync(pngDir, { recursive: true });
  fs.mkdirSync(svgDir, { recursive: true });
  fs.mkdirSync(pdfDir, { recursive: true });

  const pngOutputPath = path.join(pngDir, `${baseName}.png`);
  const svgOutputPath = path.join(svgDir, `${baseName}.svg`);
  const pdfOutputPath = path.join(pdfDir, `${baseName}.pdf`);

  const rawAbc = fs.readFileSync(inputPath, "utf8");

  const abc = prepareAbcForRendering(
    keepOnlyFirstTitle(rawAbc)
  );

  const dom = new JSDOM(`
    <!DOCTYPE html>
    <html>
      <head>
        <style>
          body {
            margin: 0;
            padding: 0;
            background: white;
          }

          #paper {
            background: white;
          }

          svg {
            background: white;
            font-family: Arial, sans-serif;
          }
        </style>
      </head>
      <body>
        <div id="paper"></div>
      </body>
    </html>
  `);

  global.window = dom.window;
  global.document = dom.window.document;
  global.navigator = dom.window.navigator;

  const paper = document.getElementById("paper");

  abcjs.renderAbc(paper, abc, {
    staffwidth: 1150,
    scale: 1.0,
    add_classes: true,
    responsive: "resize",

    paddingtop: 30,
    paddingbottom: 30,
    paddingleft: 80,
    paddingright: 40,
  });

  const svg = paper.querySelector("svg");

  if (!svg) {
    throw new Error("abcjs did not generate an SVG.");
  }

  svg.setAttribute("style", "background: white;");

  removeVoiceLabels(svg);

  const svgText = cleanSvg(svg.outerHTML);

  fs.writeFileSync(svgOutputPath, svgText, "utf8");

  await sharp(Buffer.from(svgText))
    .flatten({ background: "#ffffff" })
    .png()
    .toFile(pngOutputPath);

  await writePdfFromSvg(svgText, pdfOutputPath);

  console.log(`Rendered PNG: ${pngOutputPath}`);
  console.log(`Rendered SVG: ${svgOutputPath}`);
  console.log(`Rendered PDF: ${pdfOutputPath}`);
}

function writePdfFromSvg(svgText, pdfOutputPath) {
  return new Promise((resolve, reject) => {
    const dimensions = getSvgDimensions(svgText);

    const margin = 40;
    const pageWidth = dimensions.width + margin * 2;
    const pageHeight = dimensions.height + margin * 2;

    const doc = new PDFDocument({
      size: [pageWidth, pageHeight],
      margin,
    });

    const stream = fs.createWriteStream(pdfOutputPath);

    stream.on("finish", resolve);
    stream.on("error", reject);

    doc.pipe(stream);

    SVGtoPDF(doc, svgText, margin, margin, {
      width: dimensions.width,
      height: dimensions.height,
      preserveAspectRatio: "xMinYMin meet",
    });

    doc.end();
  });
}

function getSvgDimensions(svgText) {
  const widthMatch = svgText.match(/\swidth="([\d.]+)(?:px)?"/i);
  const heightMatch = svgText.match(/\sheight="([\d.]+)(?:px)?"/i);

  if (widthMatch && heightMatch) {
    return {
      width: Number(widthMatch[1]),
      height: Number(heightMatch[1]),
    };
  }

  const viewBoxMatch = svgText.match(/\sviewBox="([\d.\-\s]+)"/i);

  if (viewBoxMatch) {
    const parts = viewBoxMatch[1].trim().split(/\s+/).map(Number);

    if (parts.length === 4) {
      return {
        width: parts[2],
        height: parts[3],
      };
    }
  }

  return {
    width: 1200,
    height: 900,
  };
}

function keepOnlyFirstTitle(abc) {
  const lines = abc.split(/\r?\n/);
  let titleSeen = false;

  return lines
    .filter((line) => {
      if (!line.startsWith("T:")) {
        return true;
      }

      if (titleSeen) {
        return false;
      }

      titleSeen = true;
      return true;
    })
    .join("\n");
}

function prepareAbcForRendering(abc) {
  return abc
    .replace(/^(V:[^\n]*?)\s+(name|nm|sname|snm)="[^"]*"/gim, "$1")
    .replace(/^V:Voice\s*$/gim, "V:1");
}

function removeVoiceLabels(svg) {
  const texts = Array.from(svg.querySelectorAll("text"));

  for (const text of texts) {
    const content = text.textContent?.trim();

    if (content === "Voice") {
      text.remove();
    }
  }
}

function cleanSvg(svgText) {
  return svgText
    .replace(/&nbsp;/g, "&#160;")
    .replace(/&amp;nbsp;/g, "&#160;")
    .replace(/&copy;/g, "&#169;")
    .replace(/&reg;/g, "&#174;");
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});