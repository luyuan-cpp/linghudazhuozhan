// Run the real Unity JS bridge against SDK stubs. No network or credentials.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const source = fs.readFileSync(path.resolve(__dirname, "../client/Assets/Plugins/WebGL/LinghuSocketBridge.jslib"), "utf8");
const bridge = {};
const memory = [null];
const context = {
  Module: {}, LibraryManager: { library: bridge }, mergeInto: Object.assign,
  UTF8ToString: value => value,
  lengthBytesUTF8: value => Buffer.byteLength(value),
  _malloc: () => memory.push(null) - 1,
  stringToUTF8: (value, ptr, size) => {
    assert.equal(size, Buffer.byteLength(value) + 1);
    memory[ptr] = value;
  }
};
vm.runInNewContext(source, context);
const poll = () => memory[bridge.LinghuLogin_Poll()];
let first, second;
context.wx = {login: handlers => {first = handlers;}};
context.tt = {login: handlers => {second = handlers;}};
bridge.LinghuLogin_Begin("minigame_wechat");
assert.equal(poll(), null);
bridge.LinghuLogin_Begin("minigame_douyin");
first.success({code:"stale"});
assert.equal(poll(), null);
second.success({code:"new"});
second.fail();
assert.equal(poll(), "new");
assert.equal(poll(), null);
bridge.LinghuLogin_Begin("minigame_wechat");
first.success({code:"wx-code"});
assert.equal(poll(), "wx-code");
bridge.LinghuLogin_Begin("minigame_douyin");
second.fail();
assert.equal(poll(), "");
delete context.wx;
bridge.LinghuLogin_Begin("minigame_wechat");
assert.equal(poll(), "");
console.log("CHANNEL_BRIDGE_OK");
