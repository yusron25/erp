import { ActionIcon, Tooltip } from "@mantine/core";
import { IconPrinter } from "@tabler/icons-react";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { CrudTable, type Column, type FormField } from "../../components/CrudTable";
import { api } from "../../lib/api";
import { openPdf } from "../../lib/pdf";
import { formatIDR } from "../../lib/format";

const PPH = [
  { value: "21", label: "PPh 21" },
  { value: "22", label: "PPh 22" },
  { value: "23", label: "PPh 23" },
  { value: "4_2", label: "PPh 4(2)" },
  { value: "26", label: "PPh 26" },
];

const columns: Column[] = [
  { key: "bukti_potong_number", label: "No. Bukti Potong" },
  { key: "pph_type_display", label: "Jenis" },
  { key: "partner_name", label: "Pihak Dipotong" },
  { key: "base_amount", label: "DPP", align: "right", render: (r) => formatIDR(r.base_amount) },
  { key: "rate", label: "Tarif", align: "right", render: (r) => `${r.rate}%` },
  { key: "amount", label: "PPh", align: "right", render: (r) => formatIDR(r.amount) },
];

export default function WithholdingTab() {
  const { data: partners = [] } = useQuery({
    queryKey: ["partners-all"],
    queryFn: async () => (await api.get("/partners/", { params: { page_size: 1000 } })).data.results,
  });

  const fields: FormField[] = [
    { name: "pph_type", label: "Jenis PPh", type: "select", required: true, options: PPH },
    {
      name: "partner", label: "Pihak Dipotong", type: "select", required: true,
      options: partners.map((p: any) => ({ value: String(p.id), label: p.name })),
    },
    { name: "date", label: "Tanggal", type: "date", required: true },
    { name: "base_amount", label: "DPP / Dasar Potong", type: "number", thousand: true, required: true },
    { name: "rate", label: "Tarif (%)", type: "number", required: true },
    { name: "bukti_potong_number", label: "No. Bukti Potong", type: "text", span: 12, help: "Kosongkan untuk auto-nomor (BP/tahun/urut)." },
  ];

  return (
    <CrudTable
      title="Bukti Potong"
      endpoint="/tax/withholding-taxes/"
      columns={columns}
      fields={fields}
      defaultValues={{ pph_type: "23", partner: "", date: dayjs().format("YYYY-MM-DD"), base_amount: 0, rate: 2, bukti_potong_number: "" }}
      searchPlaceholder="Cari bukti potong / pihak…"
      extraActions={(row) => (
        <Tooltip label="Cetak Bukti Potong">
          <ActionIcon variant="subtle" color="gray" onClick={() => openPdf(`/tax/withholding-taxes/${row.id}/pdf/`)}>
            <IconPrinter size={16} />
          </ActionIcon>
        </Tooltip>
      )}
    />
  );
}
