---
title: uncharted-waters-2-research
author: JohanLi
source: GitHub
url: https://github.com/JohanLi/uncharted-waters-2-research
---

Title:  Uncharted Waters: New Horizons Research
Author: JohanLi
Source: GitHub
URL:    https://github.com/JohanLi/uncharted-waters-2-research

Summary
这个仓库提供《大航海时代II》的资源抽取脚本，能导出世界地图、tileset、港口、船只和决斗相关资源。它本身就是浏览器复刻项目前置研究仓库，因此对 Godot 复刻非常有参考价值。最关键的是：它已经验证了地图、港口、船只元数据和图形资源都可以被系统化抽取。后续我们可以参考它的 world map、ports、ships 抽取逻辑来替换当前 dcg-05 的简化占位资源。

Content
# Uncharted Waters: New Horizons Research

Contains a collection of one-off scripts to extract data and graphics from
the game Uncharted Waters: New Horizons (大航海時代II). They are in turn used for a browser-based
remake — see https://github.com/JohanLi/uncharted-waters-2.

Examples of what the scripts extract:

- the tilesets used for the world map, including the one for ships
- all three parts of the world map
- a visualization of winds and ocean current
- port and ship data
- dueling sprites

## Getting Started

Using this directory as root:

    pip install -r requirements.txt

The scripts available to run, which all produce files in a newly created
**output** directory, are:

- draw_tilesets.py
- draw_world_map.py
- draw_winds_current_anomalies.py
- combine_world_map_parts.py
- ports/combine_tilemaps.py
- ports/draw_tilesets.py
- ports/extract_metadata.py
- ships/extract_metadata.py
- ships/parse_shipyards.py
- dueling/extract_iap.py
- dueling/extract_iae.py

Python 3.8.12 was used.

（已按需截取，完整内容请访问原仓库）
