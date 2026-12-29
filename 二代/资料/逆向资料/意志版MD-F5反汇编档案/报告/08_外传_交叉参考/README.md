# 大航海时代 2 外传 Win95 提取包

来源目录：`E:\Games\大航海时代2外传`

本目录只保存从本地游戏文件提取/整理出的分析产物，不修改原始游戏目录。

## 目录结构

```text
README.md
manifest.json                 源文件哈希、容器/资源数量、验证状态
extraction_status.json        逐文件提取状态与未完成项

lzw_parts/                    16 个 LS11/Ls12 容器，1035 个解压 parts
tables/                       结构化文本与数据 JSON
rendered/                     图像资源与验证图
audio/                        音频资源
```

## 已提取内容

### 容器

- 14 个 `.LZW` 容器
- `MONKAO.DAT`
- `WAVES.K2`（`Ls12`）

合计 1035 个 parts。与同事的 `_拆包/ls11` 逐 part 哈希核对一致。

### 文本与数据表

- `tables/colonies.json`：100 条地点/发现物记录
- `tables/items.json`：100 条物品描述
- `tables/names.json`：192 条名称
- `tables/messages_snr0.json` ~ `messages_snr2.json`：7659 条消息
- `tables/story_corpus.json`：剧情文本索引（含说话人/占位符）
- `tables/quest_combat_candidates.json`：任务/战斗候选文本（启发式）
- `tables/sndt_topology.json`：SNDT chunk/子脚本/dispatch/初步文本引用
- `tables/sndt_summary.json`
- `tables/sndt_partial_disasm_summary.json`
- `tables/sndt_partial_disasm_expanded.json`
- `tables/sndt_text_links.json`：162 个 SNDT 子脚本文本关联
- `tables/menu_items.json`：61 组菜单
- `tables/messages_system_fixed.json`：1022 条系统消息（由同事文本重新编码核对）
- `tables/portchip_palette.json`：PORTCHIP 调色板验证结果
- `tables/portmap_atlas_map.json`
- `tables/portmap_genoa_match.json`
- `tables/data1_inventory.json`
- `tables/ports_za.json`
- `tables/windcur.json`

### 图像

共 1206 张 PNG：

- `rendered/kao/`：322 张头像/图标
- `rendered/monkao/`：256 张头像/图标（其中 11 个为 KAO 之外的新增）
- `rendered/iae_iap/`：280 张 IAE/IAP 精灵图（来自同事 `_拆包/rendered`，样本已验证）
- `rendered/portmap_preview/`：101 张港口地图预览
- `rendered/verified/`：113 张验证图（含热那亚视口验证）
- `rendered/graph_npk/` + `graph2_npk/`：74 张 GRAPH/GRAPH2 NPK 块渲染
- `rendered/worldmap*`：22 张世界地图渲染（含 worldmap_final 语义验证）
- `rendered/hdat_try/`：22 张 HDAT.PUT 尝试渲染
- `rendered/logos/`：3 张 LOGO（acer/end/press）
- 对应的 contact sheet

### 音频

- `audio/waves/wave_000.wav` ~ `wave_031.wav`：32 个 22050Hz/单声道/8-bit WAV
- `audio/waves_metadata.json`

## 已验证

- 共同 LS11 容器 parts 与同事版本哈希一致。
- `PORTCHIP` tile 解码：16×16、128 字节/tile、4bpp direct nibble、高 nibble优先。
- 热那亚视口：PORTMAP part 8，tile 起点 (23,55)，24×24 tiles。
- 562/576 屏幕 tile 匹配 atlas 0；像素差异 1145/147456（0.78%，主要为人物/UI 叠加）。
- 所有 162 个 SNDT 子脚本均以 `0xF2` 正常结束。
- `WAVES.K2` 可完整解码为 32 个 RIFF/WAVE。

## SNDT 剧本重建

- `story/sndt_disasm.json`：完整指令清单（来自同事 `_拆包`，已独立验证）
- `story/sndt_dialog.md`：对话重建
- `story/scenario_flow.md`：剧本流视图
- `tables/sndt_colleague_validation.json`：独立验证统计

`C8`（长度 3、16 位 big-endian 文本 ID）已验证为高编号文本引用：

- SNR0：C8 命中消息范围 246/248（99.2%），覆盖 246/247 条消息（99.6%）
- SNR1：3054/3058（99.9%），覆盖 3057/3739 条消息（81.8%）
- SNR2：2599/2610（99.6%），覆盖 2608/3673 条消息（71.0%）

## 仍未完全解码

- `SNR*.DAT` 的控制/分支/flag/任务奖励和战斗结算语义（文本引用已大幅补齐）。
- `EVENT.DAT`：已拆成 12 张事件图，见 `rendered/verified/event/` 与 `tables/event_dat_images.json`
- `GRAPH.DAT` / `GRAPH2.DAT`：已解码，见 `rendered/verified/graph/`
- `SDATA.DAT`、`TRANSIT.DAT`、`KNO.DAT`、`HDAT.PUT` 的结构/语义
- `DATA1` parts 与港口/船舶/战斗数据的语义映射
- `KOUKAIGD.DAT` 存档结构
- `END_LOGO.DAT` 等展示资源
- `WORLDMAP` parts 的渲染验证

## 同事互补来源

同事目录：`E:\Games\大航海时代2外传\_拆包`

- 重叠的 14 个 LS11 容器、747 个 parts 哈希完全一致。
- 额外拆出 MONKAO，并已并入本目录；其 256 个 parts 与本目录哈希一致。
- 额外提供 280 张 IAE/IAP 精灵图，已复制到 `rendered/iae_iap`。
- `MENU.DAT` 有效文本已整理到 `tables/menu_items.json`。
- `MESSAGE.DAT` 同事文本存在编码错位，已按 GBK→CP932 重新解码为 `tables/messages_system_fixed.json`，仍需和原始文件复核。

## NPK016 与 WORLDMAP 结构

- `npk_chunks/`：GRAPH.DAT 70 个、GRAPH2.DAT 2 个 NPK016 块，共 72 个
- `tables/npk_containers.json`：每块的原偏移、大小、头部字段与 SHA-256
- 像素压缩尚未解码
- `tables/worldmap_structure.json`：WORLDMAP 3 个 parts 的比特流结构摘要
- `rendered/worldmap/`：同事生成并 adopted 的 worldmap_part0/1/2、combined、thumb；combined 缩略图可见世界大陆轮廓，调色板/尺寸仍需确认

## 同事产物采用情况

- 已采用：IAE/IAP 280 张精灵、SNDT 反汇编/对话、爵位与官职表、3 张 logo、MENU 文本。
- 未采用：CHAR 渲染（样本视觉未确认）、同事的 PORTCHIP atlas（其位平面渲染已被我们的 nibble-high 4bpp 解码与实机截图验证推翻）、MONKAO 像素未解说法（我们已按 KAO 3-plane 解码验证：245/256 重复，11 个唯一）。
- LOGO 文件：`rendered/logos/acer_logo.png`、`end_logo.png`、`press_logo.png`；调色板仍未完全确认。
- 爵位/官职表：`tables/titles.json`；港口→图集映射：`tables/chip_no.json`。
