"use client";

import * as React from "react";

/** The value, once it has stopped changing for `ms` (e.g. a search box feeding a query key). */
export function useDebounced<T>(value: T, ms = 350): T {
  const [debounced, setDebounced] = React.useState(value);
  React.useEffect(() => {
    const t = setTimeout(() => setDebounced(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return debounced;
}
