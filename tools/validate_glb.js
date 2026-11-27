const fs = require("fs");
const path = require("path");
const validator = require("./gv/node_modules/gltf-validator");

(async () => {
  const files = process.argv.slice(2);
  const out = [];
  for (const f of files) {
    const bytes = new Uint8Array(fs.readFileSync(f));
    const r = await validator.validateBytes(bytes, {
      uri: path.basename(f),
      maxIssues: 100,
    });
    out.push({
      file: path.basename(f),
      errors: r.issues.numErrors,
      warnings: r.issues.numWarnings,
      infos: r.issues.numInfos,
      messages: r.issues.messages.slice(0, 12).map((m) => ({
        severity: m.severity,
        code: m.code,
        message: m.message,
      })),
    });
  }
  console.log(JSON.stringify(out, null, 2));
})();
