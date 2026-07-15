import { Badge } from "@mantine/core";
import { PageHeader } from "../../components/PageHeader";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";

const ROLE: Record<string, { label: string; color: string }> = {
  admin: { label: "Administrator", color: "red" },
  accountant: { label: "Akuntan", color: "indigo" },
  staff: { label: "Staf", color: "blue" },
  viewer: { label: "Viewer", color: "gray" },
};

const columns: Column[] = [
  { key: "username", label: "Username" },
  { key: "name", label: "Nama", render: (r) => `${r.first_name ?? ""} ${r.last_name ?? ""}`.trim() || "—" },
  { key: "email", label: "Email" },
  {
    key: "role",
    label: "Peran",
    render: (r) => {
      const role = ROLE[r.role] ?? { label: r.role, color: "gray" };
      return <Badge variant="light" color={role.color}>{role.label}</Badge>;
    },
  },
  {
    key: "is_active",
    label: "Status",
    render: (r) => <Badge variant="dot" color={r.is_active ? "teal" : "gray"}>{r.is_active ? "Aktif" : "Nonaktif"}</Badge>,
  },
];

const fields: FormField[] = [
  { name: "username", label: "Username", type: "text", required: true },
  {
    name: "role", label: "Peran", type: "select", required: true,
    options: Object.entries(ROLE).map(([value, v]) => ({ value, label: v.label })),
  },
  { name: "first_name", label: "Nama Depan", type: "text" },
  { name: "last_name", label: "Nama Belakang", type: "text" },
  { name: "email", label: "Email", type: "email" },
  { name: "phone", label: "Telepon", type: "text" },
  { name: "password", label: "Password", type: "password", span: 12, help: "Kosongkan jika tidak ingin mengubah." },
  { name: "is_active", label: "Aktif", type: "switch", span: 12 },
];

export default function UsersPage() {
  return (
    <>
      <PageHeader title="Pengguna" subtitle="Manajemen user & peran (RBAC)" />
      <CrudTable
        title="Pengguna"
        endpoint="/users/"
        columns={columns}
        fields={fields}
        defaultValues={{ username: "", role: "staff", first_name: "", last_name: "", email: "", phone: "", password: "", is_active: true }}
        searchPlaceholder="Cari pengguna…"
      />
    </>
  );
}
