import assert from "node:assert/strict";
import { test } from "node:test";
import { soma } from "../src/biblioteca.js";

test("soma todos os valores", () => {
  assert.equal(soma([2, 3, 5]), 10);
});
