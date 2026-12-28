"""Local font selection for both the report charts and the protocol drawings."""
import os
from pathlib import Path

from matplotlib import font_manager as fm


def family(env, candidates, alternatives):
    requested = os.environ.get(env)
    if requested and not Path(requested).expanduser().is_file():
        raise FileNotFoundError(f"Check {env}. It must name a readable font file.")
    for candidate in ([requested] if requested else []) + candidates:
        path = Path(candidate).expanduser()
        if path.is_file():
            fm.fontManager.addfont(str(path))
            return fm.FontProperties(fname=str(path)).get_name()
    for name in alternatives:
        try:
            fm.findfont(name, fallback_to_default=False)
            return name
        except ValueError:
            pass
    raise RuntimeError(f"No suitable local font found. Set {env} as in docs/INSTALLATION.md.")


def fonts():
    en = family("TNR_FONT",
                ["/System/Library/Fonts/Supplemental/Times New Roman.ttf"],
                ["Times New Roman", "Liberation Serif", "DejaVu Serif"])
    zh = family("KAI_FONT", ["~/Library/Fonts/kaiu.ttf", "/Library/Fonts/kaiu.ttf"],
                ["DFKai-SB", "BiauKai", "PingFang TC", "Microsoft JhengHei",
                 "Noto Sans CJK TC", "Noto Serif CJK TC", "Noto Sans CJK SC"])
    return [en, zh]

