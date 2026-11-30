"""
Checks after "yt --update", for the "Update" job of .github/workflows/tests.yml.

Run with the Python of the installed program, isolated (python -I), so that
"import yt2post" finds the installed copy and not the clone:

    <tool python> -I check_update.py NEW_TREE LAUNCHERS_DIR [--program-changed]

NEW_TREE: the files of the commit being tested, as published (git archive).
LAUNCHERS_DIR: the pyproject.toml of every version published on "stable",
one file per commit (git show <commit>:pyproject.toml).

1. The update replaced the code: the installed yt2post.py and modules/ are
   the new ones.
2. Every launcher ever published still finds its function. uv writes the
   launcher ("from yt2post import yt_command") at install time, and an
   update may keep it (30 November 2026: "yt" failed with ImportError after
   yt_command was removed). Whether uv rewrites it depends on its version,
   so this is checked for every published entry point, whatever uv does.
3. With --program-changed: the version is higher than the published one, so
   uv sees a new version (a warning: the version is bumped once per release,
   not at every commit on main).
"""

import argparse
import filecmp
import importlib
import pathlib
import sys
import tomllib


def version_key(version):
    return tuple(int(p) if p.isdigit() else 0 for p in version.split('.'))


def load(path):
    with open(path, 'rb') as f:
        return tomllib.load(f)['project']


def check_code_replaced(new_tree):
    import yt2post
    import modules
    installed_main = pathlib.Path(yt2post.__file__)
    installed_modules = pathlib.Path(modules.__file__).parent
    problems = []
    if not filecmp.cmp(installed_main, new_tree / 'yt2post.py', shallow=False):
        problems.append(f"{installed_main} is not the new yt2post.py")
    for new_file in sorted((new_tree / 'modules').glob('*.py')):
        installed = installed_modules / new_file.name
        if not installed.is_file() or not filecmp.cmp(installed, new_file, shallow=False):
            problems.append(f"{installed} is not the new modules/{new_file.name}")
    return problems


def check_launchers(launchers_dir):
    """Every entry point of every published pyproject.toml must still import."""
    targets = {}
    for path in sorted(launchers_dir.glob('*.toml')):
        project = load(path)
        for command, target in project.get('scripts', {}).items():
            targets.setdefault(target, set()).add(f"{command} ({project.get('version', '?')})")
    problems = []
    for target, used_by in sorted(targets.items()):
        module_name, _, attribute = target.partition(':')
        try:
            value = importlib.import_module(module_name)
            for part in attribute.split('.'):
                value = getattr(value, part)
            if not callable(value):
                raise TypeError(f"{target} is not a function")
            print(f"  ✓ {target}, launcher of: {', '.join(sorted(used_by))}")
        except Exception as e:
            problems.append(f"{target} ({type(e).__name__}: {e}), launcher of "
                            f"{', '.join(sorted(used_by))}: the installed launcher fails after "
                            "an update. Keep the function, as an alias (docs/DEVELOPMENT.md)")
    return problems


def check_version(launchers_dir):
    from importlib import metadata
    installed = metadata.version('youtube2post')
    published = max((load(p).get('version', '0') for p in launchers_dir.glob('*.toml')),
                    key=version_key, default='0')
    if version_key(installed) <= version_key(published):
        print(f"::warning::The program changed but its version is {installed}, as on stable "
              f"({published}): bump version in pyproject.toml before publishing "
              "(docs/DEVELOPMENT.md)")
    else:
        print(f"  ✓ version {published} → {installed}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('new_tree', type=pathlib.Path)
    parser.add_argument('launchers_dir', type=pathlib.Path)
    parser.add_argument('--program-changed', action='store_true')
    args = parser.parse_args()

    print("The update replaced the code:")
    problems = check_code_replaced(args.new_tree)
    if not problems:
        print("  ✓ yt2post.py and modules/ are the new ones")
    print("Every published launcher still works:")
    problems += check_launchers(args.launchers_dir)
    if args.program_changed:
        print("Version:")
        check_version(args.launchers_dir)
    for problem in problems:
        print(f"::error::{problem}")
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
