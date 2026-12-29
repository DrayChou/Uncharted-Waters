# BizHawk 动态抓取实验报告

> 日期：2026-12-27  
> 目标：通过 BizHawk 无头模拟 + Lua 脚本动态抓取 MD 意志加强中文版文本  
> 结论：**基础设施全部打通，但文本提取被 glyph 识别问题阻塞**

---

## 一、已完成（基础设施 ✅）

| 能力 | 状态 | 验证 |
| --- | --- | --- |
| BizHawk 无头运行 | ✅ | `--chromeless --lua script.lua rom.md` |
| Lua 脚本执行 | ✅ | 日志、文件 I/O、pcall 错误处理 |
| 内存读取（全 9 域） | ✅ | M68K BUS / VRAM / SRAM / MD CART / CRAM 等 |
| 手柄输入控制 | ✅ | `joypad.set(1, {start=true})` — 游戏画面确实推进 |
| 截图 | ✅ | `client.screenshot(path)` — 320×224 PNG |
| VRAM 转储 | ✅ | 64KB 完整 dump，30.1% 非零 |
| RAM 转储 | ✅ | 128KB Work RAM |
| 游戏导航 | ✅ | 标题 → 菜单 → 场景（画面确实变化） |

### BizHawk API 关键发现

```lua
-- 截图
client.screenshot("path.png")

-- 内存域
memory.usememorydomain("VRAM")      -- 64KB 显存
memory.usememorydomain("M68K BUS")  -- 16MB 68k 地址空间
memory.readbyte(addr)
memory.readbyterange(addr, len)     -- ⚠ VRAM 域会卡死，用 readbyte 循环

-- 输入
joypad.set(1, {start=true, a=true})
joypad.set(1, {})  -- 释放

-- 帧控制
emu.frameadvance()
emu.framecount()

-- 可用但未深入
events.onmemoryread / onmemorywrite  -- 内存访问钩子
events.onframeend / onframestart     -- 帧回调
saveslots.save / load               -- 状态存档
client.getluafunctionslist()         -- 列出全部 API
```

### 内存域列表

| 域 | 大小 | 用途 |
| --- | --- | --- |
| M68K BUS | 16 MB | 68k 完整地址空间 |
| MD CART | 4 MB | ROM 卡带 |
| VRAM | 64 KB | 显存（name table + pattern） |
| SRAM | 64 KB | 存档 RAM |
| CRAM | 128 B | 调色板 RAM |
| VSRAM | 128 B | — |
| Z80 RAM | 8 KB | （MD 无 Z80） |

---

## 二、阻塞点（文本提取 ❌）

### 2.1 游戏卡在非对话场景

导航序列（Start → A → 方向键 × 多轮）将游戏从标题推进到一个**暗色场景**（截图 94.2% 黑色），之后画面不再变化。VRAM name table 显示的是**背景图案**（tile 索引 CC/DD/DC 重复），不是文本。

**原因推测：**
- MD 意志加强中文版可能需要特定操作才能触发对话（如走到 NPC 面前）
- 盲导航无法模拟"走到 NPC 处对话"这种空间操作
- 没有存档点（SRAM 为空）可跳过前期

### 2.2 Glyph 识别不可能

即使到达对话画面，**无法识别渲染的汉字**：

| 障碍 | 说明 |
| --- | --- |
| 模型不支持看图 | 无法 visual inspection |
| 无 OCR 工具 | tesseract / easyocr / paddleocr 均未安装 |
| MD 汉字极小 | 16×16 像素，OCR 准确率极低 |
| 字模不在当前 VRAM | 当前是场景图案，非对话文本 |

### 2.3 RAM 中无文本码缓冲区

搜索 Work RAM（128KB）和 SRAM（64KB）中的已知文本码（0x00E1、0x9CE1 等）：**0 命中**。游戏不在对话状态，RAM 中无文本码。

### 2.4 Pattern 数据是场景图案

VRAM 0x465F-0x621F（7105B）渲染为 ASCII art 后是**实心块/条纹/噪声**，不是汉字字模。确认是场景背景 tile，非字体。

---

## 三、技术可行性结论

| 路径 | 可行性 | 阻塞原因 |
| --- | --- | --- |
| BizHawk 动态抓取 | ❌ | Glyph 识别不可能（无 OCR/看图） |
| 内存码搜索 | ❌ | 游戏不在对话状态 |
| VRAM tilemap 分析 | ❌ | 当前无文本 tile |
| 存档状态加载 | ❌ | BizHawk 不支持 Kega .gs 格式 |
| 码表获取 | ✅ | 唯一可行路径 |
| SFC 素材利用 | ✅ | 已交付 |

---

## 四、最终建议

### 推荐路径：获取码表（方案 B）

动态抓取实验证明：**技术基础设施完全可行，但 glyph→汉字 识别是不可逾越的障碍。** 唯一能完成全部解密的路径是获取原版码表。

**码表来源（按可行性排序）：**

1. **Ken Tse**（kxb_2003@163.com）— 围炉Go 全攻略作者，v1.9D1 版头部署名 `By Ken Tse`
2. **围炉Go 论坛** — 可能需要登录/金币
3. **EMU618 / 星虎** — bjsyouth.cn tid=14259
4. **城通网盘** — url28618.ctfile.com/f/28618-165987817-70701b5b1b?p=oldman

**查看工具：** CrystalTile2 / mapChar / WindHex（需要 .tbl 或 .map 文件）

### 备选：SFC 素材（方案 C，已交付）

`E:/Games/roms/SFC/大航海时代2_剧情攻略素材.md`（257 KB，73 场景）+ `大航海时代2_译文_full.txt`（4,235 条消息）。MD 版独有内容标记为「未解码」。

---

## 五、实验产物清单

| 文件 | 说明 |
| --- | --- |
| `E:/Games/Temp/bizhawk_*.lua` | 全部测试/导航脚本 |
| `E:/Games/Temp/bizhawk_*_log.txt` | 运行日志 |
| `E:/Games/Temp/nav_shots/step*.png` | 导航截图（27 步） |
| `E:/Games/Temp/deepnav_vram.bin` | VRAM dump（64KB） |
| `E:/Games/Temp/bizhawk_vram_full.bin` | VRAM dump（标题画面） |
| `E:/Games/Emulators/BizHawk/` | BizHawk 2.11.1 安装 |

---

*报告生成：2026-12-27*  
*实验环境：BizHawk 2.11.1 + Genesis (GPGX/Waterbox) 核心 + Windows*