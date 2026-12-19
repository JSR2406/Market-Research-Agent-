import { test } from "node:test";
import assert from "node:assert/strict";
import { inferBusiness, matchArea, osmLinks } from "../lib/localMarket.ts";

test("only a recognized, unambiguous city is selected", () => {
  assert.equal(matchArea("पुणे, महाराष्ट्र")?.id, "pune");
  assert.equal(matchArea("Maharashtra"), undefined);
  assert.equal(matchArea("Pune or Nagpur"), undefined);
});
test("category inference uses offering as well as business description", () => {
  assert.equal(inferBusiness("Shop / stall", "tea stall"), "food");
  assert.equal(inferBusiness("tailoring shop"), "service");
  assert.equal(inferBusiness("dairy"), "farm");
});
test("bounds include public center and links carry coarse precision", () => {
  const result = osmLinks(18.520124, 73.85721, 1000);
  assert.equal(new URL(result.embed).searchParams.get("marker"), "18.52,73.857");
  assert.equal(new URL(result.full).origin, "https://www.openstreetmap.org");
  assert.equal(osmLinks(NaN, 73, 500), null);
  assert.equal(osmLinks(18, 181, 500), null);
  assert.equal(osmLinks(18, 73, 5000), null);
});
