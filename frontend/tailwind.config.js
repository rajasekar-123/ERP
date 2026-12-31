export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "hsl(var(--bg))", surface: "hsl(var(--surface))", border: "hsl(var(--border))",
        fg: "hsl(var(--fg))", muted: "hsl(var(--muted))", accent: "hsl(var(--accent))",
        "accent-fg": "hsl(var(--accent-fg))", danger: "hsl(var(--danger))",
      },
      fontFamily: { sans: ["Inter", "system-ui", "Segoe UI", "sans-serif"] },
    },
  },
};
