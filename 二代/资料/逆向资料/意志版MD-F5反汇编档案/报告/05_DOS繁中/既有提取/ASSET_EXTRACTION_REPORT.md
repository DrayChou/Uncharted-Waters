# 《大航海时代2》资产提取报告

> 生成时间：2026-07-05
> 源码目录：`E:/Games/大航海时代2/sea2/`（DOS 原版繁中，1994，KOEI）
> 交叉参考：`E:/Games/大航海时代2外传/`（外传 for Windows 95，1998）、英文版研究仓库 `raw/`
> 输出目录：`E:/Games/大航海时代2_extracted/`

---

## 0. 重要前提：三个版本互不混用

| 版本 | 平台 | 数据 | 本报告用途 |
|------|------|------|-----------|
| **sea2 原版繁中** | PC DOS (1994) | `E:/Games/大航海时代2/sea2/`（64 文件） | **唯一数据真相源** |
| 外传 Windows 95 | PC (1998) | `E:/Games/大航海时代2外传/` | 仅交叉验证码位/格式 |
| 英文版研究仓库 | PC | `…/uncharted-waters-2-research-main/raw/` | 仅格式参照（与 sea2 已 md5 验证为不同版本） |

> ⚠️ sea2 与英文版 `raw/` 的 `KAO.LZW / TRANSIT.DAT / GRAPH.DAT` 经 md5 验证**内容不同**，不可直接互换；本报告所有 sea2 资产均从 `sea2/` 原始文件解码，英文版仅用于**格式参照**与**逐字节比对验证**。
>
> ⚠️ **没有任何生成图像被冒充为原图**。以下所有 PNG 均为从原始游戏数据**确定性解码**而来（算法移植自研究仓库 `scripts/`），非 AI 生成、非重绘。

---

## 1. KOEI 繁中双字节码表（文本解码基础）

- 工具：`tools/rebuild_charmap.py`（数据驱动对齐 + 多数表决 + 冲突检测）
- 真相源：`解出的游戏文本.md`（5917 行）逐 token 对齐，多数表决。
- 成果：**码表 2273 码位**（`tables/koei_cht_reconstructed.json` + `tables/KoeiCht_reconstructed.txt`）。
- 交叉验证补码：
  - 攻略推断 `GUIDE_INFERRED` 9 码（錫/干/林/云/柯/欽/巽/州/澳）。
  - 外传推断 `WAIGUAN_INFERRED` 9 码（輪/炮/斯/頓/邱/森/季/隆/俄）。
  - 物品名推断 `ITEM_INFERRED` 5 码（偃/氅/朵/柄/鳳）。
  - 女侍名推断 `WAITRESS_INFERRED` 2 码：
    - 莉（`9f30`）：Lillian 记录重叠码 `[9f30][9f30]安`=莉莉安、Natasha `娜塔[9f30]`=娜塔莉 互证；莉 此前未收录、9f30 邻接 9f32=荷 同艹部；仅女侍名表 4 处，主文本零出现。
    - 乃（`92a4`）：Layla（亚历山大港）名 `[92a4]麗`=乃麗。三重验证（2026-12-24）：① `92a0–92fd` 为笔画块，`92a4` 位于 七(`92a3`)/了(`92a6`) 之间，乃=2 画吻合；② seicing.com 女侍列表 Layla(Alexandria)=乃丽；③ 新浪博客攻略「酒場女 乃麗=亞力山卓(Alexandria)」=Layla，与字节 `[92a4]麗` 完全对应。
  - 结局/开场叙事推断 `END_INFERRED` 4 码（源 `END.EXE` 3 块 + `OPEN.EXE` 1 块叙事文本）：
    - 欣（`97bb`）：3 处固定词互证「令我欣慰 / 欣然接受 / 欣喜萬分」。
    - 史（`93b7`）：2 处「近代史」互证「如果近代史是從… / 拉開了近代史的序幕」。
    - 孜（`9597`，2026-12-25）：END.EXE 0x94d2 块「…而孜孜不倦地繼續探索」=固定成语「孜孜不倦」（孜×2，无其他候选）；95xx 块活跃（95e9=沉 等）。
    - 邀（`ab88`，2026-12-25）：**跨文件互证**——END.EXE 0x9e18「我邀請勞拉」+ OPEN.EXE 0xa719「梅爾卡特邀請」，两个不同可执行文件、两个不同语句均「邀請」；abxx 块活跃（abf0=禮 等）。
    - **低频码系统审计（2026-12-25）**：另排查 exe_texts 中 12 个低频双字节码，**全部排除、均保留 `<xx>` 占位**：
      - ① 7 码字符**已收录**（一字两码冲突）：`a4f8`=炸(99b7)、`d8c6`=裡(a3d2)、`a3f9`=橫(a8f6)、`a6f7`=誠(a3e1)、`9fec`=窮(a7ab)、`a8e7`=修(9ab9)、`9a82`=怪(9765)。
      - ② 5 码为**新字但证据不足**（仅单一出现、主文本/md 零互证）：`9893`=促?（促進）、`a9e6`=錄?（記錄）、`a6e7`=憂?（無憂無慮）、`a3b9`=董?（古董）、`a4e4`=徹?（徹底）。语境读法虽唯一，但不达「≥2 独立互证」门槛（对比 孜=成语内×2、邀=跨两文件），故不入表。
- **回读验证：5874/5878 段与 md 完全一致**（4 段差异经核实为 md 文档自身损坏，非码表错误）。
- ✅ **孤立码审计（2026-12-25）**：±8 邻域全空的孤立码共 **28 个**（如 `b9a9`=唭、`ad7a`=麗、`81b0`=─、`b086`=犰、`b7e8`=狳、`bc36`=蚺、`bcca`=喨 等）。审计：① 28 个字符在已解码语料中**全部至少出现一次（0 死码）**；② 仅出现 1–2 次的稀有孤立字符**全部见于真相源 md**（犰/狳/蚺/喨/惷/蔻/蝟/燿 各 1 次，唭/凊/鉤 各 2 次），已涵盖于回读验证。结论：孤立码为 KOEI 码表合理稀疏区（含动物名等冷僻字），非误配；「孤立即可疑」的早期担心不成立。
- 残留未知码：messages 1、snr3 1、snr5 2、colony 1（多为控制码，非缺字）。

---

## 2. 游戏文本（全部解码，共 11193 条）

工具：`tools/decode_all_text.py`，输出 `text/*.json`：

| 文件 | 条数 | 来源 |
|------|------|------|
| messages.json | 1022 | MESSAGE.DAT |
| menu.json | 61 | MENU.DAT |
| snr0–snr6.json | 192/1176/917/532/234/326/926 | SNR0–6.MES（剧情脚本） |
| names.json | 192 | NAME.TBL（水手名） |
| colony.json | 201 | COLONY.DAT |
| items.json | 100 | ITEM.MES（物品说明） |
| koukai2_dat_texts.json | 5314 | KOUKAI2.DAT |
| exe_texts.json | END.EXE 3 块 / OPEN.EXE 1 块（257 行） | 片头/片尾可执行档（`tools/extract_exe_texts.py`） |

> exe_texts.json 由 `tools/extract_exe_texts.py` 生成（块范围人工核对为常量）：按 0x00 分段、重建码表解码、过滤机器码段（含 ESC `<1b>`/`(Err=`/`File Not`/纯控制字符/全角空格）。已清除早期手工本混入的 6 行机器码（含块首 garbled `(Err=%d)`/`File Not %s`）；余 74 个 `<xx>` 占位符为叙事文本中未收录码位（2026-12-25 补 `9597`=孜、`ab88`=邀 后由 82 降为 74）。

MAIN.EXE 内嵌表（`tools/extract_main_exe.py` → `tables/main_exe_tables.json`）：
- **船名 25 艘** @`0x42F52`（步长 22）：輕木帆船 … 關船。
- **港口名 132 条** @`0x432A8`（步长 22，约 130 有效）。
- 内嵌文本 544 条（商品/酒类/武器/船员职位/国家/技能/船格/船首像/发现物类别/物品类别/称号等）。

---

## 3.  Graphics 资产

### 3.1 二代船图（sea2 GRAPH.DAT）— ✅ 完成且标注
- 工具：`tools/extract_graph_dos.py`（移植研究仓库 `scripts/art/graph-format.ts`）。
- GRAPH.DAT 记录 28–52 = 船 ID 0–24，128×96，4bpp planar。
- 输出：`art_dos/ships/ship_NN_<中文船名>.png` × 25 + `ships_sheet.png`（3200×96）。
- 船名取自 MAIN.EXE 船名表，**已逐张标注**。
- 注：GRAPH.DAT 共 65 记录，严格解码成功 61，宽松恢复 4（#0/#2/#3/#62，尾部字节未消耗，见 §5.3）。

### 3.2 KAO.LZW 头像 / 发现物 / 物品图标 — ✅ 解码完成
- 工具：`tools/extract_kao_dos.py`（移植 `scripts/shared.ts` `decodePlanar` + `portraits-items-discoveries`）。
- sea2 `KAO.LZW` 为标准 LS11 归档，**256 成员**：
  - **头像 0–127**：64×80，3bpp planar，palette3（8 色）。→ `art_dos/kao/portraits/`（128 张）+ `portraits_sheet.png`。
  - **发现物图标 128–212**：48×48。→ `art_dos/kao/discoveries/`（85 张）+ `discoveries_sheet.png`。
  - **物品图标 213–255**：48×48。→ `art_dos/kao/items/`（43 张）。
- **逐字节验证**：sea2 KAO.0–127 == 英文版 KAO.0–127（头像）；sea2 KAO.128–212 == 英文 KAO.128–212（发现物）；sea2 KAO.213–255 == 英文 KAO.227–269（物品图标）。

### 3.3 物品图标 ↔ 中文名称对应表 — ✅ 完成且验证
- **物品定义表**：sea2 `DATA1.LZW` 成员 15 @`0x075b4`，步长 20，结构 `[u16 价格/100][u8 评级][u8 类别][14B KOEI 名][u8 尾字节]`，**99 条**（`tables/sea2_item_table.json`）。
- **对齐验证（两层）**：
  - **数值层**：sea2 物品表与英文版 MAIN.EXE 物品表（@`277192`）的 `price(u16)/rating/category` **按索引 99/99 全等**（同一索引、同样数值）。
  - **名称/slice 层**：sea2 物品 i 的**名称与图标** = 英文物品 **i+1**（sea2 跳过英文 `EN[0]="Dagger"` 占位记录）。即 **sea2[i] → EN[i+1]**，全表统一 +1 位移。
    - 语义证据：短劍→Short Sword、長劍→Long Sword、土耳其彎刀→Scimitar、日本刀→Japanese Sword、神劍→Rune Blade、聖騎士甲→Crusader Armor、假面地圖→Map of Mask、破壞神寶劍→Sword of Fate、最後的財寶→Treasure Chest。
    - 修正说明：旧版 `en_index(i)= i if i<79 else i+1` 有误（使 sea2[0]短劍→EN[0]Dagger slice0，导致短劍与宝箱共用图标）；现统一为 `en_index(i)=i+1`，图标按语义正确归组（剑类 2–4、弯刀 6–7、铠甲 11–14、仪器 15–18、地图 26、宝物 42）。
- **图标映射**：sea2 物品 i → 英文 EN[i+1] 的 `imageSlice` → 图标 `KAO.(213 + slice)`（slice 0–42 → KAO 213–255）。
  - 共用图标说明：地图（10 张）共用 slice 26；私掠许可/免税证各 6 张共用 slice 24/25；部分宝物共用 slice 42；`slice 0` 为占位/特殊物品（空白/贖罪狀/免罪符/預備/最後的財寶）共用。
- 成果：**`tables/sea2_item_icon_map.json`**（99 条，含中文名/英文名/价格/评级/类别/slice/图标文件）+ `art_dos/kao/items_labeled_sheet.png`（43 图标联络表，标注中文名）。
- 物品说明文本：`text/items.json`（100 条，ITEM.MES）。

### 3.4 外传船图 — ✅ 提取并标注（含推断说明）
- 外传 `GRAPH.DAT`（NPK016，72 chunk）中 128×96 的 chunk **28–52、69**（26 张）为船图。
- 输出联络表：`E:/Games/大航海时代2外传_extracted/rendered/ships_labeled_sheet.png`。
- 船名取自外传 `tables/data1_ship_names_cn.json` / `data1_ships_full.json`（25 船：id 255 バルシャ/轻木帆船 … id 23 関船/关船；另 7 条「洋上要塞」）。
- ⚠️ **诚实说明**：
  - 外传船图为 **Windows 95 重制版重绘**，与 sea2 船图**像素不同**（差异约 79%），不可互换。
  - chunk↔船名按**记录顺序**对齐（外传 chunk 28+i = 外传船表第 i 条，id 255,0,1,…,23），与 sea2/英文版「GRAPH 记录 28 = 首船」惯例一致，但**未经像素级逐船验证**。
  - chunk 69 含独特洋红色（magenta），疑为「洋上要塞」或特别船只，**未确认**。

### 3.5 发现物图标 ↔ 中文名称对应表 — ✅ 完成
- **发现物定义表**：sea2 `COLONY.DAT` @0，步长 177，**100 条**（`tables/sea2_discoveries.json`）。
  - 结构：`name` CSTR@0（KOEI 双字节，0x20 填充至 15/16B）→ `picture` u8（name 后填充区内，可缺省）→ `description` CSTR@16。
  - **图标公式**：`KAO = 128 + picture`（picture 0–84 → 发现物图标 KAO.128–212）。
  - 97/100 条有 picture；3 条缺省（迪歐哥石碑/迪亞士石碑/恐鳥，对应英文版 picture=32 默认值）。
  - 与英文版 `raw/COLONY.DAT`（步长 293）rec0–2 的 picture 值一致（斯通亨奇列石=57、羅塞塔石=31、金字塔=26），但**记录顺序不完全相同**，跨版本对照仅作参照。
  - 最后 2 条（大航海時代/大航海時代Ⅱ）为游戏本身的彩蛋条目。
- 成果：**`tables/sea2_discoveries.json`**（100 条，含中文名/图标 KAO/描述）+ 已有 `art_dos/kao/discoveries/`（85 张图标）。
- 残留：巨石雕描述含 2 个未收录码位（`81c3`/`94b7`，疑为范围符号「～/至」），不影响名称。

### 3.6 角色头像 ↔ 名称对应表 — ⚠️ 部分完成（61/128 命名）
- **KAO 分配**（权威）：英文版 `KOUKAI2.DAT` record +0x14 显式存储的 `kao` 字节（研究仓库脚本 `characters/index.ts`）。KAO 文件 sea2/EN 逐字节相同，故适用于 sea2 头像。
- **中文名**（61 个命名，详见 `tables/sea2_portrait_map.json`）：
  - KAO 6–10 收藏家：執事麥克、摩力斯伯爵、拉納·吉姆、摩狄納公爵、摩爾迪斯教授
  - KAO 11–15 制图师：維拉夏諾、貝拉爾德·約蒂、里白羅、奧立維斯、梅爾卡特
  - KAO 16/17 技能教师：朱亞諾教授（天文）、沃爾夫（炮术）
  - KAO 20/24/27/29 君主：瑪努埃爾1世（葡）、卡洛斯1世（西）、亨利8世（英）、蘇萊曼大帝（土）
  - KAO 28/37 总督×2（總督；sea2 名佩特斯總督/耐普爾總督，与国家对应未确认）
  - KAO 30/127 故事角色：勞拉（Paula）、薩莎（Sapha）
  - KAO 97 酒馆老板：卡蕾珞娃（Carlotta）
  - KAO 98–126 酒馆女侍×29：中文名已提取（详见 `tables/sea2_waitresses.json`；28 条完整 + 2 条含缺字码 b9d7；`9f30`=莉、`92a4`=乃 已推断入表，Lillian=莉莉安/Natasha=娜塔莉/Layla=乃麗 转完整）
  - KAO 18/19/21/22/23/25/59/93/94/95/96 故事角色×11：英文名取自 `portrait-names.json`，中文名待 sea2 故事文本核实
- ⚠️ **限制**：
  - KAO 0–5（6 个）曾疑为 6 位主角头像，**该假设缺乏依据**（见 §3.7）：主角开场场景图已确认由 OPEN.EXE 例程 0x48C7 从 **OPGRAPH.LZW** 解码（非 KAO），「6 名对 6 头像」的计数推断随之失去支撑；KAO 0–5 真实身份不明（数据中无名引用，亦无证据为游戏内主角肖像）。
  - KAO 26、31–36、38–92（61 个）为水手/事件通用头像（无个体名）。
  - sea2 `KOUKAI2.DAT` 结构非 uniform（`ff XX` 字节非 KAO 索引，解读已弃用）；KAO 分配以 EN 显式字段为准。

### 3.7 OPGRAPH 开场动画图（OPEN.EXE）— ✅ 提取完成
- **源**：`sea2/OPGRAPH.LZW`（LS11/LZW 归档）→ `ls11.decode_archive` 得 **14 个成员**；每成员开头为大端 u32 偏移表（`4*record`），指向各记录头（u16LE 宽、u16LE 高、8×u16 调色板表、RLE 像素）。
- **解码**：记录格式与 GRAPH.DAT 相同，复用 `extract_graph_dos.decode_graph_record`（研究仓库 `scripts/opening/index.ts` 亦从 `graph-format.js` 引入同一解码器）。
- **工具**：`tools/extract_opgraph_dos.py` → **107 张** `art_dos/opgraph/opgraph_m<成员>_r<记录>_<宽>x<高>.png` + `opgraph_sheet.png` 拼合图。尺寸从 48×16（UI/文字）到 464×296（人物场景）、640×200（全景）。
- **意义（纠正旧假设）**：主角开场场景图在此，**不在 KAO 0–5**。开场人物顺序（研究仓库 `intro/index.ts` CHAPTERS，英文版）：João, Catalina, Otto, Ernst, Pietro, Ali；繁中名（OPEN.EXE 文本）：奧托·斯賓諾拉 / 卡特琳娜·艾蘭茨 / 恩斯特·洛佩斯 / 皮耶德·康迪 / 阿蘭·維斯特 / 約翰·法雷爾。
- ✅ **场景映射已钉**（`tables/sea2_opgraph_scene_map.json`）：research 仓 `raw/OPGRAPH/OPGRAPH.003–014` 与 sea2 成员逐字节对应（记录 MD5 全等）——**OPGRAPH.NNN = sea2 member NNN−2**；据 `game-details/opening.md` 场景表 + sea2 实际记录尺寸逐一核对，8 个角色场景（若昂/卡塔琳娜/奥托/恩斯特/皮耶德/阿蘭/三女/二男）的主图/补丁/眼睛帧均落实。
- ✅ **眼睛帧尺寸全数吻合**：8 场景主图/补丁/眼睛帧尺寸与 `opening.md` 场景表逐一核对一致（若昂 48×16、卡塔琳娜 48×24、奥托 56×24、恩斯特/皮耶德/阿蘭 48×16；三女 recs 6–8/12–14=48×16、9–11=48×24；二男 recs 0–4=72×40 发光眼、5–9=80×48）。早前疑虑的「9–11 为 48×24 而文档说 48×16」系误读——文档明记 9–11=48×24。
- ⚠️ **前导记录**：各角色主图前另有尺寸不一的方形前导记录（卡塔琳娜 168×168×3、奥托 32×32×5、恩斯特 96×96×3、皮耶德 56×64×3、阿蘭 136×136×3、三女 64×64×5），未见于场景表；二男的前导 recs 0–9 即发光眼帧（文档已记）。前导记录推断为角色面部/肖像元素，未经 trace 或像素验证（已记入 scene_map 的 `extra` 字段）。
- ✅ **成员映射已钉**（`tables/sea2_opgraph_member_map.json`）：逐记录 MD5 证实 **OPGRAPH.NNN == sea2 member NNN−2**（NNN=003–014 → member 1–12，12/12 全等）。research 独有 **OPGRAPH.000/001/002/015**（KOEI logo / 「Uncharted Waters」+「New Horizons」标题 / Title / 文本面板 part 15）——research 转储疑似英文版/完整 dump，sea2 繁中包无此四 part。
- ⚠️ **sea2 独有 member 0（15 记录）/ member 13（10 记录）**：research 无对应。基于记录数/尺寸/开场流程推断为繁中版特有画面（member 0 recs 0–1 尺寸 208×112/208×24 与 KOEI logo 部分重合、recs 10–14 为 5 个 32×32 图标；member 13 恰 10 记录呼应 part 15 文本面板），但**身份未经 OPEN.EXE trace 或像素验证**。

### 3.8 港湾城镇地图（PORTMAP.LZW）— ✅ 提取完成
- **源**：`sea2/PORTMAP.LZW`（101 成员，各 9216 B）+ `sea2/PORTCHIP.LZW`（14 成员：7 个 tileset ×（30720 B 图形 + 4 B 可走性数据））+ `sea2/CHIP_NO.DAT`（100 B，港湾→tileset）。
- **格式**（参照研究仓库 `scripts/ports/index.ts`，KOEI 引擎通用）：PORTMAP 成员 = 96×96 个瓦片索引（每字节一个瓦片号，0–239）；PORTCHIP tileset N = 成员 2N（30720 B = 240 瓦片 × 16×16 px × 4bpp VGA 平面编码）；`CHIP_NO.DAT` 给出港湾（0–99）的 tileset 号（0–6），港湾 100（补给港）固定 tileset 3（MAIN.EXE 0xDD9F）。
- **调色板**：游戏内固定 16 色（day），取自研究仓库 `paletteHex.day`；繁中版沿用同一套美术调色板。
- **工具**：`tools/extract_portmaps_dos.py` → **101 张** `art_dos/portmaps/portmap_NNN.png`（1536×1536，P 模式 16 色无损）+ `port_tilesets_day.png`（7 个 tileset 瓦片条）+ `tables/sea2_portmap_index.json`（港湾→tileset→成员映射）。
- **验证**：PORTMAP 全部瓦片索引落在 0–239（0 越界）；合成图调色板精确匹配 day 16 色；色彩合理（水=#0041c3 蓝、建筑/地=#e3b251、植被=#007161）；多港湾共用城镇地图（抽样指纹 27 个不同，与「30 补给港共享 map 100」一致）。
- ⚠️ 调色板沿用英文版硬编码值（两版游戏美术调色板相同）；未经与实际游戏画面像素级对比。

### 3.9 角色/市民精灵图（CHAR.LZW）— ✅ 提取完成
- **源**：`sea2/CHAR.LZW`（7 成员：CHAR.000–005 各 5120 B = 8 帧；CHAR.006 = 15360 B = 24 帧市民精灵）。
- **格式**（参照研究仓库 `scripts/portraits-items-discoveries/index.ts`）：每帧 32×32 像素，分 4 个 16×16 象限；每象限 1280 bits = 4 色平面 × 256 px + 1 透明平面 × 256 px（VGA 4bpp + 透明位）。调色板 16 表中仅偶数索引着色（0=黑 2=绿 4=橙红 6=浅橙 8=蓝 10=浅蓝 12=粉 14=米白）；不透明像素只用偶数索引，奇数仅见于透明像素。
- **工具**：`tools/extract_char_dos.py` → **7 条帧条** `art_dos/char/char{0..6}.png`（RGBA，透明背景，宽 = 帧数×32）。
- **意义**：CHAR.006 的 24 帧为游戏内市民动画（研究仓库 `townspeople.md`：0–7 蓝帽女子、8–15 橙衣男子、16–17 挥帽男、18–19 狗、20–21 戟守卫、22–23 老人）；其余 6 成员为其他角色/行人精灵。
- **验证**：每成员 bit 消耗 **100%**；不透明像素唯一色 = 8（与调色板吻合）；透明背景 ~58%；char6 各帧内容互异。
- ⚠️ 奇数色索引映射为黑（研究仓库调色板仅定义偶数索引；不透明像素实际不出现奇数索引，不影响可见内容）。

### 3.10 决斗剑客精灵图（IAP1–6 / IAE1.LZW）— ✅ 提取完成
- **源**：`sea2/IAP1–6.LZW`（六主角击剑精灵，n = 主角 ID + 1）+ `sea2/IAE1.LZW`（对手剑客）；各 35 成员（pose）、125 精灵。
- **格式**（参照研究仓库 `scripts/dueling/index.ts`）：每成员开头元数据表（u32BE@4 = 精灵数×8；每项 8 B：byte2=columns、byte3=rows、byte4–7=数据起点）；精灵数据 = columns×4×rows 字节，VGA 4bpp 平面（每 4 字节 = 8 像素）；决斗专用调色板（0=黑 1=透明 2=绿 4=橙红 6=橙 8=蓝 9=深蓝 10=浅蓝 12=粉 13=品红 14=米白）。
- **工具**：`tools/extract_duel_dos.py` → **245 条成员条带** `art_dos/dueling/{IAE1,IAP1..IAP6}/member_NN.png`（875 精灵按成员横排合并，RGBA 透明背景）。
- **验证**：元数据自洽（readUInt32BE(4) = 精灵数×8，数据起点连续）；色值全部落在已定义调色板内（无 3/5/7/11/15）；抽样条带透明背景 ~59%、不透明色 8 种（与调色板吻合）。

### 3.11 世界地图完整渲染（WORLDMAP.LZW + DATA1.LZW + MAIN.EXE）— ✅ 渲染完成
- **源**：`sea2/WORLDMAP.LZW`（3 块图）+ `sea2/DATA1.LZW` 成员 010（海岸表）/ 011（128 规则瓦片）/ 018（大瓦片表）+ `sea2/MAIN.EXE`（day 海面调色板）。
- **格式**（移植研究仓库 `scripts/draw-world-map` 管线，KOEI 引擎通用）：WORLDMAP 块 → 大瓦片图（540×360/部分）→ expandTileMap（2×2 → 1080×720 规则瓦片）→ keepLandTiles（大瓦片 ≥0x10 只保留 ≥0x34 规则瓦片）→ applyCoastTable（DATA1.010 海岸表：8 邻居陆地签名 + 气候带 + 沙漠扩散）→ restoreFixedLargeTiles（大瓦片 ≥0x13 按原样恢复）→ 三部分横向合并（美洲 + 欧非 + 亚洲 → 1080×2160 规则瓦片）。
- **调色板**：sea2 day 海面调色板位于 MAIN.EXE 文件偏移 **0x4785C**（经英文 day 调色板 entries 8–15 的 BGR(0-15) 模式搜索定位；海蓝 #0041c3 / 植被 #00b261 / 沙漠 #e3b251 等）。研究仓库公式（DS:0xA892）对 sea2 MAIN.EXE 不适用（构建不同，读到杂色），改用字节模式搜索定位。
- **工具**：`tools/render_worldmap_dos.py` → `art_dos/worldmap/worldmap_full_day.png`（34560×17280 全分辨率合并图）、`worldmap_overview_day.png`（2160×1080 概览缩略）、`worldmap_part{0,1,2}_day.png`（各 11520×17280）+ `tables/sea2_worldmap_render.json`（渲染参数与调色板）。
- **验证**：part0（欧非）瓦片图陆地 39% / 海 61%（68 种瓦片值，含沙漠 0x59）；概览海陆 66%/33%、三区域海占比（美洲 67% / 欧非 59% / 亚洲 72%）符合地理常识；渲染色与 day 调色板吻合（海蓝主导）。⚠️ applyCoastTable 的沙漠扩散以原图近似（非原地逐步扩散），其余管线忠实研究仓库；完整渲染未经像素级逐块验证。

---

## 4. 数据表（部分）

- `tables/main_exe_tables.json`：船名/港口名/内嵌文本。
- `tables/sea2_item_table.json`：99 条物品定义。
- `tables/sea2_item_icon_map.json`：物品↔图标↔中英文名。
- `tables/port_cross_validation.json` / `ship_cross_validation.json`：港口/船交叉验证。
- `tables/sea2_waitresses.json`：30 位酒馆女侍中文名（KAO 97–126）。
- `tables/sea2_name_table.json`：**NAME.TBL 96 条角色名**（`tools/extract_name_table.py`，96 记录 × 26 B，角色名字池）；经核对首 6 条（阿方索/卡洛斯/吉爾/佩羅蒂/岡薩羅/羅德利）**并非六主角**（六主角为约翰·法雷尔/卡特琳娜·艾兰茨/奥托·斯宾诺拉/恩斯特·洛佩斯/皮耶德·康迪/阿里·维扎斯，均不在本表）。
- `tables/koei_cht_reconstructed.json` / `KoeiCht_reconstructed.txt`：码表。
- `tables/sea2_imported/`：港口/风场/存档等结构候选；`characters.json` 已重生成为完整 128 头像总表（见 §5.1）。

---

## 5. 已知缺口（诚实说明）

### 5.1 头像名称对应 — ⚠️ 部分解决（61/128 命名）
- ✅ **61 个命名角色**的头像映射已提取（`tables/sea2_portrait_map.json`，KAO+英文名+中文名+role）。
- ✅ **30 位酒馆女侍中文名**已提取（`tables/sea2_waitresses.json`，KAO 97–126，源 sea2 MAIN.EXE 0x3ff2e 女侍名表，记录用 EN (port,favor,flag) 三元组唯一锚定）：28 条完整，2 条含缺字码（`b9d7`，仅存于女侍名表+KOUKAI2 存档，主文本 MESSAGE/SNR/COLONY 零出现，本地无源可补）。`9f30`=莉、`92a4`=乃 已推断入表（`WAITRESS_INFERRED`：莉—Lillian 重叠码 `[9f30][9f30]安`=莉莉安 与 Natasha `娜塔[9f30]`=娜塔莉 互证；乃—Layla(亚历山大港) `[92a4]麗`=乃麗，笔画块+seicing.com+新浪博客攻略三重验证），Lillian/Natasha/Layla 转完整。KAO 分配以 EN 显式 `kao` 字段为准。
- ✅ **11 个故事角色**（KAO 18/19/21/22/23/25/59/93/94/95/96）已记录；英文名取自 EN `portrait-names.json`（研究者手写名），中文名待 sea2 故事文本核实。
- ⚠️ **其余 67 个头像未识别**（水手/事件人物等，数据中无名）。其中 **KAO 0–5 曾疑为六主角头像，现该推断失去依据**（主角开场图已确认在 OPGRAPH.LZW，见 §3.7），身份仍不明。
- ✅ `tables/sea2_imported/characters.json` 已重生成为完整 128 头像总表（61 实名 + 67 诚实标未识别，PNG 路径修正为 `art_dos/kao/portraits/`）；原占位假名（Character N）/错乱 category/失效路径（kao_png_v4/）已废弃。

### 5.2 发现物中文名称 — ✅ 已解决
- 100 条发现物的**中文名+图标 KAO+描述**已全部提取（`tables/sea2_discoveries.json`，见 §3.5）。
- 图标 KAO.128–212（85 张）已解码并可与名称对应。
- 残留：巨石雕描述 1 个未收录码位 `81c3`（疑为〜/至 范围符号，仅一处出现，按「单一出现符号不入表」原则未收录，原文保留 `<81c3>` 占位；不影响名称）。**新证据（2026-12-24）**：逐字节核对 COLONY.DAT 段 196，`81c3` 前后为全角数字 `82a5`=５、`82a1`=１、`82a0`=０，即原文为「５＜81c3＞１０公尺高」＝「5～10 公尺高」，确认为数字范围符号（～）；因仅一处出现且确切字形（～ U+FF5E / 〜 U+301C）未定，仍按原原则不入表。另一码位 `94b7`（=朵，「耳朵奇大」）已经 ITEM_INFERRED 入表并修补完成。

### 5.3 GRAPH 尾部字节记录（6 条，已宽松恢复）
- GRAPH.DAT #0/#2/#3/#62、GRAPH2.DAT #0（与 GRAPH.DAT #0 同特征：1621B）、ENDGRP.DAT #58：**声明尺寸内 RLE 完整**（全部行正常解码、图像内容合理），但记录尾部有未消耗字节（如 #0 "decoded 759 of 1621 bytes" 余 862B），被严格校验 `pos == len(rec)` 拒绝。尾部字节来源未明（疑为第二数据段或填充）；研究仓库同款解码器（`graph-format.ts`）同样拒绝。
- ✅ **宽松恢复**：`extract_graph_dos.decode_graph_record_lenient` 按声明尺寸解码并忽略尾部字节，输出 `*_tr.png` 6 张（144×56 ×2、640×400 ×2、320×40、272×104）。图像可用，但完整性未经像素级验证。
- 其余均正常：GRAPH.DAT 61/65 严格 + 4 宽松、GRAPH2.DAT 1/2 严格 + 1 宽松、ENDGRP.DAT 58/59 严格 + 1 宽松。船图不受影响（GRAPH.DAT 记录 28–52 全部成功）。

### 5.4 未提取的 LZW 地图/角色档案 — ✅ 全部提取完成
以下 sea2 LZW 档案经成员级勘察确认为**结构化二进制数据**（非 GRAPH 记录格式）。**PORTMAP/PORTCHIP/CHIP_NO 已解码提取**（§3.8）、**CHAR 已解码提取**（§3.9）、**IAP/IAE 决斗精灵已解码提取**（§3.10）、**WORLDMAP 已完整渲染**（§3.11，瓦片图 + 海岸表 + 地形 + day 调色板）：

| 档案 | 成员数 | 单成员尺寸 | 状态 / 勘察结论 |
|---|---|---|---|
| `PORTMAP.LZW` | 101 | 9216 B（恒定） | ✅ **已提取**（§3.8）：96×96 瓦片索引，101 张港湾城镇图。 |
| `PORTCHIP.LZW` | 14 | 30720 B + 4 B 交替 | ✅ **已提取**（§3.8）：7 个 tileset 瓦片图形（240 瓦片 × 16×16 × 4bpp）。 |
| `WORLDMAP.LZW` | 3 | 21973–25394 B | ✅ **已完整渲染**（§3.11）：瓦片图（540×360 大瓦片/部分）+ DATA1.010/011/018 + MAIN.EXE day 调色板 → 全分辨率合并图（34560×17280）+ 概览 + 各部分。 |
| `CHAR.LZW` | 7 | 5120 B（恒定）/ 15360 B | ✅ **已提取**（§3.9）：角色/市民精灵（VGA 4bpp + 透明平面），7 条帧条；CHAR.006 = 24 帧市民动画。 |
| `IAP1–6.LZW` | 各 35 | 1976–140200 B 不等 | ✅ **已提取**（§3.10）：六主角击剑精灵（VGA 4bpp + 决斗调色板），各 125 精灵。 |
| `IAE1.LZW` | 35 | 1528–10544 B | ✅ **已提取**（§3.10）：对手剑客精灵，125 精灵。 |

- **状态**：PORTMAP/PORTCHIP/CHIP_NO 已渲染为图像（§3.8）；CHAR 已渲染为精灵帧条（§3.9）；IAP/IAE 决斗精灵已渲染为成员条带（§3.10）；WORLDMAP 已完整渲染为全分辨率世界地图（§3.11）。**所有 LZW 档案均已提取/渲染。**
- **与已提取资产的关系**：物品图标已确认走 `KOUKAI2.DAT` 成员 0（见 §3.3），港湾/人物头像已走 `KAO.LZW`（§3.2）；上述档案为引擎底层地图/角色数据，与已完成的展示资产互补。
- **建议**：LZW 档案提取已收官。若需进一步，可考虑为全分辨率世界地图生成更多缩略层级，或核对海岸表沙漠扩散的原地语义（当前以原图近似）。

### 5.5 字体数据 `1.PAT` / `2.PAT` — ⚠️ 未提取（需 MAIN.EXE 逆向 + 像素验证）

- **判定**：`1.PAT`（173112 B）与 `2.PAT`（217600 B）为**繁中版特有的 CJK 字体位图数据**（英文版 `raw/` 无此二文件，MAIN.EXE 亦无文件名字符串引用，疑为动态加载）。`2.PAT` 经统计分析为 **6800 个字形 × 32 B（16×16、1bpp）**：每 32B 块墨迹（1-bit）数 30–142、均值 89.7（≈35% 密度），符合汉字字形笔画分布，非压缩/随机数据。
- **未提取原因**：
  1. **码位→字形索引映射未知且非线性**：码表码位范围 0x8130–0xd7fb（跨度 22219）但字体仅 6800 字形，故非简单 `索引 = 码 − 基址`；映射表或算术藏在 MAIN.EXE 字体例程中，需反汇编才能确定。
  2. **本会话无图像视觉能力**，无法对字形渲染做像素级核对（与 §5.3/外传 chunk 核验同一限制）。
- **影响评估**：字体属**低层展示资源**，非必需——游戏文本已按码位提取并经码表还原为 Unicode（§2），可用任意 CJK 字体正常阅读；`1.PAT`/`2.PAT` 仅影响“复刻游戏原字体”这一小众需求。
- **状态**：⚠️ 未提取。若日后需复刻原字体，需：① 逆向 MAIN.EXE 字体加载/索引例程确定码位→字形映射；② 配合像素级验证逐字核对。

---

## 6. 关于「意志加强版 E6/F5+」— ⚠️ 不在本批文件中

经核实（联网检索），**「大航海时代2 意志加强版」**是：
- **民间 ROM 改版**，基于 **世嘉 MD（Mega Drive）日文原版**《大航海时代2》，由**「意志之路」汉化组（Ken_Tse）**制作并全文汉化。
- **E6 / F5+ 是其版本号**：`1.9E6`（2021）、`1.9F5`（2024）、`1.9F5+修正2`（2024-04-08）。并非截图编号。
- 新增内容：3 个大明朝背景角色（《东方余晖》，共 9 主角）、捕鱼系统、大明道教系统、分舰队系统、四大海怪/幽灵船、重新设计的单挑系统等；困难模式地图完全重绘。

**关键事实**：
1. 意志加强版是 **MD 平台 ROM**，其数据结构与本报告所依据的 **PC DOS 版 / Windows 外传版****完全不同**（不同平台、不同移植、不同数据布局）。
2. **本批文件（sea2 DOS 版 + 外传 Windows 版）中不包含意志加强版的任何内容**，因此无法从中提取 E6/F5+ 的截图或新增数据。
3. 若需分析意志加强版，必须**另行提供其 MD ROM 文件**，并用 MD 专用工具链（而非本报告的 DOS 工具）解析。

**正规获取途径**（供参考，请自行判断版权与安全性）：
- 官方发布方：**意志之路汉化组**论坛（`kxb4u.com/yzzl`，Ken_Tse 发布帖）。该组曾就 1.9E6 被破解商用发表声明。
- 参考仓库：GitHub `DrayChou/Uncharted-Waters`（`二代/意志加强版 ROM` 目录，含 ROM 与 macOS 存档修改器）。
- 运行环境：MD 模拟器（Fusion / Genesis Plus / Reticulate 等；注意部分模拟器核心存在兼容性问题）。

> 本报告**不会**把 DOS 版/外传版资产冒充为意志加强版内容，也不会提供来源不明的 ROM 下载。

---

## 7. 工具清单（`tools/`）

| 工具 | 用途 |
|------|------|
| `rebuild_charmap.py` | 码表重建 + 回读验证 |
| `extract_main_exe.py` | MAIN.EXE 船名/港口/内嵌文本 |
| `decode_all_text.py` | 全部 MES/DAT 文本解码 |
| `extract_exe_texts.py` | END.EXE/OPEN.EXE 叙事文本块提取（复用 decode_all_text 码表，过滤机器码） |
| `extract_graph_dos.py` | GRAPH.DAT/GRAPH2/ENDGRP 图像（含船图） |
| `extract_kao_dos.py` | KAO.LZW 头像/发现物/物品图标 + 物品映射 |
| `extract_opgraph_dos.py` | OPGRAPH.LZW 开场动画图（107 张，复用 GRAPH 解码器） |
| `extract_portmaps_dos.py` | PORTMAP/PORTCHIP/CHIP_NO 港湾城镇地图（101 张，VGA 平面解码） |
| `extract_worldmap_dos.py` | WORLDMAP.LZW 世界地图瓦片图解析 + 简化海陆视图（§3.11 完整渲染的瓦片图部分） |
| `render_worldmap_dos.py` | 世界地图完整渲染（WORLDMAP + DATA1.010/011/018 + MAIN.EXE day 调色板，移植 draw-world-map 管线） |
| `extract_char_dos.py` | CHAR.LZW 角色/市民精灵图（VGA 4bpp + 透明平面，7 条帧条） |
| `extract_duel_dos.py` | IAP1–6/IAE1.LZW 决斗剑客精灵（VGA 4bpp + 决斗调色板，245 成员条带） |
| `sync_waitress_names.py` | 码表变更后同步女侍名到 3 份 JSON |

外部依赖：`E:/Games/大航海时代2外传_extracted/tools/ls11.py`（LS11/LZW 归档解码）、PIL、numpy。

---

## 8. 结论

- **文本**：11193 条全部解码，码表 2273 码位，回读验证通过。✅
- **角色名字表**：NAME.TBL 96 条角色名已提取（`tables/sea2_name_table.json`）；确认首 6 条非六主角（仅为名字池起始项）。✅
- **船图（二代）**：25 张，已标注中文船名。✅
- **物品图标↔中文名**：99 条映射，逐字节+语义验证。✅
- **发现物**：100 条中文名+图标对应**已解决**（`sea2_discoveries.json`）。✅
- **港湾城镇地图**：101 张已提取（`art_dos/portmaps/`，PORTMAP+PORTCHIP+CHIP_NO，VGA 平面解码，16 色无损）。✅
- **世界地图**：**已完整渲染**（`art_dos/worldmap/`：全分辨率合并图 34560×17280 + 概览 + 各部分；WORLDMAP 瓦片图 + DATA1.010 海岸表 + DATA1.011 规则瓦片 + DATA1.018 大瓦片 + MAIN.EXE day 调色板 0x4785C）。⚠️ 沙漠扩散以原图近似，未经像素级逐块验证。✅
- **角色/市民精灵**：7 条帧条已提取（`art_dos/char/`，VGA 4bpp + 透明平面，CHAR.006 = 24 帧市民动画）。✅
- **决斗剑客精灵**：245 条成员条带已提取（`art_dos/dueling/`，IAP1–6 六主角 + IAE1 对手，875 精灵）。✅
- **角色头像**：61/128 命名角色已映射（KAO+英文名+中文名+role）；酒馆女侍 30 位中 28 位中文名完整（Layla=乃麗、Lillian=莉莉安、Natasha=娜塔莉 等），2 位缺 `b9d7` 码（Lupe/Rukia）；其余 67 头像未命名（主角变体/水手/事件人物）。⚠️
- **外传船图**：26 张已标注（记录顺序推断，未经像素验证）。⚠️
- **意志加强版 E6/F5+**：**不在本批文件中**，需另行提供 MD ROM。⚠️

所有图像均为原始数据确定性解码，无生成图像冒充。
