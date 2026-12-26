// Tests for the backup.html core logic. Run: node test_backup_html.js
"use strict";
const fs = require("fs");
const assert = require("assert");
const html = fs.readFileSync(__dirname + "/backup.html", "utf8");
const Core = eval(html.match(/<script>([\s\S]*)<\/script>/)[1] + ";Core");

(async () => {
  const enc = new TextEncoder();
  const raw = new Map([
    ["owner-repo-abc/MEMORY.md", enc.encode("# memory\n")],
    ["owner-repo-abc/memory/people/cafe.md", enc.encode("note\n")],
    ["owner-repo-abc/chat-transcript.json", enc.encode("{}")],
  ]);
  const entries = Core.filterMemoryEntries(raw);
  assert.strictEqual(entries.length, 2);
  const zip = await Core.packageEntries(entries, "test");
  const {files, problems} = await Core.zipRead(
    zip.buffer.slice(zip.byteOffset, zip.byteOffset + zip.byteLength));
  assert.deepStrictEqual(problems, []);
  assert.deepStrictEqual(await Core.verifyPackage(files), []);
  assert.strictEqual(Core.normalizeArcname("memory\\people\\a.md"),
                     "memory/people/a.md");
  assert.strictEqual(Core.normalizeArcname("../evil.md"), null);
  await assert.rejects(
    Core.packageEntries(
      [["MEMORY.md", enc.encode("sk-1234567890abcdefghijklmnopqrstuv")]],
      "test"),
    /secret scan/);
  console.log("backup.html core tests OK");
})().catch(err => { console.error(err); process.exit(1); });
