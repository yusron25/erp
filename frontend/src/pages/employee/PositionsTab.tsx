import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { useDepartmentOptions } from "../../lib/useHr";

const columns: Column[] = [
  { key: "title", label: "Jabatan" },
  { key: "department_name", label: "Departemen" },
];

export default function PositionsTab() {
  const departments = useDepartmentOptions();
  const fields: FormField[] = [
    { name: "title", label: "Jabatan", type: "text", required: true, span: 12 },
    { name: "department", label: "Departemen", type: "select", options: departments, span: 12 },
  ];
  return (
    <CrudTable
      title="Jabatan"
      endpoint="/employee/positions/"
      columns={columns}
      fields={fields}
      defaultValues={{ title: "", department: "" }}
      searchPlaceholder="Cari jabatan…"
    />
  );
}
