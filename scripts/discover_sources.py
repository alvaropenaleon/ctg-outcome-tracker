
import argparse
import re
from html.parser import HTMLParser
from urllib.parse import parse_qs, urljoin, urlsplit
from urllib.request import Request, urlopen


RELEASE_URL = (
    "https://www.pc.gov.au/closing-the-gap-data/"
    "annual-data-report/2026/"
)


class DatasetLinks(HTMLParser):
    def __init__(self, base_url: str):
        super().__init__()
        self.base_url = base_url
        self.links: set[str] = set()

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return

        href = dict(attrs).get("href")

        if not href:
            return

        url = urljoin(self.base_url, href)
        parts = urlsplit(url)

        if (
            parts.scheme == "https"
            and parts.hostname == "assets.pc.gov.au"
            and parts.path.lower().endswith(".csv")
            and parse_qs(parts.query).get("VersionId")
        ):
            self.links.add(url)


def discover_sources() -> dict[str, str]:
    request = Request(
        RELEASE_URL,
        headers={"User-Agent": "CTG-Source-Inventory/0.1"},
    )

    with urlopen(request, timeout=30) as response:
        html = response.read().decode("utf-8")

    parser = DatasetLinks(RELEASE_URL)
    parser.feed(html)

    sources = {}

    for url in sorted(parser.links):
        match = re.search(
            r"ctg(\d{2})-",
            urlsplit(url).path,
        )

        if not match:
            continue

        outcome = match.group(1)

        if outcome in sources:
            raise ValueError(
                f"Multiple datasets for outcome {outcome}"
            )

        sources[outcome] = url

    expected = {f"{n:02d}" for n in range(1, 18)}

    if set(sources) != expected:
        raise ValueError(
            f"Unexpected coverage: "
            f"missing={sorted(expected - set(sources))}, "
            f"extra={sorted(set(sources) - expected)}"
        )

    return sources


def main():
    parser = argparse.ArgumentParser(
        description="Discover versioned CTG 2026 datasets."
    )
    parser.parse_args()

    sources = discover_sources()

    print(f"Discovered {len(sources)} outcome datasets.")

    for outcome, url in sorted(sources.items()):
        print(f"{outcome} | {url}")


if __name__ == "__main__":
    main()
