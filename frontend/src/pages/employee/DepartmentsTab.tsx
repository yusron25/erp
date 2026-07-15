import { CrudTable, type Column, type FormField } from "../../components/CrudTable";

const columns: Column[] = [
  { key: "code", label: "Kode" },
  { key: "name", label: "Nama Departemen" },
];

const fields: FormField[] = [
  { name: "code", label: "Kode", type: "text" },
  { name: "name", label: "Nama Departemen", type: "text", required: true },
];

export default function DepartmentsTab() {
  return (
    <CrudTable
      title="Departemen"
      endpoint="/employee/departments/"
      columns={columns}
      fields={fields}
      defaultValues={{ code: "", name: "" }}
      searchPlaceholder="Cari departemen…"
    />
  );
}
