"""One-click installer: copies the macro + engine into LibreOffice user Scripts/python/."""
import os
import shutil
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def install_script_dir():
    return os.path.join(os.path.expanduser("~"), ".config", "libreoffice",
                        "user", "scripts", "python")


def install():
    dest = install_script_dir()
    os.makedirs(dest, exist_ok=True)
    shutil.copy(os.path.join(_ROOT, "calc_ui", "rave_calc_macro.py"), os.path.join(dest, "rave_calc_macro.py"))
    shutil.copytree(os.path.join(_ROOT, "engine"), os.path.join(dest, "engine"), dirs_exist_ok=True)
    return dest


if __name__ == "__main__":
    print(install())
