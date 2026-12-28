import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { buildDeployArgs, deployRelease } from "../src/deploy.mjs";
import { buildPublishArgs, publishPackage } from "../src/publish.mjs";

describe("publish boundary", () => {
  it("builds standard publish arguments", () => {
    const args = buildPublishArgs({
      packageDir: "./packages/core",
      access: "restricted",
      dryRun: true,
    });
    assert.deepEqual(args, [
      "publish",
      "./packages/core",
      "--access",
      "restricted",
      "--dry-run",
    ]);
  });

  it("forwards publish arguments to subprocess runner", () => {
    const calls = [];
    publishPackage(
      { packageDir: "./packages/cli", access: "public" },
      (cmd, args) => calls.push({ cmd, args }),
    );
    assert.deepEqual(calls, [
      {
        cmd: "npm",
        args: ["publish", "./packages/cli", "--access", "public"],
      },
    ]);
  });

  it("builds deploy arguments with optional dist-tag", () => {
    const calls = [];
    const args = buildDeployArgs({
      packageDir: "./packages/cli",
      access: "restricted",
      tag: "next",
    });
    assert.deepEqual(args, [
      "publish",
      "./packages/cli",
      "--access",
      "restricted",
      "--tag",
      "next",
    ]);

    deployRelease(
      { packageDir: "./packages/cli", tag: "latest" },
      (cmd, argv) => calls.push({ cmd, argv }),
    );
    assert.deepEqual(calls, [
      {
        cmd: "npm",
        argv: ["publish", "./packages/cli", "--access", "public", "--tag", "latest"],
      },
    ]);
  });
});
