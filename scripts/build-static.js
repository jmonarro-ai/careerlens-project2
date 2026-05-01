const fs = require("fs");
const path = require("path");

const root = process.cwd();
const out = path.join(root, "public");

fs.rmSync(out, { recursive: true, force: true });
fs.mkdirSync(out, { recursive: true });

for (const file of [
  "index.html",
  "README.md",
  "CareerLens_Project2_Deck.pptx",
  "CareerLens_Alex_Mane_Resume_Demo.pdf",
]) {
  const source = path.join(root, file);
  if (fs.existsSync(source)) {
    fs.copyFileSync(source, path.join(out, file));
  }
}
