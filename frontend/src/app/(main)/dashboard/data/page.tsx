import type { Metadata } from "next";
import { Stack } from "@mui/material";
import { PageHeader } from "@/components/common/PageHeader";
import { OutcomesTable } from "@/components/data/OutcomesTable";
import { FilterBar } from "@/components/filters/FilterBar";

export const metadata: Metadata = {
  title: "Data",
  description:
    "The raw outcome data that feeds the KPI dashboards, with filtering, sorting and paging.",
};

export default function DataPage() {
  return (
    <>
      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={1}
        sx={{ justifyContent: "space-between", alignItems: { md: "flex-end" }, mb: 2 }}
      >
        <PageHeader title="Reported Outcomes" description="The raw outcomes that feed the KPI dashboards." />
        <Stack sx={{ mb: 3, minWidth: 0 }}>
          <FilterBar />
        </Stack>
      </Stack>
      <OutcomesTable />
    </>
  );
}
