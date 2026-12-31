import html
from urllib.parse import quote

SITE = "https://rahulgurjar1983.github.io/bikepathadvocacy/"
IMAGE = SITE + "share.png"
APOS = chr(8217)
ISSUES = "https://github.com/rahulgurjar1983/bikepathadvocacy/issues/new"
IMAGE_ALT = (
    "A map with the council areas that have a bike plan in blue, "
    "beside the words: Bike routes for all ages, council by council."
)
OWNER_STYLE = (
    ".owner{margin:0;padding:6px 16px;font-size:.85rem;color:var(--ink-2,#4a5568)}"
    ".owner a{color:inherit;font-weight:600}"
)


def short_name(region) -> str:
    return region.name.split(",")[0].removesuffix(" Council")


def correction_link(region) -> str:
    name = short_name(region)
    title = quote(f"Correction: {name}", safe="")
    body = quote(f"Council: {name}\nStreet or place:\nWhat is wrong:\nHow I know:\n", safe="")
    return f"{ISSUES}?title={title}&body={body}"


def owner_line(region) -> str:
    fix = html.escape(correction_link(region))
    return (
        f'<p class="owner">One resident{APOS}s plan, not a council plan. '
        f'<a href="{SITE}">Home</a> · <a href="{fix}">Tell me what is wrong</a></p>'
    )


def share_tags(region, title: str, description: str, page: str = "") -> str:
    slug = region.id.split("-", 2)[-1]
    pairs = [
        ("property", "og:type", "website"),
        ("property", "og:title", title),
        ("property", "og:description", description),
        ("property", "og:url", f"{SITE}{slug}/{page}"),
        ("property", "og:image", IMAGE),
        ("property", "og:image:alt", IMAGE_ALT),
        ("name", "twitter:card", "summary_large_image"),
        ("name", "twitter:title", title),
        ("name", "twitter:description", description),
        ("name", "twitter:image", IMAGE),
        ("name", "twitter:image:alt", IMAGE_ALT),
    ]
    return "".join(
        f'<meta {kind}="{key}" content="{html.escape(value, quote=True)}">'
        for kind, key, value in pairs
    )
