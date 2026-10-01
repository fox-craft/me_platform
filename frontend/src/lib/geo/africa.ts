/**
 * Africa's regions and countries, as the admin-area selectors offer them. The region and country
 * names are the ones the outcome data uses (kpi_outcome.region / admin0_en), so a pick filters
 * by the same text; `code` is the ISO 3166-1 alpha-2 code (flags, GeoNames lookups).
 */

export interface AfricanCountry {
  name: string;
  /** ISO 3166-1 alpha-2 */
  code: string;
  region: string;
}

export interface AfricanRegion {
  name: string;
  countries: AfricanCountry[];
}

const region = (name: string, countries: [name: string, code: string][]): AfricanRegion => ({
  name,
  countries: countries.map(([country, code]) => ({ name: country, code, region: name })),
});

export const AFRICA_REGIONS: AfricanRegion[] = [
  region("West Africa", [
    ["Benin", "BJ"],
    ["Cabo Verde", "CV"],
    ["Côte d'Ivoire", "CI"],
    ["Gambia", "GM"],
    ["Ghana", "GH"],
    ["Guinea", "GN"],
    ["Guinea-Bissau", "GW"],
    ["Liberia", "LR"],
    ["Nigeria", "NG"],
    ["Senegal", "SN"],
    ["Sierra Leone", "SL"],
    ["Togo", "TG"],
  ]),
  region("Sahel", [
    ["Burkina Faso", "BF"],
    ["Chad", "TD"],
    ["Mali", "ML"],
    ["Mauritania", "MR"],
    ["Niger", "NE"],
  ]),
  region("East Africa", [
    ["Comoros", "KM"],
    ["Djibouti", "DJ"],
    ["Eritrea", "ER"],
    ["Ethiopia", "ET"],
    ["Kenya", "KE"],
    ["Madagascar", "MG"],
    ["Mauritius", "MU"],
    ["Seychelles", "SC"],
    ["Somalia", "SO"],
    ["South Sudan", "SS"],
    ["Sudan", "SD"],
    ["Tanzania", "TZ"],
    ["Uganda", "UG"],
  ]),
  region("Central Africa", [
    ["Burundi", "BI"],
    ["Cameroon", "CM"],
    ["Central African Republic", "CF"],
    ["Congo", "CG"],
    ["DR Congo", "CD"],
    ["Equatorial Guinea", "GQ"],
    ["Gabon", "GA"],
    ["Rwanda", "RW"],
    ["São Tomé and Príncipe", "ST"],
  ]),
  region("Southern Africa", [
    ["Angola", "AO"],
    ["Botswana", "BW"],
    ["Eswatini", "SZ"],
    ["Lesotho", "LS"],
    ["Malawi", "MW"],
    ["Mozambique", "MZ"],
    ["Namibia", "NA"],
    ["South Africa", "ZA"],
    ["Zambia", "ZM"],
    ["Zimbabwe", "ZW"],
  ]),
  region("North Africa", [
    ["Algeria", "DZ"],
    ["Egypt", "EG"],
    ["Libya", "LY"],
    ["Morocco", "MA"],
    ["Tunisia", "TN"],
  ]),
];

export const AFRICA_COUNTRIES: AfricanCountry[] = AFRICA_REGIONS.flatMap((r) => r.countries).sort((a, b) =>
  a.name.localeCompare(b.name),
);

/** Other spellings a country goes by in data and forms. */
const ALIASES: Record<string, string> = {
  "cape verde": "CV",
  "ivory coast": "CI",
  "the gambia": "GM",
  "republic of the congo": "CG",
  "congo-brazzaville": "CG",
  "congo brazzaville": "CG",
  "democratic republic of the congo": "CD",
  "democratic republic of congo": "CD",
  "congo-kinshasa": "CD",
  "drc": "CD",
  "swaziland": "SZ",
  "united republic of tanzania": "TZ",
  "sao tome & principe": "ST",
};

/** Lower case, without accents or surrounding space: "Côte d'Ivoire" → "cote d'ivoire". */
const normalise = (text: string) =>
  text
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[’`]/g, "'")
    .trim()
    .toLowerCase();

const BY_NAME = new Map(AFRICA_COUNTRIES.map((c) => [normalise(c.name), c]));
const BY_CODE = new Map(AFRICA_COUNTRIES.map((c) => [c.code, c]));

/** The country a name (any usual spelling) or alpha-2 code refers to, if it is an African country. */
export function findCountry(nameOrCode: string | null | undefined): AfricanCountry | undefined {
  if (!nameOrCode) return undefined;
  const key = normalise(nameOrCode);
  return BY_NAME.get(key) ?? BY_CODE.get(ALIASES[key] ?? nameOrCode.trim().toUpperCase());
}
