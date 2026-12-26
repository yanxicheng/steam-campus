# Steam Campus · 华工校园网 Steam 下载

在 Windows 上检查 Steam 用了哪个下载节点，尝试改善有线校园网的下载速度。可以直接使用校园网，无需安装 Clash 或 Python。

[下载 ZIP](https://github.com/yanxicheng/steam-campus/archive/refs/heads/main.zip) · [常见问题](docs/常见问题.md) · [原理与实测](docs/原理与实测.md)

## 实测效果

同一台千兆有线电脑下载 CS2，两次都启用了相同的 DNS 规则。

| 实际下载源 | 持续采样 | 平均速度 |
| --- | ---: | ---: |
| xz.pphimalayanrt.com | 38.6 秒 | 393 Mbps（49 MB/s） |
| dl.steam.clngaa.com | 28.3 秒 | 864 Mbps（108 MB/s） |

两次测量用的是不同节点。**仅靠修改 DNS 无法让 Steam 固定选中快节点，也无法保证达到 864 Mbps。**

## 快速开始

1. **检查网络。** 解压 ZIP，打开 `scripts` 文件夹，右键空白处选「在终端中打开」，使用 PowerShell 运行 `.\check.ps1`。确认有线连接为 1 Gbps 或更高。
2. **先正常下载。** 在 Steam 下载页看「网络」速度，连续观察 30 秒。若已满意，到这里即可。700 Mbps 约合 87.5 MB/s，30 秒约用 2.6 GB，请自行暂停。
3. **按环境选择。** [不用 Clash](docs/原理与实测.md#native) 时检查校园 DNS 和资源监视器。[使用 Clash](docs/原理与实测.md#clash) 时核对两个域名的解析和直连规则。重开 Steam，用同一游戏复测。

**仍然慢，且主要流量走 xz？** 可以尝试[单次指定下载源](docs/原理与实测.md#trial)。桌面版可能忽略参数。先从 Steam 菜单完全退出，确认可以恢复下载，再在同一个 PowerShell 窗口运行：

```powershell
.\try-cdn.ps1 -Launch
```

启动可能自动续传。检查[实际下载节点](docs/原理与实测.md#measure)和持续速度，看到 dl 域名也不能单独证明参数生效。

## 如何恢复

完全退出 Steam，从原快捷方式重开即可取消本次启动参数。若手动改过 DNS、Clash 规则或下载限制，按原记录恢复并重新应用配置。

## 进阶阅读

[8 路与 16 路并发对比](docs/原理与实测.md#concurrency) · [离线测试](docs/原理与实测.md#tests) · [MIT 许可](LICENSE)
