import { createTheme, type PaletteMode, type Theme, type ThemeOptions } from "@mui/material/styles";

/**
 * Design plan
 * -----------
 * Color   — brand: navy #07162a (sidebar / dark surface), orange #f26522
 *           (primary accent, used sparingly), warm black #180a03 (light-mode
 *           ink, softer than pure #000), white #ffffff. Supporting neutrals
 *           are derived greys with a faint blue cast to sit next to the navy
 *           brand color rather than a neutral SaaS grey.
 * Type    — Public Sans throughout (one family, weight does the work). It
 *           reads as civic/institutional rather than generic-startup, which
 *           suits a development-sector M&E platform. Tabular figures are
 *           used for every KPI number so columns of stats align.
 * Layout  — dark navy sidebar rail that never changes with light/dark mode
 *           (constant brand anchor), paired with a light, airy content area.
 *           Structure comes from 1px hairline dividers and a 3px orange
 *           left-rail indicator on the active nav item, not drop shadows.
 * Principle — Orange is spent in one place at a time (active state, primary
 *           actions, one key figure) so it keeps its signal value against
 *           the calmer navy/neutral field.
 */

export const brand = {
  navy: "#07162a",
  navyElevated: "#0f2338",
  navySoft: "#132c46",
  orange: "#f26522",
  orangeDark: "#c94f14",
  white: "#ffffff",
  black: "#180a03",
};

const fontFamily = "var(--font-public-sans), 'Segoe UI', Arial, sans-serif";

declare module "@mui/material/styles" {
  interface Palette {
    brand: typeof brand;
    statusOnTrack: Palette["success"];
    statusAtRisk: Palette["warning"];
    statusDelayed: Palette["error"];
  }
  interface PaletteOptions {
    brand?: typeof brand;
    statusOnTrack?: PaletteOptions["success"];
    statusAtRisk?: PaletteOptions["warning"];
    statusDelayed?: PaletteOptions["error"];
  }
}

export function createAppTheme(mode: PaletteMode) {
  const isLight = mode === "light";

  const base: ThemeOptions = {
    palette: {
      mode,
      brand,
      primary: {
        main: brand.orange,
        dark: brand.orangeDark,
        contrastText: brand.white,
      },
      secondary: {
        main: brand.navy,
        contrastText: brand.white,
      },
      background: {
        default: isLight ? "#f5f6f9" : "#081726",
        paper: isLight ? brand.white : "#0e2036",
      },
      text: {
        primary: isLight ? brand.black : "#eef1f6",
        secondary: isLight ? "#5a5f6a" : "#9aa7ba",
      },
      divider: isLight ? "#e3e6ed" : "rgba(255,255,255,0.09)",
      statusOnTrack: { main: "#1f8a4c", light: "#e5f4ea", dark: "#146536", contrastText: "#ffffff" },
      statusAtRisk: { main: "#c77700", light: "#fdf1dd", dark: "#8f5600", contrastText: "#ffffff" },
      statusDelayed: { main: "#c62828", light: "#fbe6e6", dark: "#8e1c1c", contrastText: "#ffffff" },
    },
    typography: {
      fontFamily,
      h1: { fontFamily, fontWeight: 700, letterSpacing: -0.5 },
      h2: { fontFamily, fontWeight: 700, letterSpacing: -0.4 },
      h3: { fontFamily, fontWeight: 700, letterSpacing: -0.3 },
      h4: { fontFamily, fontWeight: 700 },
      h5: { fontFamily, fontWeight: 600 },
      h6: { fontFamily, fontWeight: 600 },
      subtitle1: { fontWeight: 600 },
      subtitle2: { fontWeight: 600 },
      button: { fontWeight: 600, textTransform: "none" },
    },
    shape: { borderRadius: 8 },
    spacing: 8,
  };

  return createTheme(base, {
    components: {
      MuiCssBaseline: {
        styleOverrides: {
          body: { backgroundColor: base.palette?.background?.default },
          "*": { fontVariantNumeric: "inherit" },
          ".tabular-nums": { fontVariantNumeric: "tabular-nums" },
        },
      },
      MuiButton: {
        defaultProps: { disableElevation: true },
        styleOverrides: {
          root: { borderRadius: 8, paddingInline: 16 },
          containedPrimary: { "&:hover": { backgroundColor: brand.orangeDark } },
        },
      },
      MuiPaper: {
        styleOverrides: {
          root: { backgroundImage: "none" },
        },
        defaultProps: { elevation: 0 },
      },
      MuiCard: {
        styleOverrides: {
          root: ({ theme }: { theme: Theme }) => ({
            border: `1px solid ${theme.palette.divider}`,
            borderRadius: 10,
          }),
        },
        defaultProps: { elevation: 0 },
      },
      MuiChip: {
        styleOverrides: { root: { fontWeight: 600 } },
      },
      MuiAppBar: {
        defaultProps: { elevation: 0 },
      },
      MuiTableCell: {
        styleOverrides: {
          head: ({ theme }: { theme: Theme }) => ({
            fontWeight: 700,
            color: theme.palette.text.secondary,
            backgroundColor: isLight ? "#fafbfd" : "#0b1c2f",
          }),
        },
      },
    },
  });
}
