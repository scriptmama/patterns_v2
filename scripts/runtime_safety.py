"""Shared fail-closed runtime and output-path checks for portable commands."""
from pathlib import Path


PROTECTED_DIRS = ('inputs', 'reference', 'provenance', 'scripts', 'tests', 'docs', '.git')


def require_assertions_enabled():
    """Refuse execution when Python has removed the pipeline's integrity assertions."""
    if not __debug__:
        raise SystemExit(
            'refusing to run with Python optimization enabled: integrity assertions are required')


def resolve_path(path):
    """Return an absolute path with every existing symlink component resolved."""
    value = Path(path).expanduser()
    if not value.is_absolute():
        value = Path.cwd() / value
    return value.resolve(strict=False)


def _refuse_if_protected(path, repo_root, option):
    repo = resolve_path(repo_root)
    candidate = resolve_path(path)
    if candidate == repo:
        raise SystemExit(
            f'refusing to use the repository root as {option}; choose an isolated directory')
    if candidate in repo.parents:
        raise SystemExit(f'refusing to write above the repository root: {candidate}')
    for name in PROTECTED_DIRS:
        protected = (repo / name).resolve(strict=False)
        if candidate == protected or protected in candidate.parents:
            raise SystemExit(
                f'refusing to write inside protected source directory {name}/: {candidate}')


def validate_output_dir(output_dir, repo_root, *, option='--output-dir', planned=()):
    """Validate an output tree, including planned and existing symlink descendants."""
    output = resolve_path(output_dir)
    _refuse_if_protected(output, repo_root, option)

    existing_roots = {output}
    for relative in planned:
        candidate = resolve_path(output / relative)
        _refuse_if_protected(candidate, repo_root, option)
        existing_roots.add(candidate)

    for root in existing_roots:
        if root.is_dir():
            for existing in root.rglob('*'):
                if existing.is_symlink():
                    _refuse_if_protected(existing, repo_root, option)
    return output


def require_distinct_paths(output_path, input_path, *, description):
    """Prevent a fixed output from resolving to the file selected as an input."""
    output = resolve_path(output_path)
    source = resolve_path(input_path)
    if output == source:
        raise SystemExit(f'refusing to overwrite {description}: {source}')
