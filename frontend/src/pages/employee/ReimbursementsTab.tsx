import { Badge, ActionIcon, Tooltip } from "@mantine/core";
import { IconCircleCheck } from "@tabler/icons-react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { notifications } from "@mantine/notifications";
import dayjs from "dayjs";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { useEmployeeOptions } from "../../lib/useHr";
import { api } from "../../lib/api";
import { formatIDR } from "../../lib/format";

const ENDPOINT = "/employee/reimbursements/";
const STATUS: Record<string, { label: string; color: string }> = {
  draft: { label: "Draft", color: "yellow" },
  approved: { label: "Disetujui", color: "blue" },
  paid: { label: "Dibayar", color: "teal" },
};

const columns: Column[] = [
  { key: "employee_name", label: "Karyawan" },
  { key: "date", label: "Tanggal", render: (r) => dayjs(r.date).format("DD/MM/YYYY") },
  { key: "description", label: "Keterangan" },
  { key: "amount", label: "Jumlah", align: "right", render: (r) => formatIDR(r.amount) },
  { key: "status", label: "Status", render: (r) => <Badge variant="dot" color={STATUS[r.status]?.color}>{STATUS[r.status]?.label ?? r.status}</Badge> },
];

export default function ReimbursementsTab() {
  const qc = useQueryClient();
  const employees = useEmployeeOptions();

  const postMut = useMutation({
    mutationFn: async (id: number) => api.post(`${ENDPOINT}${id}/post/`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: [ENDPOINT] });
      qc.invalidateQueries({ queryKey: ["report"] });
      notifications.show({ color: "teal", message: "Reimbursement dibayar & diposting ke jurnal" });
    },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Gagal posting" }),
  });

  const fields: FormField[] = [
    { name: "employee", label: "Karyawan", type: "select", required: true, options: employees, span: 12 },
    { name: "date", label: "Tanggal", type: "date", required: true },
    { name: "amount", label: "Jumlah", type: "number", thousand: true, required: true },
    { name: "description", label: "Keterangan", type: "text", span: 12, placeholder: "Mis. beli ATK, transport…" },
  ];

  return (
    <CrudTable
      title="Reimbursement"
      endpoint={ENDPOINT}
      columns={columns}
      fields={fields}
      defaultValues={{ employee: "", date: dayjs().format("YYYY-MM-DD"), amount: 0, description: "" }}
      searchPlaceholder="Cari keterangan / karyawan…"
      extraActions={(row) =>
        row.is_posted ? null : (
          <Tooltip label="Bayar & posting ke jurnal">
            <ActionIcon variant="subtle" color="teal" onClick={() => postMut.mutate(row.id)}>
              <IconCircleCheck size={16} />
            </ActionIcon>
          </Tooltip>
        )
      }
    />
  );
}
