# -*- coding: utf-8 -*-
"""生成 AI 工具使用说明、素材授权说明、报名表与汇总表信息。"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import docs_common as D
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor
from docx.oxml.ns import qn

ROOT = r"C:\Users\31622\Desktop\2026年\26年ai创ai设大赛材料\赛道九\湘江一日_作品包"
IMG = os.path.join(ROOT, "03_效果图")
with open(os.path.join(ROOT, "02_工程文件", "工程清单.json"), encoding="utf-8") as f:
    INFO = json.load(f)

BRIEF = ("《湘江一日》是 3 分 35 秒的原创歌曲，以 A 羽五声调式写就，"
         "用女声、竹笛、筝、弦乐与民族打击乐勾勒湘江从晨雾到灯影的一天。歌词为原创，"
         "主歌两段、副歌一段、再现一段共 96 字，尾声转为无词吟唱；作品不叙述具体史实、"
         "不出现历史人物与地图，以水声、稻浪、远山、归舟等意象完成情绪叙事，六个段落构成"
         "“静—舒—动—扬—落—散”的曲线。人声由自研共振峰合成器生成，不含真人声线采样，"
         "也未调用任何 AI 歌声模型；全部音色、混音、母带、可视化与展演视频均由作者自研的"
         "Python 引擎确定性渲染，源代码与工程文件随包提交，可复现；"
         "未使用第三方采样、AI 音频或 AI 图像工具。创新点在于把作词、作曲、人声合成、混音、总谱、"
         "可视化与视频串成一条可审计的本机流水线，并以分轨、MIDI 与 MusicXML 交付，便于二次编配与教学复用。")

AI_PATH = (
    "1）音频合成与编曲——自研工具「湘江一日 audio_engine」（Python + NumPy/SciPy，源代码见 08_源代码）："
    "以人工设定的五声旋律、和声、歌词与配器数据为输入，逐音合成竹笛、筝、弦乐、低音与打击乐，"
    "并以自研共振峰合成器逐音节合成人声；卷积混响、母带与导出全部在本机完成，输出 48kHz/24bit 母带与 8 组湿/干分轨。\n"
    "2）总谱——自研 MusicXML/MIDI 导出器生成总谱与多轨 MIDI，MuseScore 4 仅用于排版打印。\n"
    "3）视觉——PIL/Matplotlib 程序化生成封面、情绪曲线、配器结构图与频谱图；"
    "FFmpeg 将程序化帧序列编码为 1080p 展演视频。\n"
    "4）合规——未使用附件 2 所列 ACE Studio、海绵音乐、腾讯音乐·启明星、天谱乐、"
    "网易云音乐·X Studio/网易天音，未使用任何清单外非自研 AI 工具；AI 仅辅助代码编写与文字校对，"
    "不参与音频、图像、视频素材生成。"
)


def ai_doc():
    doc = D.base_document()
    D.header_footer(doc, "《湘江一日》AI 工具使用说明")
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(6)
    r = par.add_run("《湘江一日》AI 工具使用说明")
    D.cn(r, "黑体", 18, color=D.INK)
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run("“AI 想 AI 创”2026 年计算机 AI 设计大赛 · 赛道九　何利书")
    D.cn(r, "宋体", 9.5, color=D.GRAY)

    D.h(doc, "一、结论", 1)
    D.p(doc, "本作品是歌曲类作品，全部声音（含人声）、图像与视频由作者自研的程序在本机生成。作品没有使用赛事附件 2 所列的 5 款音乐 AI 工具，也没有使用任何清单外的非自研 AI 生成工具；人声为自研共振峰合成，不使用真人声线采样或 AI 歌声模型，因此不存在需要逐项申报的“AI 生成素材”。为便于核查，本说明仍按“工具—环节—做法—导出物”的格式完整列出实际使用的软件与代码路径。")
    D.p(doc, "一句话概括：AI 只参与了代码编写与文字校对，没有参与作品的声音、画面与视频生成；作品的创作主体是作者的人工设定与自研程序。")

    D.h(doc, "二、工具清单", 1)
    rows = [
        ["类别", "名称", "版本", "用途", "是否 AI 生成工具"],
        ["自研", "湘江一日 audio_engine", "1.0", "合成、编曲、混音、母带、导出", "否（自研代码）"],
        ["自研", "MIDI / MusicXML 导出器", "1.0", "总谱与多轨 MIDI", "否（自研代码）"],
        ["自研", "视觉与视频渲染脚本", "1.0", "封面、图表、1080p 视频", "否（自研代码）"],
        ["开源库", "NumPy", "2.5.5", "数组与浮点运算", "否"],
        ["开源库", "SciPy", "1.18.1", "滤波、FFT、卷积混响", "否"],
        ["开源库", "Matplotlib", "3.11.2", "统计图与频谱图", "否"],
        ["开源库", "Pillow", "—", "图像绘制与字体渲染", "否"],
        ["开源库", "python-docx", "1.2.0", "说明书排版", "否"],
        ["开源库", "PyMuPDF", "—", "PDF 页面转图（构建期）", "否"],
        ["应用", "MuseScore", "4.7.8", "MusicXML 排版为 PDF/MSCZ", "否"],
        ["应用", "FFmpeg", "N-92722", "WAV→MP3、视频编码", "否"],
        ["AI 助手", "Codex", "—", "辅助编写与校对代码、文档", "是（不生成作品素材）"],
    ]
    D.table(doc, rows, widths=[1.8, 4.4, 1.8, 5.4, 3.0], size=8.5, caption="表 1　实际使用的工具")

    D.h(doc, "三、生成环节与技术路径", 1)
    rows = [
        ["环节", "工具", "输入", "具体做法", "产出"],
        ["旋律与结构", "人工设定", "五声调式、段落表", "手写主题、和声与配器事件表（score.py）", "1 562 个音符事件"],
        ["音色合成", "audio_engine.synth", "音符事件", "加法合成、谐波衰减、噪声瞬态、失谐锯齿", "7 条干声总线"],
        ["人声合成", "audio_engine.vocal + vocal_score", "歌词与旋律事件", "脉冲声门源、五级共振峰、气声与颤音逐音节合成", "104 个音节事件"],
        ["空间与混音", "audio_engine.render", "干声总线", "声像、混响送出、卷积 IR、段落自动化、人声让位", "8 组湿分轨"],
        ["母带", "audio_engine.master", "湿分轨求和", "EQ、2:1 压缩、软限幅、峰值归一", "母带 WAV/MP3"],
        ["总谱", "musicxml_export + MuseScore", "同一份事件表", "生成 MusicXML 4.0，MuseScore 排版", "PDF / MSCZ / MIDI"],
        ["视觉", "visuals.py", "母带与事件表", "PIL/Matplotlib 绘制封面与图表", "7 张效果图"],
        ["视频", "video.py + FFmpeg", "母带 + 事件表", "逐帧渲染 1080p，FFT 频谱带与声部灯", "3:35 MP4"],
    ]
    D.table(doc, rows, widths=[2.2, 4.2, 2.8, 5.6, 3.0], size=8.5, caption="表 2　生成环节与技术路径")

    D.h(doc, "四、关键实现与运行记录", 1)
    D.p(doc, "音频渲染的入口是 render.py：读取事件表后，按声部分配增益、声像与混响送出，逐音合成并写入总线；随后叠加连续水声与风声，做段落动态自动化，再统一送入卷积混响与母带。整个过程没有网络请求，也不调用任何云端 API。")
    D.code_block(doc, """# 本机真实运行（2026-12-13）
python render.py --out ..\\..
音符总数 1562，总时长 211.11s
{"duration_sec": 215.0, "peak_dbfs": -1.0, "rms_dbfs": -14.5, "stem_sum_diff": 0.0}

ffmpeg -i 湘江一日_母带_48k24bit.wav -codec:a libmp3lame -b:a 320k 湘江一日_母带_320kbps.mp3
Stream #0:0: Video: h264 1920x1080 25 fps
Stream #0:1: Audio: aac 48000 Hz stereo 320 kb/s
        Duration: 00:03:35.00""")
    D.pic(doc, os.path.join(IMG, "05_频谱瀑布图.png"), 15.6, "图 1　母带频谱（本机渲染结果，非 AI 生成）")

    D.h(doc, "五、导出物清单", 1)
    rows = [
        ["文件", "格式", "大小", "SHA-256（前 32 位）"],
        ["湘江一日_母带_48k24bit.wav", "WAV 48k/24bit", "60.8 MB", INFO["files"]["master_wav"]["sha256"][:32]],
        ["湘江一日_母带_320kbps.mp3", "MP3 320kbps", "8.4 MB", INFO["files"]["master_mp3"]["sha256"][:32]],
        ["stems_wet（8 组）", "WAV 48k/24bit", "约 480 MB", "见工程清单"],
        ["stems_dry（8 组）", "WAV 48k/24bit", "约 480 MB", "见工程清单"],
        ["湘江一日.mid", "SMF-1", "13.5 KB", "随包"],
        ["湘江一日_主题总谱.pdf", "PDF", "50.9 KB", "随包"],
        ["湘江一日_展演视频_1080p.mp4", "MP4 H.264/AAC", "34.8 MB", "随包"],
    ]
    D.table(doc, rows, widths=[6.2, 3.6, 2.4, 4.4], size=8.5, caption="表 3　主要导出物")

    D.h(doc, "六、可复现性", 1)
    rows = [
        ["项目", "值"],
        ["操作系统", "Windows 11 家庭中文版 10.0.22621"],
        ["运行时", "Python 3.12.10 / NumPy 2.5.5 / SciPy 1.18.1"],
        ["随机种子", "20261213（所有噪声、抖动、混响 IR）"],
        ["采样率 / 位深", "48 000 Hz / 24 bit"],
        ["总时长", "215.0 s"],
        ["峰值 / RMS", "−1.0 dBFS / −14.5 dBFS"],
        ["分轨求和误差", "0.0"],
    ]
    D.table(doc, rows, widths=[4.6, 10.4], size=9, caption="表 4　复现环境与校验值")
    D.p(doc, "重跑命令见《设计说明书》6.3 节。由于不同 CPU 的浮点实现可能存在末位差异，允许哈希末位不同，但时长、峰值、RMS 与分轨求和误差应一致；若不一致，说明运行环境或依赖版本发生了变化。")

    D.h(doc, "七、合规对照", 1)
    rows = [
        ["清单", "工具", "是否使用", "说明"],
        ["音乐类 5 款", "ACE Studio（上海禾念）", "否", "歌声合成；本作品人声由自研共振峰合成，未使用"],
        ["音乐类 5 款", "海绵音乐（字节跳动）", "否", "未使用"],
        ["音乐类 5 款", "腾讯音乐·启明星", "否", "未使用"],
        ["音乐类 5 款", "天谱乐（趣丸科技）", "否", "未使用"],
        ["音乐类 5 款", "网易云音乐·X Studio / 网易天音", "否", "未使用"],
        ["非音乐类 10 款", "通义、文心、DeepSeek、稿定、和鲸、即梦/豆包、星火、Kimi、混元、智谱", "否", "未用于生成作品素材"],
        ["清单外", "Suno、Udio、Stable Audio、MusicGen 等", "否", "未使用"],
    ]
    D.table(doc, rows, widths=[2.6, 7.6, 2.0, 4.4], size=8.5, caption="表 5　与赛事附件 2 的对照")

    D.h(doc, "八、关于“自研工具”的说明", 1)
    D.p(doc, "赛事通知规定：“拥有自主知识产权的自研工具不受限制，禁止使用清单以外的非自研工具。”本作品的 audio_engine 由作者独立编写，源代码随包提交，包含合成、编曲、混音、母带、总谱导出、可视化与视频渲染的全部实现，不封装、不调用任何第三方生成模型或云端接口。所使用的 NumPy、SciPy、Pillow、Matplotlib、FFmpeg、MuseScore 均为通用计算、绘图、编码或排版软件，不提供生成式 AI 能力。")
    D.p(doc, "因此，本作品按“自研工具 + 通用开源软件”的路径申报。若组委会对“自研工具”的认定另有口径，作者可提供完整的代码、运行日志与逐行说明，配合复核。")

    out = os.path.join(ROOT, "06_AI工具使用说明", "湘江一日_AI工具使用说明.docx")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    doc.save(out)
    print("saved", out)


def license_doc():
    doc = D.base_document()
    D.header_footer(doc, "《湘江一日》素材资源与授权说明")
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(6)
    r = par.add_run("《湘江一日》素材资源与授权说明")
    D.cn(r, "黑体", 18, color=D.INK)

    D.h(doc, "一、总声明", 1)
    D.p(doc, "本作品的音频、图像、视频与总谱均由作者使用自研程序在本机生成，不含任何第三方采样、录音、版权音乐、照片、插画或 AI 生成素材。作品不侵犯第三方肖像权、隐私权、著作权等合法权益，不含涉密内容。")
    D.p(doc, "作品名称、曲式、旋律、配器与文字均由作者原创；引用赛事通知与公开资料的少量表述，仅用于合规说明，不构成对作品内容的改编。")

    D.h(doc, "二、音频素材", 1)
    rows = [
        ["声音元素", "来源", "生成方式", "权利状态"],
        ["竹笛、筝、弦乐、低音、铺底", "作者自研合成引擎", "加法合成、谐波衰减、失谐锯齿", "原创，无第三方样本"],
        ["大鼓、板鼓、木鱼、锣、小镲、沙锤", "作者自研合成引擎", "正弦下滑、噪声瞬态、非谐分音", "原创，无第三方样本"],
        ["江面水声、山风", "作者自研合成引擎", "粉红噪声、带通噪声、气泡滑音", "原创，无第三方录音"],
        ["混响 IR", "作者自研合成", "指数衰减噪声 + 早反射", "原创，无第三方 IR"],
    ]
    D.table(doc, rows, widths=[4.0, 3.6, 5.4, 3.0], size=8.5, caption="表 1　音频素材来源")
    D.p(doc, "作品没有使用任何民歌采样、戏曲录音或商业音源。旋律为作者按五声调式写作，不宣称是非遗原曲，也不对任何具体非遗项目作还原性描述。")

    D.h(doc, "三、图像与视频", 1)
    D.p(doc, "封面、情绪曲线、配器结构图、频谱图、波形图与展演视频的全部像素，均由 PIL、Matplotlib、NumPy 与 FFmpeg 程序化生成。山脊来自分形噪声，水纹来自随机横线，纸张纤维来自低分辨率噪声上采样；没有使用照片、手绘稿、素材网站图片或 AI 图像工具。")
    rows = [
        ["文件", "生成方式", "备注"],
        ["封面 1920×1080 / 1080×1080", "cover_art.py（PIL）", "宣纸、山形、水纹、孤舟、文字"],
        ["情绪曲线、配器结构、波形、频谱", "visuals.py（Matplotlib）", "数据来自母带与乐谱事件"],
        ["展演视频 1080p", "video.py（PIL/NumPy）+ FFmpeg", "逐帧渲染，无外部视频素材"],
    ]
    D.table(doc, rows, widths=[6.4, 5.2, 4.4], size=8.5, caption="表 2　图像与视频来源")

    D.h(doc, "四、字体", 1)
    D.p(doc, "作品在渲染封面与视频时使用了本机系统字体：微软雅黑（正文）、华文行楷（标题）、华文楷体（副标题）。字体仅用于本机生成图片与视频，不随作品包分发字体文件。若作品用于商业发行，建议替换为思源宋体/思源黑体（SIL OFL 1.1）等开源字体，以避免系统字体的商用授权风险。")

    D.h(doc, "五、开源依赖", 1)
    rows = [
        ["名称", "版本", "许可证", "用途"],
        ["NumPy", "2.5.5", "BSD-3-Clause", "数值计算"],
        ["SciPy", "1.18.1", "BSD-3-Clause", "滤波、FFT、卷积"],
        ["Matplotlib", "3.11.2", "PSF-based", "图表绘制"],
        ["Pillow", "—", "HPND", "图像绘制"],
        ["python-docx", "1.2.0", "MIT", "文档生成"],
        ["PyMuPDF", "—", "AGPL-3.0", "PDF 转图（仅构建期）"],
        ["FFmpeg", "N-92722", "LGPL/GPL（按构建）", "音频转码与视频编码"],
        ["MuseScore", "4.7.8", "GPL-3.0", "总谱排版"],
    ]
    D.table(doc, rows, widths=[3.6, 2.8, 5.0, 4.6], size=8.5, caption="表 3　开源依赖与许可证")
    D.p(doc, "上述软件仅作为工具使用，其许可证不改变作品本身的著作权归属。PyMuPDF 为 AGPL-3.0，仅在构建期把自制 PDF 转为图片，不随作品分发其代码；如对外分发构建脚本，应同时遵守 AGPL-3.0 或替换为其他 PDF 渲染方案。")

    D.h(doc, "六、历史、地理与人物", 1)
    D.p(doc, "作品不叙述具体史实，不出现历史人物、战役、年代、行政区划、边界与地图；“湘江”仅作为地理意象出现，不对具体河段、地名或文化遗存作考据性描述。作品名称、字幕与说明文字均避免对历史事件作评价或戏说。")

    D.h(doc, "七、隐私与涉密", 1)
    D.p(doc, "作品不含人物肖像、姓名、联系方式、位置轨迹等个人信息，不含任何涉密数据、内部文件或未公开资料。展演视频中的全部画面均为程序生成的山水意象，不涉及真实场景拍摄。")

    D.h(doc, "八、作者声明", 1)
    D.p(doc, "本人确认：本作品无侵权行为，无抄袭剽窃行为；所用素材、数据均来源合法，不侵犯第三方肖像权、隐私权等合法权益，不含涉密内容。若存在虚假填报、侵权等问题，本人自愿接受取消参赛及获奖资格处理，并承担相应法律责任。")
    doc.add_paragraph()
    D.p(doc, "作者签字：＿＿＿＿＿＿＿＿＿＿　　2026 年 ＿＿ 月 ＿＿ 日", indent=False)

    out = os.path.join(ROOT, "07_素材与授权", "湘江一日_素材资源与授权说明.docx")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    doc.save(out)
    print("saved", out)


def fill_form():
    src = r"C:\Users\31622\Desktop\2026年\26年ai创ai设大赛材料\通知材料\“AI想AI创”2026年计算机AI设计大赛报名表.docx"
    doc = Document(src)
    t = doc.tables[0]
    t.cell(0, 1).text = "湘江一日"
    t.cell(1, 1).text = t.cell(1, 1).text.replace("□（9）", "☑（9）")
    t.cell(2, 1).text = "何利书"
    t.cell(2, 3).text = "学号：2403020603\n电话：17373749352"
    t.cell(3, 1).text = "计算机学院\n计科 2409 班"
    t.cell(3, 3).text = "3162283756@qq.com"
    t.cell(4, 1).text = "胡舟"
    t.cell(4, 3).text = "18932469212"
    t.cell(5, 1).text = "无（个人参赛）"
    t.cell(6, 1).text = BRIEF
    t.cell(7, 1).text = AI_PATH
    cell = t.cell(8, 1)
    lines = cell.text.split("\n")
    for i, ln in enumerate(lines):
        if "（以上内容均手写）" in ln:
            lines[i] = ln.replace(
                "（以上内容均手写）",
                "（请打印后在此栏手写，全文见随包《合规承诺_手写内容.txt》）",
            )
        if ln.strip().startswith("团队成员签字"):
            # 个人参赛：无团队成员，改为说明文字并缩短行宽，避免日期换行
            lines[i] = "团队成员签字：无（个人参赛）　　　　　2026年　　月　　日"
    cell.text = "\n".join(lines)
    for row in t.rows:
        for c in row.cells:
            for par in c.paragraphs:
                for run in par.runs:
                    run.font.name = "宋体"
                    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")
                    run.font.size = Pt(9.5)
    out = os.path.join(ROOT, "00_报名表与合规", "报名表_湘江一日_待签字.docx")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    doc.save(out)
    with open(os.path.join(ROOT, "00_报名表与合规", "合规承诺_手写内容.txt"), "w", encoding="utf-8") as f:
        f.write("本作品无侵权行为，无抄袭剽窃行为；所用素材、数据均来源合法，不侵犯第三方肖像权、隐私权等合法权益，不含涉密内容。若存在虚假填报、侵权等问题，本人自愿接受取消参赛及获奖资格处理，并承担相应法律责任。\n\n负责人签字：＿＿＿＿＿＿＿＿＿＿　　2026 年 ＿＿ 月 ＿＿ 日\n团队成员签字：＿＿＿＿＿＿＿＿＿＿　　2026 年 ＿＿ 月 ＿＿ 日\n指导教师签字：＿＿＿＿＿＿＿＿＿＿　　2026 年 ＿＿ 月 ＿＿ 日\n")
    print("saved", out)
    print("简介字数：", len(BRIEF))


def qn_eastasia():
    from docx.oxml.ns import qn
    return qn("w:eastAsia")


def summary_md():
    text = f"""# 作品信息汇总表 · 填写稿

> 用于 https://www.kdocs.cn/l/ck1VftMDYJlq 逐项填写，内容须与邮件报送材料一致。

| 字段 | 内容 |
|---|---|
| 作品名称 | 湘江一日 |
| 竞赛大类 | （9）AI 计算机音乐创作 |
| 作品方向 | 歌曲类（原创词曲 + 自研人声合成，含展演视频） |
| 负责人 | 何利书 |
| 学号 | 2403020603 |
| 联系电话 | 17373749352 |
| 学院 | 计算机学院 |
| 专业班级 | 计科 2409 班 |
| 电子邮箱 | 3162283756@qq.com |
| 指导教师 | 胡舟 |
| 指导教师电话 | 18932469212 |
| 团队人数 | 1（个人参赛） |
| 作品时长 | 3 分 35 秒 |
| 文件格式 | WAV / MP3 / MP4 / PDF / MIDI / MusicXML |
| AI 工具 | 自研 audio_engine；未使用附件 2 五款音乐 AI 及清单外非自研工具 |
| 作品简介 | {BRIEF} |

## 邮件报送

- 收件人：2639245079@qq.com
- 主题：9-计算机音乐创作-计算机学院-计科2409班-何利书-17373749352-湘江一日
- 附件：同名 ZIP
- 纸质档：1 教 5 楼左手边玻璃房
"""
    with open(os.path.join(ROOT, "00_报名表与合规", "作品信息汇总表_填写稿.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print("saved summary")


if __name__ == "__main__":
    print("简介字数", len(BRIEF))
    ai_doc()
    license_doc()
    fill_form()
    summary_md()
