import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { moveExistingRenderTargets, renderTargets } from "../src/core/render-targets.js";

test("renderTargets lists the master file or one file per stem", () => {
  const dir = path.resolve("/renders");
  assert.deepEqual(renderTargets({ dir, name: "mix" }), [path.join(dir, "mix.wav")]);
  assert.deepEqual(renderTargets({ dir, name: "v2", stems: ["SSO SVN v2", "A/B"] }),
    [path.join(dir, "v2_SSO SVN v2.wav"), path.join(dir, "v2_A_B.wav")]);
  assert.deepEqual(renderTargets({ dir: "relative/renders", name: "mix" }), []);
});

test("moveExistingRenderTargets moves only existing targets aside and never deletes", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "rm-render-"));
  fs.writeFileSync(path.join(dir, "v2_SSO SVN v2.wav"), "old");
  fs.writeFileSync(path.join(dir, "v2_other.wav"), "keep");
  const moved = moveExistingRenderTargets({ type: "render_audio", dir, name: "v2", stems: ["SSO SVN v2", "SSO SVN v2 N"] },
    new Date("2026-11-25T09:00:00Z"));
  assert.equal(moved.length, 1);
  assert.equal(fs.existsSync(path.join(dir, "v2_SSO SVN v2.wav")), false);
  assert.equal(fs.readFileSync(moved[0].to, "utf8"), "old");
  assert.match(moved[0].to, /_reemplazados/);
  assert.equal(fs.readFileSync(path.join(dir, "v2_other.wav"), "utf8"), "keep");
  assert.deepEqual(moveExistingRenderTargets({ type: "render_audio", dir, name: "v2", stems: ["SSO SVN v2"] }), []);
  fs.rmSync(dir, { recursive: true, force: true });
});
