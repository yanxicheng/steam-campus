# 华工校园网 Steam 下载提速指南

在华南理工大学用网线下载 Steam 游戏，速度只有十几 MB/s？可以让 Steam **这一次从另一个下载服务器取文件**，再用同一款游戏比较速度。退出 Steam 后从原入口重开，就能恢复自动选源。

[**下载工具包（ZIP）**](https://github.com/yanxicheng/steam-campus/archive/refs/heads/main.zip) · [下载仍然慢？](docs/常见问题.md) · [查看实测记录](docs/原理与实测.md)

适用于 Windows 桌面版 Steam。只需已有的 Steam 和 PowerShell。实测环境为华工千兆有线、Clash Verge Rev 开启 TUN、游戏下载直连。没有使用 Clash 的同学也可以试，尚无独立实测数据。

## 第一次用，按这三步做

1. **记下原速度。** 正常下载一个较大的游戏，在 Steam 下载页看「网络」一栏。等速度稳定后观察 30 秒，暂停下载，点左上角「Steam → 退出」。只关窗口可能仍在后台运行。
2. **换个下载服务器。** 下载并解压上面的 ZIP，打开 `scripts` 文件夹。在空白处右键选择「在终端中打开」，确认是 PowerShell，粘贴下面的命令并回车。

   ```powershell
   .\try-cdn.ps1 -Launch
   ```

3. **继续同一个游戏。** 保持下载地区和网络不变，再看 30 秒。如果更快，可以继续下。若没改善或下载卡住，完全退出 Steam，从平时的快捷方式重开即可。

> Steam 可能自动续传。按 900 Mbps 计算，30 秒约用 3.4 GB 流量，测速结束请自行暂停。脚本不会替你选择游戏、修改系统 DNS 或写入 Steam 配置。

想确认命令是否生效？打开 Steam 安装目录的 `logs\content_log.txt`，在**本次启动之后**查找下面这行。只有域名出现时，Steam 也可能是自动选到了它。

```text
Forcing content server dl.steam.clngaa.com for download!
```

找不到这行、脚本报错或速度没有变化，先看[常见问题](docs/常见问题.md)。已经使用 Clash 的同学还可以检查[校园 DNS 和直连规则](docs/网络设置.md#clash)。

## 实际能有多快？

| 游戏 | 实际下载服务器 | 采样时间 | 平均网络速度 |
| --- | --- | ---: | ---: |
| PEAK | dl.steam.clngaa.com | 30.0 秒 | **913 Mbps（114.1 MB/s）** |
| CS2 | dl.steam.clngaa.com | 28.3 秒 | 864 Mbps（108.0 MB/s） |
| CS2 | xz.pphimalayanrt.com | 38.6 秒 | 393 Mbps（49.1 MB/s） |

三次都是 Steam 桌面端持续下载时的平均值。**《PEAK》这次日志确认指定服务器生效，实际同时收数据的连接为 8 条。** 测试启动时还传入了 16 个初始下载源的参数，没观察到 16 路连接，所以公开脚本只保留选服务器的参数。

节点、时段和游戏都会影响速度。表里没有测整款游戏从点击安装到完成的平均速度，也无法确认服务器是否命中了校内缓存。700 Mbps 相当于 87.5 MB/s，比较时留意大小写。

## 换服务器会下错版本、漏文件吗？

脚本只指定 Steam 去哪里取数据。下载哪个版本、需要哪些文件、怎样校验，仍由 Steam 根据游戏清单处理。**这次《PEAK》下载完成后，目标版本与安装版本一致，Steam 没有报告缺失或损坏。**

| 核对项 | 本次安装记录 |
| --- | --- |
| 目标版本与安装版本 | 均为 `27441198` |
| 计划下载与实际下载 | 均为 11,742,783,616 字节 |
| 安装结果 | 经过 `Verifying Staged`，最终为 `Fully Installed`、`No Error` |

这次记录的是安装过程中的校验。没有额外执行安装后的完整性验证。如果游戏打不开或担心文件损坏，在 Steam 库中右键游戏 → **属性 → 已安装文件 → 验证游戏文件的完整性**。[Steam 官方说明](https://help.steampowered.com/zh-cn/faqs/view/0C48-FCBD-DA71-93EB)

---

[网络设置与测速](docs/网络设置.md) · [常见问题](docs/常见问题.md) · [实验数据与并发分析](docs/原理与实测.md) · [开发与测试](tests/README.md) · [MIT 许可](LICENSE)
