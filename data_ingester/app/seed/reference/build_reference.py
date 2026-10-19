#!/usr/bin/env python3
"""
build_reference.py — writes the reference CSVs in this folder from the tables
below. The CSVs are the editable source of truth for IITA's real Programs,
hubs, countries, Projects, organisations and commodities (compiled from public
iita.org pages on 15 Sep 2026; every row carries a source_url and
validation_status = unverified until DRMU/MELIA confirm it).

Edit the tables here (or the CSVs directly) and run:
    python3 seed/reference/build_reference.py
    make seed
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_PROGRAMS = "https://iita.org/programs/"
SRC_HUBS = "https://www.iita.org/about-iita/research-hubs-and-stations/"

# code, name, parent, theme, type, sort
PROGRAMS = [
    ("BIOTECH", "Biotechnology", None, "Biotechnology and Genetic Improvement", "research", 10),
    ("BREED", "Breeding", None, "Biotechnology and Genetic Improvement", "research", 20),
    ("BREED-BAN", "Banana and Plantain Breeding Program", "BREED", "Biotechnology and Genetic Improvement", "research", 21),
    ("BREED-CAS", "Cassava Breeding Program", "BREED", "Biotechnology and Genetic Improvement", "research", 22),
    ("BREED-COW", "Cowpea Breeding Program", "BREED", "Biotechnology and Genetic Improvement", "research", 23),
    ("BREED-MZE", "Maize Improvement Program", "BREED", "Biotechnology and Genetic Improvement", "research", 24),
    ("BREED-SOY", "Soybean Breeding Program", "BREED", "Biotechnology and Genetic Improvement", "research", 25),
    ("BREED-YAM", "Yam Improvement Program", "BREED", "Biotechnology and Genetic Improvement", "research", 26),
]

HUBS = [
    ("WA", "Western Africa", "Ibadan, Nigeria (HQ)"),
    ("CA", "Central Africa", "Kinshasa, DR Congo"),
    ("EA", "Eastern Africa", "Dar es Salaam, Tanzania"),
    ("SA", "Southern Africa", "Lusaka, Zambia"),
    ("SAHEL", "Sahel Africa", None),
]

# code, name, region, hub, lat, lon (approximate centroids)
COUNTRIES = [
    ("NGA", "Nigeria", "West Africa", "WA", 9.08, 8.68), ("BEN", "Benin", "West Africa", "WA", 9.31, 2.32),
    ("CIV", "Côte d'Ivoire", "West Africa", "WA", 7.54, -5.55), ("GHA", "Ghana", "West Africa", "WA", 7.95, -1.02),
    ("SLE", "Sierra Leone", "West Africa", "WA", 8.46, -11.78), ("TGO", "Togo", "West Africa", "WA", 8.62, 0.82),
    ("LBR", "Liberia", "West Africa", "WA", 6.43, -9.43),
    ("COD", "DR Congo", "Central Africa", "CA", -4.04, 21.76), ("BDI", "Burundi", "Central Africa", "CA", -3.37, 29.92),
    ("CMR", "Cameroon", "Central Africa", "CA", 7.37, 12.35), ("GAB", "Gabon", "Central Africa", "CA", -0.80, 11.61),
    ("RWA", "Rwanda", "Central Africa", "CA", -1.94, 29.87),
    ("TZA", "Tanzania", "East Africa", "EA", -6.37, 34.89), ("ETH", "Ethiopia", "East Africa", "EA", 9.15, 40.49),
    ("KEN", "Kenya", "East Africa", "EA", -0.02, 37.91), ("MDG", "Madagascar", "East Africa", "EA", -18.77, 46.87),
    ("UGA", "Uganda", "East Africa", "EA", 1.37, 32.29), ("SDN", "Sudan", "East Africa", "EA", 12.86, 30.22),
    ("ZMB", "Zambia", "Southern Africa", "SA", -13.13, 27.85), ("AGO", "Angola", "Southern Africa", "SA", -11.20, 17.87),
    ("MWI", "Malawi", "Southern Africa", "SA", -13.25, 34.30), ("MOZ", "Mozambique", "Southern Africa", "SA", -18.67, 35.53),
    ("ZWE", "Zimbabwe", "Southern Africa", "SA", -19.02, 29.15),
    ("BFA", "Burkina Faso", "Sahel", "SAHEL", 12.24, -1.56), ("GMB", "Gambia", "Sahel", "SAHEL", 13.44, -15.31),
    ("MLI", "Mali", "Sahel", "SAHEL", 17.57, -3.99), ("NER", "Niger", "Sahel", "SAHEL", 17.61, 8.08),
    ("SEN", "Senegal", "Sahel", "SAHEL", 14.50, -14.45),
]

COMMODITIES = [("cassava", "Cassava"), ("yam", "Yam"), ("banana", "Banana and plantain"), ("cowpea", "Cowpea"),
               ("maize", "Maize"), ("soybean", "Soybean"), ("groundnut", "Groundnut"), ("sorghum", "Sorghum"),
               ("rice", "Rice"), ("cocoa", "Cocoa"), ("coffee", "Coffee"), ("fish", "Fish")]

# org_id, name, type, country
ORGANISATIONS = [
    ("NRCRI", "National Root Crops Research Institute", "nars", "NGA"), ("IAR", "Institute for Agricultural Research, Zaria", "nars", "NGA"),
    ("NASC", "National Agricultural Seeds Council", "regulator", "NGA"), ("FUNAAB", "Federal University of Agriculture, Abeokuta", "nars", "NGA"),
    ("TARI", "Tanzania Agricultural Research Institute", "nars", "TZA"), ("TOSCI", "Tanzania Official Seed Certification Institute", "regulator", "TZA"),
    ("KALRO", "Kenya Agricultural and Livestock Research Organization", "nars", "KEN"), ("KEPHIS", "Kenya Plant Health Inspectorate Service", "regulator", "KEN"),
    ("NARO", "National Agricultural Research Organisation", "nars", "UGA"), ("RAB", "Rwanda Agriculture and Animal Resources Development Board", "nars", "RWA"),
    ("ISABU", "Institut des Sciences Agronomiques du Burundi", "nars", "BDI"), ("INERA", "Institut National pour l'Etude et la Recherche Agronomiques", "nars", "COD"),
    ("CSIR-CRI", "CSIR Crops Research Institute", "nars", "GHA"), ("CNRA", "Centre National de Recherche Agronomique", "nars", "CIV"),
    ("CARBAP", "Centre Africain de Recherches sur Bananiers et Plantains", "nars", "CMR"), ("WACCI", "West Africa Centre for Crop Improvement", "nars", "GHA"),
    ("CORNELL", "Cornell University", "ari", None), ("BTI", "Boyce Thompson Institute", "ari", None), ("WUR", "Wageningen University & Research", "ari", None),
    ("CIRAD", "CIRAD", "ari", None), ("INRAE", "INRAE", "ari", None), ("NRI", "Natural Resources Institute, University of Greenwich", "ari", None),
    ("KULEUVEN", "KU Leuven", "ari", None), ("UCDAVIS", "University of California, Davis", "ari", None), ("CLEMSON", "Clemson University", "ari", None),
    ("USDA-ARS", "USDA Agricultural Research Service", "ari", None), ("JIRCAS", "Japan International Research Center for Agricultural Sciences", "ari", None),
    ("CIMMYT", "CIMMYT", "ari", None), ("ICRISAT", "ICRISAT", "ari", None), ("ABC", "Alliance of Bioversity International and CIAT", "ari", None),
    ("TAAT-CH", "AfDB TAAT Clearinghouse", "scaling_partner", None), ("MEDA", "Mennonite Economic Development Associates", "scaling_partner", None),
    ("CRS", "Catholic Relief Services", "scaling_partner", None), ("SAA", "Sasakawa Africa Association", "scaling_partner", None),
    ("IFDC", "International Fertilizer Development Center", "scaling_partner", None), ("FAO", "Food and Agriculture Organization", "scaling_partner", None),
    ("AGRA", "AGRA", "scaling_partner", None), ("HARVESTPLUS", "HarvestPlus", "scaling_partner", None),
    ("GOSEED", "IITA GoSeed", "private", "NGA"), ("UMUDIKE-SEED", "Umudike Seed", "private", "NGA"), ("HARVESTFIELD", "Harvestfield Industries Ltd", "private", "NGA"),
    ("SFSA", "Syngenta Foundation for Sustainable Agriculture", "private", None), ("AATF", "African Agricultural Technology Foundation", "private", None),
    ("PAIRWISE", "Pairwise Plants", "private", None),
    ("BIP", "IITA Business Incubation Platform", "iita_internal", "NGA"), ("IYA", "IITA Youth Agripreneurs", "iita_internal", "NGA"),
    ("BMGF", "Bill & Melinda Gates Foundation", "donor", None), ("USAID", "USAID", "donor", None), ("AFDB", "African Development Bank", "donor", None),
    ("WORLDBANK", "World Bank", "donor", None), ("MCF", "Mastercard Foundation", "donor", None), ("EU", "European Union", "donor", None),
    ("GCF", "Green Climate Fund", "donor", None), ("DGIS", "Netherlands DGIS", "donor", None), ("IFAD", "IFAD", "donor", None),
    ("FCDO", "UK FCDO", "donor", None), ("CGIAR", "CGIAR pooled funding", "donor", None), ("ALLIANCE-FUND", "The Alliance (funder of record)", "donor", None),
]

# code, name, acronym, program, inferred, countries, donor, start, end, status, source_url
P = "https://iita.org/project/"
PROJECTS = [
    ("NEXTGEN", "NextGen Cassava Breeding, Phase 2", "NextGen Cassava", "BREED-CAS", True, "NGA,UGA,TZA", "BMGF", 2018, 2027, "active", "https://www.nextgencassava.org/our-mission/"),
    ("DRYCROPS", "AVISA → Dryland Crops (IITA leads cowpea)", "Dryland Crops", "BREED-COW", False, "BFA,ETH,GHA,MLI,NGA,TZA,UGA", "BMGF", 2019, 2024, "closed", P + "accelerated-varietal-improvement-and-seed-delivery-of-legumes-and-cereals-in-africa-avisa/"),
    ("AFPBA-CRISPR", "African Plant Breeding Academy CRISPR Course", "AfPBA CRISPR", "BIOTECH", False, "KEN", None, 2023, 2026, "active", P + "african-plant-breeding-academy-afpba-crispr-course-in-kenya/"),
    ("VIRCA", "Virus Resistant Cassava for Africa Deployment", "VIRCA", "BIOTECH", True, "KEN,RWA", None, 2023, 2024, "closed", P + "virca-deployment/"),
    ("SOYIMPROVE", "Strengthening soybean crop improvement in Africa", "Soybean improvement", "BREED-SOY", False, "BEN,ETH,GHA,KEN,MWI,MLI,NGA,TZA,UGA,ZMB", None, 2023, 2027, "active", P + "strengthening-soybean-crop-improvement-in-africa-to-accelerate-development-of-a-stream-of-climate-smart-varieties-for-small-scale-producers-enabling-their-income-growth-improved-nutrition-and-natio-10/"),
    ("BBB", "Breeding Better Bananas", "BBB", "BREED-BAN", False, "TZA,UGA", None, 2018, 2028, "active", P + "breeding-better-bananas/"),
    ("CASSAVA-EA", "Cassava improvement at the East African Hub", "Cassava EA", "BREED-CAS", True, "KEN,TZA,UGA", None, 2025, 2028, "active", P + "cassava-improvement-at-the-east-african-hub/"),
    ("COWPEA-NG", "Fast-tracking release and commercialization of climate-resilient cowpea varieties in Nigeria", "Cowpea NG", "BREED-COW", True, "NGA", None, 2025, 2027, "active", P + "fast-tracking-release-registration-and-commercialization-of-climate-resilience-cowpea-varieties-to-increase-yield-and-enhance-food-and-nutrition-security-in-nigeria/"),
    ("GI-PPP", "CGIAR Genetic Innovations Public-Private Partnership Platform", "GI PPP", "BREED", True, "NGA", "CGIAR", 2023, 2027, "active", P + "cgiar-genetic-innovations-public-private-partnership-platform/"),
    ("YAMCOWPEA-JP", "Advanced utilization of yam and cowpea genetic resources under unfavourable environments", "Yam-cowpea genetic resources", "BREED-YAM", True, "BFA,MDG,NGA", None, 2021, 2026, "active", P + "advanced-utilization-of-genetic-resources-of-yam-and-cowpea-for-food-security-and-land-sustainability-under-unfavorable-environments/"),
]

PROJECT_COMMODITIES = {
    "NEXTGEN": "cassava", "DRYCROPS": "cowpea",
    "VIRCA": "cassava", "SOYIMPROVE": "soybean", "BBB": "banana", "CASSAVA-EA": "cassava",
    "COWPEA-NG": "cowpea", "YAMCOWPEA-JP": "yam,cowpea",
}


def write(name, header, rows):
    with open(os.path.join(HERE, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    write("programs.csv", ["program_id", "name", "parent_program_id", "theme", "program_type", "sort_order", "validation_status", "source_url"],
          [(c, n, p or "", t or "", ty, s, "unverified", SRC_PROGRAMS) for c, n, p, t, ty, s in PROGRAMS])
    write("hubs.csv", ["hub_id", "name", "hub_city", "source_url"], [(h, n, c or "", SRC_HUBS) for h, n, c in HUBS])
    write("countries.csv", ["country_code", "name", "region", "hub_id", "centroid_lat", "centroid_lon"], COUNTRIES)
    write("commodities.csv", ["commodity_id", "name"], COMMODITIES)
    write("organisations.csv", ["org_id", "name", "org_type", "country_code"], [(i, n, t, c or "") for i, n, t, c in ORGANISATIONS])
    write("projects.csv", ["project_id", "name", "acronym", "program_id", "program_inferred", "start_year", "end_year", "status", "validation_status", "source_url"],
          [(c, n, a, pg, "true" if inf else "false", s, e, st, "unverified", u) for c, n, a, pg, inf, _, _, s, e, st, u in PROJECTS])
    write("project_countries.csv", ["project_id", "country_code"],
          [(c, cc) for c, *_r in PROJECTS for cc in _r[4].split(",")])
    write("project_donors.csv", ["project_id", "donor_org_id"],
          [(c, r[5]) for c, *r in PROJECTS if r[5]])
    write("project_commodities.csv", ["project_id", "commodity_id"],
          [(p, c) for p, cs in PROJECT_COMMODITIES.items() for c in cs.split(",")])
    print("wrote reference CSVs to", HERE)


if __name__ == "__main__":
    main()
