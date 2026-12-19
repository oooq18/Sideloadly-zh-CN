# Sideloadly 简体中文汉化（Windows）

针对 **Sideloadly v0.80（Windows 版）** 的运行时简体中文汉化脚本。

不修改 `sideloadly.exe` 或任何 DLL，只在 Sideloadly 运行时把内存中的英文界面字符串替换成中文；脚本退出或 Sideloadly 关闭后，原程序文件保持原样。

> 本项目与 Sideloadly 官方无关，仅供学习、研究和个人使用。请支持原版软件。

![设置窗口汉化效果](docs/settings.png)

## 特点

- **不动原文件**：不修改安装目录中的任何文件，不需要重新签名或替换资源。
- **自动接管**：从启动器启动时会自动打开 Sideloadly；如果 Sideloadly 已经开着，再运行启动器会直接接管现有窗口。
- **自动补字**：主界面、高级选项、设置窗口和窗口标题会自动切换为中文。
- **低占用**：只在启动、窗口变化和低频兜底时扫描内存。
- **无第三方依赖**：仅使用 Python 标准库，不需要安装任何 pip 包。

## 支持范围

| 项目 | 说明 |
| --- | --- |
| 系统 | Windows 10 / 11（64 位） |
| Sideloadly | v0.80（Windows 版，默认安装路径 `%LOCALAPPDATA%\Sideloadly\sideloadly.exe`） |
| Python | Python 3.8 及以上（已在 Python 3.14.6 上验证） |
| 架构 | 与原版 Sideloadly 一致（Windows x64） |

> 其他版本可能可以工作，但界面字符串变化会导致部分文字无法翻译。脚本不会破坏原程序，最多只是没有效果。

## 文件说明

| 文件 | 用途 |
| --- | --- |
| `启动 Sideloadly 中文版.cmd` | 推荐入口。双击启动，自动寻找本机 Python 并运行汉化脚本。 |
| `sideloadly_zh.py` | 汉化核心脚本。也可直接 `python sideloadly_zh.py` 运行（会显示控制台，便于排查问题）。 |
| `docs/settings.png` | 设置窗口汉化效果截图。 |

## 使用方法

### 1. 安装原版 Sideloadly

从 Sideloadly 官网下载并安装 **v0.80 Windows 版**。默认会安装到：

```text
%LOCALAPPDATA%\Sideloadly\sideloadly.exe
```

### 2. 安装 Python 3

到 [python.org](https://www.python.org/downloads/windows/) 下载安装 Python 3。安装时建议勾选 **Add python.exe to PATH**。

> 本项目只使用 Python 标准库，不需要执行 `pip install`。

### 3. 启动中文版

下载本仓库（`Code → Download ZIP`）并解压，然后双击：

```text
启动 Sideloadly 中文版.cmd
```

等待 1–2 秒，Sideloadly 主窗口标题会出现 `（中文）`，界面文字变成中文。

如果 Sideloadly 已经在运行，直接双击这个 `.cmd` 也可以；脚本会附着到已有进程。

### 4. 直接打开 IPA（可选）

把 `.ipa` 文件拖到 `启动 Sideloadly 中文版.cmd` 图标上，或者在命令行中传入路径：

```bat
"启动 Sideloadly 中文版.cmd" "C:\path\to\App.ipa"
```

参数会原样传给 Sideloadly。

### 5. 创建桌面快捷方式（可选）

右键 `启动 Sideloadly 中文版.cmd` → **发送到 → 桌面快捷方式** 即可。也可以用文本编辑器或快捷方式属性把图标改成 `%LOCALAPPDATA%\Sideloadly\sideloadly.exe` 的图标。

## 已汉化内容

- 主窗口：`设备(D)`、`<未检测到设备>`、`苹果账号(A)`、`高级选项`、`开始`、`<无>` 等。
- 高级选项：`尝试支持更旧的 iOS 版本 (7+)`、`解除设备限制 (R)`、`启用文件共享 (F)`、`修改应用名称 (N)`、`修改应用版本 (I)`、`自动使用 Bundle ID (B)`、`使用自定义 Entitlements(L)`、`插件注入`、`侧载伪装`、`增改 Info.plist 字段`、`0 项字段改动` 等。
- 设置窗口：`Sideloadly 设置`、`Anisette 认证 (T)`、`自动/本地/远程/下载`、`签名模式（重启后重置）`、`Apple ID 侧载 (P)`、`普通安装 (O)`、`Ad-hoc 签名`、`导出IPA(E)`、`忽略预检错误(I)`、`动态上传（减少总签名时间）(Y)`、`自定义上传分块大小 (MB) (C)`、`上传`、`确定`、`取消` 等。
- 窗口标题：`Sideloadly! v0.80（中文）`、`Sideloadly 设置`、`Sideloadly 提示`、`Sideloadly 错误`。

## 未汉化 / 保留英文的部分

- 账号输入框/下拉框里的动态文本，例如 `[> 6 App IDs Remaining]`。这段文字由 Sideloadly 动态生成，直接改短或改长会破坏下拉框的文字布局缓存，所以保留原样。
- 警告、错误弹窗的正文内容（目前只汉化了标题）。
- 技术术语和专有名词：`IPA`、`Bundle ID`、`Info.plist`、`dylib`、`Cydia Substrate`、`Substitute`、`Fake Anisette`、`Fake2 Anisette` 等。
- Sideloadly 底部的社交链接文字。

## 工作原理

Sideloadly v0.80 的 Windows 界面由 Go + Qt 5.15.2（miqt）编译，界面文本直接编译进可执行文件，没有 `.qm` 翻译文件，也没有语言切换菜单。因此常规的“放翻译文件”或“改资源”方式无法汉化。

本脚本的做法：

1. 启动或查找 `sideloadly.exe` 进程，用 `OpenProcess` 获取进程句柄。
2. 用 `VirtualQueryEx` 遍历进程的私有可写内存，找到 UTF-16LE 的界面字符串。
3. 校验字符串前面 24 字节的 Qt `QArrayData` 头（`ref / size / alloc / offset == 24`），确认它是 `QString` 数据区。
4. 把英文文本原位改写为等长或更短的中文，并更新 `QString` 的长度字段。
5. 用 `SetWindowTextW` 改写窗口标题。
6. Qt 的 backing store 不会因为外部 `InvalidateRect` 而重新绘制控件文字；脚本用 `SetWindowPos` 以 `SWP_NOSENDCHANGING` 临时把窗口尺寸加大 6×2 像素再恢复，触发 Qt 重新布局，从而立即显示中文。

脚本只在内存中操作，**不会修改磁盘上的 `sideloadly.exe`、DLL、注册表或配置文件**。关闭 Sideloadly 或结束脚本后，一切恢复原样。

## 常见问题

**Q：双击启动器没反应？**
先确认 Python 3 已安装并在 PATH 中。可以在命令行里运行 `python sideloadly_zh.py`，看是否有报错。也可以查看日志：`%TEMP%\sideloadly_zh.log`。

**Q：界面还是英文？**
1. 确认 Sideloadly 是 v0.80，且安装在默认路径 `%LOCALAPPDATA%\Sideloadly\sideloadly.exe`。
2. 确认脚本正在运行：任务管理器里应有 `pythonw.exe` 或 `python.exe` 的命令行包含 `sideloadly_zh.py`。
3. 查看 `%TEMP%\sideloadly_zh.log`，正常会有 `attached pid=...` 和 `patched strings=...`。
4. 如果 Sideloadly 是以管理员身份运行的，启动器也需要以管理员身份运行，否则脚本无权打开它的进程。

**Q：怎么恢复原版？**
关闭 Sideloadly，之后不要运行启动器，直接运行原版快捷方式/`sideloadly.exe` 即可。原文件从未被修改。

**Q：有安全风险吗？**
脚本需要读取/写入 Sideloadly 进程的内存，这是汉化原理所必需的。脚本只对本机的 `sideloadly.exe` 进程操作，不联网、不收集数据、不修改其他程序。

**Q：会随 Sideloadly 更新失效吗？**
如果 Sideloadly 更新后修改了界面英文或内存布局，可能会出现部分文字未汉化或不再生效。欢迎反馈具体版本和截图。

**Q：为什么只能看到窗口标题变成中文？**
请稍等 1–2 秒让脚本完成首次扫描和窗口重绘；首次启动时会自动把 Sideloadly 主窗口拉到前台。如果仍无效，查看日志。

## 开发与调试

直接运行（显示控制台）：

```bat
python sideloadly_zh.py
```

日志文件：`%TEMP%\sideloadly_zh.log`。

## 免责声明

- 本项目与 Sideloadly 官方及作者无关。
- 本项目仅提供界面语言本地化，不包含 Sideloadly 本体，不提供 IPA，不绕过任何签名、付费或授权机制。
- Sideloadly 的版权归其作者所有；请从官方渠道下载原版软件并遵守其许可协议。
- 本脚本仅供学习、研究和个人使用，使用造成的任何后果由使用者自行承担。

## License

[MIT](LICENSE)