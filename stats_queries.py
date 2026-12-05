import sqlite3
from pathlib import Path
import pandas as pd


def get_columns(cursor, table_name):
    return {
        row[1].lower()
        for row in cursor.execute(f"PRAGMA table_info({table_name})").fetchall()
    }


if __name__ == "__main__":
    database_path = Path(__file__).resolve().parent / "data" / "device_data.db"

    if not database_path.exists():
        raise FileNotFoundError(f"找不到数据库：{database_path}")

    with sqlite3.connect(database_path) as connection:
        cursor = connection.cursor()

        # 始终以 CSV 为准，刷新 devices 表
        devices_csv = Path(__file__).resolve().parent / "data" / "devices.csv"

        if not devices_csv.exists():
            raise FileNotFoundError(f"找不到设备 CSV：{devices_csv}")

        devices_df = pd.read_csv(devices_csv)
        devices_df.columns = (
            devices_df.columns.str.strip().str.lower()
        )

        # 去除重复设备，确保一个 device_id 对应一条设备资料
        if "device_id" in devices_df.columns:
            devices_df["device_id"] = (
                devices_df["device_id"]
                .astype("string")
                .str.strip()
            )
            devices_df = devices_df.drop_duplicates(
                subset=["device_id"],
                keep="first",
            )

        devices_df.to_sql(
            "devices",
            connection,
            if_exists="replace",
            index=False,
        )

        if not get_columns(cursor, "device_data"):
            raise sqlite3.OperationalError("device_data 表不存在")

        # 1. 各设备平均进食量排名（一台设备一行）
        daily_food_query = """
        SELECT
            device_id,
            ROUND(AVG(food_intake), 2) AS avg_food_intake
        FROM device_data
        GROUP BY device_id
        ORDER BY avg_food_intake DESC
        """

        # 2. 异常率超过 10% 的设备
        anomaly_rate_query = """
        SELECT
            device_id,
            SUM(is_anomaly) AS anomaly_count,
            COUNT(*) AS total_count,
            ROUND(100.0 * SUM(is_anomaly) / COUNT(*), 2) AS anomaly_rate_percent
        FROM device_data
        GROUP BY device_id
        HAVING 1.0 * SUM(is_anomaly) / COUNT(*) > 0.10
        ORDER BY anomaly_rate_percent DESC
        """

        # 3. 猫与狗的平均活动量和进食量对比
        pet_comparison_query = """
        SELECT
            pet_type,
            ROUND(AVG(activity_level), 2) AS average_activity,
            ROUND(AVG(food_intake), 2) AS average_food_intake
        FROM device_data
        WHERE pet_type IN ('cat', 'dog')
        GROUP BY pet_type
        ORDER BY pet_type
        """

        # 4. 异常明细，LEFT JOIN 补充设备资料
        device_columns = get_columns(cursor, "devices")

        extra_columns = []

        if "pet_name" in device_columns:
            extra_columns.append("devices.pet_name")

        household_column = next(
            (
                column for column in (
                    "home_type",
                    "household_type",
                    "household",
                    "family_type",
                )
                if column in device_columns
            ),
            None,
        )

        if household_column:
            extra_columns.append(
                f"devices.{household_column} AS household_type"
            )

        extra_sql = ", " + ", ".join(extra_columns) if extra_columns else ""

        anomaly_details_query = f"""
        SELECT
            device_data.*{extra_sql}
        FROM device_data
        LEFT JOIN devices
            ON LOWER(TRIM(CAST(device_data.device_id AS TEXT)))
             = LOWER(TRIM(CAST(devices.device_id AS TEXT)))
        WHERE device_data.is_anomaly = 1
        """

        # 5. 高于全体平均进食量的设备
        above_average_query = """
        SELECT
            device_id,
            ROUND(AVG(food_intake), 2) AS average_food_intake
        FROM device_data
        GROUP BY device_id
        HAVING AVG(food_intake) > (
            SELECT AVG(food_intake)
            FROM device_data
        )
        ORDER BY average_food_intake DESC
        """

        # 6. 异常次数超过指定阈值的设备
        anomaly_threshold_query = """
        SELECT
            device_id,
            SUM(is_anomaly) AS anomaly_count
        FROM device_data
        GROUP BY device_id
        HAVING SUM(is_anomaly) > ?
        ORDER BY anomaly_count DESC
        """

        queries = (
            ("设备日均进食量排名", daily_food_query, ()) ,
            ("异常率超过10%的设备", anomaly_rate_query, ()) ,
            ("猫狗平均活动量食量对比", pet_comparison_query, ()) ,
            ("异常明细报表", anomaly_details_query, ()) ,
            ("高于全体平均进食量的设备", above_average_query, ()) ,
            ("异常次数预警名单", anomaly_threshold_query, (3,)) ,
        )

        output_directory = Path(__file__).resolve().parent / "stats_results"
        output_directory.mkdir(parents=True, exist_ok=True)

        exported_results = {}

        for title, query, parameters in queries:
            print(f"\n{title}")
            print("-" * 40)

            try:
                df = pd.read_sql_query(
                    query,
                    connection,
                    params=parameters if parameters else None,
                )
                exported_results[title] = df

                if df.empty:
                    print("没有查询结果")
                    continue

                print(df.to_string(index=False))

                safe_title = "".join(
                    character
                    if character.isascii() and character.isalnum()
                    else "_"
                    for character in title
                ).strip("_")
                df.to_csv(
                    output_directory / f"{safe_title}.csv",
                    index=False,
                    encoding="utf-8-sig",
                )
            except sqlite3.Error as error:
                print(f"执行失败：{error}")

        if exported_results:
            combined_frames = []

            for query_name, result_df in exported_results.items():
                if result_df.empty:
                    continue

                frame = result_df.copy()
                frame.insert(0, "query_name", query_name)
                combined_frames.append(frame)

            if combined_frames:
                combined = pd.concat(
                    combined_frames,
                    ignore_index=True,
                    sort=False,
                )
                combined.to_csv(
                    output_directory / "all_results.csv",
                    index=False,
                    encoding="utf-8-sig",
                )

        print(f"\nCSV 已保存到：{output_directory}")
