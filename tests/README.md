# 开发与离线测试

[返回使用指南](../README.md)

普通用户无需运行测试。开发时从仓库根目录运行以下命令，使用 Node.js 18+ 和 Python 3.10+。

```sh
node tests/dns.cjs
node tests/mihoyo.cjs
python -B -m unittest discover -s tests -v
```

| 文件 | 用途 |
| --- | --- |
| [try-cdn.ps1](../scripts/try-cdn.ps1) | 预览启动参数。仅带 `-Launch` 才启动 Steam |
| [check.ps1](../scripts/check.ps1) | 查看有线网卡和 DNS 查询结果 |
| [steam-dns.js](../scripts/steam-dns.js) | Clash Verge Rev 订阅扩展，设置两个下载域名的 DNS 策略 |
| [mihoyo-dns.js](../scripts/mihoyo-dns.js) | 为四个米哈游下载域名使用系统 DNS，可与 Steam 规则合并 |
| [watch.py](../scripts/watch.py) | 仅统计 Steam，从本机 Mihomo 控制器读取连接计数 |

离线测试覆盖 DNS 脚本和流量统计逻辑。它们不会下载游戏，也无法验证实际下载速度或 Steam 是否接受启动参数。实机核对见[日志检查](../docs/网络设置.md#trial)。
