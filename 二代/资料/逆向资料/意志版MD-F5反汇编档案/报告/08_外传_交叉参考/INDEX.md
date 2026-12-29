# 大航海时代2外传 数据提取索引

## 概览

- **源文件**: `E:/Games/大航海时代2外传/` (只读)
- **输出目录**: `E:/Games/大航海时代2外传_extracted/`
- **总大小**: 36.4 MB
- **PNG 文件**: 1206 (rendered/)
- **JSON 表**: 131（94 基础 + 30 借鉴 + 4 并行会话 + 2 海战RE + 1 跨会话调和）

> **2026-12-23 多会话交叉验证修正**：参考 ocean(01a29bed)/studio(01a29866) 两会话成果——
> ① 导入 `naval_coefficients_aftermath_solved` + `naval_boarding_loot_solved`（白刃战P/Q系数、登战、战利品、外交、名声、70 NPC舰队）；
> ② **交叉验证**：ocean 的 70 舰队（@6348–15525, stride 133）为权威；本包 `data1_npc_fleet.json`（97条）系误分类（实为港口坐标，TODO #41 已标）；
> ③ studio 会话写入的 `crew_loyalty_departure_v1.json`（水手忠诚/离队/欠薪机制）已纳入。
- **音频**: WAVES.K2 (34 WAV，位于 _拆包/rendered/，目录被并行会话改动)

## 核心数据表 (tables/)

### 角色数据
- `data1_char_records.json` — 113 条角色记录 (50B/条, @3627)
- `data1_char_stats.json` — 113 条角色属性 (9维属性+等级+年龄)

### 船只数据
- `data1_ships_full.json` — 25 艘船 (22B/条, @20716)
- `data1_ship_names_cn.json` — 32 条船只中文名称 (含洋上要塞)

### 物品数据
- `commodity_table_46.json` — ✅ **完整商品表**：46 种商品/10 分类，位于 koukaigd.exe@371072（非DATA1/SDATA）
- `data1_items_full.json` — 35 件物品 (20B/条, @22773)
- `data1_treasure_names_cn.json` — 5 件宝物中文名称

### 战斗数据
- `combat_formulas_solved.json` — ✅ **战斗公式**：炮击伤害路径(0x4117D0)+射界判定(0x410360)+9种火炮/32船型+技能位/职位表

### 游戏系统数据
- `palette_evidence_solved.json` — ✅ **调色板证据**：BRG三元组+11调色板+NPK解码/图形绘制路径
- `worldmap_lookout_coast_solved.json` — ✅ **瞭望海岸**：瞭望/海岸发现机制(半径/远近/扫描)+16案例
- `kno_layout_candidates.json` — KNO.DAT 字形候选(低半字节优先+7点采样)
- `player_inventory_fleet_links_candidates.json` — 玩家背包/舰队静态关联候选
- `windcur_grid_solved.json` — ✅ **风海流网格**：WINDCUR.DAT 解码 30x15 网格+12月份风层+2洋流层
- `bank_balance_solved.json` — ✅ **银行机制**：存款/取款/借贷/还款(正存负贷)+10信用等级
- `sndt_hamburg_guns_solved.json` — ✅ **汉堡火炮**：特殊火炮获取条件(14门槛)+商店变体+火药道具
- `locations_regions_candidates.json` — 地点区域候选表(发现物/区域/港口候选)
- `shipyard_orders_refit_solved.json` — ✅ **船厂订单**：造船订单+改装机制(底线/工期/取船/收费)
- `port_investment_solved.json` — ✅ **港口投资**：投资/发展机制(字段/上限/归属重算)
- `sndt_duel_branches_solved.json` — ✅ **单挑机制**：决斗事件分支+XP阈值+等级上限
- `sndt_duel_equipment_solved.json` — ✅ **单挑装备**：特例装备+默认装备+AI攻防
- `sndt_rank_gate_solved.json` — ✅ **爵位门槛**：升级条件(R29<=8+名声公式+标志位)+藏宝图加成
- `port_services_bargain_solved.json` — ✅ **港口服务**：商店/酒馆/饮酒+议价规则+15 NPC投资表
- `supplies_weather_solved.json` — ✅ **补给天气**：食物/淡水补给+44天气危害格+消耗规则
- `sea_hazards_figureheads_solved.json` — ✅ **海怪塑像**：11船神像+海上危害规则(鼠疫/坏血病/风暴)
- `fleet_people_ship_params_candidates.json` — 舰队人物参数候选表(运行时用途未确认)
- `trade_market_solved.json` — ✅ **贸易市场**：46商品+6势力免税证+100港口挂牌+买/售/区域规则
- `worldmap_routes_solved.json` — ✅ **航线图**：622节点/715边/130地点最近节点映射+连通性
- `navigation_speed_solved.json` — ✅ **航行速度**：移动模型(风向差/逐船性能/碰撞)+25船参数
- `worldmap_data1_011_index_solved.json` — ✅ **DATA1.011 瓦片集**(结构性)：128地形瓦片+32船舶帧+112编码quad+heading_map
- `data1_013_price_audit_solved.json` — ✅ **DATA1.013 代码审计**(结构性)：312B嵌入代码+物品价格买/售路径+100物品价格
- `hero_fame_rank_solved.json` — ✅ **爵位名声系统**：国家10头衔/海盗4头衔+晋升公式+朝贡规则
- `shipyard_catalog_solved.json` — ✅ **船厂目录**：25船型/11分组/6材料+新造船公式
- `people_skills_recruitment_solved.json` — ✅ **人物技能招募**：5技能位/7职位/课程门槛+招募/工资规则

### 港口数据
- `port_locations_corrected.json` — ✅ **权威港口坐标表**：130 地点，修正偏移+坐标字段，130/130 验证
- `data1_port_names_v3.json` — 128 个港口名称 (22B/条, @31064) — 旧表，偏移 +3 错位，已被 corrected 取代
- `data1_ports_with_coords.json` — 港口坐标数据（旧表，u16_18/20 字段误判，已被 corrected 取代）
- `data1_npc_fleet.json` — 97 条记录（实为发现物记录错位，非 NPC 舰队；真舰队 @6348 70条×133B）

### 经济数据
- `data1_market.json` — 市场表 (768×8B, @24832, 93 条有效)
- `ports_za.json` — 101 港口经济数据 (24B/条)；与同事 DOS 版 Za_dat.dat 98/101 条字节一致
- `transit_dat_analysis.json` — TRANSIT.DAT 结构分析 (部分解析)

### 特殊数据
- `data1_sdata_9b_records.json` — 249 条 9B 记录 + 57 section 元数据
- `message_text.json` — 1017 条消息文本 (MESSAGE.DAT)
- `colony_text.json` — 殖民地文本 (COLONY.DAT GBK)
- `koukaigd_structure.json` — KOUKAIGD.DAT 结构
- `koukaigd_npc_names.json` — NPC 名称

### 脚本/对话
- `sndt_disasm.json` — SNDT 反汇编 (86529 指令, 33.5% 已识别)
- `sndt_dialog.md` — 对话分析
- `scenario_flow.md` — 剧情流程

## 图形资源

### 世界地图 (worldmap/)
- 5 张 PNG (11520×17280 部件, 合并 11520×5760)

### 港口地图 (portmap_preview/)
- 101 张港口小地图 PNG

### 肖像 (kao/portraits/, monkao/portraits/)
- 157 张肖像 PNG (KAO)
- 128 张肖像 PNG (MONKAO)

### 物品图标 (kao/items/, monkao/icons/)
- 175 张物品图标 PNG (KAO)
- 128 张图标 PNG (MONKAO)

### IAE/IAP 图形 (iae_iap/)
- 291 张 PNG

### 其他
- `logos/` — 3 张 logo PNG
- `portchip/` — 7 张港口芯片 PNG

## LZW 拆包 (_拆包/)
- `ls11/` — 1035 个 LZW 解压部件
- `npk_chunks/` — 72 个 NPK 块
- `saves/` — 11 个存档槽

## 工具脚本 (_拆包/)
- `ls11.py` — LZW 解压
- `render_iae_iap.py` — IAE/IAP 渲染
- `render_portchip.py` — 港口芯片渲染
- `sndt_disasm.py` — SNDT 反汇编

## 文档
- `EXTRACTION_REPORT.md` — 技术报告
- `extraction_status.json` — 机器状态
- `INDEX.md` — 本文件

## 待解决项
1. **港口数据表 (EXE .data)** — 端口数据表在 EXE .data 中为全零，需运行时填充
2. **半角片假名船名验证** — ｦﾇｽﾎﾉ, ｼﾇﾍｰﾎ, ｽﾎｸｲ (保留原样，待游戏内确认)
3. **SNDT 未知操作码** — 66.5% 未识别 (需运行时验证)
4. **HDAT.PUT 解码** — 自定义编码，需动态分析（否定结果已文档化）

## 已解决 (2026-12-23)
- ✅ **存档结构** — header 151B + stride 31226 × 10 槽 + 7 势力关系矩阵，更干净模型取代 stride-27 误判（save_structure_factions_solved.json）
- ✅ **DATA1.011 瓦片集 (结构性)** — 128 地形瓦片(128B)+32 船舶帧(image+mask)+112 编码quad 地形引用，heading_map 8朝向映射（worldmap_data1_011_index_solved.json）
- ✅ **DATA1.013 嵌入代码 (结构性)** — 312B=16位x86代码(114指令)+10条小表；物品价格买/售路径解码，100物品价格参数（data1_013_price_audit_solved.json）
- ✅ **战斗公式** — 炮击伤害路径(0x4117D0)+射界判定(0x410360)+9种火炮/32船型表+技能位/职位表，借鉴 ocean-engine（combat_formulas_solved.json）
- ✅ **商品表** — 46 种商品/10 分类完整表位于 koukaigd.exe@371072（非DATA1/SDATA）；区域价格=13贸易区×128B（commodity_table_46.json）
- ✅ **TRANSIT.DAT 结构** — 20 块 24×80 4bpp planar 图像，两组（语义部分明确）
- ✅ **世界地图位流解码** — JohanLi 格式逐字节适用，精确位消耗，语义渲染验证
- ✅ **NPK016 (GRAPH/GRAPH2)** — LZSS 变体解码，74 块
- ✅ **WAVES.K2** — 34 WAV 提取
- ✅ **Logo 资源** — acer/press/END_LOGO 已解码验证（8bpp，640×480/400，低噪声）
- ✅ **DATA1.010 沿海 LUT** — 结构解码（512B，前256B全0x41）
- ✅ **MONKAO/KAO 像素格式** — 字节交错 4bpp planar（plane p = data[p::4]），1920B=48×80、864B=48×36，100% 复现现有渲染；MONKAO 245/256 成员与 KAO 重复
- ✅ **SDATA 间隙区域澄清** — @22130–22773 和 @23473–24832 非间隙，由 table_13x128 和 table_100x38 覆盖；SDATA 19209–27597 连续
- ✅ **港口坐标对齐** — 修正记录偏移（日文 DATA1.015@31061 / 中文 SDATA.DAT@27597）与坐标字段（+0/+2 u16，日文大端/中文小端）；130 地点全部验证（旧表 128 条为 +3 错位）；坐标范围 X:64-2100/Y:60-906 匹配 2160×1080 世界逻辑坐标（port_locations_corrected.json）；附带的 97 条"NPC 舰队"实为发现物记录错位


## EXE 逆向工程分析

### 分析工具
- **zword v0.2.4** (commit 9c1c01851658)
- 目标: koukaigd.exe (大航海时代外传)
- 函数总数: 953 (338 完整, 615 部分)

### 关键发现
- **玩家结构体**: g_4904c0 (x@0, y@2, fleet@0x2b)
- **NPC 船队**: 0x4c0400 (9B/成员)
- **视口尺寸**: 640×400
- **数据访问器**: 12 个 (stride/base 对)
- **战斗函数**: 12 个
- **船名表**: 134 个 (0x4817d8)
- **文件分区**: 95 个 (0x45c5c0)

### 分析文件
- `tables/exe_reverse_analysis.json` - 完整分析数据
- `tables/EXE_REVERSE_ENGINEERING_REPORT.md` - 详细报告
- `tables/zword_sweep_export.tsv` - 函数扫描导出 (3.2MB)


## 最近进展 (2026-12-23)

### 重大突破
- **世界地图解码解决 (WORLDMAP.LZW)**: 采用 JohanLi 二代研究格式，外传逐字节适用。3 part，每 part = 2700B 头 + 位流；1350 块 × 12×12 大瓦片索引 → 45×30 块网格 → 540×360 大网格 → 1080×720 常规网格。模板 5 = 全零海洋基底；is_diff 标志 + 144 位修正掩码 + 逐像素 8 位值。**验证：part_0000 精确消耗 181552/181552 位，剩余 0**。语义渲染（reg 0=蓝水, 65=绿草, 其他=棕地）验证大陆布局。产物：`tables/worldmap_decode_solved.json`、`tables/worldmap_large_tile_grids.npz`、`rendered/worldmap_final/`。
- **NPK016 解码解决 (GRAPH.DAT/GRAPH2.DAT)**: i386 LZSS 变体（解码器 exe @0x453477），72+2 块 → 74 PNG。工具：`tools/npk016_decode.py`。16 色 RGB444 调色板。
- **WAVES.K2**: 34 个有效 WAV (k2_0000–k2_0033)，1ch/8bit/22050Hz，共 76.5 秒。

### 新增/更新数据表
- `worldmap_decode_solved.json` — 世界地图位流解码（已验证）
- `worldmap_large_tile_grids.npz` — 3×540×360 大瓦片网格
- `worldmap_structure.json` — 更新 tileset_status（NPK 已解决）
- `transit_dat_analysis.json` — TRANSIT.DAT 解码为 20 个 24×80 4bpp 图像（两组）
- `hdat_put_analysis.json` — HDAT.PUT 确认自定义编码（否定结果文档化）

### 完成的分析
- **TRANSIT.DAT**: 20 块 24×80 4bpp planar 图像；全部连贯（非噪声）；两组（0-7 字形/边框类，8-19 抖动纹理）
- **HDAT.PUT**: 7×9216B；低熵 3.25 bits/B；非 8bpp/4bpp 图像、非标准压缩；自定义编码，需动态分析（否定结果终态）
- **DATA1.010**: 512B 沿海查找表（16 唯一值）
- **DATA1.018**: 大瓦片地图解码（0-15 为 2×2 水陆位掩码）

### 文件统计更新
- **总 JSON 表**: 87
- **已验证**: 18
- **未解决项**: 8
- **PNG**: 1206 (rendered/) + 995 (_拆包/rendered/)
- **WAV**: 34
