#!/usr/bin/env python
"""Initialize database and run migrations"""

import subprocess
import sys
from pathlib import Path

print("[*] Initializing database...")

# Run Alembic migrations
print("[*] Running Alembic migrations...")
result = subprocess.run(
    [sys.executable, "-m", "alembic", "upgrade", "head"],
    cwd=Path(__file__).parent
)

if result.returncode != 0:
    print("[!] Alembic migration failed, but trying manual table creation...")
    # Fallback: Create tables manually
    try:
        from core.database import engine
        from models import Base
        print("[*] Creating tables from models...")
        Base.metadata.create_all(bind=engine)
        print("[SUCCESS] Database tables created successfully!")
    except Exception as e:
        print(f"[ERROR] Failed to create tables: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
else:
    print("[SUCCESS] Database initialized successfully!")
