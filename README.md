# PawCloud 设备数据管道

&gt; FDE 仿真交付项目 · 虚构客户「派云 PawCloud」（宠物智能硬件公司）：
&gt; 设备上云后数据有了，但没人看得出问题。本项目搭建从**数据仿真 → 清洗入库 → 统计分析 → 异常检测**的设备数据底座。

## 项目进度

- [X] 数据仿真：`simulator.py` 生成双物种传感器数据
- [X] 数据自检：分布检查 + 分组均值验证 + 异常行人工核对（见 notebook）
- [X] 清洗入库：CSV → SQLite（`build_db.py`），维度表 + JOIN 报表
- [X] SQL 统计分析：6 条业务查询（`stats_queries.py`）
- [X] 可视化：三面板散点图（`plot.py`）
- [ ] 异常检测：Isolation Forest 按猫/狗分组训练，与注入标签对账（目标：检出率 ≥85%，误报率 ≤10%）

## 数据说明

`simulator.py` 模拟 3 台设备（cat-001 / cat-002 / dog-001）30 天传感器读数，共 1200 条：

| 字段                                                | 含义                            |
| --------------------------------------------------- | ------------------------------- |
| device_id / pet_type / timestamp                    | 设备号 / 猫狗 / 时间戳          |
| food_intake / water_count / weight / activity_level | 食量 / 饮水次数 / 体重 / 活动量 |
| is_anomaly / anomaly_type                           | 异常标记 / 异常类型             |

- 猫狗两套独立基线 + 高斯噪声（如食量：猫 ≈60g vs 狗 ≈220g），数据天然分簇
- 随机注入约 3% 异常：low_food（堵粮）、low_water（饮水骤降）、low_activity（活动骤降）、weight_drop（体重下降）

## 快速开始

```bash
python simulator.py     # 1. 生成 data/devices.csv（seed=42 可复现）
python build_db.py      # 2. 建库 data/device_data.db + devices 维度表 + JOIN 报表
python stats_queries.py # 3. 跑 6 条业务统计，导出到 stats_results/
python plot.py          # 4. 生成 data/visualization.png
```

用 `data/queries.sql` 验收：总条数 1200，异常 31 条（≈2.6%），JOIN 后异常行数不变。

## 统计分析（6 条业务查询）

1. 各设备平均进食量排名
2. 异常率超过 10% 的设备（预警名单）
3. 猫 vs 狗平均活动量 / 进食量对比
4. 异常明细（LEFT JOIN 宠物名、家庭类型）
5. 高于全体平均体重的设备（子查询）
6. 异常率汇总

每条查询带业务含义注释，结果导出 `stats_results/`。

## 可视化

![三面板散点：正常绿点 / 异常红点，猫狗基线带清晰分开](data/visualization.png)

## 技术栈

Python · pandas · SQLite · scikit-learn（Isolation Forest）· Jupyter · matplotlib

## 复盘

见 [复盘.md](复盘.md)——每周踩坑记录与下周计划（JOIN fan-out、SQLite 整数除法、聚合粒度等）。
