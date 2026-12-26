const assert = require("node:assert/strict");
const vm = require("node:vm");
const code = require("node:fs").readFileSync("scripts/steam-dns.js", "utf8");
const apply = vm.runInNewContext(code + "\nmain");
const expected = {"dl.steam.clngaa.com": "system", "xz.pphimalayanrt.com": "system"};
for (const config of [{}, {dns: {enable: true, "nameserver-policy": {"example.org": "local", "dl.steam.clngaa.com": "old"}}, rules: ["MATCH,DIRECT"]}]) {
  const copy = structuredClone(config);
  copy.dns ??= {};
  copy.dns["nameserver-policy"] = {...copy.dns["nameserver-policy"], ...expected};
  assert.deepEqual(JSON.parse(JSON.stringify(apply(apply(config)))), copy);
}
