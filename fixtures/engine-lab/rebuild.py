"""每次创建独立副本，保留之前的实验和人工修改。"""
from pathlib import Path
import shutil
import tempfile

root = Path(__file__).resolve().parent
base = root / ".lab"
if base.is_symlink() or root.parent.is_symlink():
    raise SystemExit("隔离目录指向其他位置，已停止。请检查目录。")
base.mkdir(exist_ok=True)
work = Path(tempfile.mkdtemp(prefix="run-", dir=base))
for name in ("index.html", "checks.py", ".env.example"):
    source = root / "template" / name
    if source.is_symlink() or source.resolve().parent != root / "template":
        raise SystemExit("模板路径异常，已停止。请检查模板。")
    shutil.copyfile(source, work / name)
print(work)
