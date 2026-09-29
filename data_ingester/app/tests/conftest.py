import os
import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("PG_DSN"), reason="PG_DSN not set")
