<div align="center">

# Campus Download

**华南理工大学校园网 · Steam 与米哈游游戏下载提速**

[下载工具包 ZIP](https://github.com/yanxicheng/steam-campus/archive/refs/heads/main.zip)　·　[Steam 指南](docs/Steam.md)　·　[米哈游指南](docs/米哈游.md)　·　[反馈问题](https://github.com/yanxicheng/steam-campus/issues)

</div>

宿舍网口是千兆，游戏下载却忽快忽慢？我们在华工校园网下载《星布谷地》时，看到启动器换了一台服务器，速度从 **60.13 MB/s 降到 5.81 MB/s**。后来临时指定原来的服务器，另一次下载平均达到 **59.71 MB/s**。

## 选你正在用的客户端

| 我要下载 | 怎么做 | 本机实测 |
| --- | --- | ---: |
| [**Steam 游戏 →**](docs/Steam.md) | 用启动脚本临时指定下载服务器，正常重开即可恢复 | 《PEAK》**114.1 MB/s** |
| [**米哈游游戏 →**](docs/米哈游.md) | 在 Clash Verge Rev 里，让游戏下载域名使用系统 DNS | 同一任务从 **11.3 到 60.6 MB/s** |

| [**米哈游下载中途掉速 →**](mihoyo/README.md) | 配好上面的 DNS 后，运行 `pin.cmd` 临时指定节点 | 《星布谷地》**59.71 MB/s** |

Steam 和米哈游可以单独配置。**已有 Steam 规则，请按[合并步骤](docs/米哈游.md#setup)保留原脚本。** 表中数据来自不同测试，速度取决于你所在的网络、游戏和时段。

## 快速开始

### Steam

1. [下载 ZIP](https://github.com/yanxicheng/steam-campus/archive/refs/heads/main.zip) 并解压。从 Steam 左上角菜单点「退出」。
2. 打开解压后的 `scripts` 文件夹，在空白处右键选「在终端中打开」，用 PowerShell 运行以下命令。

   ```powershell
   .\try-cdn.ps1 -Launch
   ```

3. 在 Steam 里继续下载。没变快就完全退出，从原来的快捷方式重开。

[确认是否生效、查看 CS2 和 PEAK 实测及文件完整性说明 →](docs/Steam.md)

### 米哈游启动器

1. 先看[适用条件](docs/米哈游.md#before)。已经用 Clash Verge Rev 的同学，先备份当前订阅的扩展脚本。
2. 根据[已有脚本的情况](docs/米哈游.md#setup)，添加 [mihoyo-dns.js](scripts/mihoyo-dns.js) 的规则，保存并重新应用订阅。
3. 从系统托盘退出米哈游启动器，重新打开后继续下载同一款游戏。没改善就恢复备份并重新应用订阅。

[已有 Steam 规则怎么合并、怎么测速、怎么撤销 →](docs/米哈游.md)

### 米哈游下载到一半突然变慢？

同一个下载域名可以对应多台服务器，也叫 CDN 节点。启动器重新连接时可能换到另一台。校园 DNS 能帮你找到节点，但无法保证每次都连到同一个。

**新增的指定节点模式**会先检查 `222.200.254.73` 能否提供所选游戏的文件清单。验证通过后，脚本临时让 Clash 将该游戏的新下载连接引向这台服务器。对部分直接连接 IP 的请求，脚本会从 TLS 握手中识别游戏域名。下载和文件校验仍由官方启动器完成。

1. 先完成上面的米哈游 DNS 设置。暂停下载，从托盘退出启动器，保存 Clash 中未保存的改动。
2. 准备好 Python 3.11+ 和 Node.js 24。在解压后的 `mihoyo` 目录打开终端，首次运行 `python -m pip install -r requirements.txt`。
3. 双击 **`pin.cmd`**，选游戏，粘贴官方 `launcher.exe` 的完整路径。看到「直连验证通过」后，在官方启动器里手动下载，保持脚本窗口开启。
4. 传输停止约 **20 秒**后脚本尝试恢复原配置。5 分钟内没有开始传输也会恢复。长时间解压可能提前触发恢复。

> [!IMPORTANT]
> 仅建议在华工校园网使用。切换和恢复都会重载 Clash，可能短暂打断其他连接。节点不可用时可从官方入口正常下载。旧的 `start.cmd` 仍用于自动比较候选节点。两个脚本请勿同时运行。

**四款游戏都测过直连与恢复，只有《星布谷地》测过指定节点后的实际下载。** [查看逐段测速、适用条件和异常恢复方法 →](mihoyo/README.md)

## 怎样比较速度？

在同一网络下，用同一个游戏下载前后各观察约 30 秒，看**网络下载速度**，避开解压和磁盘写入阶段。若显示 Mbps，除以 8 就是 MB/s。比如 480 Mbps 约等于 60 MB/s。

> [!NOTE]
> 测试环境为 Windows、华工千兆有线、Clash Verge Rev 开启 TUN，游戏流量直连。Steam 采样约 30 秒，米哈游基础 DNS 对照各约 18 秒，指定节点测试约 38 秒。按 900 Mbps 计算，30 秒约消耗 3.4 GB 流量，请自行暂停。

<details>
<summary><strong>会下错游戏或漏文件吗？</strong></summary>

两种方法都由官方客户端继续下载和校验。Steam《PEAK》实测的目标版本、安装版本、计划与实际下载量均一致，安装日志报告成功。[查看校验记录](docs/Steam.md#integrity)。米哈游这次只测了下载速度，未验证完整安装。

</details>

---

[Steam 排查](docs/常见问题.md) · [米哈游排查](docs/米哈游.md#faq) · [开发测试](tests/README.md) · [MIT](LICENSE)

社区项目，与学校、Valve 和米哈游无隶属关系。反馈时请勿上传完整日志、订阅链接或密钥。
