import sys
from pathlib import Path

# Depo kökünü içe aktarma yoluna ekle (tools/ ve src/ paketleri için).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
