# Steam Campus · 华工校园网下载选源

在华南理工大学校园网使用 Clash Verge Rev 时，可以让两个 Steam 下载域名跟随系统 DNS，再观察 Steam 实际选中了哪个节点。适合系统 DNS 已能解析到校园附近节点、Steam 下载流量经过 Mihomo 的环境。

本项目只调整两个域名的解析策略，不固定 IP，不改变代理路由，不增加下载并发。**如果系统 DNS 本身不合适，或者 Steam 没有使用这些域名，调整可能无效。**

## 从这里开始

**两次 CS2 测试都已启用相同的 DNS 规则。** 一次约 393 Mbps，另一次约 864 Mbps。两条规则无法指定 Steam 选哪个域名。先看 [Windows 有线复现指南](REPRODUCE.md)，按自己的网络环境操作。

1. 在解压后的仓库目录打开 PowerShell，运行 `.\check.ps1` 检查有线、DNS 和 IPv6。
2. 没用 Clash 的读者直接走 [原生网络](REPRODUCE.md#native)，无需安装 Clash。使用 Clash 的读者先记录基线，再按下节配置并[检查直连](REPRODUCE.md#clash)。
3. [核对实际节点和速度](REPRODUCE.md#measure)。若主要流量一直走 xz，可选做[单次启动实验](REPRODUCE.md#trial)，桌面端效果待验证。

## Clash Verge Rev 配置

1. 在 Steam 下载页记下当前速度和单位。尽量用同一游戏、同一网络，在持续下载时比较相同长度的时间段。避开解压和磁盘写入造成的停顿。
2. 备份当前订阅的扩展脚本。在 Clash Verge Rev 的「订阅」页右键当前订阅，打开扩展脚本编辑器（菜单名随版本变化）。
3. 如果脚本为空或只有默认模板，粘贴 [steam-dns.js](steam-dns.js) 全文。已有自定义逻辑时，只复制函数内部从 `const dns` 到第二条 `"system"` 赋值的四行，放在最终返回配置前，确保变量名与原脚本一致，避免重复声明。
4. 保存并重新应用该订阅。检查最终配置中 DNS 已启用，且包含以下两项。若还有其他策略，请保留。使用自定义 `direct-nameserver` 时，直连解析可能另走其他设置。
5. 完全退出并重开 Steam，自行恢复下载。观察新连接的域名、路由和持续速度。Steam 可能自动恢复队列，请留意流量。

```yaml
dns:
  nameserver-policy:
    dl.steam.clngaa.com: system
    xz.pphimalayanrt.com: system
```

**撤销**　恢复原扩展脚本，重新应用订阅并重启 Steam。如果原先已有这两条策略，应恢复原值。离校后也建议重新比较。

## 可选的只读测速

可以直接查看 Clash 的连接面板。若已有仅本机可用的 Mihomo HTTP 控制器，也可用 Python 3.10+ 运行 [watch.py](watch.py)，无需安装依赖。将 9090 换成实际控制器端口，注意区分代理端口。

```sh
python watch.py --port 9090 --seconds 60
```

仅在可信终端输入本机控制器密钥。不要把密钥贴进命令行、截图或 issue。若仅启用了命名管道，请使用连接面板，无需为测速开放网络接口。

脚本每秒读取一次本机 `/connections`，显示合计速度和各域名、IP、路由的速度及收数连接数，最后按节点汇总。它不保存连接记录，不启动下载。短连接、缺少域名的连接和绕过内核的流量会漏计。其他同时运行的 Steam 下载也可能计入。

## 华工实测与限制

Windows 千兆有线网络，两次 CS2 下载中都观察到 8 条收数连接。

| 实际下载域名 | 观测速度 |
| --- | ---: |
| xz.pphimalayanrt.com | 约 393 Mbps |
| dl.steam.clngaa.com（IPv6 直连） | 约 864 Mbps |

第二次连续 28.266 秒接收 3051.43 MB，平均 107.95 MB/s。十进制单位下，MB/s 乘 8 即为 Mbps。两次测量的节点和时段不同，没有验证缓存命中，也没有隔离 DNS 调整的贡献。结果不能用来预测其他网络或游戏的速度。

实测期间尝试过 Steam 启动参数，桌面端没有确认强制选源成功。后续的 `+set_var` 写法只在 SteamCMD 中读回过变量值，因此公开脚本不包含启动参数。

## 离线测试

在仓库根目录运行（Node.js 18+ 和 Python 3.10+）。

```sh
node tests/dns.cjs
python -B -m unittest discover -s tests -v
```

参考 [Mihomo DNS 文档](https://wiki.metacubex.one/config/dns/) 和 [Clash Verge Rev 覆写说明](https://www.clashverge.dev/guide/extend.html)。本项目与 Valve 无隶属关系，采用 [MIT 许可](LICENSE)。
