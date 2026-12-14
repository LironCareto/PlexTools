/* Synthetic regression checks; run with Node.js. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const gate = new Function("return (" + fs.readFileSync(path.join(__dirname, "../scripts/api_preflight.js"), "utf8") + ")")();
const entry = {path: "example.txt", mode: "100644", type: "blob", content: "safe"};
const message = "Synthetic change";
const rule = "example-private-marker";
const original = {...entry};
const prepared = gate.prepare([original], [message], [rule]);
original.content = rule;
assert.equal(prepared.entries[0].content, "safe");
assert.ok(Object.isFrozen(prepared.entries[0]));
assert.ok(Object.isFrozen(prepared.messages));
for (const bad of [
    {...entry, path: "example.review.json"},
    {...entry, path: "../example.txt"},
    {...entry, content: "\0"},
    {...entry, content: "192." + "168.0.1"},
    {...entry, content: "gh" + "p_" + "x".repeat(36)},
    {...entry, content: "-----BEGIN " + "PRIVATE KEY-----"},
    {...entry, content: "pass" + "word = " + "'example-value'"},
    {...entry, content: "/ho" + "me/example/file"},
    {...entry, content: rule.toUpperCase()},
    {...entry, path: rule + ".txt"},
    {...entry, mode: "120000"},
    {...entry, sha: "example"}
]) {
    assert.throws(() => gate.prepare([bad], [message], [rule]), /Publication blocked/);
}
assert.throws(() => gate.prepare([entry], [rule], [rule]), /Publication blocked/);
assert.throws(() => gate.prepare([entry, entry], [message], []), /Publication blocked/);
assert.throws(() => gate.prepare([entry], [], []), /Publication blocked/);
assert.throws(() => gate.prepare([entry], [message], [""]), /Publication blocked/);
console.log("API preflight tests passed.");
