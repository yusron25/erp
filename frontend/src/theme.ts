import { createTheme, type MantineColorsTuple } from "@mantine/core";

// Brand: indigo yang matang & korporat (skala penuh, terkontrol).
const brand: MantineColorsTuple = [
  "#eef2ff", "#e0e7ff", "#c7d2fe", "#a5b4fc", "#818cf8",
  "#6366f1", "#4f46e5", "#4338ca", "#3730a3", "#312e81",
];

// Neutral: slate yang lebih sejuk & profesional (menggantikan gray default).
const slate: MantineColorsTuple = [
  "#f8fafc", "#f1f5f9", "#e2e8f0", "#cbd5e1", "#94a3b8",
  "#64748b", "#475569", "#334155", "#1e293b", "#0f172a",
];

export const theme = createTheme({
  primaryColor: "brand",
  primaryShade: { light: 6, dark: 5 },
  colors: { brand, gray: slate },
  white: "#ffffff",
  fontFamily:
    '"Inter Variable", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
  fontFamilyMonospace: '"JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace',
  defaultRadius: "md",
  radius: { md: "8px", lg: "12px" },
  headings: {
    fontFamily: '"Inter Variable", -apple-system, sans-serif',
    fontWeight: "700",
    sizes: {
      h1: { fontSize: "1.9rem", lineHeight: "1.2" },
      h2: { fontSize: "1.4rem", lineHeight: "1.25" },
      h3: { fontSize: "1.15rem", lineHeight: "1.3" },
      h4: { fontSize: "1rem", lineHeight: "1.35" },
    },
  },
  shadows: {
    xs: "0 1px 2px rgba(15,23,42,.04)",
    sm: "0 1px 3px rgba(15,23,42,.06), 0 1px 2px rgba(15,23,42,.04)",
    md: "0 4px 12px rgba(15,23,42,.06), 0 2px 4px rgba(15,23,42,.04)",
    lg: "0 12px 28px rgba(15,23,42,.10)",
  },
  cursorType: "pointer",
  components: {
    Card: {
      defaultProps: { radius: "lg", withBorder: true, shadow: "xs" },
      styles: { root: { borderColor: "var(--mantine-color-gray-2)" } },
    },
    Paper: { defaultProps: { radius: "lg" } },
    Modal: {
      defaultProps: { radius: "lg", shadow: "lg", centered: true, overlayProps: { backgroundOpacity: 0.45, blur: 2 } },
      styles: { title: { fontWeight: 700 } },
    },
    Button: { defaultProps: { radius: "md" }, styles: { root: { fontWeight: 600 } } },
    ActionIcon: { defaultProps: { radius: "md" } },
    Badge: { defaultProps: { radius: "sm" }, styles: { root: { fontWeight: 600, textTransform: "none" } } },
    TextInput: { defaultProps: { radius: "md" } },
    PasswordInput: { defaultProps: { radius: "md" } },
    NumberInput: { defaultProps: { radius: "md" } },
    Select: { defaultProps: { radius: "md" } },
    Textarea: { defaultProps: { radius: "md" } },
    Table: {
      styles: {
        th: {
          textTransform: "uppercase",
          fontSize: "11px",
          letterSpacing: "0.04em",
          color: "var(--mantine-color-gray-6)",
          fontWeight: 600,
        },
      },
    },
    Tooltip: { defaultProps: { radius: "md", withArrow: true } },
    NavLink: { styles: { root: { borderRadius: "8px" } } },
  },
});
