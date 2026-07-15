export const formatIDR = (n: number | string) =>
  new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(Number(n || 0));

export const formatNum = (n: number | string) =>
  new Intl.NumberFormat("id-ID", {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(Number(n || 0));

export const ACCOUNT_TYPES = [
  { value: "asset", label: "Aset", color: "blue" },
  { value: "liability", label: "Liabilitas", color: "orange" },
  { value: "equity", label: "Ekuitas", color: "grape" },
  { value: "income", label: "Pendapatan", color: "teal" },
  { value: "expense", label: "Beban", color: "red" },
];

export const accountTypeLabel = (v: string) =>
  ACCOUNT_TYPES.find((t) => t.value === v)?.label ?? v;

export const accountTypeColor = (v: string) =>
  ACCOUNT_TYPES.find((t) => t.value === v)?.color ?? "gray";
