import { Badge } from "@mantine/core";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { api } from "../../lib/api";
import { formatNum } from "../../lib/format";

const columns: Column[] = [
  { key: "date", label: "Tanggal", render: (r) => dayjs(r.date).format("DD/MM/YYYY") },
  { key: "product_name", label: "Produk" },
  { key: "warehouse_name", label: "Gudang" },
  {
    key: "move_type",
    label: "Tipe",
    render: (r) =>
      r.move_type === "in" ? (
        <Badge color="green" variant="light">Masuk</Badge>
      ) : (
        <Badge color="red" variant="light">Keluar</Badge>
      ),
  },
  { key: "quantity", label: "Qty", align: "right", render: (r) => formatNum(r.quantity) },
  { key: "reference", label: "Referensi" },
];

export default function StockMovesTab() {
  const products = useQuery({
    queryKey: ["products", "options"],
    queryFn: async () => (await api.get("/products/", { params: { page_size: 1000 } })).data,
  });
  const warehouses = useQuery({
    queryKey: ["inventory-warehouses", "options"],
    queryFn: async () =>
      (await api.get("/inventory/warehouses/", { params: { page_size: 1000 } })).data,
  });

  const productOptions = (products.data?.results ?? []).map((p: any) => ({
    value: String(p.id),
    label: `${p.code || ""} ${p.name}`.trim(),
  }));
  const warehouseOptions = (warehouses.data?.results ?? []).map((w: any) => ({
    value: String(w.id),
    label: w.name,
  }));

  const fields: FormField[] = [
    { name: "product", label: "Produk", type: "select", required: true, options: productOptions },
    { name: "warehouse", label: "Gudang", type: "select", required: true, options: warehouseOptions },
    { name: "date", label: "Tanggal", type: "date", required: true },
    {
      name: "move_type",
      label: "Tipe",
      type: "select",
      required: true,
      options: [
        { value: "in", label: "Masuk" },
        { value: "out", label: "Keluar" },
      ],
    },
    { name: "quantity", label: "Qty", type: "number", required: true },
    { name: "reference", label: "Referensi", type: "text" },
    { name: "note", label: "Catatan", type: "text", span: 12 },
  ];

  return (
    <CrudTable
      title="Mutasi Stok"
      endpoint="/inventory/stock-moves/"
      columns={columns}
      fields={fields}
      defaultValues={{
        product: "",
        warehouse: "",
        date: dayjs().format("YYYY-MM-DD"),
        move_type: "in",
        quantity: 0,
        reference: "",
        note: "",
      }}
      searchPlaceholder="Cari mutasi…"
    />
  );
}
