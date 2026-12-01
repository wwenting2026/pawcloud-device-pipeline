import sqlite3

AVG_FOOD_INTAKE_BY_DEVICE_QUERY = """
SELECT
	device_id,
	AVG(food_intake) AS average_food_intake
FROM device_data
GROUP BY device_id
ORDER BY average_food_intake ASC
"""

AVG_WATER_INTAKE_BY_PET_TYPE_QUERY = """
SELECT
	pet_type,
	AVG(water_count) AS average_water_intake
FROM device_data
GROUP BY pet_type
ORDER BY average_water_intake ASC
"""


if __name__ == "__main__":
	with sqlite3.connect("data/device_data.db") as connection:
		cursor = connection.cursor()

		cursor.execute(AVG_FOOD_INTAKE_BY_DEVICE_QUERY)
		print("Average food intake by device:", cursor.fetchall())

		cursor.execute(AVG_WATER_INTAKE_BY_PET_TYPE_QUERY)
		print("Average water intake by pet type:", cursor.fetchall())
