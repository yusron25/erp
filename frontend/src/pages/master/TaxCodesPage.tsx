import { Badge } from "@mantine/core";
import { PageHeader } from "../../components/PageHeader";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";

const NATURE: Record<string, string> = {
  output: "Keluaran",
  input: "Masukan",
  withholding: "Pemotongan",
};

const columns: Column[] = [
  { key: "code", label: "Kode" },
  { key: "name", label: "Nama" },
  {
    key: "tax_type",
    label: "Jenis",
    render: (r) => (
      <Badge variant="light" color={r.tax_type === "ppn" ? "indigo" : "orange"}>{r.tax_type?.toUpperCase()}</Badge>
    ),
  },
  { key: "nature", label: "Sifat", render: (r) => NATURE[r.nature] ?? r.nature },
  { key: "rate", label: "Tarif", align: "right", render: (r) => `${r.rate}%` },
];

const fields: FormField[] = [
  { name: "code", label: "Kode", type: "text", required: true, placeholder: "PPN-OUT-11" },
  { name: "name", label: "Nama", type: "text", required: true },
  {
    name: "tax_type", label: "Jenis", type: "select", required: true,
    options: [{ value: "ppn", label: "PPN" }, { value: "pph", label: "PPh" }],
  },
  {
    name: "nature", label: "Sifat", type: "select", required: true,
    options: Object.entries(NATURE).map(([value, label]) => ({ value, label })),
  },
  { name: "rate", label: "Tarif (%)", type: "number", placeholder: "11" },
  { name: "is_active", label: "Aktif", type: "switch", span: 12 },
];

export default function TaxCodesPage() {
  return (
    <>
      <PageHeader title="Kode Pajak" subtitle="PPN & PPh — dipakai Invoicing, Purchasing, dan Tax" />
      <CrudTable
        title="Kode Pajak"
        endpoint="/tax-codes/"
        columns={columns}
        fields={fields}
        defaultValues={{ code: "", name: "", tax_type: "ppn", nature: "output", rate: 0, is_active: true }}
        searchPlaceholder="Cari kode pajak…"
      />
    </>
  );
}
