# Data Generator

```
Generate fake people, organizations and addresses with Faker.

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
```

## AI usage
Completely generated. Although I added `CHAR_CONVERSION` and `gen_mail()`.
