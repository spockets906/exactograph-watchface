# 精准时图 Exactograph

基于 **Watch Face Format 4**（Wear OS 6 / API 36，纯声明式 `hasCode="false"`）实现的 Exactograph 风格指针大盘表盘，支持两种刻度样式与 55 套主题配色。

## 示意图

配色 **Indigo（靛蓝色）**，时间 **10:08:30**，模拟器实机渲染截图：

| 经典样式 | 条带样式 |
| --- | --- |
| ![经典样式](screenshots/classic_10-08-30_indigo.png) | ![条带样式](screenshots/band_10-08-30_indigo.png) |

## 自定义项

- **配色 `colorway`**：55 组四色主题（`.0` 时系、`.1` 分系、`.2` 内腔/底色、`.3` 秒系）。
- **刻度样式 `scale_style`**：
  - `经典样式`（默认）：时针、分针大盘纯平移公转（大盘自身不自转，Φ=0），黑底，配内腔分色指针。
  - `条带样式`：分钟与秒钟展开为大盘彩带（秒带叠在分带上方），带内深炭色刻度数字；中心为彩色小时圆盘（7.5° 三档刻度与 `12/3/6/9`）；分带内圈与小时盘外圈内切，秒带内圈与分带外圈在大盘圆心与表心共线同侧时内切；白腔深框胶囊指针与深底白点表心；非纯黑底色随主题 `.2` 槽位自适应，息屏回纯黑底。

## 构建

环境要求：macOS、Python 3（含 Pillow）、JDK 17+、Android SDK Platform 36 与 Build Tools 36.1.0（脚本默认查找 `~/Library/Android/sdk` 或 `ANDROID_HOME`，以及 Android Studio 自带 JBR）。

字体已内置：仓库 `fonts/GoogleSansFlex.ttf` 是 Google Fonts 官方发布的 **Google Sans Flex** 可变字体（SIL Open Font License 1.1，许可文本见 `fonts/OFL.txt`），开箱即可构建。如需替换成自己的字体，可通过环境变量 `GSF_FONT_PATH` 指定 `.ttf` 绝对路径。

构建步骤：

```bash
# 1. 生成 res/ 资源、AndroidManifest.xml 与本地预览图（res/ 等生成物不入库）
python3 generate.py

# 2. 编译打包并签名，产物在 build/Exactograph-1.0.apk
./build.sh
```

签名说明：
- 若存在本地 `signing/pw4-port.jks`，默认使用它；否则首次构建会自动用 `keytool` 生成 `signing/local.jks` 本地密钥（`signing/` 已被 git 忽略）。
- 覆盖安装已发布的包时必须使用**同一签名证书**。可用环境变量自定义密钥库：`KS_FILE`、`KS_PASS`、`KEY_PASS`、`KEY_ALIAS`。
- 仓库 Releases 页提供已签名的 `Exactograph-1.0-release.apk`（`versionCode=2 / versionName=1.0.1`，包名 `local.faceports.exactograph`），可直接覆盖更新同证书的旧版。

## 安装

```bash
adb install -r build/Exactograph-1.0.apk
```

## 许可

表盘代码以 MIT License 发布（见 [LICENSE](LICENSE)）；`fonts/` 下的字体文件遵循 SIL Open Font License 1.1（见 [fonts/OFL.txt](fonts/OFL.txt)）。表盘设计灵感来自 Exactograph 官方视觉设计。
