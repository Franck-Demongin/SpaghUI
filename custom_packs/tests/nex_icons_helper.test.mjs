// Node helper tests for shared/icons.js (PRD-036 T01).
import assert from "node:assert/strict";
import { iconName, iconUrl, iconStylesUrl } from "../nex/web/shared/icons.js";

assert.equal(iconName("send"), "send");
assert.equal(iconName("chevron-left"), "chevron-left");
assert.equal(iconName(" icon-24 "), "icon-24");
for (const bad of ["", "../send", "Send", "send_2", "a/b", "a b", "-x", "x-", null]) {
  assert.throws(() => iconName(bad), TypeError, `expected invalid icon name rejection: ${String(bad)}`);
}
assert.match(iconUrl("send"), /\/web\/assets\/icons\/send\.svg$/);
assert.match(iconUrl("chevron-left"), /\/web\/assets\/icons\/chevron-left\.svg$/);
assert.match(iconStylesUrl(), /\/web\/assets\/icons\/icons\.css$/);
assert.throws(() => iconUrl("../secret"), TypeError);
console.log("icons helper tests OK");
