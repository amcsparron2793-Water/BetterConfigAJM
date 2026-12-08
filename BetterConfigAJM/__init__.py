from pathlib import Path
from typing import Optional


def find_project_root(start: Optional[Path] = None, **kwargs) -> Path:
    start: Path = start or Path(__file__).resolve()
    marker_file = kwargs.get("marker_file", "setup.py")

    for path in [start, *start.parents]:
        if (path / marker_file).exists():
            return path

    raise FileNotFoundError(f"Could not find project root containing {marker_file}")


try:
    PROJECT_ROOT = find_project_root()
    MISC_PROJECT_DIR = PROJECT_ROOT / "Misc_Project_Files"
    #OUTPUT_FILES_DIR = MISC_PROJECT_DIR / "output_files"
except FileNotFoundError as e:
    import sys
    sys.stderr.write(f"Could not find project root: {e}\n Falling back to current directory.\n")
    PROJECT_ROOT = Path(".")
    MISC_PROJECT_DIR = PROJECT_ROOT / "Misc_Project_Files"
    #OUTPUT_FILES_DIR = MISC_PROJECT_DIR / "output_files"


from BetterConfigAJM.better_config_ajm import BetterConfigAJM
