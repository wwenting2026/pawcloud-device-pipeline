# build_db.py — 项目6：读取 CSV，建 SQLite 库（device_data 表）
# 用法：把本文件放在仓库根目录（和 simulator.py 同级），运行  python build_db.py
import sqlite3
import pandas as pd
from pathlib import Path

BASE = Path(__file__).parent                 # 仓库根目录
CSV_PATH = BASE / "data" / "devices.csv"
DB_PATH = BASE / "data" / "device_data.db"

# 表结构定稿：字段和 CSV 完全一致
CREATE_SQL = """
CREATE TABLE IF NOT EXISTS device_data (
    device_id      TEXT,      -- 设备号，如 DEV-2132
    pet_type       TEXT,      -- cat / dog
    timestamp      TEXT,      -- ISO 格式，文本即可排序
    food_intake    REAL,      -- 食量
    water_count    INTEGER,   -- 饮水次数
    weight         REAL,      -- 体重
    activity_level REAL,      -- 活动量
    is_anomaly     INTEGER,   -- 0=正常 1=异常
    anomaly_type   TEXT       -- none / blocked_food / water_drop / activity_drop
);
"""

CREATE_DEVICES_SQL = """
CREATE TABLE IF NOT EXISTS devices (
    device_id TEXT,
    pet_name  TEXT,
    pet_type  TEXT,
    home_type TEXT
);
"""

READING_COLUMNS = [
    "device_id", "pet_type", "timestamp", "food_intake", "water_count",
    "weight", "activity_level", "is_anomaly", "anomaly_type",
]

def main():
    df = pd.read_csv(CSV_PATH)
    devices = df
    devices = devices.drop_duplicates(subset=['device_id'], keep='first')
    if "pet_name" not in devices.columns:
        devices = devices.assign(pet_name="未命名")
    if "home_type" not in devices.columns:
        devices = devices.assign(home_type="家庭")
    devices = devices[["device_id", "pet_name", "pet_type", "home_type"]].fillna(
        {"pet_name": "未命名", "home_type": "家庭"}
    )
    # 临时检查 devices.csv；需要检查时取消注释：
    # check_df = pd.read_csv(CSV_PATH)
    # print(f"总行数：{len(check_df)}")
    # print(f"device_id 重复行数：{check_df.duplicated(subset=['device_id']).sum()}")
    # print(f"列名列表：{check_df.columns.tolist()}")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("BEGIN")
    cur.execute(CREATE_SQL)                  # 1. 建表（已存在则跳过）
    cur.execute("DROP TABLE IF EXISTS devices")
    cur.execute(CREATE_DEVICES_SQL)          # 创建设备维度表
    cur.execute("DELETE FROM device_data")   # 2. 清空旧数据，保证可重复运行
    cur.executemany(                         # 3. 批量插入
        "INSERT INTO device_data VALUES (?,?,?,?,?,?,?,?,?)",
        df[READING_COLUMNS].itertuples(index=False, name=None),
    )

    cur.executemany(
        "INSERT INTO devices (device_id, pet_name, pet_type, home_type) VALUES (?,?,?,?)",
        devices.itertuples(index=False, name=None),
    )
    conn.commit()

    # ③ JOIN 查询：将每台设备的宠物信息关联到设备数据并生成报表
    report = pd.read_sql_query(
        """
        SELECT dd.device_id, d.pet_name, dd.pet_type, d.home_type,
               dd.timestamp, dd.food_intake, dd.water_count, dd.weight,
               dd.activity_level, dd.is_anomaly, dd.anomaly_type
        FROM device_data AS dd
        LEFT JOIN devices AS d ON dd.device_id = d.device_id
        ORDER BY dd.device_id, dd.timestamp
        """,
        conn,
    )
    report_path = BASE / "data" / "device_report.csv"
    report.to_csv(report_path, index=False, encoding="utf-8-sig")
    print(f"   JOIN 报表已生成：{report_path}（{len(report)} 行）")

    # ④ 子查询：找出进食量高于全体平均值的设备
    high_intake_devices = cur.execute(
        """
        SELECT DISTINCT device_id
        FROM device_data
        WHERE food_intake > (SELECT AVG(food_intake) FROM device_data)
        ORDER BY device_id
        """
    ).fetchall()
    print(f"   进食量高于全体平均的设备：{[row[0] for row in high_intake_devices]}")
    
    #手动检验， 查询全体设备的平均进食量，以及 dog-001 的平均进食量
    overall_avg_intake = cur.execute(
        "SELECT AVG(food_intake) FROM device_data"
    ).fetchone()[0]
    dog_avg_intake = cur.execute(
        "SELECT AVG(food_intake) FROM device_data WHERE device_id = ?",
        ("dog-001",),
    ).fetchone()[0]
    print(f"   全体平均进食量：{overall_avg_intake}")
    print(f"   dog-001 平均进食量：{dog_avg_intake}")

    # 自检：行数 + 猫狗分布
    n = cur.execute("SELECT COUNT(*) FROM device_data").fetchone()[0]
    pets = cur.execute("SELECT pet_type, COUNT(*) FROM device_data GROUP BY pet_type").fetchall()
    print(f"OK 建库完成：{DB_PATH}")
    print(f"   共 {n} 行，CSV 也是 {len(df)} 行 -> 数量{'一致' if n == len(df) else '不一致！'}")
    print(f"   猫狗分布：{pets}")
    conn.close()

if __name__ == "__main__":
    main()

