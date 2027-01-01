import html

SITE = "https://rahulgurjar1983.github.io/bikepathadvocacy/"
IMAGE = SITE + "share.png"
APOS = chr(8217)
ADDRESS = "rahulgurjar1983.github.io/bikepathadvocacy"
IMAGE_ALT = (
    "A map with the council areas that have a bike plan in blue, "
    "beside the words: Bike routes for all ages, council by council."
)
OWNER_STYLE = (
    ".owner{margin:0;flex:1 1 auto;font-size:.85rem;color:var(--ink-2,#4a5568)}"
    ".owner a{color:inherit;font-weight:600}"
    "@media (max-width:420px){.top{padding:6px 12px;gap:2px 8px}"
    ".owner{flex:1 0 100%;order:3;font-size:.75rem;line-height:1.25}"
    ".owner a{white-space:nowrap}}"
    "@media print{.owner a{text-decoration:none}}"
)


def owner_line(region) -> str:
    return (
        f'<p class="owner">One resident{APOS}s plan, not a council plan. '
        '<a href="../">Home</a> · <a href="../#fix">Tell me what is wrong</a></p>'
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
