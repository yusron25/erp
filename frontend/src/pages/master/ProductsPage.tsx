import { Badge } from "@mantine/core";
import { useQuery } from "@tanstack/react-query";
import { PageHeader } from "../../components/PageHeader";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { api } from "../../lib/api";
import { formatIDR } from "../../lib/format";

const columns: Column[] = [
  { key: "code", label: "Kode" },
  { key: "name", label: "Nama" },
  {
    key: "kind",
    label: "Jenis",
    render: (r) => (
      <Badge variant="light" color={r.kind === "service" ? "grape" : "blue"}>
        {r.kind === "service" ? "Jasa" : "Barang"}
      </Badge>
    ),
  },
  { key: "uom_name", label: "Satuan" },
  { key: "sale_price", label: "Harga Jual", align: "right", render: (r) => formatIDR(r.sale_price) },
  {
    key: "is_oot", label: "OOT",
    render: (r) => (r.is_oot ? <Badge variant="light" color="red">OOT{r.bpom_code ? ` · ${r.bpom_code}` : ""}</Badge> : "—"),
  },
];

export default function ProductsPage() {
  const { data: units = [] } = useQuery({
    queryKey: ["units-opt"],
    queryFn: async () => (await api.get("/units/", { params: { page_size: 1000 } })).data.results,
  });
  const { data: accounts = [] } = useQuery({
    queryKey: ["accounts-opt"],
    queryFn: async () =>
      (await api.get("/accounting/accounts/", { params: { is_group: false, page_size: 1000, ordering: "code" } })).data.results,
  });
  const { data: taxes = [] } = useQuery({
    queryKey: ["taxes-opt"],
    queryFn: async () => (await api.get("/tax-codes/", { params: { page_size: 200 } })).data.results,
  });

  const acctOpts = (type: string) =>
    accounts.filter((a: any) => a.account_type === type).map((a: any) => ({ value: String(a.id), label: `${a.code} - ${a.name}` }));
  const taxOpts = (nature: string) =>
    taxes.filter((t: any) => t.nature === nature).map((t: any) => ({ value: String(t.id), label: `${t.code} (${t.rate}%)` }));

  const fields: FormField[] = [
    { name: "name", label: "Nama", type: "text", required: true, span: 12 },
    { name: "code", label: "Kode", type: "text" },
    { name: "kind", label: "Jenis", type: "select", required: true, options: [{ value: "goods", label: "Barang" }, { value: "service", label: "Jasa" }] },
    { name: "uom", label: "Satuan", type: "select", options: units.map((u: any) => ({ value: String(u.id), label: u.name })) },
    { name: "sale_price", label: "Harga Jual", type: "number", thousand: true },
    { name: "purchase_price", label: "Harga Beli", type: "number", thousand: true },
    { name: "sale_tax", label: "Pajak Jual", type: "select", options: taxOpts("output") },
    { name: "purchase_tax", label: "Pajak Beli", type: "select", options: taxOpts("input") },
    { name: "income_account", label: "Akun Pendapatan", type: "select", options: acctOpts("income") },
    { name: "expense_account", label: "Akun Beban", type: "select", options: acctOpts("expense") },
    { name: "is_oot", label: "Obat-Obat Tertentu (OOT) — wajib lapor BPOM", type: "switch", span: 12 },
    { name: "bpom_code", label: "Kode Obat Jadi (BPOM)", type: "text", help: "Untuk laporan OOT ke BPOM", span: 12 },
    { name: "is_active", label: "Aktif", type: "switch", span: 12 },
  ];

  return (
    <>
      <PageHeader title="Produk" subtitle="Barang & jasa" />
      <CrudTable
        title="Produk"
        endpoint="/products/"
        columns={columns}
        fields={fields}
        defaultValues={{
          name: "", code: "", kind: "goods", uom: "", sale_price: 0, purchase_price: 0,
          sale_tax: "", purchase_tax: "", income_account: "", expense_account: "",
          is_oot: false, bpom_code: "", is_active: true,
        }}
        searchPlaceholder="Cari produk…"
      />
    </>
  );
}
