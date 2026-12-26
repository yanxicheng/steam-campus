<div align="center">

# Campus Download

**华南理工大学校园网 · Steam 与米哈游游戏下载提速**

[下载工具包 ZIP](https://github.com/yanxicheng/steam-campus/archive/refs/heads/main.zip)　·　[Steam 指南](docs/Steam.md)　·　[米哈游指南](docs/米哈游.md)　·　[反馈问题](https://github.com/yanxicheng/steam-campus/issues)

</div>

宿舍网口是千兆，下载游戏却只有十几 MB/s？同一个游戏，连到不同的下载服务器，速度可能相差很大。这里提供两种用官方客户端尝试更换下载节点的方法。

## 选你正在用的客户端

**新增 [米哈游自动优选（实验版）](mihoyo/README.md)**。已经配好校园 DNS，但同一款游戏时快时慢？可以在下载前比较节点。只有多轮测试都更快才临时切换，到期或停止传输后尝试恢复。

| 我要下载 | 怎么做 | 本机实测 |
| --- | --- | ---: |
| [**Steam 游戏 →**](docs/Steam.md) | 用启动脚本临时指定下载服务器，正常重开即可恢复 | 《PEAK》**114.1 MB/s** |
| [**米哈游游戏 →**](docs/米哈游.md) | 在 Clash Verge Rev 里，让游戏下载域名使用系统 DNS | 同一任务从 **11.3 到 60.6 MB/s** |

两套方法可以单独使用。**已经配好 Steam 的同学，添加米哈游规则时请保留原来的脚本。** 两者都不用固定 IP。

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

## 怎样比较速度？

在同一网络下，用同一个游戏下载前后各观察约 30 秒，看**网络下载速度**，避开解压和磁盘写入阶段。若显示 Mbps，除以 8 就是 MB/s。比如 480 Mbps 约等于 60 MB/s。

> [!NOTE]
> 测试环境为 Windows、华工千兆有线、Clash Verge Rev 开启 TUN，游戏流量直连。Steam 表中为约 30 秒平均，米哈游前后各约 18 秒。不同游戏、节点和时段结果会变。按 900 Mbps 计算，30 秒约消耗 3.4 GB 流量，请自行暂停。

<details>
<summary><strong>会下错游戏或漏文件吗？</strong></summary>

两种方法都由官方客户端继续下载和校验。Steam《PEAK》实测的目标版本、安装版本、计划与实际下载量均一致，安装日志报告成功。[查看校验记录](docs/Steam.md#integrity)。米哈游这次只测了下载速度，未验证完整安装。

</details>

---

[Steam 排查](docs/常见问题.md) · [米哈游排查](docs/米哈游.md#faq) · [开发测试](tests/README.md) · [MIT](LICENSE)

社区项目，与学校、Valve 和米哈游无隶属关系。反馈时请勿上传完整日志、订阅链接或密钥。
