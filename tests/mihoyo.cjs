const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const read = name => fs.readFileSync("scripts/" + name + "-dns.js", "utf8");
const hyp = read("mihoyo");
const steam = read("steam");
const block = hyp.match(/\/\/ BEGIN miHoYo DNS[\s\S]*?\/\/ END miHoYo DNS/)[0];
const merged = steam.replace("return config;", block + "\n  return config;");
const run = code => vm.runInNewContext(code + "\nmain");
const hosts = ["yuanshen", "bhsr", "juequling", "hygxbgd"];
for (const code of [hyp, merged]) {
  const apply = run(code);
  for (const config of [{}, {dns: {enable: true, "nameserver-policy": {
    "example.org": "local", "autopatchcn.yuanshen.com": "old",
    "dl.steam.clngaa.com": "custom"
  }}, rules: ["MATCH,DIRECT"]}]) {
    const expected = structuredClone(config);
    if (code === merged) run(steam)(expected);
    expected.dns ??= {};
    const policy = expected.dns["nameserver-policy"] ??= {};
    for (const host of hosts) policy["autopatchcn." + host + ".com"] = "system";
    assert.deepEqual(JSON.parse(JSON.stringify(apply(apply(config)))), JSON.parse(JSON.stringify(expected)));
  }
}
