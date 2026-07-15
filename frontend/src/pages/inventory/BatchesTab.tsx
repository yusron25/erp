import { Badge, Text } from "@mantine/core";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { api } from "../../lib/api";
import { formatNum } from "../../lib/format";

const QC: Record<string, { label: string; color: string }> = {
  pending: { label: "Menunggu QC", color: "yellow" },
  passed: { label: "Lolos QC", color: "teal" },
  failed: { label: "Karantina", color: "red" },
};

function expiryBadge(d: string | null) {
  if (!d) return <Text size="sm" c="dimmed">—</Text>;
  const days = dayjs(d).diff(dayjs(), "day");
  const color = days < 0 ? "red" : days <= 90 ? "orange" : "gray";
  const label = days < 0 ? `Kedaluwarsa` : `${days} hari`;
  return (
    <Badge variant="light" color={color}>
      {dayjs(d).format("DD/MM/YYYY")} · {label}
    </Badge>
  );
}

export default function BatchesTab() {
  const products = useQuery({
    queryKey: ["products", "options"],
    queryFn: async () => (await api.get("/products/", { params: { page_size: 1000 } })).data,
  });
  const warehouses = useQuery({
    queryKey: ["inventory-warehouses", "options"],
    queryFn: async () => (await api.get("/inventory/warehouses/", { params: { page_size: 1000 } })).data,
  });
  const vendors = useQuery({
    queryKey: ["partners", "vendors"],
    queryFn: async () => (await api.get("/partners/", { params: { page_size: 1000 } })).data,
  });

  const productOptions = (products.data?.results ?? []).map((p: any) => ({ value: String(p.id), label: `${p.code || ""} ${p.name}`.trim() }));
  const warehouseOptions = (warehouses.data?.results ?? []).map((w: any) => ({ value: String(w.id), label: w.name }));
  const vendorOptions = (vendors.data?.results ?? [])
    .filter((p: any) => p.kind === "vendor" || p.kind === "both")
    .map((p: any) => ({ value: String(p.id), label: p.name }));

  const columns: Column[] = [
    { key: "product_name", label: "Produk" },
    { key: "batch_number", label: "No. Batch", render: (r) => <Text ff="monospace" size="sm">{r.batch_number}</Text> },
    { key: "expiry_date", label: "Kedaluwarsa (ED)", render: (r) => expiryBadge(r.expiry_date) },
    { key: "on_hand", label: "Sisa", align: "right", render: (r) => formatNum(r.on_hand) },
    { key: "qc_status", label: "QC", render: (r) => { const q = QC[r.qc_status] ?? { label: r.qc_status, color: "gray" }; return <Badge variant="dot" color={q.color}>{q.label}</Badge>; } },
    { key: "supplier_name", label: "Pemasok" },
    { key: "source_reference", label: "Sumber" },
  ];

  const fields: FormField[] = [
    { name: "product", label: "Produk", type: "select", required: true, options: productOptions, span: 12 },
    { name: "warehouse", label: "Gudang", type: "select", required: true, options: warehouseOptions },
    { name: "supplier", label: "Pemasok", type: "select", options: vendorOptions },
    { name: "batch_number", label: "No. Batch", type: "text", required: true },
    { name: "qc_status", label: "Status QC", type: "select", options: Object.entries(QC).map(([value, v]) => ({ value, label: v.label })) },
    { name: "mfg_date", label: "Tgl Produksi", type: "date" },
    { name: "expiry_date", label: "Kedaluwarsa (ED)", type: "date" },
    { name: "initial_qty", label: "Qty Awal", type: "number" },
    { name: "source_reference", label: "Referensi Sumber", type: "text", span: 12 },
    { name: "note", label: "Catatan", type: "text", span: 12 },
  ];

  return (
    <CrudTable
      title="Batch"
      endpoint="/inventory/batches/"
      columns={columns}
      fields={fields}
      defaultValues={{ product: "", warehouse: "", supplier: "", batch_number: "", qc_status: "pending", mfg_date: "", expiry_date: "", initial_qty: 0, source_reference: "", note: "" }}
      searchPlaceholder="Cari batch / produk / pemasok…"
    />
  );
}
