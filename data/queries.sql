-- 验收 data/device_data.db
SELECT COUNT(*) FROM device_data;

-- 在同一个 SQLite 连接中执行以下语句
CREATE TEMP VIEW IF NOT EXISTS device_readings AS
SELECT * FROM main.device_data;

-- 验收 1：统计当前读数表中的异常总数
SELECT COUNT(*) FROM device_readings WHERE is_anomaly = 1;

-- 验收 2：JOIN 后的异常行数应与验收 1 相等
SELECT COUNT(*) FROM device_readings r JOIN devices d ON r.device_id = d.device_id WHERE r.is_anomaly = 1;

-- 查看异常明细及对应的宠物名、家庭类型
SELECT r.*, d.pet_name, d.home_type
FROM device_data AS r
JOIN devices AS d ON r.device_id = d.device_id
WHERE r.is_anomaly = 1;

SELECT pet_type, ROUND(AVG(food_intake), 2) FROM device_data GROUP BY pet_type;
