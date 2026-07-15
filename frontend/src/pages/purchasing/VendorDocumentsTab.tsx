import { Badge } from "@mantine/core";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { api } from "../../lib/api";

const DOC = [
  { value: "NPWP", label: "NPWP" },
  { value: "NIB", label: "NIB / Izin Usaha" },
  { value: "PKP", label: "Pengukuhan PKP" },
  { value: "CDOB", label: "Sertifikat CDOB" },
  { value: "IZIN_PBF", label: "Izin PBF" },
  { value: "LAINNYA", label: "Lainnya" },
];
const LABEL = Object.fromEntries(DOC.map((d) => [d.value, d.label]));

function validity(expiry: string | null) {
  if (!expiry) return <Badge variant="light" color="gray">Tetap</Badge>;
  const days = dayjs(expiry).startOf("day").diff(dayjs().startOf("day"), "day");
  const color = days < 0 ? "red" : days <= 60 ? "orange" : "teal";
  const label = days < 0 ? `Kedaluwarsa (${dayjs(expiry).format("DD/MM/YY")})` : `Berlaku s/d ${dayjs(expiry).format("DD/MM/YY")}`;
  return <Badge variant="light" color={color}>{label}</Badge>;
}

const columns: Column[] = [
  { key: "partner_name", label: "Pemasok" },
  { key: "doc_type", label: "Dokumen", render: (r) => LABEL[r.doc_type] ?? r.doc_type },
  { key: "number", label: "Nomor" },
  { key: "expiry_date", label: "Masa Berlaku", render: (r) => validity(r.expiry_date) },
];

export default function VendorDocumentsTab() {
  const { data: vendors = [] } = useQuery({
    queryKey: ["vendors-opt"],
    queryFn: async () => (await api.get("/partners/", { params: { page_size: 1000, kind: "vendor" } })).data.results,
  });
  const fields: FormField[] = [
    { name: "partner", label: "Pemasok", type: "select", required: true, span: 12,
      options: vendors.map((v: any) => ({ value: String(v.id), label: v.name })) },
    { name: "doc_type", label: "Jenis Dokumen", type: "select", required: true, options: DOC },
    { name: "number", label: "Nomor", type: "text" },
    { name: "issue_date", label: "Tanggal Terbit", type: "date" },
    { name: "expiry_date", label: "Masa Berlaku s/d", type: "date", help: "Kosongkan bila tidak kedaluwarsa (mis. NPWP)" },
  ];
  return (
    <CrudTable
      title="Dokumen Vendor"
      endpoint="/purchasing/vendor-documents/"
      columns={columns}
      fields={fields}
      defaultValues={{ partner: "", doc_type: "NPWP", number: "", issue_date: "", expiry_date: "" }}
      searchPlaceholder="Cari pemasok / nomor dokumen…"
    />
  );
}
