# EXE 逆向工程报告

**分析工具**: zword v0.2.4 (commit 9c1c01851658)
**目标文件**: koukaigd.exe (大航海时代外传)
**函数总数**: 953

## 关键发现

### 1. 玩家结构体 (g_4904c0)
- 被 49 个函数引用（最多全局变量）
- 偏移 0x00: X 坐标 (int16)
- 偏移 0x02: Y 坐标 (int16)
- 偏移 0x1a: 未知字段
- 偏移 0x2b: 船队数据起始（8B/成员，最多 10 个）

### 2. NPC 船队 (0x4c0400)
- 步长 9 字节/成员
- 访问器: sub_43b8f0
- 玩家船队: g_4904c0 + 0x2b
- NPC 船队: 0x4c0400 + (idx-10)*9

### 3. 视口尺寸
- 宽度: 640 像素 (x ≤ 0x27f)
- 高度: 400 像素 (y ≤ 0x18f)
- 验证函数: sub_406d20

### 4. 数据访问器 (12 个)
| 函数 | 步长 | 基址 | 调用者 | 用途 |
|------|------|------|--------|------|
| 0x43b830 | 14 | 0x4777a8 | 8 | ? |
| 0x43b850 | 27 | 0x477c48 | 67 | ? |
| 0x43b870 | 26 | 0x4777c8 | 1 | ? |
| 0x43b890 | 19 | 0x477a08 | 2 | ? |
| 0x43b8b0 | 133 | 0x47b8a8 | 26 | SDATA section table (stride 133 matches SDATA.DAT @9344) |
| 0x43b8d0 | 30 | 0x482070 | 38 | ? |
| 0x43b8f0 | 9 | 0x4c0400 | 32 | NPC fleet (stride 9 matches SDATA.DAT @21406); idx<10 uses g_4904c0+idx*8+0x2b |
| 0x43b920 | 22 | 0x482520 | 39 | ASCII digit string table (0-255), NOT ship stats |
| 0x43b940 | 12 | 0x482b50 | 13 | ? |
| 0x43b960 | 22 | 0x47f478 | 17 | ? |
| 0x43b980 | 26 | 0x47ffa8 | 8 | ? |
| 0x43ba00 | 22 | 0x4817d8 | 3 | SHIP NAME TABLE (half-width katakana, 256 entries) |

### 5. 战斗/交互函数 (12 个)
- `0x432f80` (216 行): coord packing 96*dy+dx, SDATA section access, flag manipulation
- `0x407500` (212 行): writes player pos to section record (port arrival?), checks 0x3c
- `0x4170d0` (199 行): 0x2710=10000 constant, fleet accessor, ship byte 15 read
- `0x434c60` (186 行): player + ship data
- `0x432a60` (182 行): player + ship data
- `0x418d90` (161 行): 100 - stat (0x64 - x pattern)
- `0x40ed50` (134 行): player + ship data
- `0x411a80` (94 行): player + ship data

### 6. 市场结构
- 函数: 0x41c0e0 (548 行)
- 步长: 0x48 (72 字节)
- 循环: 72 次（商品数量）
- 特殊值: 0x29 (41) 阈值检查, 0x59 (89) 特殊商品
- 数据源: sub_453be9(0x48fad0, ...)

### 7. SDATA.DAT 加载器
- 函数: 0x416860
- 字符串 VMA: 0x45f668
- 复制大小: 0x630 (1584 字节)
- 目标地址: 0x482520

### 8. 文件分区索引
- VMA: 0x45c5c0
- 格式: (offset u32, size u32) 对，累积偏移
- 总分区: 95 个
- 用途: sub_43b580 用于打包文件提取

## 未解决问题

1. **战斗公式**: 反编译质量有限，需要更精确的汇编分析
2. **市场价格表**: 72 字节步长是运行时结构，静态表中未找到
3. **港口数据**: stride-27 表 (0x477c48) 仅 2 个非零记录
4. **船只属性**: EXE 船名表 (0x4817d8) 与 015.bin 不匹配
5. **SNDT 操作码**: 66.5% 未知，需要更多反编译

## 数据文件对照

- **SDATA.DAT**: 33922 字节，章节表 @9344 (stride 133)
- **015.bin**: 船只记录 @20716 (25×22B)
- **ZA_DAT.DAT**: 港口经济 (101 记录，98% 匹配 DOS 版)
- **WINDCUR.DAT**: 风向数据 (1350/1350 完全匹配)
