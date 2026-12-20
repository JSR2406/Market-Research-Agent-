import { test } from "node:test";
import assert from "node:assert/strict";
import { inferBusiness, matchArea, osmLinks, marketPlan, parseNearby, parsePublicMapLink } from "../lib/localMarket.ts";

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

test("regional advice and map category come from explicit choices", () => {
  assert.deepEqual(marketPlan("farm", "supplies", "rural"), {
    category: "produce", checks: ["local.action.farmSupplies", "local.check.farm", "local.areaCheck.rural"],
  });
  assert.equal(marketPlan("food", "customers", "residential").category, "food");
  assert.equal(marketPlan("food", "location", "commercial").category, "transport");
  assert.equal(marketPlan("other", "customers", "unknown").category, null);
});

test("accepts only valid public coordinates in OpenStreetMap share links", () => {
  assert.equal(parsePublicMapLink("https://www.openstreetmap.org/?mlat=18.52011&mlon=73.85721")?.lat, 18.52);
  assert.equal(parsePublicMapLink("https://www.openstreetmap.org/#map=14/26.912/75.787")?.lon, 75.787);
  assert.equal(parsePublicMapLink("https://www.openstreetmap.org/?mlat=26.912"), null);
  assert.equal(parsePublicMapLink("https://www.openstreetmap.org.example/#map=14/26.912/75.787"), null);
  assert.equal(parsePublicMapLink("https://www.openstreetmap.org/#map=14/95/75.787"), null);
});

test("the UI rejects invalid provider data without rendering outside links", () => {
  const meta = { limited: false, fetched_at: "2026-01-01T00:00:00Z" };
  const place = { name: "Cafe", source_url: "https://www.openstreetmap.org/node/10", distance_m: 10 };
  assert.equal(parseNearby({ ...meta, places: [place] })?.places.length, 1);
  assert.equal(parseNearby({ ...meta, places: [{ ...place, source_url: "https://example.org" }] }), null);
  assert.equal(parseNearby({ ...meta, places: null }), null);
  assert.equal(parseNearby({ ...meta, fetched_at: "bad", places: [] }), null);
});
