// Browser smoke test against a locally running Next.js production build.
// Requires playwright and a Chromium executable (CHROMIUM_PATH if not on default path).
import { chromium } from "playwright";
import assert from "node:assert/strict";

(async () => {
  const browser = await chromium.launch({ ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}), headless: true, args: ["--no-sandbox", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] });
  try {
    const context = await browser.newContext({ permissions: ["microphone"] });
    const page = await context.newPage();
    const calls = [];
    const text = "How can I prepare my business documents?";
    const reply = "Start by organizing your business records.";
    const evidenceReply = 'The language model is unavailable. Retrieved public source excerpts only, not a generated recommendation:\n\nRBI financial diary: “keep a record of their income and expenses”.\nSource: https://rbi.org.in/Scripts/NotificationUser.aspx?Id=7844';
    let chatReply = reply;
    let rejectChat = false;
    const wav = Buffer.alloc(44 + 3200);
    wav.write("RIFF", 0); wav.writeUInt32LE(wav.length - 8, 4); wav.write("WAVEfmt ", 8);
    wav.writeUInt32LE(16, 16); wav.writeUInt16LE(1, 20); wav.writeUInt16LE(1, 22);
    wav.writeUInt32LE(16000, 24); wav.writeUInt32LE(32000, 28); wav.writeUInt16LE(2, 32); wav.writeUInt16LE(16, 34);
    wav.write("data", 36); wav.writeUInt32LE(3200, 40);
    const cors = { "access-control-allow-origin": "*", "access-control-allow-methods": "GET,POST,OPTIONS", "access-control-allow-headers": "*" };
    let rejectTranscription = false;
    let expectedLanguage = "en-IN";
    await page.route("**/api/**", async route => {
      const request = route.request();
      const path = new URL(request.url()).pathname;
      if (request.method() === "OPTIONS") return route.fulfill({ status: 204, headers: cors });
      if (path === "/api/voice/livekit-token") throw new Error("LiveKit unexpectedly called");
      if (path === "/api/voice/transcribe") {
        calls.push(path);
        assert.ok(request.postDataBuffer().length > 100, "recorded audio should not be empty");
        assert.ok(request.postDataBuffer().includes(Buffer.from(expectedLanguage)));
        return route.fulfill({ status: rejectTranscription ? 503 : 200, headers: cors, json: { text } });
      }
      if (path === "/api/chat") {
        calls.push(path);
        const body = request.postDataJSON();
        assert.equal(body.message, text);
        assert.equal(body.voice, true);
        assert.equal(body.voice_language, expectedLanguage);
        assert.ok(body.session_id, "voice must share a chat session");
        assert.ok(body.intake && typeof body.intake === "object");
        return route.fulfill({ status: rejectChat ? 503 : 200, headers: cors, json: rejectChat ? { detail: "Voice advisor unavailable; please retry later." } : { reply: chatReply } });
      }
      if (path === "/api/voice/speak") {
        calls.push(path);
        assert.equal(request.postDataJSON().text, chatReply.replace(/https?:\/\/[^\s)]+/g, "").replace(/Source:\s*(?=\n|$)/gi, "").trim());
        assert.equal(request.postDataJSON().language_code, expectedLanguage);
        return route.fulfill({ status: 200, headers: { ...cors, "content-type": "audio/wav" }, body: wav });
      }
      return route.fulfill({ status: 200, headers: cors, json: { messages: [] } });
    });
    await page.goto(process.env.VOICE_TEST_URL || "http://localhost:3100/advisor");
    await page.getByRole("button", { name: "Start Voice" }).click();
    await page.getByRole("button", { name: "Stop & Ask" }).waitFor();
    await page.waitForTimeout(500);
    await page.getByRole("button", { name: "Stop & Ask" }).click();
    await page.locator("audio[controls]").waitFor();
    await page.getByText(reply, { exact: true }).waitFor();
    assert.deepEqual(calls, ["/api/voice/transcribe", "/api/chat", "/api/voice/speak"]);
    await page.getByLabel("Project language").first().selectOption("mr");
    expectedLanguage = "mr-IN";
    await page.waitForFunction(() => document.documentElement.lang === "mr");
    await page.getByRole("button", { name: "Start Voice" }).click();
    await page.getByRole("button", { name: "Stop & Ask" }).waitFor();
    await page.waitForTimeout(500);
    await page.getByRole("button", { name: "Stop & Ask" }).click();
    await page.locator("audio[controls]").waitFor();
    assert.deepEqual(calls.slice(3), ["/api/voice/transcribe", "/api/chat", "/api/voice/speak"]);
    await page.getByLabel("Project language").first().selectOption("en");
    expectedLanguage = "en-IN";
    rejectTranscription = true;
    await page.getByRole("button", { name: "Start Voice" }).click();
    await page.getByRole("button", { name: "Stop & Ask" }).waitFor();
    await page.waitForTimeout(500);
    await page.getByRole("button", { name: "Stop & Ask" }).click();
    await page.getByRole("alert").filter({ hasText: "Could not connect to the voice advisor" }).waitFor();
    assert.equal(calls.filter(path => path === "/api/chat").length, 2);
    assert.equal(await page.getByRole("button", { name: "Start Voice" }).isEnabled(), true);
    rejectTranscription = false;
    rejectChat = true;
    const before503 = calls.length;
    await page.getByRole("button", { name: "Start Voice" }).click();
    await page.getByRole("button", { name: "Stop & Ask" }).waitFor();
    await page.waitForTimeout(500);
    await page.getByRole("button", { name: "Stop & Ask" }).click();
    await page.getByRole("alert").filter({ hasText: "Could not connect to the voice advisor" }).waitFor();
    assert.deepEqual(calls.slice(before503), ["/api/voice/transcribe", "/api/chat"]);
    assert.equal(await page.locator("audio[controls]").count(), 0);
    rejectChat = false;
    chatReply = evidenceReply;
    const beforeEvidence = calls.length;
    await page.getByRole("button", { name: "Start Voice" }).click();
    await page.getByRole("button", { name: "Stop & Ask" }).waitFor();
    await page.waitForTimeout(500);
    await page.getByRole("button", { name: "Stop & Ask" }).click();
    await page.locator("audio[controls]").waitFor();
    await page.getByText("The language model is unavailable.", { exact: false }).waitFor();
    await page.getByRole("link", { name: "https://rbi.org.in/Scripts/NotificationUser.aspx?Id=7844" }).waitFor();
    assert.deepEqual(calls.slice(beforeEvidence), ["/api/voice/transcribe", "/api/chat", "/api/voice/speak"]);
    console.log("PASS: microphone → STT → model or retrieved source → TTS; explicit 503 never synthesized; source link remains clickable and label spoken; no LiveKit.");
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
