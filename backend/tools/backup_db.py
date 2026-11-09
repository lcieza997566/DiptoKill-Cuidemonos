"""Copia de seguridad de la base SQLite (segura aunque el servidor esté escribiendo). Uso: python tools/backup_db.py"""
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEEP = 30  # cantidad de copias que se conservan


def backup(db_path: Path | None = None, out_dir: Path | None = None) -> Path:
    db_path = db_path or ROOT / "data" / "diptokill.db"
    out_dir = out_dir or ROOT / "backups"
    if not db_path.exists():
        raise SystemExit(f"No existe la base: {db_path}")
    out_dir.mkdir(exist_ok=True)
    target = out_dir / f"diptokill-{datetime.now():%Y%m%d-%H%M%S}.db"
    src, dst = sqlite3.connect(db_path), sqlite3.connect(target)
    with dst:
        src.backup(dst)
    src.close()
    dst.close()
    for old in sorted(out_dir.glob("diptokill-*.db"))[:-KEEP]:
        old.unlink()
    return target


if __name__ == "__main__":
    print("Copia creada:", backup())
    sys.exit(0)
