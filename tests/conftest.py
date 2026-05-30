"""pytest 配置：添加 src 到 Python 路径"""

import sys
from pathlib import Path

# 将项目 src 目录添加到 sys.path
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
