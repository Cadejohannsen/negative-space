import os
import tempfile

# Configure an isolated database and no background scheduler before the app is imported.
_tmpdir = tempfile.mkdtemp(prefix="marketmag-test-")
os.environ["DATABASE_PATH"] = os.path.join(_tmpdir, "test.db")
os.environ["ENABLE_SCHEDULER"] = "false"

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def clear_caches():
    from app.services.data_service import cache
    from app.services.model_service import model_cache
    from app.security import login_limiter

    cache.clear()
    model_cache.clear()
    login_limiter._attempts.clear()
    yield
