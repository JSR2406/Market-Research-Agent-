import fs from "node:fs";
import ts from "typescript";
const source = fs.readFileSync(new URL("../lib/i18n.tsx", import.meta.url), "utf8");
const tree = ts.createSourceFile("i18n.tsx", source, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
const dict = {};
for (const stmt of tree.statements) {
  if (!ts.isVariableStatement(stmt)) continue;
  for (const decl of stmt.declarationList.declarations) {
    if (decl.name.getText(tree) !== "EN" || !ts.isObjectLiteralExpression(decl.initializer)) continue;
    for (const prop of decl.initializer.properties) {
      if (!ts.isPropertyAssignment(prop) || !ts.isStringLiteral(prop.name) || !ts.isStringLiteral(prop.initializer)) throw new Error("EN dictionary requires literal strings");
      dict[prop.name.text] = prop.initializer.text;
    }
  }
}
if (Object.keys(dict).length < 500) throw new Error("Incomplete English dictionary");
const chunks = [];
let chunk = {}, size = 0;
for (const [key, value] of Object.entries(dict)) {
  const cost = value.length + 12;
  if (size + cost > 1550 && size) { chunks.push(chunk); chunk = {}; size = 0; }
  chunk[key] = value; size += cost;
}
if (size) chunks.push(chunk);
const version = (await import("node:crypto")).createHash("sha256").update(JSON.stringify(chunks)).digest("hex").slice(0, 12);
const data = { version, chunks };
fs.writeFileSync(new URL("../../backend/core/ui_dictionary.json", import.meta.url), JSON.stringify(data, null, 2) + "\n");
fs.writeFileSync(new URL("../lib/uiDictionaryVersion.json", import.meta.url), JSON.stringify({ version, count: chunks.length }) + "\n");
console.log(Object.keys(dict).length, "strings;", chunks.length, "batches");
