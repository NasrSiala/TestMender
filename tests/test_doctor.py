from types import SimpleNamespace
from unittest.mock import patch

import pytest

from testmender.doctor import check_disk


@pytest.mark.parametrize(
    ("free_bytes", "expected_ok"),
    [
        (2_000_000_000, True),
        (1_999_999_999, False),
    ],
)
def test_disk_space_threshold(free_bytes, expected_ok):
    with patch("testmender.doctor.shutil.disk_usage") as disk_usage:
        disk_usage.return_value = SimpleNamespace(free=free_bytes)
        result = check_disk()

    assert result.name == "Disque"
    assert result.ok is expected_ok
