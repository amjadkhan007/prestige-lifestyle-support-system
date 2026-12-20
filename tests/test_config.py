from prestige_support.config import PROJECT_ROOT, COMPLAINTS_FILE


def test_project_root():
    assert PROJECT_ROOT.exists()
    assert PROJECT_ROOT.is_dir()
    assert PROJECT_ROOT.name == "prestige-lifestyle-support-system"


def test_complaints_file():
    assert COMPLAINTS_FILE.exists()
    assert COMPLAINTS_FILE.is_file()
    assert COMPLAINTS_FILE.name == "customer_complaints.csv"