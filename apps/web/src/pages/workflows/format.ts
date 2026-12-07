// Display helpers for table cells and numbers.

const numberFormat = new Intl.NumberFormat("en-US")
const compactFormat = new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 })

export function formatNumber(value: number | null | undefined, compact = false): string {
  if (value === null || value === undefined) return "–"
  return (compact && Math.abs(value) >= 10_000 ? compactFormat : numberFormat).format(value)
}

export function formatCell(value: unknown): string {
  if (value === null || value === undefined || value === "") return "–"
  if (Array.isArray(value)) return value.map(formatCell).join(", ")
  if (typeof value === "number") return formatNumber(value)
  if (typeof value === "boolean") return value ? "Yes" : "No"
  if (typeof value === "object") return JSON.stringify(value)
  return String(value)
}

export function humanize(name: string): string {
  const text = name.replace(/_/g, " ")
  return text.charAt(0).toUpperCase() + text.slice(1)
}
