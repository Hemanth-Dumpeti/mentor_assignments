
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db import init_db

try:
    init_db()
    print("MySQL Connected Successfully!")
    print("Database initialization completed!")

except Exception as e:
    print("Database Connection Failed!")
    print("Error:", e)

