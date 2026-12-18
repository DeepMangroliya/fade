"""Course packs: everything course-specific, as data. Packs import only ``scaffold.shared``."""

from scaffold.courses.intro_python.pack import PACK as INTRO_PYTHON
from scaffold.shared.packs import CoursePack

PACKS: dict[str, CoursePack] = {INTRO_PYTHON.id: INTRO_PYTHON}
