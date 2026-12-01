"""Africa's countries as the platform names them (frontend/src/lib/geo/africa.ts, which this
file must follow), with the codes forms use for them, their region and dialling code."""
from __future__ import annotations

import unicodedata
from typing import NamedTuple


class Country(NamedTuple):
    name: str
    iso2: str
    iso3: str
    dial: str
    region: str


COUNTRIES = (
    Country('Benin', 'bj', 'ben', '229', 'West Africa'),
    Country('Cabo Verde', 'cv', 'cpv', '238', 'West Africa'),
    Country("Côte d'Ivoire", 'ci', 'civ', '225', 'West Africa'),
    Country('Gambia', 'gm', 'gmb', '220', 'West Africa'),
    Country('Ghana', 'gh', 'gha', '233', 'West Africa'),
    Country('Guinea', 'gn', 'gin', '224', 'West Africa'),
    Country('Guinea-Bissau', 'gw', 'gnb', '245', 'West Africa'),
    Country('Liberia', 'lr', 'lbr', '231', 'West Africa'),
    Country('Nigeria', 'ng', 'nga', '234', 'West Africa'),
    Country('Senegal', 'sn', 'sen', '221', 'West Africa'),
    Country('Sierra Leone', 'sl', 'sle', '232', 'West Africa'),
    Country('Togo', 'tg', 'tgo', '228', 'West Africa'),
    Country('Burkina Faso', 'bf', 'bfa', '226', 'Sahel'),
    Country('Chad', 'td', 'tcd', '235', 'Sahel'),
    Country('Mali', 'ml', 'mli', '223', 'Sahel'),
    Country('Mauritania', 'mr', 'mrt', '222', 'Sahel'),
    Country('Niger', 'ne', 'ner', '227', 'Sahel'),
    Country('Comoros', 'km', 'com', '269', 'East Africa'),
    Country('Djibouti', 'dj', 'dji', '253', 'East Africa'),
    Country('Eritrea', 'er', 'eri', '291', 'East Africa'),
    Country('Ethiopia', 'et', 'eth', '251', 'East Africa'),
    Country('Kenya', 'ke', 'ken', '254', 'East Africa'),
    Country('Madagascar', 'mg', 'mdg', '261', 'East Africa'),
    Country('Mauritius', 'mu', 'mus', '230', 'East Africa'),
    Country('Seychelles', 'sc', 'syc', '248', 'East Africa'),
    Country('Somalia', 'so', 'som', '252', 'East Africa'),
    Country('South Sudan', 'ss', 'ssd', '211', 'East Africa'),
    Country('Sudan', 'sd', 'sdn', '249', 'East Africa'),
    Country('Tanzania', 'tz', 'tza', '255', 'East Africa'),
    Country('Uganda', 'ug', 'uga', '256', 'East Africa'),
    Country('Burundi', 'bi', 'bdi', '257', 'Central Africa'),
    Country('Cameroon', 'cm', 'cmr', '237', 'Central Africa'),
    Country('Central African Republic', 'cf', 'caf', '236', 'Central Africa'),
    Country('Congo', 'cg', 'cog', '242', 'Central Africa'),
    Country('DR Congo', 'cd', 'cod', '243', 'Central Africa'),
    Country('Equatorial Guinea', 'gq', 'gnq', '240', 'Central Africa'),
    Country('Gabon', 'ga', 'gab', '241', 'Central Africa'),
    Country('Rwanda', 'rw', 'rwa', '250', 'Central Africa'),
    Country('São Tomé and Príncipe', 'st', 'stp', '239', 'Central Africa'),
    Country('Angola', 'ao', 'ago', '244', 'Southern Africa'),
    Country('Botswana', 'bw', 'bwa', '267', 'Southern Africa'),
    Country('Eswatini', 'sz', 'swz', '268', 'Southern Africa'),
    Country('Lesotho', 'ls', 'lso', '266', 'Southern Africa'),
    Country('Malawi', 'mw', 'mwi', '265', 'Southern Africa'),
    Country('Mozambique', 'mz', 'moz', '258', 'Southern Africa'),
    Country('Namibia', 'na', 'nam', '264', 'Southern Africa'),
    Country('South Africa', 'za', 'zaf', '27', 'Southern Africa'),
    Country('Zambia', 'zm', 'zmb', '260', 'Southern Africa'),
    Country('Zimbabwe', 'zw', 'zwe', '263', 'Southern Africa'),
    Country('Algeria', 'dz', 'dza', '213', 'North Africa'),
    Country('Egypt', 'eg', 'egy', '20', 'North Africa'),
    Country('Libya', 'ly', 'lby', '218', 'North Africa'),
    Country('Morocco', 'ma', 'mar', '212', 'North Africa'),
    Country('Tunisia', 'tn', 'tun', '216', 'North Africa'),
)

ALIASES = {
    'cape verde': 'cv',
    'ivory coast': 'ci',
    'the gambia': 'gm',
    'republic of the congo': 'cg',
    'congo-brazzaville': 'cg',
    'congo brazzaville': 'cg',
    'democratic republic of the congo': 'cd',
    'democratic republic of congo': 'cd',
    'congo-kinshasa': 'cd',
    'drc': 'cd',
    'swaziland': 'sz',
    'united republic of tanzania': 'tz',
    'sao tome & principe': 'st',
}


def fold(text: str) -> str:
    """Lower case, without accents or extra spaces."""
    plain = "".join(c for c in unicodedata.normalize("NFKD", str(text)) if not unicodedata.combining(c))
    return " ".join(plain.replace("\u2019", "'").casefold().split())


_BY_KEY: dict[str, Country] = {}
for _c in COUNTRIES:
    for _key in (_c.name, _c.iso2, _c.iso3):
        _BY_KEY[fold(_key)] = _c
for _alias, _iso2 in ALIASES.items():
    _BY_KEY[fold(_alias)] = _BY_KEY[_iso2]


def find_country(answer: str | None) -> Country | None:
    """The country a code (ISO 3166-1 alpha-2 or alpha-3), name or known spelling stands for."""
    return _BY_KEY.get(fold(answer).replace("_", " ")) if answer not in (None, "") else None
