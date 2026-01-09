import sqlite3
conn = sqlite3.connect('workmerate.db')
conn.execute("UPDATE inventory SET quantity = 20 WHERE name = 'Phone'")
conn.commit()
print('Phone stock updated to 20')
conn.close()
