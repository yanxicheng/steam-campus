// Clash Verge Rev subscription script. Keep existing settings outside these two keys.
function main(config) {
  const dns = config.dns || (config.dns = {});
  const policy = dns["nameserver-policy"] || (dns["nameserver-policy"] = {});
  policy["dl.steam.clngaa.com"] = "system";
  policy["xz.pphimalayanrt.com"] = "system";
  return config;
}
