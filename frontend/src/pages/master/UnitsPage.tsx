import { PageHeader } from "../../components/PageHeader";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";

const columns: Column[] = [
  { key: "code", label: "Kode" },
  { key: "name", label: "Nama" },
];

const fields: FormField[] = [
  { name: "code", label: "Kode", type: "text", required: true, placeholder: "PCS" },
  { name: "name", label: "Nama", type: "text", required: true, placeholder: "Pieces" },
];

export default function UnitsPage() {
  return (
    <>
      <PageHeader title="Satuan" subtitle="Unit of Measure" />
      <CrudTable
        title="Satuan"
        endpoint="/units/"
        columns={columns}
        fields={fields}
        defaultValues={{ code: "", name: "" }}
        searchPlaceholder="Cari satuan…"
      />
    </>
  );
}
