import { Badge } from "@mantine/core";
import { useQuery } from "@tanstack/react-query";
import { PageHeader } from "../../components/PageHeader";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { api } from "../../lib/api";

const KIND: Record<string, { label: string; color: string }> = {
  customer: { label: "Pelanggan", color: "teal" },
  vendor: { label: "Pemasok", color: "orange" },
  both: { label: "Pelanggan & Pemasok", color: "indigo" },
};

const columns: Column[] = [
  { key: "name", label: "Nama" },
  {
    key: "kind",
    label: "Tipe",
    render: (r) => {
      const k = KIND[r.kind] ?? { label: r.kind, color: "gray" };
      return <Badge variant="light" color={k.color}>{k.label}</Badge>;
    },
  },
  { key: "npwp", label: "NPWP" },
  { key: "city_name", label: "Kota/Kab", render: (r) => r.city_name || "—" },
  {
    key: "is_active",
    label: "Status",
    render: (r) => (
      <Badge variant="dot" color={r.is_active ? "teal" : "gray"}>{r.is_active ? "Aktif" : "Nonaktif"}</Badge>
    ),
  },
];

export default function PartnersPage() {
  const { data: regions = [] } = useQuery({
    queryKey: ["regions-opt"],
    queryFn: async () => (await api.get("/regions/", { params: { page_size: 1000, ordering: "name" } })).data.results,
  });
  const cityOptions = regions.map((r: any) => ({ value: String(r.id), label: `${r.name} — ${r.province_name}` }));

  const fields: FormField[] = [
    { name: "name", label: "Nama", type: "text", required: true, span: 12 },
    { name: "code", label: "Kode", type: "text" },
    {
      name: "kind", label: "Tipe", type: "select", required: true,
      options: Object.entries(KIND).map(([value, v]) => ({ value, label: v.label })),
    },
    { name: "npwp", label: "NPWP", type: "text" },
    { name: "nik", label: "NIK", type: "text" },
    { name: "email", label: "Email", type: "email" },
    { name: "phone", label: "Telepon", type: "text" },
    { name: "credit_limit", label: "Batas Kredit (Rp) — 0 = tanpa batas", type: "number", thousand: true },
    {
      name: "price_level", label: "Level Harga (pelanggan)", type: "select",
      options: [1, 2, 3, 4, 5].map((i) => ({ value: String(i), label: `Level ${i}` })),
      help: "Tingkat daftar harga bertingkat untuk pelanggan ini",
    },
    {
      name: "city", label: "Kota/Kabupaten (BPOM)", type: "select", options: cityOptions,
      help: "Untuk laporan OOT ke BPOM; provinsi otomatis mengikuti", span: 12,
    },
    { name: "address", label: "Alamat", type: "textarea", span: 12 },
    { name: "is_active", label: "Aktif", type: "switch", span: 12 },
  ];

  return (
    <>
      <PageHeader title="Mitra" subtitle="Pelanggan & pemasok" />
      <CrudTable
        title="Mitra"
        endpoint="/partners/"
        columns={columns}
        fields={fields}
        defaultValues={{ name: "", code: "", kind: "customer", npwp: "", nik: "", email: "", phone: "", credit_limit: 0, price_level: "1", city: "", address: "", is_active: true }}
        searchPlaceholder="Cari nama / NPWP…"
      />
    </>
  );
}
