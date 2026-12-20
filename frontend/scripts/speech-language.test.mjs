import assert from "node:assert/strict";
import { test } from "node:test";
import { speechLang } from "../lib/speech.ts";

test("browser audio uses the selected Indian language or a safe fallback", () => {
  for (const locale of ["en", "hi", "mr", "ta", "or"]) assert.equal(speechLang(locale), locale + "-IN");
  for (const invalid of ["", "en-US", "not a locale"]) assert.equal(speechLang(invalid), "en-IN");
});
