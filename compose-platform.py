"""Install the module into a disposable diploma-v2 build tree."""

import argparse
from pathlib import Path
from shutil import copytree

HERE = Path(__file__).resolve().parent

EDITS = {
    "server/main.py": (
        ("from server.labs.automata.release import automata_lab",
         "from server.labs.automata.release import automata_lab\n"
         "from server.labs.pushdown_lab.admin import router as pushdown_admin\n"
         "from server.labs.pushdown_lab.release import pushdown_lab"),
        ("modules=(automata_lab,)", "modules=(automata_lab, pushdown_lab)"),
        ("app.include_router(automata_admin)",
         "app.include_router(automata_admin)\n    app.include_router(pushdown_admin)"),
    ),
    "apps/student/main.tsx": (
        ("const modules = [automata];",
         'import { pushdownStudent } from "../../packages/pushdown/modules";\n\n'
         "const modules = [automata, pushdownStudent];"),
    ),
    "apps/teacher/desktop/teacher-workspace.tsx": (
        ('const labs = registerLabScreens("teacher", [automata]);',
         'const labs = registerLabScreens("teacher", [automata, pushdownTeacher]);'),
        ('import { automata } from "../automata/module";',
         'import { automata } from "../automata/module";\n'
         'import { pushdownTeacher } from "../../../packages/pushdown/modules";'),
    ),
}


def compose(target: Path) -> None:
    patches = {}
    packages = (
        (HERE / "platform-ui", target / "packages/pushdown"),
        (HERE / "pushdown_lab", target / "server/labs/pushdown_lab"),
    )
    if any(destination.exists() for _, destination in packages):
        raise SystemExit("Use a fresh platform checkout.")
    for name, changes in EDITS.items():
        path = target / name
        contents = path.read_text()
        for before, after in changes:
            if contents.count(before) != 1:
                raise SystemExit(f"Unrecognized SDK entry point: {name}")
            contents = contents.replace(before, after)
        patches[path] = contents
    for source, destination in packages:
        copytree(source, destination)
    for path, contents in patches.items():
        path.write_text(contents)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("disposable_checkout", type=Path)
    compose(parser.parse_args().disposable_checkout)
