// Clash Verge Rev subscription script. Merge only the marked block into an existing main(config).
function main(config) {
  // BEGIN miHoYo DNS
  {
    const dns = config.dns || (config.dns = {});
    const policy = dns["nameserver-policy"] || (dns["nameserver-policy"] = {});
    for (const host of [
      "autopatchcn.yuanshen.com",
      "autopatchcn.bhsr.com",
      "autopatchcn.juequling.com",
      "autopatchcn.hygxbgd.com"
    ]) {
      policy[host] = "system";
    }
  }
  // END miHoYo DNS
  return config;
}
