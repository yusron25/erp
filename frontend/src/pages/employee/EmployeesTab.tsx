import { Badge } from "@mantine/core";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { useDepartmentOptions, usePositionOptions } from "../../lib/useHr";

const columns: Column[] = [
  { key: "employee_number", label: "NIP" },
  { key: "name", label: "Nama" },
  { key: "department_name", label: "Departemen" },
  { key: "position_title", label: "Jabatan" },
  {
    key: "status",
    label: "Status",
    render: (r) => <Badge variant="dot" color={r.status === "active" ? "teal" : "gray"}>{r.status === "active" ? "Aktif" : "Nonaktif"}</Badge>,
  },
];

export default function EmployeesTab() {
  const departments = useDepartmentOptions();
  const positions = usePositionOptions();
  const fields: FormField[] = [
    { name: "name", label: "Nama Lengkap", type: "text", required: true, span: 12 },
    { name: "employee_number", label: "NIP / No. Karyawan", type: "text" },
    { name: "status", label: "Status", type: "select", options: [{ value: "active", label: "Aktif" }, { value: "inactive", label: "Nonaktif" }] },
    { name: "department", label: "Departemen", type: "select", options: departments },
    { name: "position", label: "Jabatan", type: "select", options: positions },
    { name: "nik", label: "NIK", type: "text" },
    { name: "npwp", label: "NPWP", type: "text" },
    { name: "hire_date", label: "Tgl. Masuk", type: "date" },
    { name: "email", label: "Email", type: "email" },
    { name: "phone", label: "Telepon", type: "text" },
  ];
  return (
    <CrudTable
      title="Karyawan"
      endpoint="/employee/employees/"
      columns={columns}
      fields={fields}
      defaultValues={{ name: "", employee_number: "", status: "active", department: "", position: "", nik: "", npwp: "", hire_date: "", email: "", phone: "" }}
      searchPlaceholder="Cari nama / NIP / NIK…"
    />
  );
}
