"""把两版 host_session 退出时保存的工程限制在本次实验目录。"""

import os
import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def private_workspace() -> Generator[Path, None, None]:
    # Both stop_host helpers read TEMP in the parent process, even on startup failure.
    previous = os.environ.get('TEMP')
    with tempfile.TemporaryDirectory(prefix='sv-audio2score-') as directory:
        os.environ['TEMP'] = directory
        try:
            yield Path(directory)
        finally:
            if previous is None:
                del os.environ['TEMP']
            else:
                os.environ['TEMP'] = previous
