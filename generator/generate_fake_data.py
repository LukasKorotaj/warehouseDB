"""Generate fake people, organizations and addresses with Faker.

Writes one CSV per entity into the output folder (``data/`` by default):

    people.csv         -> full_name, email_address, phone_number
    organizations.csv  -> organization_name
    addresses.csv      -> house_address, post_number, city

No foreign keys or other relationships are added on purpose; link the rows
yourself once they are loaded into the database.

How to run it (from the project root, where pyproject.toml lives):

    uv run python generator/generate_fake_data.py

Change how many rows are produced with the flags, for example:

    uv run python generator/generate_fake_data.py -p 500 -o 50 -a 500
    uv run python generator/generate_fake_data.py --count 10000

Use ``--help`` to see every option.
"""

from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path

from faker import Faker

HERE = Path(__file__).parent
DEFAULT_OUT = HERE / "data"

# Column names match the ER diagram so the CSVs can be loaded directly.
PEOPLE_FIELDS = ["full_name", "email_address", "phone_number"]
ORGANIZATION_FIELDS = ["organization_name"]
ADDRESS_FIELDS = ["house_address", "post_number", "city"]

# Swedish mobile prefixes, so phone numbers look realistic and always fit
# the varchar(16) column (the result is 13 characters, e.g. "073-123 45 67").
MOBILE_PREFIXES = ["070", "072", "073", "076", "079"]

CHAR_CONVERSION = {'å': 'a', 'Å': 'A', 'ä': 'a', 'Ä': 'A', 'ö': 'o', 'Ö': 'O'}

def gen_mail(name):
    s = ''.join(CHAR_CONVERSION.get(c, c) for c in name)
    s = s.replace(' ', '').lower()
    return s + "@example.com"

def phone_number(faker: Faker) -> str:
    """Return a formatted Swedish mobile number such as "073-123 45 67"."""
    prefix = random.choice(MOBILE_PREFIXES)
    return f"{prefix}-{faker.numerify('### ## ##')}"


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    """Write ``rows`` to ``path`` using ``fieldnames`` as the header."""
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"  Wrote {len(rows):>6,} rows to {path}")


def make_people(faker: Faker, count: int) -> list[dict[str, str]]:
    """Build ``count`` people rows."""
    people = []
    for _ in range(count):
        name = faker.name()
        people.append(
            {
                "full_name": name,
                "email_address": gen_mail(name),
                "phone_number": phone_number(faker),
            }
        )
    return people


def make_organizations(faker: Faker, count: int) -> list[dict[str, str]]:
    """Build ``count`` organization rows."""
    return [{"organization_name": faker.company()} for _ in range(count)]


def make_addresses(faker: Faker, count: int) -> list[dict[str, str]]:
    """Build ``count`` address rows."""
    return [
        {
            "house_address": faker.street_address(),
            "post_number": faker.postcode(),
            "city": faker.city(),
        }
        for _ in range(count)
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("-p", "--people", type=int, default=1000,
                        help="number of people to generate (default: 1000)")
    parser.add_argument("-o", "--organizations", type=int, default=100,
                        help="number of organizations to generate (default: 100)")
    parser.add_argument("-a", "--addresses", type=int, default=1000,
                        help="number of addresses to generate (default: 1000)")
    parser.add_argument("--count", type=int, default=None,
                        help="override people, organizations and addresses at once")
    parser.add_argument("--locale", default="sv_SE",
                        help="Faker locale (default: sv_SE)")
    parser.add_argument("--seed", type=int, default=None,
                        help="seed the RNG for reproducible output")
    parser.add_argument("-d", "--out", type=Path, default=DEFAULT_OUT,
                        help=f"output folder (default: {DEFAULT_OUT.relative_to(HERE.parent)})")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.seed is not None:
        Faker.seed(args.seed)
        random.seed(args.seed)

    faker = Faker(args.locale)

    if args.count is not None:
        args.people = args.organizations = args.addresses = args.count

    args.out.mkdir(parents=True, exist_ok=True)
    print(f"Generating fake data with locale '{args.locale}':")

    write_csv(args.out / "people.csv", PEOPLE_FIELDS,
              make_people(faker, args.people))
    write_csv(args.out / "organizations.csv", ORGANIZATION_FIELDS,
              make_organizations(faker, args.organizations))
    write_csv(args.out / "addresses.csv", ADDRESS_FIELDS,
              make_addresses(faker, args.addresses))

    print(f"\nDone. Files saved to {args.out}")


if __name__ == "__main__":
    main()
