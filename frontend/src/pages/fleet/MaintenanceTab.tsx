import { Badge, ActionIcon, Tooltip } from "@mantine/core";
import { IconCircleCheck } from "@tabler/icons-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { notifications } from "@mantine/notifications";
import dayjs from "dayjs";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { useVehicleOptions } from "../../lib/useVehicles";
import { api } from "../../lib/api";
import { formatIDR } from "../../lib/format";

const ENDPOINT = "/fleet/maintenance-records/";

const columns: Column[] = [
  { key: "vehicle_plate", label: "Kendaraan" },
  { key: "date", label: "Tanggal", render: (r) => dayjs(r.date).format("DD/MM/YYYY") },
  { key: "description", label: "Keterangan" },
  { key: "cost", label: "Biaya", align: "right", render: (r) => formatIDR(r.cost) },
  { key: "vendor_name", label: "Bengkel/Vendor" },
  { key: "is_posted", label: "Jurnal", render: (r) => <Badge variant="dot" color={r.is_posted ? "teal" : "yellow"}>{r.is_posted ? "Terposting" : "Belum"}</Badge> },
];

export default function MaintenanceTab() {
  const qc = useQueryClient();
  const vehicles = useVehicleOptions();
  const { data: partners = [] } = useQuery({
    queryKey: ["partners-all"],
    queryFn: async () => (await api.get("/partners/", { params: { page_size: 1000 } })).data.results,
  });

  const postMut = useMutation({
    mutationFn: async (id: number) => api.post(`${ENDPOINT}${id}/post/`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: [ENDPOINT] });
      qc.invalidateQueries({ queryKey: ["report"] });
      qc.invalidateQueries({ queryKey: ["fleet-costs"] });
      notifications.show({ color: "teal", message: "Servis diposting ke jurnal" });
    },
    onError: (e: any) => notifications.show({ color: "red", message: e?.response?.data?.detail ?? "Gagal posting" }),
  });

  const fields: FormField[] = [
    { name: "vehicle", label: "Kendaraan", type: "select", required: true, options: vehicles },
    { name: "date", label: "Tanggal", type: "date", required: true },
    { name: "description", label: "Keterangan", type: "text", span: 12, placeholder: "Ganti oli, servis berkala…" },
    { name: "cost", label: "Biaya", type: "number", thousand: true, required: true },
    { name: "vendor", label: "Bengkel/Vendor", type: "select", options: partners.map((p: any) => ({ value: String(p.id), label: p.name })) },
  ];

  return (
    <CrudTable
      title="Servis"
      endpoint={ENDPOINT}
      columns={columns}
      fields={fields}
      defaultValues={{ vehicle: "", date: dayjs().format("YYYY-MM-DD"), description: "", cost: 0, vendor: "" }}
      searchPlaceholder="Cari keterangan servis…"
      extraActions={(row) =>
        row.is_posted ? null : (
          <Tooltip label="Posting ke jurnal">
            <ActionIcon variant="subtle" color="teal" onClick={() => postMut.mutate(row.id)}>
              <IconCircleCheck size={16} />
            </ActionIcon>
          </Tooltip>
        )
      }
    />
  );
}
