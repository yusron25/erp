import { Badge } from "@mantine/core";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";

const columns: Column[] = [
  { key: "code", label: "Kode" },
  { key: "name", label: "Nama" },
  { key: "address", label: "Alamat" },
  { key: "is_default", label: "Default", render: (r) => (r.is_default ? <Badge variant="light" color="indigo">Default</Badge> : "—") },
];

const fields: FormField[] = [
  { name: "code", label: "Kode", type: "text" },
  { name: "name", label: "Nama", type: "text", required: true },
  { name: "address", label: "Alamat", type: "textarea", span: 12 },
  { name: "is_active", label: "Aktif", type: "switch" },
  { name: "is_default", label: "Gudang default (mutasi otomatis)", type: "switch" },
];

export default function WarehousesTab() {
  return (
    <CrudTable
      title="Gudang"
      endpoint="/inventory/warehouses/"
      columns={columns}
      fields={fields}
      defaultValues={{ code: "", name: "", address: "", is_active: true, is_default: false }}
      searchPlaceholder="Cari gudang…"
    />
  );
}
