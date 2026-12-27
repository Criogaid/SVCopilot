"""一次制作核验共享的文件视图、目录边界和材料身份。"""

from hashlib import file_digest

from tools.json_records import read, require, revision, text as label


class RoundFiles:
    """一次只读核对内，各入口共享同一份 JSON 与材料摘要。下次调用必须重新读取。"""

    def __init__(self, *, history=False):
        self.history = history
        self._records = {}
        self._hashes = {}
        self.batches = {}

    def read(self, path):
        path = path.resolve()
        if path not in self._records:
            self._records[path] = read(path)
        return self._records[path]

    def digest(self, path):
        if path not in self._hashes:
            self._hashes[path] = digest(path)
        return self._hashes[path]

    def fingerprint(self):
        """使设计结果随实际材料变化，不参与历史试唱、选段或审批键的计算。"""
        return revision([sorted((p.as_posix(), v) for p, v in rows.items())
                         for rows in (self._records, self._hashes)])

    def approval_link(self, actual, current, legacy, action):
        """旧键不含确认文字，只在明确请求的历史回放里用于核对旧链。"""
        if actual != current:
            require(actual == legacy, action)
            require(self.history, "旧记录只绑定技术复核；请用 --history 只读回放，新轮需使用人声 approved_key")


def local(root, name):
    path = (root / label(name)).resolve()
    require(path.is_relative_to(root), f"文件越出制作目录：{name}")
    require(path.is_file() and path.stat().st_size, f"文件不存在或为空：{name}")
    return path


def archived_lock(root, doc):
    return "lock" in doc and "05_vocallock" in {p.casefold() for p in root.parts}


def check_blind_asset(path):
    answer = path.name.casefold() == "key.json" and (path.parent / "public").is_dir()
    clip = any(p.name.casefold() == "public" and (p.parent / "key.json").is_file() for p in path.parents)
    require(not (answer or clip), "盲听包的答案或片段不能作为实测报告、技术复核或正式成品")


def report_path(root, name):
    path = local(root, name)
    check_blind_asset(path)
    return path


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def file_state(path):
    """One operation's source identity, independent of a report's supplied name."""
    info = path.stat()
    return path.resolve(), info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def file_states(paths):
    return {p: file_state(p) for p in paths if p is not None}


def check_states(states):
    for path, before in states.items():
        require(file_state(path) == before, f"{path} 在测量期间改变，请重新测量")


def identity(path):
    stat = path.stat()
    return stat.st_dev, stat.st_ino
