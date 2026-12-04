# Birthplace lookup sources

Place names, alternative names, coordinates, modern timezone associations and population ranks come from GeoNames cities500 packaged by geonamescache 3.0.2. Coverage varies by population and administrative importance. The geographic dataset is distributed under CC BY 4.0. See https://www.geonames.org/export/ and https://creativecommons.org/licenses/by/4.0/.

The first-level administrative names are the unmodified admin1CodesASCII.txt snapshot from https://download.geonames.org/export/dump/admin1CodesASCII.txt (SHA-256 2e4867f5397acb056ea26377601b57af37cb4c81399770225018e9e439e91ad3). Lookup materializes a local SQLite index under .runtime. Running python -c "from backend.places import database; print(database())" prebuilds it. Search accepts a name prefix or alias, optionally followed by a comma and country, country code or region. Coordinates represent settlements. Historical zone boundaries require separate verification.
