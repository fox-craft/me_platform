"use client";

import * as React from "react";
import { Stack } from "@mui/material";
import { KeyValueEditor, type KeyValueOption } from "./KeyValueEditor";
import type { DisaggregatorConfig } from "@/types/framework";

export const ADMIN_KEYS = ["admin0_en", "region", "admin1_en"];

/** True when the config maps nothing (so it needn't be stored). */
export const isEmptyConfig = (c: DisaggregatorConfig | null | undefined) =>
  !c ||
  (!Object.keys(c.disaggregatorMappings ?? {}).length &&
    !Object.keys(c.adminMappings ?? {}).length &&
    !Object.keys(c.filterMappings ?? {}).length &&
    !c.aggregateMethod);

/**
 * The disaggregations, admin areas and filters of a disaggregator config, as the pipeline reads them
 * (question keys). Used for a KPI's institution-level default and for a project indicator's own config;
 * the options (a form's questions and choices) are given when a form is known, else keys are typed.
 */
export function DisaggregationFields({
  value,
  onChange,
  disaggregateOptions,
  questionOptions,
  choicesOf,
}: {
  value: DisaggregatorConfig | null | undefined;
  onChange: (patch: Partial<DisaggregatorConfig>) => void;
  disaggregateOptions?: KeyValueOption[];
  questionOptions?: KeyValueOption[];
  choicesOf?: (key: string) => KeyValueOption[];
}) {
  return (
    <Stack spacing={2}>
      <KeyValueEditor
        label="Disaggregations"
        help="Breakdown name → question key, e.g. sex → rsp_sex."
        value={value?.disaggregatorMappings ?? {}}
        onChange={(v) => onChange({ disaggregatorMappings: v })}
        keyLabel="Disaggregate"
        valueOptions={disaggregateOptions}
      />
      <KeyValueEditor
        label="Admin areas"
        help="Admin level → question key."
        value={value?.adminMappings ?? {}}
        onChange={(v) => onChange({ adminMappings: v })}
        fixedKeys={ADMIN_KEYS}
        keyLabel="Level"
        valueOptions={questionOptions}
      />
      <KeyValueEditor
        label="Filters"
        help="Only submissions where the question has this value count, e.g. consent → yes."
        value={value?.filterMappings ?? {}}
        onChange={(v) => onChange({ filterMappings: v })}
        keyLabel="Question key"
        valueLabel="Required value"
        keyOptions={questionOptions}
        valueOptions={choicesOf}
      />
    </Stack>
  );
}
