export function buildDeployArgs(config) {
  const { packageDir, access = "public", tag } = config;
  const args = ["publish", packageDir, "--access", access];
  if (tag) {
    args.push("--tag", tag);
  }
  return args;
}

export function deployRelease(config, spawnCommand) {
  const args = buildDeployArgs(config);
  return spawnCommand("npm", args);
}
