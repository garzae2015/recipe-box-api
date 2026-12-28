import sqlite3

# 1) Development DB: recipes.db
dev_conn = sqlite3.connect("recipes.db")
dev_cursor = dev_conn.cursor()
dev_cursor.execute("SELECT COUNT(*) FROM users")
(dev_count,) = dev_cursor.fetchone()
dev_conn.close()

print("development users:", dev_count)

# 2) Testing DB: recipes_test.db
test_conn = sqlite3.connect("recipes_test.db")
test_cursor = test_conn.cursor()
test_cursor.execute("SELECT COUNT(*) FROM users")
(test_count,) = test_cursor.fetchone()
test_conn.close()

print("testing users:", test_count)
