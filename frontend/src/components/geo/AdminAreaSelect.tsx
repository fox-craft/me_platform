"use client";

import * as React from "react";
import { MultiSelectField, type SelectOption } from "@/components/filters/MultiSelectField";
import { CountryFlag } from "./CountryFlag";
import { AFRICA_COUNTRIES, AFRICA_REGIONS, findCountry } from "@/lib/geo/africa";
import { useAdmin1Areas, useAdmin2Areas } from "@/lib/geo/queries";

export interface AdminAreaValue {
  region: string[];
  /** country names */
  admin0En: string[];
  /** admin 1 area names */
  admin1En: string[];
  /** admin 2 area names; only used with `withAdmin2` */
  admin2?: string[];
}

/** An area as it occurs in the data, e.g. from the dashboard's filter options. */
export interface KnownArea {
  admin0En: string | null;
  region: string | null;
  admin1En: string | null;
}

const flag = (option: SelectOption) => <CountryFlag country={String(option.value)} />;
const same = (a: string, b: string) => a.localeCompare(b, undefined, { sensitivity: "base" }) === 0;

/**
 * Cascading admin-area selection: region of Africa → country → admin 1 (→ admin 2 with
 * `withAdmin2`). Each level only offers what lies under the level above: countries of the
 * picked regions (all of Africa when none), admin 1 areas of the picked countries, admin 2
 * areas of the picked admin 1 areas, so the level above must be picked first. Changing a
 * level drops the picks below that no longer belong to it.
 *
 * Regions and countries are the fixed list in lib/geo/africa; the levels below come from
 * GeoNames (when configured) plus, for admin 1, those in `knownAreas`, i.e. already in the data.
 */
export function AdminAreaSelect({
  value,
  onChange,
  knownAreas = [],
  withAdmin2 = false,
  emptyText = "All",
}: {
  value: AdminAreaValue;
  onChange: (patch: Partial<AdminAreaValue>) => void;
  knownAreas?: KnownArea[];
  withAdmin2?: boolean;
  /** what an empty level means: "All" in a filter, "None" in a form */
  emptyText?: "All" | "None";
}) {
  const filtering = emptyText === "All";
  const admin2 = value.admin2 ?? [];
  const regionOptions: SelectOption[] = AFRICA_REGIONS.map((r) => ({ value: r.name, label: r.name }));

  const countryOptions: SelectOption[] = AFRICA_COUNTRIES.filter(
    (c) => value.region.length === 0 || value.region.includes(c.region),
  ).map((c) => ({ value: c.name, label: c.name, group: c.region }));
  countryOptions.sort((a, b) => (a.group ?? "").localeCompare(b.group ?? "") || a.label.localeCompare(b.label));

  const pickedCountries = value.admin0En.map((name) => ({ name, code: findCountry(name)?.code }));
  const codes = pickedCountries.map((c) => c.code).filter((c): c is string => !!c);
  const lookedUp = useAdmin1Areas(codes);

  // admin 1: per picked country, GeoNames' areas (with their codes, for the level below) and the data's
  const admin1Options: (SelectOption & { country?: string; code?: string })[] = [];
  for (const country of pickedCountries) {
    const found = country.code ? (lookedUp.byCountry[country.code] ?? []) : [];
    const known = knownAreas
      .filter((a) => a.admin0En && a.admin1En && same(a.admin0En, country.name))
      .map((a) => ({ name: a.admin1En!, code: "" }));
    for (const area of [...found, ...known].sort((a, b) => a.name.localeCompare(b.name))) {
      if (!admin1Options.some((o) => o.value === area.name)) {
        admin1Options.push({
          value: area.name,
          label: area.name,
          group: country.name,
          country: country.code,
          code: area.code,
        });
      }
    }
  }

  // admin 2: per picked admin 1 area GeoNames knows
  const admin2Parents = withAdmin2
    ? admin1Options.filter((o) => value.admin1En.includes(String(o.value)) && o.country && o.code)
    : [];
  const admin2Lookup = useAdmin2Areas(admin2Parents.map((o) => ({ country: o.country!, admin1: o.code! })));
  const admin2Options: SelectOption[] = [];
  admin2Parents.forEach((parent, i) => {
    for (const area of admin2Lookup.areas[i] ?? []) {
      if (!admin2Options.some((o) => o.value === area.name)) {
        admin2Options.push({ value: area.name, label: area.name, group: parent.label });
      }
    }
  });

  /** The admin 2 picks that still lie in `admin1` areas. */
  const admin2Within = (admin1: string[]) => {
    const kept = admin2Options.filter((o) => admin1.includes(o.group ?? "")).map((o) => o.value);
    return admin2.filter((a) => kept.includes(a));
  };
  const setAdmin1 = (admin1: string[]): Partial<AdminAreaValue> => ({
    admin1En: admin1,
    ...(withAdmin2 ? { admin2: admin2Within(admin1) } : {}),
  });
  /** The picks below the country level that still belong to `countries`. */
  const setCountries = (countries: string[]): Partial<AdminAreaValue> => {
    const kept = admin1Options.filter((o) => countries.includes(o.group ?? "")).map((o) => o.value);
    return { admin0En: countries, ...setAdmin1(value.admin1En.filter((a) => kept.includes(a))) };
  };
  const setRegions = (regions: string[]): Partial<AdminAreaValue> => {
    // countries outside the picked regions go, and what was picked inside them
    const countries = value.admin0En.filter(
      (name) => regions.length === 0 || regions.includes(findCountry(name)?.region ?? ""),
    );
    return { region: regions, ...(countries.length !== value.admin0En.length ? setCountries(countries) : {}) };
  };

  return (
    <>
      <MultiSelectField
        label="Regions"
        options={regionOptions}
        value={value.region}
        onChange={(v) => onChange(setRegions(v.map(String)))}
        emptyPlaceholder={emptyText}
      />
      <MultiSelectField
        label="Countries (admin 0)"
        options={countryOptions}
        value={value.admin0En}
        onChange={(v) => onChange(setCountries(v.map(String)))}
        icon={flag}
        emptyPlaceholder={filtering && value.region.length ? "All in the selected regions" : emptyText}
      />
      <MultiSelectField
        label="Admin 1 areas"
        options={admin1Options}
        value={value.admin1En}
        onChange={(v) => onChange(setAdmin1(v.map(String)))}
        disabled={value.admin0En.length === 0}
        loading={lookedUp.loading}
        helperText={value.admin0En.length === 0 ? "Select a country first" : undefined}
        emptyPlaceholder={filtering ? "All in the selected countries" : emptyText}
      />
      {withAdmin2 && (
        <MultiSelectField
          label="Admin 2 areas"
          options={admin2Options}
          value={admin2}
          onChange={(v) => onChange({ admin2: v.map(String) })}
          disabled={value.admin1En.length === 0}
          loading={admin2Lookup.loading}
          helperText={value.admin1En.length === 0 ? "Select an admin 1 area first" : undefined}
          emptyPlaceholder={filtering ? "All in the selected admin 1 areas" : emptyText}
        />
      )}
    </>
  );
}
