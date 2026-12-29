"""Date boundary for the New Year's Eve line on / and /tonight/.

The line is in the HTML for a build at 2026-12-31 23:59 America/New_York,
and gone for a build at 2027-01-01 00:00. The client-side cutoff constant
is 2027-01-01T00:00:00-05:00. NYN_BUILD_NOW injects the build clock.
"""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import nye_line  # noqa: E402

FAILS = 0
BEFORE = "2026-12-31T23:59:00-05:00"
AT = "2027-01-01T00:00:00-05:00"
CUTOFF = "2027-01-01T00:00:00-05:00"
HREF = "/guides/nyc-new-years-eve.html#book"
COPY = "New Year's Eve: book a cruise or tour →"


def fail(msg):
    global FAILS
    FAILS += 1
    print("FAIL", msg)


def u(path):
    return path


def check_markup(now, expect_present):
    html = nye_line.markup("/", u, now=now) + nye_line.markup("/tonight/", u, now=now)
    other = nye_line.markup("/guides/nyc-new-years-eve.html", u, now=now)
    if other:
        fail(f"NYE line rendered on the guide itself at {now}")
    if expect_present:
        for path in ("/", "/tonight/"):
            piece = nye_line.markup(path, u, now=now)
            if 'class="nye-line"' not in piece or f'href="{HREF}"' not in piece:
                fail(f"{path} missing the NYE line at {now}")
            if COPY not in piece:
                fail(f"{path} NYE copy mismatch at {now}")
            if 'rel="sponsored' in piece:
                fail(f"{path} NYE line is marked sponsored")
            if "$" in piece or "21+" in piece:
                fail(f"{path} NYE line added a price or age claim")
        if CUTOFF not in html:
            fail("client-side cutoff constant is missing from the rendered line")
        if f'Date.parse("{CUTOFF}")' not in html:
            fail("client-side check does not use the cutoff constant")
    else:
        if html:
            fail(f"NYE line still rendered at {now}")
        if nye_line.show_at_build(now):
            fail(f"show_at_build stayed true at {now}")


def check_injected_env():
    previous = os.environ.get("NYN_BUILD_NOW")
    try:
        os.environ["NYN_BUILD_NOW"] = BEFORE
        if not nye_line.show_at_build():
            fail("NYN_BUILD_NOW before cutoff did not keep the line")
        os.environ["NYN_BUILD_NOW"] = AT
        if nye_line.show_at_build():
            fail("NYN_BUILD_NOW at cutoff still showed the line")
        os.environ["NYN_BUILD_NOW"] = "2027-01-01T00:00:00"
        if nye_line.show_at_build():
            fail("naive NYN_BUILD_NOW at midnight ET still showed the line")
    finally:
        if previous is None:
            os.environ.pop("NYN_BUILD_NOW", None)
        else:
            os.environ["NYN_BUILD_NOW"] = previous


def check_built_pages():
    root = pathlib.Path(__file__).resolve().parent.parent
    nye = (root / "guides" / "nyc-new-years-eve.html").read_text(encoding="utf-8")
    if 'id="book"' not in nye:
        fail("NYE guide is missing the #book anchor")
    home = (root / "index.html").read_text(encoding="utf-8")
    tonight = (root / "tonight" / "index.html").read_text(encoding="utf-8")
    live = nye_line.show_at_build()
    for label, text in (("home", home), ("tonight", tonight)):
        present = 'class="nye-line"' in text
        if live and not present:
            fail(f"{label} missing the NYE line on a pre-cutoff build")
        if not live and present:
            fail(f"{label} still shows the NYE line after the cutoff")
        if present:
            if f'href="{HREF}"' not in text:
                fail(f"{label} NYE line does not link to {HREF}")
            if CUTOFF not in text:
                fail(f"{label} client-side cutoff is not {CUTOFF}")
            if text.count('rel="sponsored nofollow noopener"') != 4:
                fail(f"{label} sponsored rel count changed")
            # The line sits at the top of the page, before main.
            head_end = text.find("<main")
            line_at = text.find('class="nye-line"')
            if head_end < 0 or line_at < 0 or line_at > head_end:
                fail(f"{label} NYE line is not at the top of the page")


def main():
    if nye_line.CUTOFF_ISO != CUTOFF:
        fail(f"CUTOFF_ISO is {nye_line.CUTOFF_ISO!r}, want {CUTOFF!r}")
    if nye_line.HREF != HREF:
        fail(f"HREF is {nye_line.HREF!r}")
    check_markup(BEFORE, True)
    check_markup(AT, False)
    check_markup("2027-01-01T00:00:01-05:00", False)
    check_injected_env()
    check_built_pages()
    if FAILS:
        print(f"{FAILS} failed")
        return 1
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
