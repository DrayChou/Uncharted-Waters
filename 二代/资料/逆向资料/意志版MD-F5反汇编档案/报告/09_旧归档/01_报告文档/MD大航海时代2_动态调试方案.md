# MD 大航海时代2 (1.9F5) 动态调试方案

**目标**: 捕获「文本码 → 字形 tile 索引」映射（静态分析已证明 ROM 中无此表）
**模拟器**: RetroArch + Genesis Plus GX（`E:/Games/RetroArch/retroarch.exe`）
**ROM**: `大航海时代2 (Daikoukai Jidai II Plus) [加强版] [v1.9F5修正2] [意志之路] [32Mb] (简繁).bin`

---

## 一、已确认的关键地址（静态分析成果）

### 文本系统
| 地址 | 含义 |
|------|------|
| `0xDE222` | 文本绘制入口 |
| `0xDDF3E` | 主文本例程 |
| `0xDD366` | Lead byte 校验器（`0x80–0x9F` ∪ `0xE0–0xFC` → 双字节） |
| `0xDE1BE` | 逐字节主循环，存储 lead+trail 到缓冲区 |
| `$FF8E44` | 光标位置 |
| `$FF7144` | 文本缓冲区（字体加载器 a2 引用） |
| `0x29B000–0x3FDAAB` | 文本数据区（私有编码） |
| `0x264BC0` | 场景/对话指针表 |

### 字体系统
| 地址 | 含义 |
|------|------|
| `0xF9ECC` | 符号字形加载函数（仅 104 符号集） |
| `0xFA05E–0xFA0A4` | 字形加载核心（用 `0x018100` 表） |
| `0x018100` | 104 项字形地址表（u32 BE） |
| `0x0182A0` | 104 字形位图（32 字节/字形） |
| `$FFA9CC` | 字形 bank 计数器（仅在 `0xFB0E8` 被 `clr.w` 重置） |
| `0xFB08E` | 场景/文本设置函数（加载 VDP 数据 + 重置 `$FFA9CC`） |

### VDP 加载/解码函数
| 地址 | 含义 |
|------|------|
| `$DB434` | XOR 流 VDP 加载（递增密钥，`eor.l d4` + `addq #$1`） |
| `$DB49A` | 变体 VDP 加载 |
| `$DB514` | 通用 tile 解码器（27 处调用，先调 `$E1D3A` 解密） |
| `$E1D3A` | 解密：`原值 = ~(存储值 XOR 地址)`，含校验和 |
| `$DE318` | 简单 VDP 字节复制 |
| `$DE2C6` | VDP 写入（字体加载器 a3） |
| `$C00000` | VDP 数据端口 |
| `$C00004` | VDP 控制端口 |

---

## 二、动态调试步骤（Genesis Plus GX）

### 阶段 1：定位主 font 加载

**目标**: 找到主中文 font 从 ROM 加载到 VRAM 的时刻。

1. **启动 ROM**，进入有文字的界面（对话/菜单）。
2. **监控 `$FFA9CC`**（字形 bank 计数器）：
   - RetroArch 调试器 → Memory → 添加 watch `$FFA9CC`
   - 或 Genesis Plus GX 的 VRAM viewer
   - 观察何时被写入（非 `clr.w` 重置）
3. **监控 VDP 写入**：
   - 在 `$DE2C6`（VDP 写入函数）设断点
   - 或在 `$C00000`（VDP 数据端口）观察写入
   - 记录写入的 tile 数据和源地址

**预期**: 找到主 font 加载时，代码从某 ROM 地址读取数据 → 解密 → 写入 VRAM pattern table。

### 阶段 2：捕获码 → tile 映射

**目标**: 在字形渲染时，记录「输入码」和「输出 tile 索引」。

1. **在 `0xDD366`（lead 校验器）设断点**：
   - 此时 d0 = 当前处理的文本码
   - 记录码值
2. **在 VDP name table 写入处设断点**：
   - name table 写入 tile 索引
   - 记录 tile 索引
3. **关联**：同一字符渲染时，码值 → tile 索引的对应关系。

**关键**: 需要知道**当前屏幕显示的文字**（人工识别），与 name table 中的 tile 位置对应。

### 阶段 3：批量采集

1. 遍历不同界面（港口、对话、菜单、物品），每屏记录：
   - 屏幕文字（人工）
   - name table tile 索引
   - pattern table 字形
2. 积累足够样本后，反推码 → tile 映射规律。

---

## 三、RetroArch Lua 脚本（辅助采集）

将以下内容保存为 `font_trace.lua`，在 RetroArch 中通过 `Content Directory` → `Lua` 加载，或放入 `system/lua` 目录。

```lua
-- font_trace.lua: 大航海时代2 字体映射采集脚本
-- 用法: RetroArch → Main Menu → Info → Lua Core 或自动化脚本加载

local TEXT_BUF = 0xFF7144   -- 文本缓冲区
local CURSOR   = 0xFF8E44   -- 光标
local BANK_CNT = 0xFFA9CC   -- 字形 bank 计数器
local VRAM_NT  = 0x0000     -- name table 起始（需根据游戏 VRAM 配置调整）

-- MD RAM 映射: $FF0000-$FFFFFF → RetroArch RAM 偏移
-- Genesis Plus GX: RAM 基址通常为 0x000000 (64KB)
-- 地址转换: retro_addr = md_addr & 0xFFFF (若 RAM 映射到 0)

local log = io.open("font_trace.log", "w")
local frame_count = 0
local last_cursor = -1

function emu_cb()
    frame_count = frame_count + 1

    -- 每 60 帧采样一次（约 1 秒）
    if frame_count % 60 ~= 0 then return end

    -- 读取光标位置（检测文字变化）
    local cursor = memory.readword(CURSOR)
    if cursor ~= last_cursor then
        last_cursor = cursor
        log:write(string.format("Frame %d: cursor changed to 0x%04X\n", frame_count, cursor))
    end

    -- 读取 bank 计数器
    local bank = memory.readword(BANK_CNT)
    log:write(string.format("Frame %d: bank_cnt=0x%04X cursor=0x%04X\n",
        frame_count, bank, cursor))

    -- 采集 name table 区域（屏幕 tile 索引）
    -- 注意: 需根据实际 VRAM 布局调整 VRAM_NT
    local nt_data = memory.readmem(VRAM_NT, 0x400)  -- 读取 1KB name table
    if nt_data then
        -- 记录非零 tile 索引
        local tiles = {}
        for i = 1, #nt_data - 1, 2 do
            local tile = nt_data[i] * 256 + nt_data[i+1]
            local tile_idx = tile & 0x3FF
            if tile_idx ~= 0 then
                table.insert(tiles, tile_idx)
            end
        end
        log:write(string.format("Frame %d: NT tiles (%d): %s\n",
            frame_count, #tiles, table.concat(tiles, ",")))
    end
end

-- 注册回调（RetroArch Lua API）
if not emu_cb_registered then
    emu_cb_registered = true
    -- 注意: RetroArch Lua 的回调注册方式因版本而异
    -- 可能需要使用 emu.RegisterCallback 或 framework
    emu.RegisterCallback(function()
        emu_cb()
    end)
end

log:write("font_trace.lua started\n")
```

**注意**:
- RetroArch Lua API 因版本差异较大，`memory.readmem` / `emu.RegisterCallback` 需按实际版本调整。
- VRAM name table 地址需根据游戏的 VRAM 配置确定（MD 游戏可自定义）。
- 此脚本为骨架，实际使用需调试 API 兼容性。

---

## 四、更强大的替代方案：BizHawk

BizHawk 提供最强的 MD 调试能力：
- **Memory Viewer** + **Hex Editor** + **Trace Logger**
- **Lua API**: `memory.readword()`, `memory.writebreakpoint()`, `emu.registerbefore()`
- **Graphics Viewer**: 可直接查看 VRAM tile 并关联 name table

**BizHawk Lua 断点脚本示例**:
```lua
-- BizHawk: 在 VDP 写入时捕获
-- 设置写入断点在 $C00000 (VDP 数据端口)
memory.writebreakpoint(0xC00000, function(addr, value, size)
    -- 记录每次 VDP 写入
    log(string.format("VDP write: addr=0x%06X val=0x%02X", addr, value))
end)

-- 在 lead 校验器 (0xDD366) 设执行断点
memory.executebreakpoint(0xDD366, function()
    local code = mainmemory.read_u16_be(0xFF8E44)  -- 示例
    log(string.format("Lead check: code=0x%04X", code))
end)
```

**安装**: https://bizhawk.github.io/ （需 .NET 或独立版）

---

## 五、推荐路径

| 路径 | 可行性 | 工作量 | 说明 |
|------|--------|--------|------|
| **BizHawk 动态调试** | ⭐⭐⭐⭐ | 中 | 唯一能直接捕获映射的方法 |
| **RetroArch Lua 轮询** | ⭐⭐⭐ | 中高 | API 兼容性需调试 |
| **手动 debugger 关联** | ⭐⭐⭐ | 高 | 需人工识别屏幕文字 |
| **改用 SFC 版** | ⭐⭐⭐⭐⭐ | 低 | 码表完整，立即可用 |
| **联系意志之路** | ⭐⭐ | 低 | 外部依赖，不确定 |

---

## 六、静态分析最终结论（多会话汇总）

1. **编码**: 私有双字节编码（61 bank × 256 index，lead `0x80–0x9F` ∪ `0xE0–0xFC`）
2. **排除**: Shift-JIS、GBK/GB2312、EUC-JP（频率分析 + trail 合法性）
3. **无转换表**: ROM 中不存在 (码→字形索引) 表（穷举搜索确认）
4. **高熵区**: `0x01B200–0x09E200` (660KB) 加密/无结构，多种解密方案失败
5. **字体加载**: 复杂路径（`$DB514` 通用 tile 解码 + `$E1D3A` 地址 XOR 解密）
6. **VRAM**: 字体非大型静态区域，疑动态加载
7. **判定**: 静态逆向已达极限，映射只能运行时捕获

**若目标仅为文本提取**: 强烈建议改用 **SFC 版**（`putong.tbl` 2942 条完整码表 + `yasuogongju.py` 成熟工具链）。