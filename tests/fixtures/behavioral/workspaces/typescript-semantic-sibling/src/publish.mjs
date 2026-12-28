function toSubprocessArgs(normalized) {
  const args = ["publish", normalized.packageDir, "--access", normalized.access];
  if (normalized.dryRun) {
    args.push("--dry-run");
  }
  if (normalized.privateRegistry) {
    args.push("--registry", normalized.privateRegistry);
  }
  return args;
}

export function buildPublishArgs(options) {
  const baseOpts = {
    packageDir: options.packageDir,
    dryRun: Boolean(options.dryRun),
  };
  const access = options.access ?? "public";
  const normalized = { ...baseOpts, access };
  return toSubprocessArgs(normalized);
}

export function publishPackage(options, spawnCommand) {
  const args = buildPublishArgs(options);
  return spawnCommand("npm", args);
}
