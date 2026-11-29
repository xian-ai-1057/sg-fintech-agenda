#!/usr/bin/env node
/* GitHub Pages 部署用：把 index.html 裡的 <script type="text/babel"> 預先轉成一般 JS，
   拿掉瀏覽器端的 Babel（約 3 MB，手機上轉譯要好幾秒）。

   原始碼照舊不需要建置：本機用 `python3 -m http.server` 開 index.html 仍是瀏覽器即時轉譯。
   只有部署時由 .github/workflows/pages.yml 執行：

     npm install --no-save --prefix "$RUNNER_TEMP/esb" esbuild@0.24.2
     NODE_PATH="$RUNNER_TEMP/esb/node_modules" node scripts/build_pages.cjs _site

   會把整個 repo（排除 .git、.github、node_modules 與輸出資料夾本身）複製到輸出資料夾，
   再覆寫其中的 index.html。archive/2025 是凍結的舊站，原樣複製、不轉譯。 */
const fs = require("fs");
const path = require("path");
const esbuild = require("esbuild");

const root = path.resolve(__dirname, "..");
const out = path.resolve(process.argv[2] || "_site");
const SKIP = new Set([".git", ".github", "node_modules", "__pycache__", ".pytest_cache", path.basename(out)]);

function copyTree(src, dst) {
  fs.mkdirSync(dst, { recursive: true });
  for (const ent of fs.readdirSync(src, { withFileTypes: true })) {
    if (src === root && SKIP.has(ent.name)) continue;
    const a = path.join(src, ent.name), b = path.join(dst, ent.name);
    if (ent.isDirectory()) copyTree(a, b);
    else if (ent.isFile()) fs.copyFileSync(a, b);
  }
}

function compile(html) {
  let blocks = 0;
  html = html.replace(/<script type="text\/babel">([\s\S]*?)<\/script>/g, (_, code) => {
    blocks++;
    const js = esbuild.transformSync(code, { loader: "jsx", jsx: "transform", target: "es2019" }).code;
    if (/<\/script/i.test(js)) throw new Error("compiled block contains </script>");
    return "<script>\n" + js + "</script>";
  });
  const before = html.length;
  html = html.replace(/[ \t]*<script src="[^"]*@babel\/standalone[^"]*"[^>]*><\/script>\n?/, "");
  if (!blocks) throw new Error("no text/babel blocks found in index.html");
  if (html.length === before) throw new Error("Babel standalone <script> tag not found");
  if (/text\/babel/.test(html.replace(/\/\*[\s\S]*?\*\//g, ""))) throw new Error("text/babel left after compile");
  return { html, blocks };
}

copyTree(root, out);
const { html, blocks } = compile(fs.readFileSync(path.join(root, "index.html"), "utf8"));
fs.writeFileSync(path.join(out, "index.html"), html);
console.log(`compiled ${blocks} text/babel block(s) -> ${path.relative(process.cwd(), out) || out}/index.html`);
