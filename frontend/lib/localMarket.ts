export type Business = "food" | "retail" | "service" | "farm" | "other";
export type Goal = "customers" | "location" | "supplies";

// Public demonstration centers, not automatically inferred pin locations.
export const areas = [
  { id: "pune", label: "Pune, Maharashtra", match: /pune|पुणे|पूना/iu, lat: 18.520, lon: 73.857 },
  { id: "nagpur", label: "Nagpur, Maharashtra", match: /nagpur|नागपुर|नागपूर/iu, lat: 21.146, lon: 79.089 },
  { id: "indore", label: "Indore, Madhya Pradesh", match: /indore|इंदौर|इन्दौर/iu, lat: 22.720, lon: 75.858 },
  { id: "jaipur", label: "Jaipur, Rajasthan", match: /jaipur|जयपुर/iu, lat: 26.912, lon: 75.787 },
  { id: "lucknow", label: "Lucknow, Uttar Pradesh", match: /lucknow|लखनऊ/iu, lat: 26.847, lon: 80.946 },
  { id: "bengaluru", label: "Bengaluru, Karnataka", match: /bangalore|bengaluru|बेंगलुरु|ಬೆಂಗಳೂರು/iu, lat: 12.972, lon: 77.595 },
  { id: "chennai", label: "Chennai, Tamil Nadu", match: /chennai|चेन्नई|சென்னை/iu, lat: 13.083, lon: 80.270 },
  { id: "guwahati", label: "Guwahati, Assam", match: /guwahati|gauhati|गुवाहाटी|গুৱাহাটী/iu, lat: 26.184, lon: 91.746 },
];

export function matchArea(location = "") {
  const candidates = areas.filter(a => a.match.test(location));
  return candidates.length === 1 ? candidates[0] : undefined;
}

export function inferBusiness(business = "", offering = ""): Business {
  const detail = business + " " + offering;
  if (/farm|dairy|cattle|poultry|kheti|खेती|डेयरी|शेती/i.test(detail)) return "farm";
  if (/cafe|café|restaurant|food|snacks|tea stall|bakery|खाना|चाय|हॉटेल/i.test(detail)) return "food";
  if (/service|salon|tailor|repair|tuition|सिलाई|शिंपी|मरम्मत/i.test(detail)) return "service";
  if (/kirana|grocery|retail|shop|किराना|किराणा|दुकान/i.test(detail)) return "retail";
  return "other";
}

export function osmLinks(latitude: number, longitude: number, radius: number) {
  if (!Number.isFinite(latitude) || Math.abs(latitude) > 85
    || !Number.isFinite(longitude) || Math.abs(longitude) > 180
    || ![500, 1000, 2000].includes(radius)) return null;
  const lat = Number(latitude.toFixed(3));
  const lon = Number(longitude.toFixed(3));
  const dy = radius / 111320;
  const dx = dy / Math.cos(lat * Math.PI / 180);
  const bbox = [Math.max(-180, lon - dx), Math.max(-85.05, lat - dy),
    Math.min(180, lon + dx), Math.min(85.05, lat + dy)];
  const osm = "https://www.openstreetmap.org";
  const params = new URLSearchParams({ bbox: bbox.join(","), layer: "mapnik", marker: lat + "," + lon });
  const zoom = radius === 500 ? 16 : radius === 1000 ? 15 : 14;
  return { lat, lon, embed: osm + "/export/embed.html?" + params,
    full: osm + "/?mlat=" + lat + "&mlon=" + lon + "#map=" + zoom + "/" + lat + "/" + lon };
}
