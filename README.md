# 湘江一日

“AI 想 AI 创”2026 年计算机 AI 设计大赛 · 赛道九（AI 计算机音乐创作）· **配乐与声音设计类**

一部 3 分 35 秒的原创配乐（纯器乐：民族器乐 + 声音设计）。以 A 羽五声调式（A–C–D–E–G）写就，用竹笛、筝、弦乐群、低音与民族打击乐勾勒湘江从晨雾到灯影的一天。六个段落构成“静—舒—动—扬—落—散”的情绪曲线，全部声音由作者自研的 Python 引擎确定性生成。全曲不含人声、哼鸣与歌词。

| 项目 | 内容 |
| --- | --- |
| 作品名称 | 湘江一日 |
| 作品类别 | 配乐与声音设计类（原创纯器乐 + 声音设计） |
| 时长 | 3 分 35 秒（215.0 s） |
| 采样规格 | 48 kHz / 24 bit / 立体声 |
| 母带指标 | 峰值 −1.0 dBFS，RMS −14.5 dBFS，−14.8 LUFS |
| 音符事件 | 1562 个器乐事件（竹笛 144、筝 636、弦乐 250、低音 246、打击 278、氛围 8） |
| 作者 | 何利书 · 计算机学院 计科 2409 班 · 学号 2403020603 |
| 指导教师 | 胡舟 |

**在线展示页：<https://shu1-oss.github.io/xiangjiang-yiri/>**

---

## 一、在线内容

| 内容 | 地址 |
| --- | --- |
| 在线试听（320 kbps 母带） | [`audio/xiangjiang-yiri-320.mp3`](audio/xiangjiang-yiri-320.mp3) |
| 展演视频（在线 720p 轻量版） | [Release v1.4 720p](https://github.com/SHU1-oss/xiangjiang-yiri/releases/download/v1.4/xiangjiang-yiri-720p.mp4) |
| 展演视频（1080p 原片 / 25fps / H.264） | [Release v1.4 1080p](https://github.com/SHU1-oss/xiangjiang-yiri/releases/download/v1.4/xiangjiang-yiri-1080p.mp4) |
| 设计说明书（13 页） | [`docs/design.pdf`](docs/design.pdf) |
| AI 工具使用说明（3 页） | [`docs/ai-tools.pdf`](docs/ai-tools.pdf) |
| 素材资源与授权说明（3 页） | [`docs/license.pdf`](docs/license.pdf) |
| 主题总谱（2 页） | [`docs/score.pdf`](docs/score.pdf) |

网页在桌面端与手机端均已适配：顶部固定导航、移动端折叠菜单、可拖动进度条、六段章节跳转与实时频谱可视化。

## 二、仓库结构

```
.
├─ index.html                展示页
├─ assets/                   样式、脚本、封面与图表
├─ audio/                    母带 MP3（在线试听）
├─ docs/                     四份 PDF（说明书、AI 说明、授权说明、总谱）
└─ src/
   ├─ audio_engine/          生成引擎（乐谱、合成、渲染、导出、可视化、视频）
   └─ tools/                 文档生成与 docx→pdf 转换脚本
```

展演视频不在仓库里（体积大），统一放在 [Release v1.4](https://github.com/SHU1-oss/xiangjiang-yiri/releases/tag/v1.4)；作品包 `09_线上展示页/media/` 内另附 720p / 1080p 两个本地文件，供离线打开时播放。

## 三、技术路线

同一份乐谱数据，驱动音频、总谱、图表与视频四条流水线：

```
score.py（1562 个音符事件）
   ├─→ render.py            → 母带 48k/24bit + 7 组分轨（湿声/干声，纯器乐）+ 工程清单
   ├─→ midi_export.py       → MIDI（SMF Format 1）
   ├─→ musicxml_export.py   → MusicXML 4.0 → MuseScore 排版 → PDF 总谱
   ├─→ visuals.py           → 情绪曲线、配器结构、频谱瀑布、波形、封面
   └─→ video.py             → 1080p 展演视频（水墨背景 + 音频驱动可视化 + 段落字幕）
```

| 模块 | 职责 |
| --- | --- |
| `score.py` | 乐谱数据：六个段落的音高、节奏、力度、配器，人工设定后逐音固定 |
| `synth.py` | 合成引擎：谐波加法合成、噪声整形、滤波、合成混响 IR；固定随机种子 |
| `render.py` | 分轨渲染、混音、母带（峰值 −1 dBFS）、WAV/MP3 导出、工程清单 |
| `midi_export.py` | 标准 MIDI 导出（PPQ 480，GM 音色映射） |
| `musicxml_export.py` | MusicXML 4.0 总谱导出（竹笛、筝、低音三声部） |
| `visuals.py` | 程序化视觉：情绪曲线、配器结构图、频谱瀑布、母带波形 |
| `cover_art.py` / `hero_art.py` | 封面与网页头图：宣纸肌理、分形山脊、水纹、孤舟 |
| `video.py` | 展演视频：NumPy / PIL 逐帧绘制，FFmpeg 编码 |
| `vocal.py` / `vocal_score.py` | 可选的人声合成模块（脉冲声门源 + 共振峰），交付版本默认不启用 |
| `analyze.py` | 母带体检：分段落电平、频谱重心、波形与频谱图 |

声音设计要点：

- **竹笛**：10 次谐波加法合成，4.75 Hz 延迟颤音，叠加 1.2–7.2 kHz 气声与 2.2 kHz 管体共振；承担全曲旋律主线，音域 A4–E6。
- **低音与铺底**：低音以正弦为主叠加二、三次谐波，稳住调式中心；铺底为气声和声层，负责空气感。
- **筝**：16 次谐波独立衰减，拨片噪声瞬态；泛音奏法只保留 1/2/3 次谐波。
- **弦乐**：三路 ±0.5% 失谐锯齿波，2.6 kHz 低通，慢起音，负责“气层”。
- **打击乐**：大鼓、板鼓、木鱼、锣、小镲、沙锤六类合成音色，承担时间感与段落标记。
- **环境声**：粉红噪声低通 + 气泡滑音形成江面；山风为带通噪声与慢速幅度调制。
- **空间**：3.4 秒合成 IR，左右去相关，五个早反射；混响发送量随段落动态变化。

## 四、复现

环境：Python 3.12、NumPy、SciPy、Pillow、Matplotlib、FFmpeg（视频编码）、MuseScore 4（总谱排版，可选）。

```bash
pip install numpy scipy pillow matplotlib

cd src/audio_engine

# 1) 渲染母带、分轨、MP3 与工程清单
python render.py --out ../..

# 2) 导出 MIDI 与 MusicXML
python midi_export.py
python musicxml_export.py

# 3) 生成图表与封面
python visuals.py --wav "../../01_音频成品/湘江一日_母带_48k24bit.wav" --out ../..

# 4) 生成 1080p 展演视频
python video.py --wav "../../01_音频成品/湘江一日_母带_48k24bit.wav" \
                --out "../../04_短片与展演/湘江一日_展演视频_1080p.mp4" --crf 20
```

输出目录结构与赛事作品包一致（`01_音频成品/`、`02_工程文件/`、`03_效果图/`、`04_短片与展演/`）。所有随机过程使用固定种子 `20261213`，同一环境下可逐样本复现。

## 五、合规声明

- 本作品**未使用**赛事附件 2 所列 5 款音乐 AI 工具（ACE Studio、海绵音乐、腾讯音乐·启明星、天谱乐、网易云音乐·X Studio / 网易天音），也**未使用**任何清单外的 AI 生成工具。
- 音频、图像、视频全部由作者自研程序在本机生成；无第三方采样、无版权音乐、无照片与插画。
- 全曲为纯器乐，不含人声、哼鸣与歌词；无真人声线采样，不涉及声音克隆。
- AI 仅辅助代码编写与文字校对，不参与作品素材生成。
- 字体仅用于本机渲染（微软雅黑 / 华文行楷 / 华文楷体等系统字体），不随作品包分发。

## 六、作者与许可

作者：何利书（计算机学院 计科 2409 班，学号 2403020603），指导教师：胡舟。

本仓库内容用于“AI 想 AI 创”2026 年计算机 AI 设计大赛评审与教学展示；转载请注明作者与作品名，不得用于商业用途。
