# tests/test_apply.py

import pytest

import apply

IDENTITY_KEYS = ["FIRST_NAME", "LAST_NAME", "EMAIL", "PHONE", "RESUME_PATH"]


def set_complete_identity(monkeypatch, resume_path):
    monkeypatch.setenv("FIRST_NAME", "Test")
    monkeypatch.setenv("LAST_NAME", "Candidate")
    monkeypatch.setenv("EMAIL", "test@example.com")
    monkeypatch.setenv("PHONE", "5555555555")
    monkeypatch.setenv("RESUME_PATH", str(resume_path))


@pytest.fixture
def resume(tmp_path):
    path = tmp_path / "resume.pdf"
    path.write_text("%PDF-1.4 test")
    return path


# --- ATS detection ---------------------------------------------------------

@pytest.mark.parametrize("url", [
    "https://boards.greenhouse.io/figma/jobs/123",
    "https://job-boards.greenhouse.io/anthropic/jobs/456",
    "https://boards.greenhouse.io/figma/jobs/123?gh_jid=123",
])
def test_detects_greenhouse_across_both_hosts(url):
    assert apply.detect_ats(url) == "greenhouse"


def test_detects_ashby():
    assert apply.detect_ats("https://jobs.ashbyhq.com/linear/abc-def") == "ashby"


@pytest.mark.parametrize("url", [
    "https://linkedin.com/jobs/view/123",
    "https://jobs.lever.co/company/abc",
    "https://example.com",
])
def test_returns_none_for_unsupported_ats(url):
    assert apply.detect_ats(url) is None


# --- Identity loading ------------------------------------------------------

def test_load_identity_returns_all_fields(monkeypatch, resume):
    set_complete_identity(monkeypatch, resume)

    identity = apply.load_identity()

    assert identity["first_name"] == "Test"
    assert identity["resume_path"] == str(resume)


@pytest.mark.parametrize("missing", IDENTITY_KEYS)
def test_load_identity_exits_when_any_field_is_blank(monkeypatch, resume, missing):
    set_complete_identity(monkeypatch, resume)
    monkeypatch.setenv(missing, "")

    with pytest.raises(SystemExit):
        apply.load_identity()


def test_load_identity_exits_when_resume_file_absent(monkeypatch, tmp_path):
    set_complete_identity(monkeypatch, tmp_path / "does-not-exist.pdf")

    with pytest.raises(SystemExit):
        apply.load_identity()


# --- Form filling ----------------------------------------------------------

class RecordingPage:
    """Captures which labels were filled with what, without a browser."""

    def __init__(self):
        self.filled = {}
        self.uploaded = []

    def get_by_label(self, label, exact=False):
        return RecordingLocator(self, str(label))

    def locator(self, selector):
        return RecordingLocator(self, selector, is_file=True)


class RecordingLocator:
    def __init__(self, page, name, is_file=False):
        self.page = page
        self.name = name
        self.is_file = is_file

    @property
    def first(self):
        return self

    def wait_for(self, **kwargs):
        return None

    def fill(self, value):
        self.page.filled[self.name] = value

    def set_input_files(self, path):
        self.page.uploaded.append(path)


IDENTITY = {
    "first_name": "Maksat",
    "last_name": "Sharshekeev",
    "email": "test@example.com",
    "phone": "5555555555",
    "resume_path": "/tmp/resume.pdf",
}


def test_greenhouse_fills_first_and_last_name_separately():
    page = RecordingPage()
    apply.fill_greenhouse_form(page, IDENTITY)

    assert page.filled["First Name"] == "Maksat"
    assert page.filled["Last Name"] == "Sharshekeev"
    assert page.uploaded == ["/tmp/resume.pdf"]


def test_ashby_combines_first_and_last_into_one_name_field():
    """Ashby exposes a single Name field, unlike Greenhouse's split fields."""
    page = RecordingPage()
    apply.fill_ashby_form(page, IDENTITY)

    assert page.filled["Name"] == "Maksat Sharshekeev"
    assert "First Name" not in page.filled


class MissingLocator:
    """A locator for a field the form doesn't have — resolves, then fails on use.

    Mirrors real Playwright: get_by_label() builds a locator without touching the
    page, so a missing field surfaces at wait_for/fill time, not construction.
    """

    @property
    def first(self):
        return self

    def wait_for(self, **kwargs):
        raise RuntimeError("field not present on this form")

    def fill(self, value):
        raise RuntimeError("field not present on this form")


def test_field_failures_are_skipped_rather_than_aborting_the_run(capsys):
    class FlakyPage(RecordingPage):
        def get_by_label(self, label, exact=False):
            if "hone" in str(label):
                return MissingLocator()
            return RecordingLocator(self, str(label))

    page = FlakyPage()
    apply.fill_ashby_form(page, IDENTITY)

    # Name and email still got filled despite the phone field blowing up.
    assert page.filled["Name"] == "Maksat Sharshekeev"
    assert page.filled["Email"] == "test@example.com"
    assert "⚠️" in capsys.readouterr().out


# --- Safety ----------------------------------------------------------------

def test_apply_module_contains_no_submit_action():
    """Hard safety constraint: nothing in apply.py may trigger form submission."""
    import inspect

    # Strip comment lines — the file's safety note names these patterns in prose.
    code = "\n".join(
        line for line in inspect.getsource(apply).splitlines()
        if not line.strip().startswith("#")
    )
    banned = [".click(", "request_submit", "form.submit", 'press("Enter")', "keyboard.press"]

    for pattern in banned:
        assert pattern not in code, f"apply.py must never contain {pattern!r}"


def test_browser_launch_is_hardcoded_headed():
    """Supervision requires a visible browser — headless must not be reachable."""
    import inspect

    source = inspect.getsource(apply.run_apply)
    assert "headless=False" in source
    assert "headless=True" not in source
