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
    ("GENEBANK", "Genebank (Genetic Resources Centre)", None, "Biotechnology and Genetic Improvement", "research", 30),
    ("SEED", "Seed Systems", None, "Plant Production, Plant Health, Nutrition and Food Technology", "research", 40),
    ("FSA", "Farming Systems Agronomy", None, "Natural Resource Management", "research", 50),
    ("PH", "Plant Health", None, "Plant Production, Plant Health, Nutrition and Food Technology", "research", 60),
    ("NRM", "Natural Resource Management", None, "Natural Resource Management", "research", 70),
    ("MECH", "Mechanization", None, "Plant Production, Plant Health, Nutrition and Food Technology", "research", 80),
    ("FIAS", "Foresight, Impact Assessment and Scaling", None, "Social Science and Agribusiness", "research", 90),
    ("GYSI", "Gender, Youth and Social Inclusion", None, "Social Science and Agribusiness", "research", 100),
    ("NH", "Nutrition and Health", None, "Plant Production, Plant Health, Nutrition and Food Technology", "research", 110),
    ("RCA", "Resilience and Climate Adaptation", None, "Natural Resource Management", "research", 120),
    ("VCMA", "Value Chains, Markets and Agribusiness", None, "Social Science and Agribusiness", "research", 130),
    ("CDO", "Capacity Development Office", None, None, "support", 200),
    ("DRM", "Data and Research Methods", None, None, "support", 210),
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
    ("BASICS2", "Building an Economically Sustainable Integrated Cassava Seed System, Phase II", "BASICS-II", "SEED", True, "NGA,TZA", "BMGF", 2020, 2025, "closed", "https://www.iita.org/news-item/project-to-build-sustainable-cassava-seed-system-in-africa-gets-new-phase/"),
    ("PROSSIVA", "Program for Seed System Innovation for Vegetatively-propagated Crops in Africa", "PROSSIVA", "SEED", True, "GHA,NGA,RWA,TZA,UGA", "BMGF", 2022, 2027, "active", "https://prossiva.iita.org/about-prossiva/"),
    ("NEXTGEN", "NextGen Cassava Breeding, Phase 2", "NextGen Cassava", "BREED-CAS", True, "NGA,UGA,TZA", "BMGF", 2018, 2027, "active", "https://www.nextgencassava.org/our-mission/"),
    ("AICCRA-GH", "Accelerating Impacts of CGIAR Climate Research for Africa — Ghana", "AICCRA", "RCA", True, "GHA", "WORLDBANK", 2021, 2025, "closed", P + "accelerating-impacts-of-cgiar-climate-research-for-africa-aiccra-ghana-program/"),
    ("TAAT2", "Technologies for African Agricultural Transformation, Phase II", "TAAT II", "FIAS", True, "BEN,CMR,COD,GMB,KEN,MWI", "AFDB", 2022, 2027, "active", P + "technologies-for-african-agricultural-transformation-phase-ii/"),
    ("ENABLE-TAAT", "ENABLE-TAAT Youth in Agribusiness Compact", "ENABLE-TAAT", "GYSI", False, "TZA,UGA,KEN,NGA,ZMB,COD", "AFDB", 2018, 2026, "active", "https://youthagripreneurs.org/enable-taat/"),
    ("YAW-NG", "Young Africa Works — agribusiness training and start-up for Nigeria's young people", "Young Africa Works", "GYSI", False, "NGA", "MCF", 2020, 2025, "closed", P + "an-innovative-approach-to-agribusiness-training-and-start-up-for-nigerias-young-people-within-the-young-africa-works-program/"),
    ("ACAI", "African Cassava Agronomy Initiative", "ACAI", "FSA", True, "COD,GHA,NGA,TZA,UGA", "BMGF", 2015, 2022, "closed", "https://mel.cgiar.org/projects/acai"),
    ("AFRISING2", "Africa RISING Phase II", "Africa RISING", "FSA", True, "GHA,MLI,MWI,TZA,ZMB", "USAID", 2017, 2022, "closed", "https://africa-rising.net/tag/phase-ii/"),
    ("DRYCROPS", "AVISA → Dryland Crops (IITA leads cowpea)", "Dryland Crops", "BREED-COW", False, "BFA,ETH,GHA,MLI,NGA,TZA,UGA", "BMGF", 2019, 2024, "closed", P + "accelerated-varietal-improvement-and-seed-delivery-of-legumes-and-cereals-in-africa-avisa/"),
    ("AFLASAFE-EA", "Aflasafe for aflatoxin management (East Africa)", "Aflasafe EA", "PH", True, "TZA,UGA,KEN,MDG", None, 2025, 2028, "active", P + "aflasafe-for-aflatoxin-management/"),
    ("AFLASAFE-SD", "Aflatoxin biocontrol in groundnut, sorghum, sesame and cottonseed value chains, Sudan", "Aflasafe Sudan", "PH", True, "SDN", None, 2024, 2027, "active", P + "development-and-promotion-of-aflatoxin-biological-control-in-the-groundnut-sorghum-sesame-and-cottonseed-value-chains-to-improve-public-health-and-enhance-food-security-in-sudan/"),
    ("1000FARMS", "1000 Farms Trials Platform", "1000FARMS", "DRM", True, "KEN,NGA,RWA,TZA,UGA,ZWE", "ALLIANCE-FUND", 2021, 2025, "closed", P + "1000-farms-trials-platform/"),
    ("AFPBA-CRISPR", "African Plant Breeding Academy CRISPR Course", "AfPBA CRISPR", "BIOTECH", False, "KEN", None, 2023, 2026, "active", P + "african-plant-breeding-academy-afpba-crispr-course-in-kenya/"),
    ("RTBFOODS", "RTBfoods — breeding RTB products for end-user preferences", "RTBfoods", "NH", True, "BEN,CMR,CIV,NGA,UGA", "BMGF", 2017, 2022, "closed", "https://www.cirad.fr/en/worldwide/cirad-worldwide/projects/rtb-foods-project"),
    ("CBSD-ECSA", "Mitigating cassava virus epidemics and whitefly vectors in East, Central and Southern Africa", "CBSD ECSA", "PH", True, "COD,TZA,ZMB", None, 2023, 2025, "closed", P + "mitigating-the-impacts-of-cassava-virus-epidemics-and-their-whitefly-vectors-in-east-central-and-southern-africa-through-surveillance-scaling-of-digital-extension-tools-and-ipm/"),
    ("VIRCA", "Virus Resistant Cassava for Africa Deployment", "VIRCA", "BIOTECH", True, "KEN,RWA", None, 2023, 2024, "closed", P + "virca-deployment/"),
    ("ZAMBEZI", "Data-driven agronomy and climate adaptation in the Zambezi River Basin", "Zambezi agronomy", "FSA", True, "AGO,MOZ,ZMB", None, 2025, 2027, "active", P + "advancing-sustainable-agronomy-and-climate-adaptation-through-data-driven-agricultural-solutions-in-the-zambezi-river-basin/"),
    ("AGVACS", "AgVACS — climate-smart agronomy vision for adapted crops and soils", "AgVACS", "FSA", True, "GHA,NGA", None, 2025, 2028, "active", P + "agvacs-a-climate-smart-agronomy-vision-for-adapted-crops-and-soils/"),
    ("ZEROHUNGER", "Agricultural transformation in Nigerian states and Togolese regions towards Zero Hunger", "Zero Hunger", "VCMA", True, "NGA,TGO", "IFAD", 2021, 2026, "active", "https://www.iita.org/iita-project/agricultural-transformation-in-nigerian-federal-states-and-togolese-regions-towards-achieving-zero-hunger/"),
    ("SOYIMPROVE", "Strengthening soybean crop improvement in Africa", "Soybean improvement", "BREED-SOY", False, "BEN,ETH,GHA,KEN,MWI,MLI,NGA,TZA,UGA,ZMB", None, 2023, 2027, "active", P + "strengthening-soybean-crop-improvement-in-africa-to-accelerate-development-of-a-stream-of-climate-smart-varieties-for-small-scale-producers-enabling-their-income-growth-improved-nutrition-and-natio-10/"),
    ("BBB", "Breeding Better Bananas", "BBB", "BREED-BAN", False, "TZA,UGA", None, 2018, 2028, "active", P + "breeding-better-bananas/"),
    ("CASSAVA-EA", "Cassava improvement at the East African Hub", "Cassava EA", "BREED-CAS", True, "KEN,TZA,UGA", None, 2025, 2028, "active", P + "cassava-improvement-at-the-east-african-hub/"),
    ("COWPEA-NG", "Fast-tracking release and commercialization of climate-resilient cowpea varieties in Nigeria", "Cowpea NG", "BREED-COW", True, "NGA", None, 2025, 2027, "active", P + "fast-tracking-release-registration-and-commercialization-of-climate-resilience-cowpea-varieties-to-increase-yield-and-enhance-food-and-nutrition-security-in-nigeria/"),
    ("GI-PPP", "CGIAR Genetic Innovations Public-Private Partnership Platform", "GI PPP", "BREED", True, "NGA", "CGIAR", 2023, 2027, "active", P + "cgiar-genetic-innovations-public-private-partnership-platform/"),
    ("CTEH", "Crops to End Hunger CtEH-07 / CtEH-16", "CtEH", "GENEBANK", True, "NGA,KEN", "CGIAR", 2023, 2024, "closed", P + "crops-to-end-hunger-cteh-research-project-cteh-07-upgrading-infrastructure-and-facilities-for-accelerated-breeding-and-genetic-gain-in-cassava-cteh-16-regional-germplasm-hub-for-vegetativ/"),
    ("AID-I-MZ", "Accelerated Innovation Delivery Initiative for Mozambique", "AID-I", "SEED", True, "MOZ", "USAID", 2024, 2028, "active", P + "iita-accelerated-innovation-delivery-initiative-aid-i-for-mozambique/"),
    ("CANALLS", "Agroecology Living Labs in the humid tropics of Central and Eastern Africa", "CANALLS", "NRM", True, "BDI,COD,RWA,CMR", "EU", 2023, 2026, "active", P + "driving-agroecological-transitions-in-the-humid-tropics-of-central-and-eastern-africa-through-transdisciplinary-agroecology-living-labs-canalls/"),
    ("SOILVALUES", "Soil Values Project in West Africa", "Soil Values", "NRM", True, "BFA,MLI,NER,NGA", "DGIS", 2024, 2034, "active", P + "soil-values-project-in-west-africa/"),
    ("MADIPHS", "Malawi Digital Plant Health Service", "MaDiPHS", "PH", True, "MWI", None, 2022, 2027, "active", P + "malawi-digital-plant-health-service-madiphs/"),
    ("ACRESAL", "ACReSAL — technical assistance for climate-smart agriculture, 19 northern states", "ACReSAL", "RCA", True, "NGA", "WORLDBANK", 2026, 2027, "planned", P + "agro-climatic-resilience-in-semi-arid-landscapes-acresal-technical-assistance-for-climate-smart-agriculture-and-farmer-led-irrigation-development-in-19-northern-states-and-the-federal-capital-terri/"),
    ("LARACI", "Sustainable land management and climate-resilient agri-food systems, Côte d'Ivoire", "LARACI", "RCA", True, "CIV", "GCF", 2026, 2031, "planned", P + "enhancing-sustainable-land-management-and-climate-resilient-agri-food-systems-in-cote-divoire-laraci/"),
    ("YAMCOWPEA-JP", "Advanced utilization of yam and cowpea genetic resources under unfavourable environments", "Yam-cowpea genetic resources", "BREED-YAM", True, "BFA,MDG,NGA", None, 2021, 2026, "active", P + "advanced-utilization-of-genetic-resources-of-yam-and-cowpea-for-food-security-and-land-sustainability-under-unfavorable-environments/"),
]

PROJECT_COMMODITIES = {
    "BASICS2": "cassava", "PROSSIVA": "cassava,yam,banana", "NEXTGEN": "cassava", "ACAI": "cassava", "DRYCROPS": "cowpea",
    "AFLASAFE-EA": "maize,groundnut", "AFLASAFE-SD": "groundnut,sorghum", "RTBFOODS": "cassava,yam,banana", "CBSD-ECSA": "cassava",
    "VIRCA": "cassava", "ZEROHUNGER": "maize,cassava", "SOYIMPROVE": "soybean", "BBB": "banana", "CASSAVA-EA": "cassava",
    "COWPEA-NG": "cowpea", "CTEH": "cassava", "AID-I-MZ": "maize,soybean", "YAMCOWPEA-JP": "yam,cowpea", "TAAT2": "cassava,maize,fish",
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
