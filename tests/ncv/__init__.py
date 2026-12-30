import shutil

from support.checks import run_checks
from support.environment import ROOT
from support.pdf import test_asset
from .test_profile import check_photos, check_profile, check_centering
from .test_contacts import check_contacts, check_contact_flow, check_urls
from .test_entries import check_publications, check_skills, check_entries, check_skill_height
from .test_pagination import check_pagination, check_overflow
from .test_layout import check_example, check_english, check_limits


def run_suite(work, env, package, group=None):
    shutil.copyfile(ROOT / "docs/ncv/chuxia.png", work / "chuxia.png")
    # Match the real portrait aspect ratio for layout tests.
    test_asset(work / "avatar.png", 75, 105)
    run_checks(__name__, GROUPS, work, env, group=group)


GROUPS = {
    "profile": (check_example, check_photos, check_publications, check_contacts, check_urls,
                check_skills, check_english, check_profile, check_contact_flow),
    "entries": (check_limits, check_pagination, check_overflow, check_entries, check_centering,
                check_skill_height),
}
