"use strict";

const fs = require("fs");
const path = require("path");
const { Mumpix } = require("mumpix");

async function main() {
  const dbPath = process.argv[2];
  if (!dbPath) throw new Error("mumpix trace bridge requires a database path");
  process.env.MUMPIX_LICENSE_WATERMARK_PATH ||= path.join(path.dirname(dbPath), ".mumpix-license-watermark.json");
  const input = fs.readFileSync(0, "utf8");
  const event = JSON.parse(input);
  const payload = event.payload || {};
  const project = payload.project || {};
  const db = await Mumpix.open(dbPath, { consistency: "eventual", telemetry: false });
  try {
    const result = await db.remember(JSON.stringify(event), {
      workspace: "wydcode-cross-project-traces",
      repo: project.repository_name || project.project_scope_id || "unknown",
      source: "wydcode:validated-fix-trace",
      ts: Date.parse(event.timestamp) || Date.now(),
    });
    process.stdout.write(JSON.stringify({ ok: true, record_id: String(result.id), consistency: result.consistency }));
  } finally {
    await db.close();
  }
}

main().catch((error) => {
  process.stderr.write(String(error && error.stack ? error.stack : error));
  process.exitCode = 1;
});
